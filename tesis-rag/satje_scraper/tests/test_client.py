"""Mocked HTTP tests for SatjeClient using respx — no real network."""

from __future__ import annotations

import httpx
import pytest
import respx

from satje_scraper.api.client import (
    URL_CATALOGO,
    URL_CONSULTA,
    URL_CONSULTA_CLEX,
    URL_MANTICORE,
    URL_UBICACION,
    SatjeClient,
)
from satje_scraper.api.models import SearchByJuezPayload


@pytest.mark.asyncio
@respx.mock
async def test_list_jueces() -> None:
    respx.get(f"{URL_MANTICORE}/consulta/jueces").mock(
        return_value=httpx.Response(
            200,
            json=[
                {"idjuez": None, "identificacionjuez": "0103599049",
                 "nombrejuez": "RIERA  PALLCHISACA ROMELIA ENRIQUETA"},
            ],
        )
    )
    async with SatjeClient(rate_per_second=1000) as c:
        jueces = await c.list_jueces()
    assert len(jueces) == 1
    assert jueces[0].identificacionjuez == "0103599049"


@pytest.mark.asyncio
@respx.mock
async def test_search_by_juez_wraps_payload() -> None:
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        import json
        captured["body"] = json.loads(request.content.decode())
        captured["params"] = dict(request.url.params)
        return httpx.Response(
            200,
            json={
                "totalRegistros": 1,
                "resultadoProcesosResueltos": [{
                    "fechaIngreso": "2023-11-23 14:59:31.807",
                    "idJuicio": "01333202311549",
                    "nombreDelito": "COBRO DE PAGARÉ A LA ORDEN",
                    "estadoActual": "A",
                }],
            },
        )

    respx.post(f"{URL_MANTICORE}/consulta/procesos-judiciales-resueltos").mock(side_effect=handler)
    async with SatjeClient(rate_per_second=1000) as c:
        resp = await c.search_by_juez(
            SearchByJuezPayload(identificacionJuez="0103599049", idMateria=[32]),
            page=1, size=10,
        )
    assert resp.totalRegistros == 1
    assert resp.resultadoProcesosResueltos[0].idJuicio == "01333202311549"
    assert captured["body"] == {
        "resultadoSearch": {
            "identificacionJuez": "0103599049", "idMateria": [32],
            "idTipoAccion": None, "idDelito": None,
            "idProvincia": "", "idCanton": "", "fechaInicio": "", "fechaFin": "",
        }
    }
    assert captured["params"] == {"page": "1", "size": "10"}


@pytest.mark.asyncio
@respx.mock
async def test_iter_search_paginates_until_total() -> None:
    page1 = {"totalRegistros": 3, "resultadoProcesosResueltos": [
        {"idJuicio": "A", "fechaIngreso": "x", "nombreDelito": "d", "estadoActual": "A"},
        {"idJuicio": "B", "fechaIngreso": "x", "nombreDelito": "d", "estadoActual": "A"},
    ]}
    page2 = {"totalRegistros": 3, "resultadoProcesosResueltos": [
        {"idJuicio": "C", "fechaIngreso": "x", "nombreDelito": "d", "estadoActual": "A"},
    ]}

    route = respx.post(f"{URL_MANTICORE}/consulta/procesos-judiciales-resueltos").mock(
        side_effect=[
            httpx.Response(200, json=page1),
            httpx.Response(200, json=page2),
        ]
    )
    async with SatjeClient(rate_per_second=1000) as c:
        ids = []
        async for causa in c.iter_search_by_juez(
            SearchByJuezPayload(identificacionJuez="X", idMateria=[1]), page_size=2
        ):
            ids.append(causa.idJuicio)
    assert ids == ["A", "B", "C"]
    assert route.call_count == 2


@pytest.mark.asyncio
@respx.mock
async def test_get_actuaciones_posts_correct_body() -> None:
    captured = {}

    def handler(req: httpx.Request) -> httpx.Response:
        import json
        captured["body"] = json.loads(req.content.decode())
        return httpx.Response(200, json=[{
            "codigo": 1, "idJudicatura": "01333", "idJuicio": "01333202311549",
            "fecha": "2024-05-28T10:17:00",
            "tipo": "SENTENCIA", "actividad": "<p>texto</p>",
        }])

    respx.post(f"{URL_CONSULTA}/informacion/actuacionesJudiciales").mock(side_effect=handler)
    async with SatjeClient(rate_per_second=1000) as c:
        actuaciones = await c.get_actuaciones(
            id_juicio="01333202311549", id_judicatura="01333",
            id_incidente_judicatura=27043096,
            id_movimiento_juicio_incidente=25673594,
            nombre_judicatura="UNIDAD JUDICIAL CIVIL CUENCA",
            incidente=1,
        )
    assert len(actuaciones) == 1
    assert captured["body"] == {
        "idMovimientoJuicioIncidente": 25673594,
        "idJuicio": "01333202311549",
        "idJudicatura": "01333",
        "idIncidenteJudicatura": 27043096,
        "aplicativo": "web",
        "nombreJudicatura": "UNIDAD JUDICIAL CIVIL CUENCA",
        "incidente": 1,
    }


@pytest.mark.asyncio
@respx.mock
async def test_retries_on_500() -> None:
    route = respx.get(f"{URL_CATALOGO}/materia/getAllNemonico").mock(
        side_effect=[
            httpx.Response(500, json={"err": "boom"}),
            httpx.Response(200, json=[{"idMateria": 32, "nombreMateria": "CIVIL"}]),
        ]
    )
    async with SatjeClient(rate_per_second=1000, max_retries=3) as c:
        materias = await c.list_materias()
    assert materias[0].idMateria == 32
    assert route.call_count == 2


@pytest.mark.asyncio
@respx.mock
async def test_get_incidentes_uses_clex() -> None:
    respx.get(f"{URL_CONSULTA_CLEX}/informacion/getIncidenteJudicatura/01333202311549").mock(
        return_value=httpx.Response(200, json=[{
            "idJudicatura": "01333", "nombreJudicatura": "X", "ciudad": "C",
            "lstIncidenteJudicatura": [{
                "idIncidenteJudicatura": 1, "idMovimientoJuicioIncidente": 2,
                "idJudicaturaDestino": "01333",
                "fechaCrea": "2023-11-23T14:59:31.807",
                "incidente": 1,
                "lstLitiganteActor": [], "lstLitiganteDemandado": [],
            }],
        }])
    )
    async with SatjeClient(rate_per_second=1000) as c:
        groups = await c.get_incidentes("01333202311549")
    assert groups[0].nombreJudicatura == "X"


@pytest.mark.asyncio
@respx.mock
async def test_provincias() -> None:
    respx.get(f"{URL_UBICACION}/provincia/getAll").mock(
        return_value=httpx.Response(200, json=[
            {"idProvincia": "01", "nombreProvincia": "AZUAY", "idPais": "EC"},
        ])
    )
    async with SatjeClient(rate_per_second=1000) as c:
        provs = await c.list_provincias()
    assert provs[0].idProvincia == "01"
