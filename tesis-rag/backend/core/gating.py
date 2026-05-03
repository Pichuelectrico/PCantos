from typing import List, Dict, Tuple, Any, Optional

# =====================================================================
# MOTOR DE GATING (REGLAS DE ABSTENCIÓN MATEMÁTICAS) — UMBRALES DINÁMICOS
# =====================================================================
#
# Las cinco reglas G1..G5 controlan que el sistema solo emita una decisión
# cuando dispone de evidencia suficiente y trazable. G3, G4 y G5 admiten
# umbrales dinámicos que se ajustan según el contexto del análisis (módulo
# jurídico detectado, densidad técnica de la consulta y volumen de citas).
#
# Esta formalización implementa la propuesta descrita en la sección 2.2.4
# del documento de tesis y atiende la recomendación del Entregable 2 sobre
# evitar umbrales estáticos.
# =====================================================================

# --- Parámetros de los umbrales dinámicos ---------------------------------
# G3 — Cobertura Mínima Total (proporción de checklist con evidencia).
G3_BASE: float = 0.70
G3_MODULE_DELTAS: Dict[str, float] = {
    # Pagaré: requisitos más concretos y binarios -> umbral menos exigente.
    "pagare": -0.05,
    # Prescripción: módulo de referencia, sin ajuste.
    "prescripcion": 0.00,
    # Arrendamiento: mayor variabilidad contractual -> umbral más permisivo.
    "arrendamiento": -0.10,
    # Default
    "general": 0.00,
    "unknown": 0.00,
}

# G4 — Confianza de recuperación (promedio top-3 sobre scores RRF).
# Calibrado a los rangos observados en la fusión RRF (k=60, 2 listas):
# scores típicos en (0.016, 0.033). Un umbral de 0.015 exige que los top
# chunks aparezcan en al menos una de las dos listas.
G4_BASE_RRF: float = 0.015
G4_TECHNICAL_BONUS: float = 0.005

# G5 — Verificación plena de citas (chunk_id + quote + página).
G5_BASE: float = 0.50
G5_HIGH_VOLUME_THRESHOLD: int = 10
G5_HIGH_VOLUME_BONUS: float = 0.10


# =====================================================================
# CÁLCULO DE UMBRALES DINÁMICOS
# =====================================================================

def compute_dynamic_thresholds(
    module: str = "general",
    high_technical_density: bool = False,
    citation_total: int = 0,
) -> Dict[str, float]:
    """
    Computa los umbrales dinámicos del gating según el contexto del análisis.

    Reglas (consistentes con la sección 2.2.4 del documento de tesis):
      - G3: umbral base ± delta_modulo (acotado a [0, 1]).
      - G4: umbral base + bonus_tecnico si la consulta es técnicamente densa.
      - G5: umbral base + bonus_volumen si total_citas > umbral_volumen.

    Args:
        module: módulo jurídico detectado ("pagare", "prescripcion",
            "arrendamiento", "general", "unknown").
        high_technical_density: True si la consulta tiene alta densidad de
            términos legales técnicos (calibración heurística).
        citation_total: número total de citas generadas por el LLM.

    Returns:
        Dict con claves "g3", "g4", "g5" (umbrales aplicables).
    """
    g3 = G3_BASE + G3_MODULE_DELTAS.get(module, 0.0)
    g3 = max(0.0, min(1.0, g3))

    g4 = G4_BASE_RRF + (G4_TECHNICAL_BONUS if high_technical_density else 0.0)

    g5 = G5_BASE + (G5_HIGH_VOLUME_BONUS if citation_total > G5_HIGH_VOLUME_THRESHOLD else 0.0)
    g5 = max(0.0, min(1.0, g5))

    return {"g3": g3, "g4": g4, "g5": g5}


# =====================================================================
# EVALUACIÓN PRINCIPAL DEL GATING
# =====================================================================

def evaluate_gating(
    checklist: List[Dict[str, Any]],
    retrieval_scores: List[float],
    min_coverage_threshold: float = 0.70,
    min_score_threshold: float = 0.015,
    citation_verification: Optional[Tuple[int, int]] = None,
    min_citation_verified_ratio: float = 0.5,
    *,
    module: Optional[str] = None,
    high_technical_density: bool = False,
    use_dynamic_thresholds: bool = False,
) -> Tuple[bool, List[str]]:
    """
    Evalúa si el sistema tiene evidencia suficiente para emitir una decisión.

    Modo de operación:
      - Estático (default, use_dynamic_thresholds=False): los umbrales son los
        valores pasados como parámetros (`min_coverage_threshold`,
        `min_score_threshold`, `min_citation_verified_ratio`). Comportamiento
        idéntico al de versiones previas.
      - Dinámico (use_dynamic_thresholds=True): los umbrales se calculan en
        función de `module`, `high_technical_density` y el total de citas,
        sobreescribiendo los valores estáticos. Atender la sección 2.2.4 del
        documento de tesis para la formalización.

    Reglas evaluadas:
      G1 — Cobertura crítica: requisito crítico con falta_evidencia ⇒ abstención.
      G2 — Exigencia de citación: cumple/no_cumple sin citas ⇒ abstención.
      G3 — Cobertura mínima total: proporción ≥ umbral G3.
      G4 — Confianza de recuperación: promedio top-3 ≥ umbral G4
            (sólo si hay scores; con caso long-context el corpus debe aportar).
      G5 — Verificación plena de citas: ratio verificadas ≥ umbral G5.

    Returns:
        (allow_decision, reasons): True si todas las reglas se satisfacen.
    """
    # 1. Resolución de umbrales
    if use_dynamic_thresholds:
        cit_total = citation_verification[0] if citation_verification else 0
        dyn = compute_dynamic_thresholds(
            module=module or "general",
            high_technical_density=high_technical_density,
            citation_total=cit_total,
        )
        g3_threshold = dyn["g3"]
        g4_threshold = dyn["g4"]
        g5_threshold = dyn["g5"]
    else:
        g3_threshold = min_coverage_threshold
        g4_threshold = min_score_threshold
        g5_threshold = min_citation_verified_ratio

    # 2. Validación inicial
    allow_decision = True
    reasons: List[str] = []

    if not checklist:
        return False, ["Checklist vacío o no procesado."]

    total_requirements = len(checklist)
    requirements_with_evidence = 0

    for item in checklist:
        req_id = item.get("requirement_id", "Unknown")
        status = item.get("status")
        is_critical = item.get("critical", False)
        has_citations = len(item.get("citations", [])) > 0

        # G1 - Cobertura Crítica Obligatoria
        if is_critical and status == "falta_evidencia":
            allow_decision = False
            reasons.append(f"[G1] Requisito crítico sin evidencia: {req_id}")

        # G2 - Citas Obligatorias para afirmaciones
        if status in ["cumple", "no_cumple"] and not has_citations:
            allow_decision = False
            reasons.append(f"[G2] Afirmación sin citas en requisito: {req_id} ({status})")

        # Contabilidad para G3
        if status != "falta_evidencia" and has_citations:
            requirements_with_evidence += 1

    # G3 - Cobertura Mínima Total (umbral dinámico o estático)
    coverage_ratio = requirements_with_evidence / total_requirements
    if coverage_ratio < g3_threshold:
        allow_decision = False
        reasons.append(
            f"[G3] Cobertura total insuficiente: {coverage_ratio:.0%} "
            f"(Mínimo {g3_threshold:.0%})"
        )

    # G4 - Confianza de Recuperación (Promedio Top 3 sobre scores RRF)
    # Desde 2026-04-26 el caso ya no se vectoriza (long-context directo al LLM).
    # G4 ahora aplica solo a los scores del corpus de referencia. Si no hay
    # scores (corpus vacío), el sistema NO falla por G4 — eso lo refleja la
    # lista `limitations` del output.
    if retrieval_scores:
        top_scores = retrieval_scores[:3]
        avg_top_score = sum(top_scores) / len(top_scores)
        if avg_top_score < g4_threshold:
            allow_decision = False
            reasons.append(
                f"[G4] Confianza de recuperación baja: {avg_top_score:.4f} "
                f"(Mínimo {g4_threshold:.4f})"
            )

    # G5 - Verificación de Citas contra Context Pack
    if citation_verification is not None:
        cit_total, cit_verified = citation_verification
        if cit_total > 0:
            ratio = cit_verified / cit_total
            if ratio < g5_threshold:
                allow_decision = False
                reasons.append(
                    f"[G5] Citas no verificadas: {cit_verified}/{cit_total} "
                    f"({ratio:.0%}, mínimo {g5_threshold:.0%})"
                )

    return allow_decision, reasons
