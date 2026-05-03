"""JSONL writer for RAG ingestion.

One file per scraping run, one line per actuación. The schema mirrors what
downstream RAG / chunking pipelines typically expect: stable id, full plain
text, and the metadata needed for filters and citations.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from types import TracebackType
from typing import IO


@dataclass(slots=True)
class RagDocument:
    """One actuación, ready for chunking + embedding."""

    id: str
    numero_proceso: str
    materia: str | None
    tipo_accion: str | None
    asunto: str | None
    judicatura: str | None
    juez: str | None
    cedula_juez: str | None
    fecha_acto: str | None  # ISO 8601
    tipo_acto_raw: str
    tipo_acto_normalizado: str
    es_input: bool
    es_ground_truth: bool
    es_administrativo: bool
    decision: str | None
    normas_citadas: list[str]
    cuantia_usd: float | None
    actores: list[str] = field(default_factory=list)
    demandados: list[str] = field(default_factory=list)
    nombre_archivo: str | None = None
    pdf_path: str | None = None  # local path if --download-pdfs was used
    texto: str = ""
    fetched_at: str = ""

    def to_jsonl(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)


class JsonlWriter:
    """Append-only JSONL writer with optional rotation by line count."""

    def __init__(self, path: str | Path, lines_per_shard: int | None = None) -> None:
        self._base = Path(path)
        self._base.parent.mkdir(parents=True, exist_ok=True)
        self._lines_per_shard = lines_per_shard
        self._shard_index = 0
        self._line_count = 0
        self._fp: IO[str] | None = None

    def _open_shard(self) -> IO[str]:
        if self._lines_per_shard is None:
            target = self._base
        else:
            stem = self._base.stem
            suffix = self._base.suffix or ".jsonl"
            target = self._base.with_name(f"{stem}.{self._shard_index:04d}{suffix}")
        target.parent.mkdir(parents=True, exist_ok=True)
        return target.open("a", encoding="utf-8", buffering=1)

    def __enter__(self) -> "JsonlWriter":
        self._fp = self._open_shard()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if self._fp is not None:
            self._fp.close()
            self._fp = None

    def write(self, doc: RagDocument) -> None:
        if self._fp is None:
            self._fp = self._open_shard()
        if not doc.fetched_at:
            doc.fetched_at = (
                datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
            )
        self._fp.write(doc.to_jsonl())
        self._fp.write("\n")
        self._line_count += 1
        if self._lines_per_shard and self._line_count >= self._lines_per_shard:
            self._fp.close()
            self._fp = None
            self._shard_index += 1
            self._line_count = 0
