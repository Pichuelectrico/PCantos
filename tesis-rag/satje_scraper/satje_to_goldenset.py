"""
Convierte el output del scraper SATJE a manifest del golden_set para evaluar
el sistema RAG con casos REALES de la Función Judicial de Ecuador.

Estrategia:
  - Para cada causa única en el JSONL del scraper:
    * Input: AUTO DE CALIFICACIÓN (primer AUTO_SUSTANCIACION cronológico) — texto rico
      donde el juez resume las pretensiones validadas del actor.
    * Ground truth: SENTENCIA con `decision != desconocida` (texto completo + normas + cuantía).
  - Salida: golden_set_v2 con archivos .md por caso + manifest.json.

Uso:
    python satje_to_goldenset.py
"""
import json
import re
from collections import defaultdict
from pathlib import Path

JSONL_PATH = Path("/home/pcantos/tesis-rag/satje_scraper/data/smoke_riera/actuaciones.0000.jsonl")
OUT_DIR = Path("/home/pcantos/tesis-rag/backend/eval/golden_set_v2")
CASES_DIR = OUT_DIR / "cases"

# Mapeo de asunto SATJE → módulo del sistema
ASUNTO_TO_MODULE = {
    "COBRO DE PAGARÉ A LA ORDEN": "pagare",
    "COBRO DE LETRA DE CAMBIO": "pagare",  # mismo módulo: título valor ejecutivo
    "LAS ORDENADAS POR LEY ART. 347 #8": "pagare",  # procedimiento ejecutivo COGEP
    "PROHIBICIÓN DE ENAJENAR": None,  # medida cautelar — fuera de scope
}


def map_outcome(decision: str) -> str:
    """SATJE decision → expected_outcome del manifest."""
    if decision == "procedente":
        return "decision"
    if decision == "improcedente":
        return "decision"  # también es decisión, no abstención
    return "abstain"


def filter_normas(normas: list[str]) -> list[str]:
    """Filtra normas constitucionales genéricas; queda lo sustantivo."""
    skip_patterns = [
        r"Constitución de la República",  # Art. 76, Art. 1: genéricos
    ]
    return [n for n in normas if not any(re.search(p, n) for p in skip_patterns)][:8]


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    CASES_DIR.mkdir(parents=True, exist_ok=True)

    # Cargar y agrupar por causa
    with open(JSONL_PATH, encoding="utf-8") as f:
        rows = [json.loads(l) for l in f]

    by_causa = defaultdict(list)
    for r in rows:
        by_causa[r["numero_proceso"]].append(r)

    cases = []
    skipped = []

    for numero_proceso, acts in sorted(by_causa.items()):
        asunto = acts[0]["asunto"]
        module = ASUNTO_TO_MODULE.get(asunto)

        # Filtros para incluir el caso en el golden set
        if module is None:
            skipped.append((numero_proceso, asunto, "asunto fuera de scope"))
            continue

        autos = sorted(
            [a for a in acts if a["tipo_acto_normalizado"] == "AUTO_SUSTANCIACION"
             and "CALIFICACION" in a.get("tipo_acto_raw", "").upper()],
            key=lambda x: x["fecha_acto"],
        )
        sentencias = [
            a for a in acts
            if a["tipo_acto_normalizado"] == "SENTENCIA"
            and a.get("decision") and a["decision"] != "desconocida"
        ]

        if not autos:
            skipped.append((numero_proceso, asunto, "sin AUTO de CALIFICACION"))
            continue
        if not sentencias:
            skipped.append((numero_proceso, asunto, "sin SENTENCIA con decisión válida"))
            continue

        auto = autos[0]
        sent = sentencias[0]

        # ID del caso
        case_id = f"real_{numero_proceso}"

        # Construir el .md del input (lo que el sistema procesará)
        actores_str = ", ".join(acts[0].get("actores") or []) or "(no identificados)"
        demandados_str = ", ".join(acts[0].get("demandados") or []) or "(no identificados)"

        md_lines = [
            f"# Causa Civil — {asunto}",
            "",
            f"**Número de proceso:** {numero_proceso}",
            f"**Judicatura:** {acts[0].get('judicatura')}",
            f"**Tipo de acción:** {acts[0].get('tipo_accion')}",
            f"**Asunto:** {asunto}",
            f"**Actor(es):** {actores_str}",
            f"**Demandado(s):** {demandados_str}",
            "",
            "---",
            "",
            "## Auto de calificación de la solicitud/demanda",
            "",
            f"_Fecha del acto: {auto['fecha_acto'][:10]}_",
            "",
            (auto.get("texto") or "").strip(),
            "",
        ]
        md_path = CASES_DIR / f"{case_id}.md"
        md_path.write_text("\n".join(md_lines), encoding="utf-8")

        # Entrada en el manifest
        cases.append({
            "id": case_id,
            "label": f"{asunto} ({numero_proceso})",
            "file": f"cases/{case_id}.md",
            "expected_module": module,
            "expected_outcome": map_outcome(sent["decision"]),
            "ref_should_be_pertinent": True,
            "key_facts": [
                f"Actor(es): {actores_str}",
                f"Demandado(s): {demandados_str}",
                f"Cuantía: USD {sent.get('cuantia_usd', 0)}",
            ],
            "relevant_norms": filter_normas(sent.get("normas_citadas", [])),
            # Ground truth real para validar contra la salida del sistema
            "ground_truth": {
                "source": "SATJE Función Judicial Ecuador",
                "decision": sent["decision"],
                "fecha_sentencia": sent["fecha_acto"][:10],
                "cuantia_usd": sent.get("cuantia_usd"),
                "normas_citadas_real": sent.get("normas_citadas", []),
                "sentencia_chars": len(sent.get("texto") or ""),
                "auto_calificacion_chars": len(auto.get("texto") or ""),
                "judicatura": acts[0].get("judicatura"),
                "juez": acts[0].get("juez"),
            },
        })

    # Manifest
    manifest = {
        "version": "2.0-real",
        "created_at": "2026-04-29",
        "source": "SATJE Función Judicial Ecuador — smoke run sobre Riera/CIVIL",
        "description": (
            "Golden set construido con causas reales de la Unidad Judicial Civil de Cuenca, "
            "juzgadas por la jueza Romelia Riera. Input: auto de calificación de la "
            "demanda (texto rico donde el juez valida y resume las pretensiones del "
            "actor). Ground truth: sentencia firme con decisión, cuantía y normas "
            "citadas, parseadas automáticamente por el scraper SATJE."
        ),
        "cases": cases,
    }

    manifest_path = OUT_DIR / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"=== Generated golden_set_v2 ===")
    print(f"Manifest: {manifest_path}")
    print(f"Casos generados: {len(cases)}")
    print(f"Casos saltados: {len(skipped)}")
    for proc, asunto, reason in skipped:
        print(f"  - skip {proc} ({asunto}): {reason}")
    print()
    print(f"=== Distribución por módulo ===")
    from collections import Counter
    by_module = Counter(c["expected_module"] for c in cases)
    for k, v in by_module.most_common():
        print(f"  {v}× {k}")
    print()
    print(f"=== Distribución por outcome ===")
    by_outcome = Counter(c["expected_outcome"] for c in cases)
    for k, v in by_outcome.most_common():
        print(f"  {v}× {k}")
    print()
    print(f"=== Muestra: primer caso ===")
    print(json.dumps(cases[0], ensure_ascii=False, indent=2)[:1500])


if __name__ == "__main__":
    main()
