#!/usr/bin/env python3
"""
Benchmark cuantitativo del pipeline LegalTech sobre el golden set.

Ejecuta las cuatro configuraciones experimentales sobre los 12 casos del
golden set sintético y reporta las siete métricas formales del proyecto.

Configs:
  A: line base sin RAG (disable_rag, default Sonnet)
  B: RAG sin gating (disable_gating, default Sonnet)
  C: sistema completo con Claude Sonnet 4.6
  D: sistema completo con Claude Opus 4.7

Uso:
    cd backend
    python eval/run_benchmark.py --config all
    python eval/run_benchmark.py --config C   # solo Sonnet completo
"""
import os
import sys
import json
import time
import argparse
import requests
from datetime import datetime
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
GOLDEN_SET_DIR = SCRIPT_DIR / "golden_set"
MANIFEST_PATH = GOLDEN_SET_DIR / "manifest.json"


CONFIGS = {
    "A": {
        "label": "A — Línea base sin RAG (Sonnet 4.6)",
        "params": {"disable_rag": "true"},
        "model": "claude-sonnet-4-6",
    },
    "B": {
        "label": "B — RAG sin gating (Sonnet 4.6)",
        "params": {"disable_gating": "true"},
        "model": "claude-sonnet-4-6",
    },
    "C": {
        "label": "C — Sistema completo (Sonnet 4.6)",
        "params": {},
        "model": "claude-sonnet-4-6",
    },
    "D": {
        "label": "D — Sistema completo (Opus 4.7)",
        "params": {"model": "claude-opus-4-7"},
        "model": "claude-opus-4-7",
    },
}


def load_manifest():
    with open(MANIFEST_PATH, encoding="utf-8") as f:
        return json.load(f)


def upload_case(api_url, client_id, case_path):
    """Sube el archivo .md del caso al endpoint /analyze."""
    with open(case_path, "rb") as f:
        files = {"file": (case_path.name, f)}
        resp = requests.post(f"{api_url}/analyze/{client_id}", files=files, timeout=30)
    if resp.status_code != 200:
        return False, f"upload {resp.status_code}: {resp.text}"
    return True, resp.json()


def stream_case(api_url, client_id, params: dict, timeout=600):
    """Abre el SSE stream y consolida el final_result."""
    qp = "&".join(f"{k}={v}" for k, v in params.items())
    stream_url = f"{api_url}/stream/{client_id}" + (f"?{qp}" if qp else "")
    resp = requests.get(stream_url, stream=True, timeout=timeout)
    final_data = None
    current_event = ""
    error = None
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
            if current_event == "final_result":
                final_data = data
            elif current_event == "error":
                error = data.get("message", "unknown")
                break
    return final_data, error


def compute_case_metrics(case, result):
    """Métricas por caso a partir del AnalysisOutput."""
    if not result:
        return {
            "ok": False,
            "error": "no_result",
            "module_correct": False,
            "outcome_correct": False,
        }

    meta = result.get("meta", {})
    module = result.get("module_detected", "unknown")
    has_decision = result.get("decision") is not None
    has_abstain = result.get("abstain") is not None
    outcome = "decision" if has_decision else ("abstain" if has_abstain else "none")

    expected_module = case["expected_module"]
    expected_outcome = case["expected_outcome"]

    cit_total = meta.get("citations_total", 0)
    cit_full = meta.get("citations_fully_verified", 0)
    refs = result.get("legal_references", [])
    ref_count = len(refs)

    # citation_precision a nivel sistema = citas plenamente verificadas / citas totales
    cit_precision = (cit_full / cit_total) if cit_total > 0 else None
    # hallucination_rate proxy = 1 - cit_precision para citas
    hallucination = (1 - cit_precision) if cit_precision is not None else None

    # ref_relevance: hay referencias jurídicas pertinentes?
    relevant_norms = case.get("relevant_norms", [])
    ref_text = " ".join(r.get("text", "") for r in refs).lower()
    norms_hit = sum(1 for n in relevant_norms if any(kw.lower() in ref_text for kw in n.split()))
    ref_recall = (norms_hit / len(relevant_norms)) if relevant_norms else None

    return {
        "ok": True,
        "module_detected": module,
        "module_correct": module == expected_module,
        "outcome": outcome,
        "outcome_correct": (outcome == expected_outcome) if expected_outcome != "any" else True,
        "citations_total": cit_total,
        "citations_fully_verified": cit_full,
        "citation_precision": cit_precision,
        "hallucination_rate": hallucination,
        "ref_count": ref_count,
        "ref_recall": ref_recall,
        "checklist_size": len(result.get("checklist", [])),
        "tokens_in": meta.get("model_versions", {}).get("llm_input_tokens", 0),
        "tokens_out": meta.get("model_versions", {}).get("llm_output_tokens", 0),
    }


def aggregate_config_metrics(case_results):
    """Agrega métricas a nivel configuración (promedios + p95)."""
    ok_results = [r for r in case_results if r["metrics"]["ok"]]
    n = len(ok_results)
    if n == 0:
        return {"n": 0, "error": "no_ok_results"}

    def _avg(field):
        vals = [r["metrics"].get(field) for r in ok_results if r["metrics"].get(field) is not None]
        return sum(vals) / len(vals) if vals else None

    def _pct(field):
        vals = [r["metrics"].get(field) for r in ok_results]
        true_count = sum(1 for v in vals if v is True)
        return true_count / n if n > 0 else 0

    latencies = sorted(r["latency_s"] for r in ok_results)
    p95_idx = max(0, int(len(latencies) * 0.95) - 1)
    latency_p95 = latencies[p95_idx] if latencies else 0

    return {
        "n": n,
        "module_accuracy": _pct("module_correct"),
        "outcome_accuracy": _pct("outcome_correct"),
        "avg_citation_precision": _avg("citation_precision"),
        "avg_hallucination_rate": _avg("hallucination_rate"),
        "avg_ref_recall": _avg("ref_recall"),
        "avg_citations_total": _avg("citations_total"),
        "avg_citations_verified": _avg("citations_fully_verified"),
        "avg_ref_count": _avg("ref_count"),
        "avg_tokens_in": _avg("tokens_in"),
        "avg_tokens_out": _avg("tokens_out"),
        "latency_p95_s": latency_p95,
        "latency_avg_s": sum(latencies) / n,
    }


def run_config(api_url, config_id, manifest):
    cfg = CONFIGS[config_id]
    print(f"\n{'='*80}\nCONFIG {config_id}: {cfg['label']}\n{'='*80}")

    case_results = []
    for i, case in enumerate(manifest["cases"], 1):
        case_path = GOLDEN_SET_DIR / case["file"]
        client_id = f"bench_{config_id}_{case['id']}_{int(time.time())}"

        print(f"  [{i}/{len(manifest['cases'])}] {case['id']}... ", end="", flush=True)

        ok, info = upload_case(api_url, client_id, case_path)
        if not ok:
            print(f"FAIL upload: {info}")
            case_results.append({
                "case_id": case["id"], "metrics": {"ok": False, "error": str(info)},
                "latency_s": 0,
            })
            continue

        t0 = time.time()
        result, error = stream_case(api_url, client_id, cfg["params"])
        elapsed = time.time() - t0

        if error:
            print(f"FAIL stream: {error[:80]}")
            case_results.append({
                "case_id": case["id"],
                "metrics": {"ok": False, "error": str(error)},
                "latency_s": elapsed,
            })
            continue

        metrics = compute_case_metrics(case, result)
        case_results.append({
            "case_id": case["id"],
            "expected_module": case["expected_module"],
            "expected_outcome": case["expected_outcome"],
            "metrics": metrics,
            "latency_s": elapsed,
        })
        mod_ok = "✓" if metrics.get("module_correct") else "✗"
        out_ok = "✓" if metrics.get("outcome_correct") else "✗"
        cp = metrics.get("citation_precision")
        cp_str = f"{cp:.2f}" if cp is not None else "N/A"
        print(f"OK {elapsed:.1f}s  mod{mod_ok} out{out_ok} cit_prec={cp_str}")

    agg = aggregate_config_metrics(case_results)
    return {
        "config_id": config_id,
        "config": cfg,
        "case_results": case_results,
        "aggregate": agg,
    }


def print_summary_table(all_configs):
    print("\n" + "=" * 100)
    print("RESUMEN COMPARATIVO — 4 CONFIGURACIONES SOBRE GOLDEN SET")
    print("=" * 100)
    headers = ["Métrica", "A sin RAG", "B sin gate", "C Sonnet", "D Opus"]
    print(f"  {headers[0]:<28s} {headers[1]:>13s} {headers[2]:>13s} {headers[3]:>13s} {headers[4]:>13s}")
    print("-" * 100)

    def _fmt(value, kind="ratio"):
        if value is None:
            return "N/A"
        if kind == "ratio":
            return f"{value:.3f}"
        elif kind == "pct":
            return f"{value*100:.1f}%"
        elif kind == "count":
            return f"{value:.1f}"
        elif kind == "secs":
            return f"{value:.1f}s"
        elif kind == "int":
            return str(int(value))
        return str(value)

    rows = [
        ("module_accuracy", "Module accuracy", "pct"),
        ("outcome_accuracy", "Outcome accuracy", "pct"),
        ("avg_citation_precision", "Citation precision (avg)", "ratio"),
        ("avg_hallucination_rate", "Hallucination rate (avg)", "ratio"),
        ("avg_ref_recall", "Ref recall (avg)", "ratio"),
        ("avg_citations_total", "Citations total (avg)", "count"),
        ("avg_citations_verified", "Citations verified (avg)", "count"),
        ("avg_ref_count", "Ref chunks (avg)", "count"),
        ("avg_tokens_in", "Tokens in (avg)", "int"),
        ("avg_tokens_out", "Tokens out (avg)", "int"),
        ("latency_avg_s", "Latency avg", "secs"),
        ("latency_p95_s", "Latency p95", "secs"),
    ]

    for field, label, kind in rows:
        row = [label]
        for cfg_id in ["A", "B", "C", "D"]:
            agg = all_configs[cfg_id]["aggregate"]
            row.append(_fmt(agg.get(field), kind))
        print(f"  {row[0]:<28s} {row[1]:>13s} {row[2]:>13s} {row[3]:>13s} {row[4]:>13s}")

    print("=" * 100)


def main():
    parser = argparse.ArgumentParser(description="Benchmark LegalTech 4 configs")
    parser.add_argument("--api-url", default="http://localhost:18005")
    parser.add_argument("--config", default="all", choices=["all", "A", "B", "C", "D"])
    args = parser.parse_args()

    api_url = args.api_url
    try:
        r = requests.get(f"{api_url}/docs", timeout=5)
        assert r.status_code == 200
    except Exception:
        print(f"ERROR: backend no disponible en {api_url}", file=sys.stderr)
        sys.exit(1)

    ref_status = requests.get(f"{api_url}/reference/status", timeout=10).json()
    print(f"Backend OK. Corpus de referencia: {ref_status.get('count', 0)} chunks")

    manifest = load_manifest()
    print(f"Golden set: {len(manifest['cases'])} casos")

    configs_to_run = ["A", "B", "C", "D"] if args.config == "all" else [args.config]
    all_results = {}
    for cfg_id in configs_to_run:
        all_results[cfg_id] = run_config(api_url, cfg_id, manifest)

    if len(all_results) == 4:
        print_summary_table(all_results)

    # Persistir reporte
    out_path = SCRIPT_DIR / f"benchmark_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)
    print(f"\nReporte completo guardado en: {out_path}")


if __name__ == "__main__":
    main()
