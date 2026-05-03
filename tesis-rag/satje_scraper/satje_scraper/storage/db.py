"""SQLite persistence layer for the SATJE scraper.

Three tables:
    causas            — one row per idJuicio
    incidentes        — one row per idIncidenteJudicatura (FK to causas)
    actuaciones       — one row per (codigo, idIncidenteJudicatura)

The store is idempotent: re-running the scraper re-upserts the same rows.
We also keep a `state` table to mark which causas have been fully processed,
so an interrupted run can resume.
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


def _now_utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")

SCHEMA = """
CREATE TABLE IF NOT EXISTS causas (
    id_juicio        TEXT PRIMARY KEY,
    fecha_ingreso    TEXT,
    nombre_delito    TEXT,
    estado_actual    TEXT,
    materia          TEXT,
    tipo_accion      TEXT,
    judicatura       TEXT,
    nombre_juez      TEXT,
    cedula_juez      TEXT,
    info_raw         TEXT,                     -- JSON of getInformacionJuicio
    fetched_at       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS incidentes (
    id_incidente_judicatura      INTEGER PRIMARY KEY,
    id_juicio                    TEXT NOT NULL,
    id_judicatura                TEXT,
    id_movimiento_juicio_incidente INTEGER,
    incidente                    INTEGER,
    fecha_crea                   TEXT,
    nombre_judicatura            TEXT,
    ciudad                       TEXT,
    actores_json                 TEXT,
    demandados_json              TEXT,
    raw                          TEXT,
    FOREIGN KEY (id_juicio) REFERENCES causas(id_juicio)
);

CREATE INDEX IF NOT EXISTS idx_incidentes_juicio ON incidentes(id_juicio);

CREATE TABLE IF NOT EXISTS actuaciones (
    -- Primary key is the API-supplied uuid: codigo collides because a single auto and
    -- its razón-de-notificación share the same codigo. uuid is unique per actuación.
    uuid                         TEXT PRIMARY KEY,
    codigo                       INTEGER NOT NULL,
    id_incidente_judicatura      INTEGER NOT NULL,
    id_juicio                    TEXT NOT NULL,
    id_judicatura                TEXT,
    fecha                        TEXT,
    tipo_raw                     TEXT,
    tipo_normalizado             TEXT,
    actividad_html               TEXT,
    texto_plano                  TEXT,
    decision                     TEXT,
    cuantia_usd                  REAL,
    normas_citadas_json          TEXT,
    es_input                     INTEGER DEFAULT 0,
    es_ground_truth              INTEGER DEFAULT 0,
    es_administrativo            INTEGER DEFAULT 0,
    nombre_archivo               TEXT,
    raw                          TEXT,
    fetched_at                   TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_actuaciones_juicio ON actuaciones(id_juicio);
CREATE INDEX IF NOT EXISTS idx_actuaciones_tipo ON actuaciones(tipo_normalizado);
CREATE INDEX IF NOT EXISTS idx_actuaciones_codigo ON actuaciones(codigo);

CREATE TABLE IF NOT EXISTS state (
    id_juicio        TEXT PRIMARY KEY,
    completed_at     TEXT,
    actuaciones_count INTEGER,
    error            TEXT
);
"""


class ScrapeStore:
    """Thin sqlite3 wrapper. Connection is opened lazily and reused per instance."""

    def __init__(self, db_path: str | Path) -> None:
        self.path = Path(db_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path, isolation_level=None)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.executescript(SCHEMA)

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "ScrapeStore":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    @contextmanager
    def _tx(self) -> Iterator[sqlite3.Connection]:
        self._conn.execute("BEGIN")
        try:
            yield self._conn
        except Exception:
            self._conn.execute("ROLLBACK")
            raise
        else:
            self._conn.execute("COMMIT")

    # ---- Reads ----

    def is_completed(self, id_juicio: str) -> bool:
        row = self._conn.execute(
            "SELECT completed_at, error FROM state WHERE id_juicio = ?", (id_juicio,)
        ).fetchone()
        return bool(row and row["completed_at"] and not row["error"])

    def list_pending(self, all_ids: list[str]) -> list[str]:
        if not all_ids:
            return []
        placeholders = ",".join(["?"] * len(all_ids))
        rows = self._conn.execute(
            f"SELECT id_juicio FROM state WHERE completed_at IS NOT NULL "
            f"AND error IS NULL AND id_juicio IN ({placeholders})",
            all_ids,
        ).fetchall()
        done = {r["id_juicio"] for r in rows}
        return [j for j in all_ids if j not in done]

    def stats(self) -> dict[str, int]:
        c = self._conn.execute("SELECT COUNT(*) FROM causas").fetchone()[0]
        i = self._conn.execute("SELECT COUNT(*) FROM incidentes").fetchone()[0]
        a = self._conn.execute("SELECT COUNT(*) FROM actuaciones").fetchone()[0]
        return {"causas": c, "incidentes": i, "actuaciones": a}

    # ---- Writes ----

    def upsert_causa(
        self,
        *,
        id_juicio: str,
        fecha_ingreso: str | None,
        nombre_delito: str | None,
        estado_actual: str | None,
        materia: str | None = None,
        tipo_accion: str | None = None,
        judicatura: str | None = None,
        nombre_juez: str | None = None,
        cedula_juez: str | None = None,
        info_raw: dict[str, Any] | list[Any] | None = None,
    ) -> None:
        with self._tx() as c:
            c.execute(
                """
                INSERT INTO causas (id_juicio, fecha_ingreso, nombre_delito, estado_actual,
                                    materia, tipo_accion, judicatura,
                                    nombre_juez, cedula_juez, info_raw, fetched_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id_juicio) DO UPDATE SET
                    fecha_ingreso=excluded.fecha_ingreso,
                    nombre_delito=excluded.nombre_delito,
                    estado_actual=excluded.estado_actual,
                    materia=COALESCE(excluded.materia, causas.materia),
                    tipo_accion=COALESCE(excluded.tipo_accion, causas.tipo_accion),
                    judicatura=COALESCE(excluded.judicatura, causas.judicatura),
                    nombre_juez=COALESCE(excluded.nombre_juez, causas.nombre_juez),
                    cedula_juez=COALESCE(excluded.cedula_juez, causas.cedula_juez),
                    info_raw=COALESCE(excluded.info_raw, causas.info_raw),
                    fetched_at=excluded.fetched_at
                """,
                (
                    id_juicio,
                    fecha_ingreso,
                    nombre_delito,
                    estado_actual,
                    materia,
                    tipo_accion,
                    judicatura,
                    nombre_juez,
                    cedula_juez,
                    json.dumps(info_raw, ensure_ascii=False) if info_raw is not None else None,
                    _now_utc_iso(),
                ),
            )

    def upsert_incidente(
        self,
        *,
        id_incidente_judicatura: int,
        id_juicio: str,
        id_judicatura: str | None,
        id_movimiento_juicio_incidente: int | None,
        incidente: int | None,
        fecha_crea: str | None,
        nombre_judicatura: str | None,
        ciudad: str | None,
        actores: list[dict[str, Any]] | None,
        demandados: list[dict[str, Any]] | None,
        raw: dict[str, Any] | list[Any] | None,
    ) -> None:
        with self._tx() as c:
            c.execute(
                """
                INSERT INTO incidentes (id_incidente_judicatura, id_juicio, id_judicatura,
                                        id_movimiento_juicio_incidente, incidente,
                                        fecha_crea, nombre_judicatura, ciudad,
                                        actores_json, demandados_json, raw)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id_incidente_judicatura) DO UPDATE SET
                    id_juicio=excluded.id_juicio,
                    id_judicatura=excluded.id_judicatura,
                    id_movimiento_juicio_incidente=excluded.id_movimiento_juicio_incidente,
                    incidente=excluded.incidente,
                    fecha_crea=excluded.fecha_crea,
                    nombre_judicatura=excluded.nombre_judicatura,
                    ciudad=excluded.ciudad,
                    actores_json=excluded.actores_json,
                    demandados_json=excluded.demandados_json,
                    raw=excluded.raw
                """,
                (
                    id_incidente_judicatura,
                    id_juicio,
                    id_judicatura,
                    id_movimiento_juicio_incidente,
                    incidente,
                    fecha_crea,
                    nombre_judicatura,
                    ciudad,
                    json.dumps(actores or [], ensure_ascii=False),
                    json.dumps(demandados or [], ensure_ascii=False),
                    json.dumps(raw, ensure_ascii=False) if raw is not None else None,
                ),
            )

    def upsert_actuacion(
        self,
        *,
        uuid: str,
        codigo: int,
        id_incidente_judicatura: int,
        id_juicio: str,
        id_judicatura: str | None,
        fecha: str | None,
        tipo_raw: str,
        tipo_normalizado: str,
        actividad_html: str,
        texto_plano: str,
        decision: str | None,
        cuantia_usd: float | None,
        normas_citadas: list[str],
        es_input: bool,
        es_ground_truth: bool,
        es_administrativo: bool,
        nombre_archivo: str | None,
        raw: dict[str, Any],
    ) -> None:
        with self._tx() as c:
            c.execute(
                """
                INSERT INTO actuaciones (uuid, codigo, id_incidente_judicatura, id_juicio, id_judicatura,
                                         fecha, tipo_raw, tipo_normalizado,
                                         actividad_html, texto_plano,
                                         decision, cuantia_usd, normas_citadas_json,
                                         es_input, es_ground_truth, es_administrativo,
                                         nombre_archivo, raw, fetched_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(uuid) DO UPDATE SET
                    codigo=excluded.codigo,
                    id_incidente_judicatura=excluded.id_incidente_judicatura,
                    id_juicio=excluded.id_juicio,
                    id_judicatura=excluded.id_judicatura,
                    fecha=excluded.fecha,
                    tipo_raw=excluded.tipo_raw,
                    tipo_normalizado=excluded.tipo_normalizado,
                    actividad_html=excluded.actividad_html,
                    texto_plano=excluded.texto_plano,
                    decision=excluded.decision,
                    cuantia_usd=excluded.cuantia_usd,
                    normas_citadas_json=excluded.normas_citadas_json,
                    es_input=excluded.es_input,
                    es_ground_truth=excluded.es_ground_truth,
                    es_administrativo=excluded.es_administrativo,
                    nombre_archivo=excluded.nombre_archivo,
                    raw=excluded.raw,
                    fetched_at=excluded.fetched_at
                """,
                (
                    uuid,
                    codigo,
                    id_incidente_judicatura,
                    id_juicio,
                    id_judicatura,
                    fecha,
                    tipo_raw,
                    tipo_normalizado,
                    actividad_html,
                    texto_plano,
                    decision,
                    cuantia_usd,
                    json.dumps(normas_citadas, ensure_ascii=False),
                    int(es_input),
                    int(es_ground_truth),
                    int(es_administrativo),
                    nombre_archivo,
                    json.dumps(raw, ensure_ascii=False),
                    _now_utc_iso(),
                ),
            )

    def mark_completed(self, id_juicio: str, actuaciones_count: int) -> None:
        with self._tx() as c:
            c.execute(
                """
                INSERT INTO state (id_juicio, completed_at, actuaciones_count, error)
                VALUES (?, ?, ?, NULL)
                ON CONFLICT(id_juicio) DO UPDATE SET
                    completed_at=excluded.completed_at,
                    actuaciones_count=excluded.actuaciones_count,
                    error=NULL
                """,
                (id_juicio, _now_utc_iso(), actuaciones_count),
            )

    def mark_error(self, id_juicio: str, error: str) -> None:
        with self._tx() as c:
            c.execute(
                """
                INSERT INTO state (id_juicio, completed_at, actuaciones_count, error)
                VALUES (?, NULL, NULL, ?)
                ON CONFLICT(id_juicio) DO UPDATE SET error=excluded.error
                """,
                (id_juicio, error[:500]),
            )
