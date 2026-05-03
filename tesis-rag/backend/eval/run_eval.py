#!/usr/bin/env python3
"""
Evaluacion reproducible del pipeline RAG dual.

Uso:
    cd backend
    python eval/run_eval.py                          # corre evaluacion normal
    python eval/run_eval.py --compare baseline.json   # compara contra baseline guardado

Requiere: Docker Compose corriendo + referencia indexada
"""
import os
import sys
import json
import time
import argparse
import requests
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))

EVAL_CASES = [
    {
        "id": "prescripcion_real",
        "label": "Demanda de prescripcion adquisitiva (real)",
        "file": os.path.join(REPO_ROOT, "pdf (1).pdf"),
        "expected_module": "prescripcion",
        "expected_outcome": "abstain",
        "ref_should_be_pertinent": True,
    },
    {
        "id": "pagare_muestra",
        "label": "Pagare a la orden (muestra)",
        "file": os.path.join(REPO_ROOT, "pagare_muestra.pdf"),
        "expected_module": "pagare",
        "expected_outcome": "any",
        "ref_should_be_pertinent": False,
    },
    {
        "id": "demanda_2",
        "label": "Segunda demanda judicial (real)",
        "file": os.path.join(REPO_ROOT, "pdf.pdf"),
        "expected_module": "any",
        "expected_outcome": "any",
        "ref_should_be_pertinent": None,
    },
]

SYNTHETIC_INSUFFICIENT = {
    "id": "sintetico_insuficiente",
    "label": "Documento sintetico con evidencia insuficiente",
    "content": "Este documento no contiene informacion legal relevante. Es un texto de prueba sin hechos, sin partes, sin montos y sin fechas.",
    "expected_module": "unknown",
    "expected_outcome": "abstain",
    "ref_should_be_pertinent": False,
}


def run_case(api_url, case_id, file_path, ocr_engine=None):
    with open(file_path, "rb") as f:
        resp = requests.post(f"{api_url}/analyze/{case_id}", files={"file": (os.path.basename(file_path), f)})
    if resp.status_code != 200:
        return {"error": f"Upload failed: {resp.status_code} {resp.text}"}
    stream_url = f"{api_url}/stream/{case_id}"
    if ocr_engine:
        stream_url += f"?ocr={ocr_engine}"
    resp = requests.get(stream_url, stream=True, timeout=600)
    final_data = None
    current_event = ""
    stages = []
    for line in resp.iter_lines(decode_unicode=True):
        if not line:
            continue
        if line.startswith("event: "):
            current_event = line[7:]
            continue
        if line.startswith("data: "):
            try:
                data = json.loads(line[6:])
            except json.JSONDecodeError:
                continue
            if current_event == "progress":
                stages.append(data.get("message", ""))
            elif current_event == "final_result":
                final_data = data
            elif current_event == "error":
                return {"error": data.get("message", "Unknown error"), "stages": stages}
    if final_data is None:
        return {"error": "No final_result received", "stages": stages}
    return final_data


def run_synthetic_case(api_url, ocr_engine=None):
    temp_path = os.path.join(SCRIPT_DIR, "temp_synthetic.md")
    with open(temp_path, "w") as f:
        f.write(SYNTHETIC_INSUFFICIENT["content"])
    try:
        return run_case(api_url, SYNTHETIC_INSUFFICIENT["id"] + f"_{int(time.time())}", temp_path, ocr_engine=ocr_engine)
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


def analyze_result(result, case):
    if "error" in result:
        return {"status": "ERROR", "error": result["error"], "module_detected": None,
                "outcome": None, "citas_total": 0, "citas_fully_verified": 0,
                "case_chunks": 0, "ref_count": 0, "ref_pertinent": None,
                "checklist_cumple": 0, "checklist_falta": 0, "checklist_total": 0,
                "observations": [f"Pipeline fallo: {result['error']}"]}

    meta = result.get("meta", {})
    module = result.get("module_detected", "?")
    has_decision = result.get("decision") is not None
    has_abstain = result.get("abstain") is not None
    outcome = "decision" if has_decision else ("abstain" if has_abstain else "none")

    cit_total = meta.get("citations_total", 0)
    cit_full = meta.get("citations_fully_verified", 0)

    # Cobertura de checklist
    checklist = result.get("checklist", [])
    ch_cumple = sum(1 for c in checklist if c.get("status") == "cumple")
    ch_falta = sum(1 for c in checklist if c.get("status") == "falta_evidencia")
    ch_total = len(checklist)

    # Context pack size
    evidence = result.get("evidence_case", [])
    case_chunks = len(evidence)

    refs = result.get("legal_references", [])
    ref_count = len(refs)
    limitations = result.get("limitations", [])

    ref_pertinent = None
    if case.get("ref_should_be_pertinent") is True:
        kw = ["prescripci", "posesi", "cogep", "dominio", "adquisitiva"]
        ref_texts = " ".join(r.get("text", "") for r in refs).lower()
        ref_pertinent = any(k in ref_texts for k in kw)
    elif case.get("ref_should_be_pertinent") is False:
        ref_pertinent = True

    observations = []
    exp_module = case.get("expected_module", "any")
    if exp_module != "any" and module != exp_module:
        observations.append(f"MODULO INCORRECTO: esperado={exp_module}, obtenido={module}")
    exp_outcome = case.get("expected_outcome", "any")
    if exp_outcome != "any" and outcome != exp_outcome:
        observations.append(f"OUTCOME INCORRECTO: esperado={exp_outcome}, obtenido={outcome}")
    if cit_total > 0 and cit_full == cit_total:
        observations.append("Todas las citas verificadas")
    elif cit_total > 0:
        observations.append(f"Citas parciales: {cit_full}/{cit_total}")
    if not observations:
        observations.append("OK")

    return {
        "status": "OK", "module_detected": module, "outcome": outcome,
        "citas_total": cit_total, "citas_fully_verified": cit_full,
        "case_chunks": case_chunks, "ref_count": ref_count, "ref_pertinent": ref_pertinent,
        "checklist_cumple": ch_cumple, "checklist_falta": ch_falta, "checklist_total": ch_total,
        "limitations_count": len(limitations), "observations": observations,
    }


def print_report(results, label="EVALUACION"):
    print("\n" + "=" * 90)
    print(f"REPORTE DE {label}")
    print(f"Fecha: {datetime.now().isoformat()}")
    print("=" * 90)
    for r in results:
        print(f"\n--- {r['label']} ---")
        m = r["metrics"]
        if m["status"] == "ERROR":
            print(f"  ERROR: {m.get('error', '?')}")
            continue
        print(f"  Modulo: {m['module_detected']:15s}  Outcome: {m['outcome']}")
        print(f"  Citas:  {m['citas_fully_verified']}/{m['citas_total']} verified    Case chunks: {m['case_chunks']}  Ref chunks: {m['ref_count']}")
        print(f"  Checklist: {m['checklist_cumple']} cumple / {m['checklist_falta']} falta / {m['checklist_total']} total")
        for obs in m["observations"]:
            print(f"    > {obs}")
    print("\n" + "-" * 90)
    ok = [r for r in results if r["metrics"]["status"] == "OK"]
    tc = sum(r["metrics"]["citas_total"] for r in ok)
    tv = sum(r["metrics"]["citas_fully_verified"] for r in ok)
    tch = sum(r["metrics"]["case_chunks"] for r in ok)
    print(f"  {len(ok)}/{len(results)} OK | Citas: {tv}/{tc} ({tv/tc*100:.0f}%)" if tc else f"  {len(ok)}/{len(results)} OK")
    print(f"  Case chunks recuperados (total): {tch}")
    print("=" * 90)


def print_comparison(baseline, current):
    print("\n" + "=" * 90)
    print("COMPARACION: BASELINE (dense-only) vs ACTUAL (hibrido)")
    print("=" * 90)
    print(f"{'Caso':<35s} {'Metrica':<20s} {'Baseline':>10s} {'Hibrido':>10s} {'Cambio':>10s}")
    print("-" * 90)
    b_by_id = {r["case_id"]: r["metrics"] for r in baseline}
    c_by_id = {r["case_id"]: r["metrics"] for r in current}
    for case_id in b_by_id:
        if case_id not in c_by_id:
            continue
        bm = b_by_id[case_id]
        cm = c_by_id[case_id]
        if bm["status"] != "OK" or cm["status"] != "OK":
            continue
        label = case_id[:33]
        for metric in ["citas_fully_verified", "case_chunks", "checklist_cumple", "checklist_falta"]:
            bv = bm.get(metric, 0)
            cv = cm.get(metric, 0)
            delta = cv - bv
            sign = "+" if delta > 0 else ""
            print(f"  {label:<33s} {metric:<20s} {bv:>10} {cv:>10} {sign}{delta:>9}")
        print()
    # Totals
    b_ok = [r for r in baseline if r["metrics"]["status"] == "OK"]
    c_ok = [r for r in current if r["metrics"]["status"] == "OK"]
    b_cit = sum(r["metrics"]["citas_fully_verified"] for r in b_ok)
    c_cit = sum(r["metrics"]["citas_fully_verified"] for r in c_ok)
    b_ch = sum(r["metrics"].get("case_chunks", 0) for r in b_ok)
    c_ch = sum(r["metrics"].get("case_chunks", 0) for r in c_ok)
    print(f"  {'TOTAL':<33s} {'citas_verified':<20s} {b_cit:>10} {c_cit:>10} {'+' if c_cit-b_cit>0 else ''}{c_cit-b_cit:>9}")
    print(f"  {'TOTAL':<33s} {'case_chunks':<20s} {b_ch:>10} {c_ch:>10} {'+' if c_ch-b_ch>0 else ''}{c_ch-b_ch:>9}")
    print("=" * 90)


def main():
    parser = argparse.ArgumentParser(description="Evaluacion RAG dual LegalTech")
    parser.add_argument("--api-url", default="http://localhost:18005")
    parser.add_argument("--ocr", default=None, help="Force OCR engine: paddle or tesseract")
    parser.add_argument("--compare", help="Path to baseline JSON for comparison", default=None)
    args = parser.parse_args()

    api_url = args.api_url
    try:
        r = requests.get(f"{api_url}/docs", timeout=5)
        assert r.status_code == 200
    except Exception:
        print(f"ERROR: Backend no disponible en {api_url}")
        sys.exit(1)

    print(f"Backend OK en {api_url}")
    ref_status = requests.get(f"{api_url}/reference/status").json()
    print(f"Corpus de referencia: {ref_status.get('count', 0)} chunks")

    results = []
    for case in EVAL_CASES:
        if not os.path.exists(case["file"]):
            print(f"\nSKIP: {case['label']}")
            results.append({"case_id": case["id"], "label": case["label"],
                            "metrics": {"status": "SKIP", "error": "File not found",
                                        "module_detected": None, "outcome": None,
                                        "citas_total": 0, "citas_fully_verified": 0,
                                        "case_chunks": 0, "ref_count": 0, "ref_pertinent": None,
                                        "checklist_cumple": 0, "checklist_falta": 0, "checklist_total": 0,
                                        "observations": ["Archivo no encontrado"]}})
            continue
        print(f"\nEjecutando: {case['label']}...")
        t0 = time.time()
        result = run_case(api_url, case["id"] + f"_{int(time.time())}", case["file"], ocr_engine=args.ocr)
        elapsed = time.time() - t0
        print(f"  Completado en {elapsed:.1f}s")
        metrics = analyze_result(result, case)
        results.append({"case_id": case["id"], "label": case["label"], "metrics": metrics})

    print(f"\nEjecutando: {SYNTHETIC_INSUFFICIENT['label']}...")
    t0 = time.time()
    result = run_synthetic_case(api_url, ocr_engine=args.ocr)
    elapsed = time.time() - t0
    print(f"  Completado en {elapsed:.1f}s")
    metrics = analyze_result(result, SYNTHETIC_INSUFFICIENT)
    results.append({"case_id": SYNTHETIC_INSUFFICIENT["id"], "label": SYNTHETIC_INSUFFICIENT["label"], "metrics": metrics})

    ocr_label = args.ocr or "default"
    print_report(results, f"EVALUACION — OCR={ocr_label}")

    out_path = os.path.join(SCRIPT_DIR, f"eval_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\nReporte guardado: {out_path}")

    # Comparacion con baseline si se proporciona
    if args.compare:
        baseline_path = args.compare
        if not os.path.isabs(baseline_path):
            baseline_path = os.path.join(SCRIPT_DIR, baseline_path)
        if os.path.exists(baseline_path):
            with open(baseline_path) as f:
                baseline = json.load(f)
            print_comparison(baseline, results)
        else:
            print(f"\nBaseline no encontrado: {baseline_path}")


if __name__ == "__main__":
    main()
