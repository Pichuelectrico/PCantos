"""
Indexa los .md generados por generate_corpus_from_satje.py en la colección
legal_reference de Milvus, vía /reference/ingest del backend.

Uso:
    python index_corpus_to_milvus.py
"""
import argparse
import sys
import time
from pathlib import Path

import requests


def ingest(api_url: str, file_path: Path, module: str, source_label: str) -> dict:
    with open(file_path, "rb") as f:
        files = {"file": (file_path.name, f, "text/markdown")}
        data = {
            "doc_type": "jurisprudencia",
            "module": module,
            "source_label": source_label,
        }
        resp = requests.post(
            f"{api_url}/reference/ingest",
            files=files,
            data=data,
            timeout=900,
        )
    resp.raise_for_status()
    return resp.json()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-url", default="http://localhost:18005")
    parser.add_argument(
        "--reference-dir",
        type=Path,
        default=Path("/home/pcantos/tesis-rag/backend/eval/reference"),
    )
    args = parser.parse_args()

    api = args.api_url
    print(f"=== Pre-status ===")
    print(requests.get(f"{api}/reference/status").json())

    targets = sorted(args.reference_dir.glob("satje_*_corpus.md"))
    if not targets:
        print(f"ERROR: no .md de SATJE en {args.reference_dir}", file=sys.stderr)
        sys.exit(1)

    for f in targets:
        # Extraer módulo del nombre: satje_pagare_corpus.md → pagare
        parts = f.stem.split("_")
        if len(parts) < 3:
            print(f"  SKIP {f.name}: nombre inesperado")
            continue
        module = parts[1]
        label = f"Jurisprudencia SATJE — {module}"
        size_kb = f.stat().st_size / 1024
        print(f"\n=== Indexando {f.name} ({size_kb:.0f} KB) → módulo {module} ===")
        t0 = time.time()
        try:
            r = ingest(api, f, module, label)
            elapsed = time.time() - t0
            print(f"  OK: {r.get('chunks_indexed')} chunks indexados en {elapsed:.1f}s")
        except Exception as e:
            print(f"  FAIL: {type(e).__name__}: {str(e)[:300]}")

    print(f"\n=== Post-status ===")
    print(requests.get(f"{api}/reference/status").json())


if __name__ == "__main__":
    main()
