"""Async HTTP client for the SATJE / E-SATJE 2020 backend.

Reverse-engineered from the Angular SPA at
https://procesosjudiciales.funcionjudicial.gob.ec (v4.0.1).

The backend has no auth and no captcha enforcement (the reCAPTCHA visible in
the SPA is purely client-side gating). All endpoints are public.

Concurrency model: a single httpx.AsyncClient with a semaphore-based rate
limiter and tenacity-driven exponential backoff on 429/5xx responses.
"""

from __future__ import annotations

import asyncio
import random
from contextlib import asynccontextmanager
from pathlib import Path
from types import TracebackType
from typing import Any, AsyncIterator, Self

import httpx
import structlog
from tenacity import (
    AsyncRetrying,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential_jitter,
)

from satje_scraper.api.models import (
    Actuacion,
    ActuacionRequest,
    Canton,
    Causa,
    Delito,
    InformacionJuicio,
    Juez,
    JudicaturaIncidente,
    Materia,
    Provincia,
    SearchByJuezPayload,
    SearchByJuezResponse,
    TipoAccion,
    coerce_list,
)

log = structlog.get_logger(__name__)


# ---------- Constants ----------

API_BASE = "https://api.funcionjudicial.gob.ec"
SPA_ORIGIN = "https://procesosjudiciales.funcionjudicial.gob.ec"

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)

URL_MANTICORE = f"{API_BASE}/MANTICORE-SERVICE/api/manticore"
URL_CONSULTA = f"{API_BASE}/EXPEL-CONSULTA-CAUSAS-SERVICE/api/consulta-causas"
URL_CONSULTA_CLEX = f"{API_BASE}/EXPEL-CONSULTA-CAUSAS-CLEX-SERVICE/api/consulta-causas-clex"
URL_CATALOGO = f"{API_BASE}/EXPEL-CATALOGO-JURIDICO-SERVICE/api/catalogo"
URL_UBICACION = f"{API_BASE}/EXPEL-UBICACION-SERVICE/api/ubicacion"
URL_JUDICATURAS = f"{API_BASE}/EXPEL-JUDICATURAS-SERVICE/api/judicaturas"
URL_DOCUMENTO = f"{API_BASE}/CJ-DOCUMENTO-SERVICE/api/document"
URL_DOCUMENTO_HBA = f"{URL_DOCUMENTO}/query/hba"  # ?code={uuid}


def _is_retriable(exc: BaseException) -> bool:
    """Retry on transient errors: 429, 5xx, network/timeout."""

    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code == 429 or exc.response.status_code >= 500
    return isinstance(exc, (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError))


class RateLimiter:
    """Simple token-bucket-ish limiter via asyncio.Semaphore + sleep with jitter."""

    def __init__(self, rate_per_second: float, jitter_ratio: float = 0.25):
        self._period = 1.0 / max(rate_per_second, 0.01)
        self._jitter_ratio = jitter_ratio
        self._lock = asyncio.Lock()
        self._next_ts = 0.0

    async def acquire(self) -> None:
        async with self._lock:
            now = asyncio.get_event_loop().time()
            wait = self._next_ts - now
            if wait > 0:
                await asyncio.sleep(wait)
            base = self._period
            jitter = random.uniform(-base * self._jitter_ratio, base * self._jitter_ratio)
            self._next_ts = max(now, self._next_ts) + base + jitter


# ---------- Client ----------

class SatjeClient:
    """Async client for the public SATJE / E-SATJE 2020 backend.

    Usage::

        async with SatjeClient() as client:
            jueces = await client.list_jueces()
            search = await client.search_by_juez(SearchByJuezPayload(
                identificacionJuez="0103599049", idMateria=[32]),
                page=1, size=10)
    """

    def __init__(
        self,
        rate_per_second: float = 2.0,
        timeout: float = 30.0,
        max_retries: int = 5,
        user_agent: str = DEFAULT_USER_AGENT,
        spa_referer: str = SPA_ORIGIN + "/busqueda-por-juez",
    ) -> None:
        self._rate = RateLimiter(rate_per_second)
        self._max_retries = max_retries
        # The backend sometimes responds with `application/vnd.api.v1+json`, so we ask
        # for "*/*" to avoid 406 / odd 500 paths inside the gateway content negotiation.
        self._client = httpx.AsyncClient(
            timeout=timeout,
            headers={
                "User-Agent": user_agent,
                "Origin": SPA_ORIGIN,
                "Referer": spa_referer,
                "Accept": "*/*",
                "Accept-Language": "es-EC,es;q=0.9,en;q=0.8",
            },
            follow_redirects=True,
        )

    # context manager glue
    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        await self._client.aclose()

    # ---- Internal request helpers ----

    async def _request(
        self,
        method: str,
        url: str,
        *,
        json: Any = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        await self._rate.acquire()
        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(self._max_retries),
            wait=wait_exponential_jitter(initial=1, max=30),
            retry=retry_if_exception(_is_retriable),
            reraise=True,
        ):
            with attempt:
                log.debug("satje.request", method=method, url=url, params=params)
                resp = await self._client.request(method, url, json=json, params=params)
                resp.raise_for_status()
                return resp.json()
        # unreachable — tenacity reraises on exhaustion
        raise RuntimeError("retry loop exited without raising")

    # ---- 1. Jueces ----

    async def list_jueces(self) -> list[Juez]:
        """GET /MANTICORE/consulta/jueces — all judges in Ecuador."""

        data = await self._request("GET", f"{URL_MANTICORE}/consulta/jueces")
        return [Juez.model_validate(x) for x in data]

    async def find_juez_by_name(self, nombre_substring: str) -> list[Juez]:
        """Local filter by case-insensitive substring on nombrejuez."""

        target = nombre_substring.upper().strip()
        all_jueces = await self.list_jueces()
        return [j for j in all_jueces if target in j.nombrejuez.upper()]

    # ---- 2. Search by judge ----

    async def search_by_juez(
        self,
        payload: SearchByJuezPayload,
        page: int = 1,
        size: int = 10,
    ) -> SearchByJuezResponse:
        """POST /MANTICORE/consulta/procesos-judiciales-resueltos."""

        data = await self._request(
            "POST",
            f"{URL_MANTICORE}/consulta/procesos-judiciales-resueltos",
            json={"resultadoSearch": payload.model_dump(by_alias=True)},
            params={"page": page, "size": size},
        )
        return SearchByJuezResponse.model_validate(data)

    async def iter_search_by_juez(
        self,
        payload: SearchByJuezPayload,
        page_size: int = 10,
        max_pages: int | None = None,
    ) -> AsyncIterator[Causa]:
        """Yield every Causa for a judge, paging until exhausted.

        max_pages is a safety cap; None means no limit.
        """

        page = 1
        seen = 0
        while True:
            resp = await self.search_by_juez(payload, page=page, size=page_size)
            if not resp.resultadoProcesosResueltos:
                break
            for c in resp.resultadoProcesosResueltos:
                yield c
                seen += 1
            log.info(
                "search_by_juez.page",
                page=page,
                yielded=len(resp.resultadoProcesosResueltos),
                total_so_far=seen,
                total_registros=resp.totalRegistros,
            )
            if seen >= resp.totalRegistros:
                break
            if max_pages is not None and page >= max_pages:
                break
            page += 1

    # ---- 3. Información juicio + incidentes + actuaciones ----

    async def get_informacion_juicio(self, id_juicio: str) -> list[InformacionJuicio]:
        """GET /CONSULTA/informacion/getInformacionJuicio/{idJuicio}.

        Always returns a list (usually length 0 or 1) per API contract.
        """

        data = await self._request(
            "GET", f"{URL_CONSULTA}/informacion/getInformacionJuicio/{id_juicio.strip()}"
        )
        return coerce_list(data, InformacionJuicio)  # type: ignore[return-value]

    async def get_incidentes(self, id_juicio: str) -> list[JudicaturaIncidente]:
        """GET /CONSULTA-CLEX/informacion/getIncidenteJudicatura/{idJuicio}."""

        data = await self._request(
            "GET", f"{URL_CONSULTA_CLEX}/informacion/getIncidenteJudicatura/{id_juicio.strip()}"
        )
        return coerce_list(data, JudicaturaIncidente)  # type: ignore[return-value]

    async def get_actuaciones(
        self,
        *,
        id_juicio: str,
        id_judicatura: str,
        id_incidente_judicatura: int,
        id_movimiento_juicio_incidente: int,
        nombre_judicatura: str = "",
        incidente: int = 1,
    ) -> list[Actuacion]:
        """POST /CONSULTA/informacion/actuacionesJudiciales."""

        body = ActuacionRequest(
            idMovimientoJuicioIncidente=id_movimiento_juicio_incidente,
            idJuicio=id_juicio.strip(),
            idJudicatura=id_judicatura,
            idIncidenteJudicatura=id_incidente_judicatura,
            aplicativo="web",
            nombreJudicatura=nombre_judicatura,
            incidente=incidente,
        )
        data = await self._request(
            "POST",
            f"{URL_CONSULTA}/informacion/actuacionesJudiciales",
            json=body.model_dump(),
        )
        return coerce_list(data, Actuacion)  # type: ignore[return-value]

    # ---- 4. Catálogos ----

    async def list_materias(self) -> list[Materia]:
        data = await self._request("GET", f"{URL_CATALOGO}/materia/getAllNemonico")
        return [Materia.model_validate(x) for x in data]

    async def list_tipo_accion(self, id_materia: int) -> list[TipoAccion]:
        data = await self._request(
            "GET", f"{URL_CATALOGO}/tipoAccion/obtenerPorIdMateria/{id_materia}"
        )
        return [TipoAccion.model_validate(x) for x in data]

    async def list_delitos(self, id_materia: int, id_tipo_accion: int) -> list[Delito]:
        data = await self._request(
            "GET",
            f"{URL_CATALOGO}/delito/obtenerPorIdMateriaIdTipoAccion/{id_materia}/{id_tipo_accion}",
        )
        return [Delito.model_validate(x) for x in data]

    async def list_provincias(self) -> list[Provincia]:
        data = await self._request("GET", f"{URL_UBICACION}/provincia/getAll")
        return [Provincia.model_validate(x) for x in data]

    async def list_cantones(self, id_provincia: str) -> list[Canton]:
        data = await self._request(
            "GET", f"{URL_UBICACION}/canton/byProvinciaId/{id_provincia}"
        )
        return [Canton.model_validate(x) for x in data]

    # ---- 5. Document download ----

    async def download_pdf(self, uuid: str) -> bytes:
        """GET /CJ-DOCUMENTO-SERVICE/api/document/query/hba?code={uuid}.

        Returns raw bytes (typically application/pdf, sometimes audio/video for
        anexos). Caller is responsible for sniffing Content-Type and writing
        the right extension.
        """

        await self._rate.acquire()
        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(self._max_retries),
            wait=wait_exponential_jitter(initial=1, max=30),
            retry=retry_if_exception(_is_retriable),
            reraise=True,
        ):
            with attempt:
                resp = await self._client.get(URL_DOCUMENTO_HBA, params={"code": uuid})
                resp.raise_for_status()
                return resp.content
        raise RuntimeError("retry loop exited without raising")

    async def download_pdf_to(self, uuid: str, dest: "str | Path") -> Path:
        """Download a PDF (or other anexo) to ``dest``. Returns the final Path.

        If ``dest`` is a directory, the filename is derived from the
        Content-Disposition header (server provides a UUID-based name).
        """

        from pathlib import Path  # local to avoid forward-ref pollution
        await self._rate.acquire()
        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(self._max_retries),
            wait=wait_exponential_jitter(initial=1, max=30),
            retry=retry_if_exception(_is_retriable),
            reraise=True,
        ):
            with attempt:
                resp = await self._client.get(URL_DOCUMENTO_HBA, params={"code": uuid})
                resp.raise_for_status()
                target = Path(dest)
                if target.is_dir():
                    cd = resp.headers.get("Content-Disposition", "")
                    fn = ""
                    if "filename=" in cd:
                        fn = cd.split("filename=", 1)[1].strip().strip('"').strip()
                    if not fn:
                        ext = ".pdf" if "pdf" in resp.headers.get("Content-Type", "") else ".bin"
                        fn = f"{uuid}{ext}"
                    target = target / fn
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(resp.content)
                return target
        raise RuntimeError("retry loop exited without raising")


# ---------- Convenience ----------

@asynccontextmanager
async def open_client(**kwargs: Any) -> AsyncIterator[SatjeClient]:
    """Context-manager helper: ``async with open_client() as c:``."""

    client = SatjeClient(**kwargs)
    try:
        yield client
    finally:
        await client.aclose()
