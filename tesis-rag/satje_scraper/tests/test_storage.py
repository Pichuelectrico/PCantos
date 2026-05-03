"""Persistence tests — uses a temporary SQLite file."""

from __future__ import annotations

import json
from pathlib import Path

from satje_scraper.storage import JsonlWriter, RagDocument, ScrapeStore


def test_scrapestore_roundtrip(tmp_path: Path) -> None:
    db = tmp_path / "test.sqlite3"
    with ScrapeStore(db) as store:
        store.upsert_causa(
            id_juicio="01333202311549",
            fecha_ingreso="2023-11-23 14:59:31.807",
            nombre_delito="COBRO DE PAGARÉ A LA ORDEN",
            estado_actual="A",
            materia="CIVIL",
            tipo_accion="EJECUTIVO",
            judicatura="UNIDAD JUDICIAL CIVIL CUENCA",
            nombre_juez="RIERA PALLCHISACA ROMELIA ENRIQUETA",
            cedula_juez="0103599049",
            info_raw=[{"some": "data"}],
        )
        store.upsert_incidente(
            id_incidente_judicatura=27043096,
            id_juicio="01333202311549",
            id_judicatura="01333",
            id_movimiento_juicio_incidente=25673594,
            incidente=1,
            fecha_crea="2023-11-23T14:59:31.807",
            nombre_judicatura="UNIDAD JUDICIAL CIVIL CUENCA",
            ciudad="CUENCA",
            actores=[{"nombresLitigante": "COOPERATIVA"}],
            demandados=[{"nombresLitigante": "DEMANDADO"}],
            raw={"k": "v"},
        )
        store.upsert_actuacion(
            uuid="20240528-101700-A",
            codigo=12345,
            id_incidente_judicatura=27043096,
            id_juicio="01333202311549",
            id_judicatura="01333",
            fecha="2024-05-28T10:17:00",
            tipo_raw="SENTENCIA (RESOLUCION) ",
            tipo_normalizado="SENTENCIA",
            actividad_html="<p>Texto sentencia</p>",
            texto_plano="Texto sentencia",
            decision="procedente",
            cuantia_usd=3893.97,
            normas_citadas=["Art. 352 COGEP"],
            es_input=False,
            es_ground_truth=True,
            es_administrativo=False,
            nombre_archivo="01333202311549_X.pdf",
            raw={"codigo": 12345},
        )
        # Upsert idempotency
        store.upsert_actuacion(
            uuid="20240528-101700-A",
            codigo=12345,
            id_incidente_judicatura=27043096,
            id_juicio="01333202311549",
            id_judicatura="01333",
            fecha="2024-05-28T10:17:00",
            tipo_raw="SENTENCIA (RESOLUCION) ",
            tipo_normalizado="SENTENCIA",
            actividad_html="<p>Texto sentencia v2</p>",
            texto_plano="Texto sentencia v2",
            decision="procedente",
            cuantia_usd=3893.97,
            normas_citadas=["Art. 352 COGEP", "Art. 187 Código de Comercio"],
            es_input=False,
            es_ground_truth=True,
            es_administrativo=False,
            nombre_archivo="01333202311549_X.pdf",
            raw={"codigo": 12345, "v": 2},
        )
        # Different uuid but same codigo → second row, not upsert
        store.upsert_actuacion(
            uuid="20240528-101700-B",
            codigo=12345,
            id_incidente_judicatura=27043096,
            id_juicio="01333202311549",
            id_judicatura="01333",
            fecha="2024-05-28T10:18:00",
            tipo_raw="SENTENCIA (RAZON DE NOTIFICACION)",
            tipo_normalizado="NOTIFICACION",
            actividad_html="<p>Notif</p>",
            texto_plano="Notif",
            decision=None,
            cuantia_usd=None,
            normas_citadas=[],
            es_input=False,
            es_ground_truth=False,
            es_administrativo=True,
            nombre_archivo=None,
            raw={"codigo": 12345, "uuid": "B"},
        )
        store.mark_completed("01333202311549", 2)
        assert store.is_completed("01333202311549")
        assert store.stats() == {"causas": 1, "incidentes": 1, "actuaciones": 2}
        # The first row (uuid A) was upserted with v2 content
        row_a = store._conn.execute(
            "SELECT texto_plano FROM actuaciones WHERE uuid = ?", ("20240528-101700-A",)
        ).fetchone()
        assert row_a["texto_plano"] == "Texto sentencia v2"


def test_state_pending(tmp_path: Path) -> None:
    with ScrapeStore(tmp_path / "s.sqlite3") as store:
        store.upsert_causa(id_juicio="A", fecha_ingreso=None, nombre_delito=None, estado_actual=None)
        store.mark_completed("A", 0)
        store.upsert_causa(id_juicio="B", fecha_ingreso=None, nombre_delito=None, estado_actual=None)
        pending = store.list_pending(["A", "B", "C"])
        assert pending == ["B", "C"]


def test_state_error_marks_pending(tmp_path: Path) -> None:
    with ScrapeStore(tmp_path / "s.sqlite3") as store:
        store.mark_error("X", "boom")
        assert not store.is_completed("X")
        assert store.list_pending(["X", "Y"]) == ["X", "Y"]


def test_jsonl_writer(tmp_path: Path) -> None:
    path = tmp_path / "out.jsonl"
    with JsonlWriter(path) as w:
        w.write(RagDocument(
            id="1", numero_proceso="01333202311549", materia="CIVIL",
            tipo_accion="EJECUTIVO", asunto="COBRO DE PAGARÉ",
            judicatura="Unidad Civil Cuenca", juez="RIERA",
            cedula_juez="0103599049",
            fecha_acto="2024-05-28T10:17:00",
            tipo_acto_raw="SENTENCIA", tipo_acto_normalizado="SENTENCIA",
            es_input=False, es_ground_truth=True, es_administrativo=False,
            decision="procedente", normas_citadas=["Art. 352 COGEP"], cuantia_usd=3893.97,
            actores=["X"], demandados=["Y"],
            texto="Texto sentencia plana",
        ))

    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    obj = json.loads(lines[0])
    assert obj["es_ground_truth"] is True
    assert obj["fecha_acto"] == "2024-05-28T10:17:00"
    assert obj["fetched_at"]


def test_jsonl_shards(tmp_path: Path) -> None:
    base = tmp_path / "shard.jsonl"
    with JsonlWriter(base, lines_per_shard=2) as w:
        for i in range(5):
            w.write(RagDocument(
                id=str(i), numero_proceso="X", materia=None, tipo_accion=None,
                asunto=None, judicatura=None, juez=None, cedula_juez="",
                fecha_acto=None, tipo_acto_raw="", tipo_acto_normalizado="OTROS",
                es_input=False, es_ground_truth=False, es_administrativo=False,
                decision=None, normas_citadas=[], cuantia_usd=None, texto="",
            ))

    files = sorted(p.name for p in tmp_path.iterdir())
    # 5 lines, 2 per shard → 3 shards (2+2+1)
    shards = [f for f in files if f.startswith("shard.")]
    assert len(shards) == 3
