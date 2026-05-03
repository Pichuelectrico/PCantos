"""End-to-end ETL: search-by-judge → movimientos → actuaciones → SQLite + JSONL.

Designed to be resumable: state for each idJuicio is persisted in SQLite,
so a re-run skips already-completed cases.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import structlog

from satje_scraper.api.client import SatjeClient, open_client
from satje_scraper.api.models import (
    Actuacion,
    Causa,
    InformacionJuicio,
    JudicaturaIncidente,
    SearchByJuezPayload,
)
from satje_scraper.normalize import (
    classify_relevance,
    detect_cuantia,
    detect_decision,
    extract_normas_citadas,
    extract_text_from_html,
    normalize_acto_tipo,
)
from satje_scraper.storage import JsonlWriter, RagDocument, ScrapeStore

log = structlog.get_logger(__name__)


@dataclass(slots=True)
class ScrapeJob:
    """All inputs needed to scrape one judge's caseload."""

    cedula_juez: str
    nombre_juez: str = ""
    id_materia: list[int] = field(default_factory=list)
    id_tipo_accion: int | None = None
    id_delito: int | None = None
    id_provincia: str = ""
    id_canton: str = ""
    fecha_inicio: str = ""  # DD/MM/YYYY
    fecha_fin: str = ""

    page_size: int = 10
    max_pages: int | None = None
    concurrency: int = 4
    rate_per_second: float = 2.0

    out_dir: Path = field(default_factory=lambda: Path("data"))
    db_filename: str = "satje.sqlite3"
    jsonl_filename: str = "actuaciones.jsonl"
    lines_per_shard: int | None = 5000

    # PDFs / anexos. When download_pdfs is True, every actuación with
    # ieDocumentoAdjunto == "S" is downloaded into <out_dir>/pdfs/<idJuicio>/<uuid>.pdf
    # The on-disk path is recorded in the JSONL field `pdf_path`.
    download_pdfs: bool = False

    def payload(self) -> SearchByJuezPayload:
        return SearchByJuezPayload(
            identificacionJuez=self.cedula_juez,
            idMateria=self.id_materia,
            idTipoAccion=self.id_tipo_accion,
            idDelito=self.id_delito,
            idProvincia=self.id_provincia,
            idCanton=self.id_canton,
            fechaInicio=self.fecha_inicio,
            fechaFin=self.fecha_fin,
        )


def _isoformat(value: object) -> str | None:
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()  # type: ignore[no-any-return]
    return str(value)


def _build_rag_doc(
    *,
    actuacion: Actuacion,
    info: InformacionJuicio | None,
    incidente_group: JudicaturaIncidente | None,
    actores: list[str],
    demandados: list[str],
    job: ScrapeJob,
) -> tuple[RagDocument, dict[str, object]]:
    plain = extract_text_from_html(actuacion.actividad)
    tipo_norm = normalize_acto_tipo(actuacion.tipo)
    relevance = classify_relevance(tipo_norm)
    decision = detect_decision(plain) if relevance.es_ground_truth else None
    cuantia = detect_cuantia(plain) if relevance.es_ground_truth or relevance.es_input else None
    normas = extract_normas_citadas(plain)

    fecha_iso = _isoformat(actuacion.fecha)
    # uuid is unique per actuación (codigo collides between auto+notification pairs)
    doc_id = actuacion.uuid or f"{actuacion.idJuicio.strip()}_{actuacion.codigo}_{actuacion.idMovimientoJuicioIncidente or 0}"

    rag = RagDocument(
        id=doc_id,
        numero_proceso=actuacion.idJuicio.strip(),
        materia=info.nombreMateria if info else None,
        tipo_accion=info.nombreTipoAccion if info else None,
        asunto=info.nombreDelito if info else None,
        judicatura=incidente_group.nombreJudicatura if incidente_group else None,
        juez=job.nombre_juez,
        cedula_juez=job.cedula_juez,
        fecha_acto=fecha_iso,
        tipo_acto_raw=actuacion.tipo.strip(),
        tipo_acto_normalizado=tipo_norm.value,
        es_input=relevance.es_input,
        es_ground_truth=relevance.es_ground_truth,
        es_administrativo=relevance.es_administrativo,
        decision=decision.value if decision else None,
        normas_citadas=normas,
        cuantia_usd=cuantia,
        actores=actores,
        demandados=demandados,
        nombre_archivo=actuacion.nombreArchivo,
        texto=plain,
    )

    db_extras: dict[str, object] = {
        "tipo_normalizado": tipo_norm.value,
        "decision": decision.value if decision else None,
        "cuantia_usd": cuantia,
        "normas_citadas": normas,
        "es_input": relevance.es_input,
        "es_ground_truth": relevance.es_ground_truth,
        "es_administrativo": relevance.es_administrativo,
        "texto_plano": plain,
    }
    return rag, db_extras


async def _process_one_causa(
    *,
    client: SatjeClient,
    causa: Causa,
    job: ScrapeJob,
    store: ScrapeStore,
    jsonl: JsonlWriter,
    semaphore: asyncio.Semaphore,
) -> int:
    """Returns the number of actuaciones written for this causa."""

    async with semaphore:
        id_juicio = causa.idJuicio.strip()
        if store.is_completed(id_juicio):
            log.debug("skip.completed", idJuicio=id_juicio)
            return 0

        try:
            info_list, incidente_groups = await asyncio.gather(
                client.get_informacion_juicio(id_juicio),
                client.get_incidentes(id_juicio),
            )
        except Exception as exc:
            log.warning("fetch.causa_metadata.error", idJuicio=id_juicio, error=str(exc))
            store.mark_error(id_juicio, f"metadata: {exc}")
            return 0

        info = info_list[0] if info_list else None

        # SATJE sometimes returns the same actuación (same uuid) multiple times
        # within a single response — once per movimiento it's referenced from.
        # Dedupe per causa.
        seen_uuids: set[str] = set()

        store.upsert_causa(
            id_juicio=id_juicio,
            fecha_ingreso=causa.fechaIngreso,
            nombre_delito=causa.nombreDelito,
            estado_actual=causa.estadoActual,
            materia=info.nombreMateria if info else None,
            tipo_accion=info.nombreTipoAccion if info else None,
            judicatura=info.nombreJudicatura if info else None,
            nombre_juez=job.nombre_juez or None,
            cedula_juez=job.cedula_juez,
            info_raw=[i.model_dump(mode="json") for i in info_list],
        )

        total_actuaciones = 0
        for group in incidente_groups:
            for inc in group.lstIncidenteJudicatura:
                actores = [lit.nombresLitigante for lit in inc.lstLitiganteActor]
                demandados = [lit.nombresLitigante for lit in inc.lstLitiganteDemandado]
                store.upsert_incidente(
                    id_incidente_judicatura=inc.idIncidenteJudicatura,
                    id_juicio=id_juicio,
                    id_judicatura=group.idJudicatura,
                    id_movimiento_juicio_incidente=inc.idMovimientoJuicioIncidente,
                    incidente=inc.incidente,
                    fecha_crea=_isoformat(inc.fechaCrea),
                    nombre_judicatura=group.nombreJudicatura,
                    ciudad=group.ciudad,
                    actores=[lit.model_dump(mode="json") for lit in inc.lstLitiganteActor],
                    demandados=[lit.model_dump(mode="json") for lit in inc.lstLitiganteDemandado],
                    raw=inc.model_dump(mode="json"),
                )
                try:
                    actuaciones = await client.get_actuaciones(
                        id_juicio=id_juicio,
                        id_judicatura=group.idJudicatura,
                        id_incidente_judicatura=inc.idIncidenteJudicatura,
                        id_movimiento_juicio_incidente=inc.idMovimientoJuicioIncidente,
                        nombre_judicatura=group.nombreJudicatura or "",
                        incidente=inc.incidente,
                    )
                except Exception as exc:
                    log.warning(
                        "fetch.actuaciones.error",
                        idJuicio=id_juicio,
                        idIncidente=inc.idIncidenteJudicatura,
                        error=str(exc),
                    )
                    store.mark_error(id_juicio, f"actuaciones: {exc}")
                    continue

                for act in actuaciones:
                    rag, extras = _build_rag_doc(
                        actuacion=act,
                        info=info,
                        incidente_group=group,
                        actores=actores,
                        demandados=demandados,
                        job=job,
                    )
                    if rag.id in seen_uuids:
                        continue
                    seen_uuids.add(rag.id)
                    if (
                        job.download_pdfs
                        and act.uuid
                        and (act.ieDocumentoAdjunto or "").upper() == "S"
                    ):
                        pdf_dir = job.out_dir / "pdfs" / id_juicio
                        try:
                            saved = await client.download_pdf_to(act.uuid, pdf_dir)
                            rag.pdf_path = str(saved.relative_to(job.out_dir))
                        except Exception as exc:
                            log.warning(
                                "fetch.pdf.error",
                                idJuicio=id_juicio, uuid=act.uuid, error=str(exc),
                            )
                    store.upsert_actuacion(
                        uuid=rag.id,
                        codigo=act.codigo,
                        id_incidente_judicatura=inc.idIncidenteJudicatura,
                        id_juicio=id_juicio,
                        id_judicatura=group.idJudicatura,
                        fecha=_isoformat(act.fecha),
                        tipo_raw=act.tipo,
                        tipo_normalizado=str(extras["tipo_normalizado"]),
                        actividad_html=act.actividad,
                        texto_plano=str(extras["texto_plano"]),
                        decision=extras["decision"],  # type: ignore[arg-type]
                        cuantia_usd=extras["cuantia_usd"],  # type: ignore[arg-type]
                        normas_citadas=list(extras["normas_citadas"]),  # type: ignore[arg-type]
                        es_input=bool(extras["es_input"]),
                        es_ground_truth=bool(extras["es_ground_truth"]),
                        es_administrativo=bool(extras["es_administrativo"]),
                        nombre_archivo=act.nombreArchivo,
                        raw=act.model_dump(mode="json"),
                    )
                    jsonl.write(rag)
                    total_actuaciones += 1

        store.mark_completed(id_juicio, total_actuaciones)
        log.info(
            "causa.done",
            idJuicio=id_juicio,
            actuaciones=total_actuaciones,
        )
        return total_actuaciones


async def run_juez(job: ScrapeJob, *, dry_run: bool = False) -> dict[str, int]:
    """Run the full pipeline for a single judge."""

    job.out_dir.mkdir(parents=True, exist_ok=True)
    db_path = job.out_dir / job.db_filename
    jsonl_path = job.out_dir / job.jsonl_filename

    log.info(
        "scrape.start",
        cedula_juez=job.cedula_juez,
        nombre_juez=job.nombre_juez,
        materia=job.id_materia,
        out=str(job.out_dir),
    )

    semaphore = asyncio.Semaphore(job.concurrency)
    written = 0

    with ScrapeStore(db_path) as store, JsonlWriter(jsonl_path, job.lines_per_shard) as jsonl:
        async with open_client(rate_per_second=job.rate_per_second) as client:
            payload = job.payload()
            tasks: list[asyncio.Task[int]] = []
            count = 0
            async for causa in client.iter_search_by_juez(
                payload, page_size=job.page_size, max_pages=job.max_pages
            ):
                count += 1
                if dry_run:
                    log.info("dry_run.causa", idJuicio=causa.idJuicio, nombreDelito=causa.nombreDelito)
                    continue
                tasks.append(
                    asyncio.create_task(
                        _process_one_causa(
                            client=client,
                            causa=causa,
                            job=job,
                            store=store,
                            jsonl=jsonl,
                            semaphore=semaphore,
                        )
                    )
                )
                # process in chunks of 100 to avoid unbounded memory in long runs
                if len(tasks) >= 100:
                    written += sum(await asyncio.gather(*tasks, return_exceptions=False))
                    tasks = []

            if tasks:
                written += sum(await asyncio.gather(*tasks, return_exceptions=False))

        stats = store.stats()
        log.info("scrape.done", causas_listadas=count, actuaciones_escritas=written, **stats)
        return {"causas_listadas": count, "actuaciones_escritas": written, **stats}


def _items_or_empty(maybe: Iterable[object] | None) -> list[object]:
    return list(maybe) if maybe else []
