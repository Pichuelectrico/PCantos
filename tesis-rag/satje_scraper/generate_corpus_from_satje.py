"""
Genera archivos .md por módulo a partir del scrape masivo de SATJE,
filtrando solo sentencias firmes (decision != desconocida).

Output: backend/eval/reference/satje_<modulo>_corpus.md (uno por módulo)

Cada archivo agrupa N sentencias del mismo módulo, separadas por separadores
markdown, con header de cada caso (numero proceso, fecha, decision, cuantía,
partes, normas).

Uso:
    python generate_corpus_from_satje.py [--scrape-dir data/satje/riera_full]
"""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

# Mapeo de asunto SATJE → módulo del sistema
ASUNTO_TO_MODULE = {
    # PAGARÉ / TÍTULOS EJECUTIVOS
    "COBRO DE PAGARÉ A LA ORDEN": "pagare",
    "COBRO DE LETRA DE CAMBIO": "pagare",
    "COBRO DE CHEQUE": "pagare",
    "COBRO DE DINERO": "pagare",
    "LAS ORDENADAS POR LEY ART. 347 #8": "pagare",
    "CONTRATO DE MUTUO O PRESTAMO": "pagare",  # ejecutivo o monitorio sobre obligación dineraria
    # PRESCRIPCIÓN
    "PRESCRIPCIÓN EXTRAORDINARIA ADQUISITIVA DE DOMINIO": "prescripcion",
    "PRESCRIPCION ADQUISITIVA DE DOMINIO": "prescripcion",
    "PRESCRIPCIÓN ORDINARIA ADQUISITIVA DE DOMINIO": "prescripcion",
    # ARRENDAMIENTO
    "TERMINACIÓN DE CONTRATO DE ARRENDAMIENTO": "arrendamiento",
    "TERMINACIÓN DE CONTRATO": "arrendamiento",  # cuando es de arrendamiento
    "DESAHUCIO": "arrendamiento",
    # OTROS — fuera de scope
    "PROHIBICIÓN DE ENAJENAR": None,
    "AMPARO POSESORIO": None,
}

# Filtros mínimos para que la sentencia sea aprovechable como referencia
MIN_TEXT_CHARS = 5000   # las RAZONES suelen ser <500; SENTENCIAS son 8k-13k
MAX_PER_MODULE = 250    # cap superior por módulo para no inflar corpus excesivamente


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--scrape-dir",
        type=Path,
        default=Path("/home/pcantos/tesis-rag/satje_scraper/data/satje/riera_full"),
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("/home/pcantos/tesis-rag/backend/eval/reference"),
    )
    args = parser.parse_args()

    # Buscar todos los JSONL del scrape
    jsonl_files = sorted(args.scrape_dir.glob("actuaciones.*.jsonl"))
    if not jsonl_files:
        print(f"ERROR: no se encontraron JSONL en {args.scrape_dir}")
        return
    print(f"Leyendo {len(jsonl_files)} archivo(s) JSONL...")

    # Cargar todas las actuaciones
    rows = []
    for f in jsonl_files:
        with open(f, encoding="utf-8") as fh:
            for line in fh:
                rows.append(json.loads(line))
    print(f"Total actuaciones: {len(rows):,}")

    # Filtrar solo sentencias firmes con texto sustantivo
    sentencias = [
        r for r in rows
        if r.get("tipo_acto_normalizado") == "SENTENCIA"
        and r.get("decision") and r["decision"] != "desconocida"
        and len(r.get("texto") or "") >= MIN_TEXT_CHARS
    ]
    print(f"Sentencias firmes con texto >= {MIN_TEXT_CHARS} chars: {len(sentencias):,}")

    # Agrupar por módulo según asunto
    by_module = defaultdict(list)
    skipped_unknown = 0
    for s in sentencias:
        asunto = s.get("asunto", "").strip()
        module = ASUNTO_TO_MODULE.get(asunto)
        if module is None:
            skipped_unknown += 1
            continue
        by_module[module].append(s)

    print(f"\n=== Distribución por módulo ===")
    for mod in sorted(by_module):
        print(f"  {len(by_module[mod]):4d}× {mod}")
    print(f"  (saltadas {skipped_unknown} de asuntos fuera de scope)")

    # Generar .md por módulo
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for module, items in sorted(by_module.items()):
        # Cap si hay demasiadas
        if len(items) > MAX_PER_MODULE:
            print(f"\n[{module}] truncando de {len(items)} a {MAX_PER_MODULE} sentencias")
            items = items[:MAX_PER_MODULE]

        out_path = args.out_dir / f"satje_{module}_corpus.md"
        lines = [
            f"# Jurisprudencia ecuatoriana — Módulo {module}",
            "",
            f"> Compilación de {len(items)} sentencias firmes scrapeadas del Sistema",
            "> Automatizado de Trámites Judiciales del Ecuador (SATJE) de la Función",
            "> Judicial. Cada sentencia incluye decisión parseada, cuantía monetaria,",
            "> normas citadas y texto completo del fallo. Origen: scraper interno",
            "> SATJE. Fecha de generación: 2026-04-29.",
            "",
            "---",
            "",
        ]
        for s in items:
            head = (
                f"## Causa N° {s['numero_proceso']} — {s.get('asunto', 'N/A')}\n\n"
                f"**Fecha de sentencia:** {s['fecha_acto'][:10]}\n"
                f"**Decisión parseada:** {s['decision']}\n"
                f"**Cuantía (USD):** {s.get('cuantia_usd', 'N/A')}\n"
                f"**Judicatura:** {s.get('judicatura', 'N/A')}\n"
                f"**Juez(a):** {s.get('juez', 'N/A')}\n"
                f"**Actor(es):** {', '.join(s.get('actores') or []) or 'N/A'}\n"
                f"**Demandado(s):** {', '.join(s.get('demandados') or []) or 'N/A'}\n"
                f"**Normas citadas (top 6):** {', '.join((s.get('normas_citadas') or [])[:6])}\n\n"
            )
            text = re.sub(r"\n{3,}", "\n\n", (s.get("texto") or "").strip())
            lines.append(head)
            lines.append(text)
            lines.append("\n---\n")

        content = "\n".join(lines)
        out_path.write_text(content, encoding="utf-8")
        print(f"\n[{module}] {out_path.name}: {len(content):,} chars (de {len(items)} sentencias)")


if __name__ == "__main__":
    main()
