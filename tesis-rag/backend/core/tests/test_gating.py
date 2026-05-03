import pytest
from core.gating import (
    evaluate_gating,
    compute_dynamic_thresholds,
    G3_BASE,
    G4_BASE_RRF,
    G5_BASE,
)

def test_gating_all_ok():
    # Caso ideal
    checklist = [
        {"requirement_id": "r1", "critical": True, "status": "cumple", "citations": [{"doc_id": "1"}]},
        {"requirement_id": "r2", "critical": False, "status": "no_cumple", "citations": [{"doc_id": "1"}]}
    ]
    retrieval_scores = [0.85, 0.90]
    
    allow, reasons = evaluate_gating(checklist, retrieval_scores)
    assert allow is True
    assert len(reasons) == 0

def test_g1_critical_missing():
    # G1: Requisito crítico sin evidencia
    checklist = [
        {"requirement_id": "r1", "critical": True, "status": "falta_evidencia", "citations": []},
        {"requirement_id": "r2", "critical": False, "status": "cumple", "citations": [{"doc_id": "1"}]}
    ]
    retrieval_scores = [0.85]
    
    allow, reasons = evaluate_gating(checklist, retrieval_scores, min_coverage_threshold=0.1) # Bajamos G3 para testear solo G1
    assert allow is False
    assert any("[G1]" in r for r in reasons)
    assert "r1" in reasons[0]

def test_g2_mandatory_citations():
    # G2: Afirma cumplir pero no tiene citas
    checklist = [
        {"requirement_id": "r1", "critical": True, "status": "cumple", "citations": []}
    ]
    retrieval_scores = [0.85]
    
    allow, reasons = evaluate_gating(checklist, retrieval_scores)
    assert allow is False
    assert any("[G2]" in r for r in reasons)

def test_g3_minimum_coverage():
    # G3: Menos del 70% del checklist completado
    checklist = [
        {"requirement_id": "r1", "critical": True, "status": "cumple", "citations": [{"doc_id": "1"}]},
        {"requirement_id": "r2", "critical": False, "status": "falta_evidencia", "citations": []},
        {"requirement_id": "r3", "critical": False, "status": "falta_evidencia", "citations": []},
        {"requirement_id": "r4", "critical": False, "status": "falta_evidencia", "citations": []}
    ]
    retrieval_scores = [0.85]
    
    # 1 de 4 (25%) < 70%
    allow, reasons = evaluate_gating(checklist, retrieval_scores, min_coverage_threshold=0.70)
    assert allow is False
    assert any("[G3]" in r for r in reasons)

def test_g4_confidence_score():
    # G4: Scores demasiado bajos
    checklist = [
        {"requirement_id": "r1", "critical": True, "status": "cumple", "citations": [{"doc_id": "1"}]}
    ]
    retrieval_scores = [0.30, 0.40] # Promedio 0.35 < 0.50
    
    allow, reasons = evaluate_gating(checklist, retrieval_scores, min_score_threshold=0.50)
    assert allow is False
    assert any("[G4]" in r for r in reasons)

def test_multiple_failures():
    # Fallo masivo: Faltan citas (G2) y bajo score (G4)
    checklist = [
        {"requirement_id": "r1", "critical": True, "status": "cumple", "citations": []}
    ]
    retrieval_scores = [0.005]  # Bajo incluso para RRF

    allow, reasons = evaluate_gating(checklist, retrieval_scores)
    assert allow is False
    assert len(reasons) >= 2 # Debería reportar [G2] y [G4] (al menos)


# =====================================================================
# G5 - Verificación de citas contra context pack
# =====================================================================

def test_g5_all_citations_verified():
    """G5: todas las citas verificadas, no bloquea."""
    checklist = [
        {"requirement_id": "r1", "critical": True, "status": "cumple", "citations": [{"doc_id": "1"}]}
    ]
    retrieval_scores = [0.85]

    allow, reasons = evaluate_gating(
        checklist, retrieval_scores,
        citation_verification=(3, 3),
    )
    assert allow is True
    assert not any("[G5]" in r for r in reasons)


def test_g5_no_citations_verified():
    """G5: ninguna cita verificada, bloquea."""
    checklist = [
        {"requirement_id": "r1", "critical": True, "status": "cumple", "citations": [{"doc_id": "1"}]}
    ]
    retrieval_scores = [0.85]

    allow, reasons = evaluate_gating(
        checklist, retrieval_scores,
        citation_verification=(5, 0),
    )
    assert allow is False
    assert any("[G5]" in r for r in reasons)


def test_g5_partial_citations():
    """G5: algunas citas verificadas, depende del umbral."""
    checklist = [
        {"requirement_id": "r1", "critical": True, "status": "cumple", "citations": [{"doc_id": "1"}]}
    ]
    retrieval_scores = [0.85]

    # 2/4 = 50%, umbral default 50% -> pasa
    allow, reasons = evaluate_gating(
        checklist, retrieval_scores,
        citation_verification=(4, 2),
        min_citation_verified_ratio=0.5,
    )
    assert allow is True

    # 1/4 = 25%, umbral 50% -> falla
    allow, reasons = evaluate_gating(
        checklist, retrieval_scores,
        citation_verification=(4, 1),
        min_citation_verified_ratio=0.5,
    )
    assert allow is False
    assert any("[G5]" in r for r in reasons)


def test_g5_not_provided():
    """G5: si no se pasa citation_verification, G5 no aplica (backward compat)."""
    checklist = [
        {"requirement_id": "r1", "critical": True, "status": "cumple", "citations": [{"doc_id": "1"}]}
    ]
    retrieval_scores = [0.85]

    allow, reasons = evaluate_gating(checklist, retrieval_scores)
    assert allow is True
    assert not any("[G5]" in r for r in reasons)


def test_gating_with_rrf_scores():
    """Gating con scores reales de RRF (k=60, 2 listas). Rango tipico: 0.016-0.033."""
    checklist = [
        {"requirement_id": "r1", "critical": True, "status": "cumple", "citations": [{"doc_id": "1"}]},
        {"requirement_id": "r2", "critical": True, "status": "cumple", "citations": [{"doc_id": "1"}]},
    ]

    # Scores tipicos RRF: chunk aparece en ambas listas (top ranks)
    good_rrf = [0.033, 0.030, 0.025, 0.020]
    allow_good, _ = evaluate_gating(checklist, good_rrf)
    assert allow_good is True

    # Scores muy bajos: chunks con ranking pobre
    bad_rrf = [0.008, 0.005, 0.003]
    allow_bad, reasons_bad = evaluate_gating(checklist, bad_rrf)
    assert allow_bad is False
    assert any("[G4]" in r for r in reasons_bad)


# =====================================================================
# UMBRALES DINÁMICOS — compute_dynamic_thresholds
# =====================================================================

def test_dynamic_thresholds_default_module():
    """Módulo 'general': sin ajustes, valores base."""
    t = compute_dynamic_thresholds(module="general")
    assert t["g3"] == pytest.approx(G3_BASE)
    assert t["g4"] == pytest.approx(G4_BASE_RRF)
    assert t["g5"] == pytest.approx(G5_BASE)


def test_dynamic_thresholds_pagare_module():
    """Pagaré: G3 -0.05 (checklist más concreto)."""
    t = compute_dynamic_thresholds(module="pagare")
    assert t["g3"] == pytest.approx(G3_BASE - 0.05)
    assert t["g4"] == pytest.approx(G4_BASE_RRF)
    assert t["g5"] == pytest.approx(G5_BASE)


def test_dynamic_thresholds_arrendamiento_module():
    """Arrendamiento: G3 -0.10 (mayor variabilidad contractual)."""
    t = compute_dynamic_thresholds(module="arrendamiento")
    assert t["g3"] == pytest.approx(G3_BASE - 0.10)


def test_dynamic_thresholds_unknown_module():
    """Módulo no reconocido: cae al default sin ajuste."""
    t = compute_dynamic_thresholds(module="otro_modulo_inexistente")
    assert t["g3"] == pytest.approx(G3_BASE)


def test_dynamic_thresholds_high_technical_density():
    """Alta densidad técnica: G4 +0.005."""
    base = compute_dynamic_thresholds(module="general", high_technical_density=False)
    high = compute_dynamic_thresholds(module="general", high_technical_density=True)
    assert high["g4"] == pytest.approx(base["g4"] + 0.005)
    assert high["g3"] == pytest.approx(base["g3"])  # G3 no se afecta


def test_dynamic_thresholds_high_citation_volume():
    """G5 sube +0.10 cuando total citas > 10."""
    low_volume = compute_dynamic_thresholds(citation_total=5)
    high_volume = compute_dynamic_thresholds(citation_total=15)
    assert low_volume["g5"] == pytest.approx(G5_BASE)
    assert high_volume["g5"] == pytest.approx(G5_BASE + 0.10)


def test_dynamic_thresholds_g5_boundary():
    """G5: el ajuste se aplica estrictamente cuando total > 10, no en =10."""
    at_threshold = compute_dynamic_thresholds(citation_total=10)
    just_over = compute_dynamic_thresholds(citation_total=11)
    assert at_threshold["g5"] == pytest.approx(G5_BASE)
    assert just_over["g5"] == pytest.approx(G5_BASE + 0.10)


def test_dynamic_thresholds_combined():
    """Combinación: pagaré + alta densidad + alto volumen."""
    t = compute_dynamic_thresholds(
        module="pagare",
        high_technical_density=True,
        citation_total=20,
    )
    assert t["g3"] == pytest.approx(G3_BASE - 0.05)
    assert t["g4"] == pytest.approx(G4_BASE_RRF + 0.005)
    assert t["g5"] == pytest.approx(G5_BASE + 0.10)


def test_dynamic_thresholds_clamped_to_unit_interval():
    """Los umbrales nunca pueden salirse de [0, 1]."""
    # Aunque G3_MODULE_DELTAS no produce valores fuera de rango con la config
    # actual, validamos la salvaguarda explícitamente.
    t = compute_dynamic_thresholds(module="general", citation_total=999)
    assert 0.0 <= t["g3"] <= 1.0
    assert 0.0 <= t["g5"] <= 1.0


# =====================================================================
# evaluate_gating con use_dynamic_thresholds=True
# =====================================================================

def test_evaluate_gating_dynamic_pagare_passes():
    """Pagaré con cobertura 67% pasa G3 dinámico (umbral 0.65) pero falla estático (0.70)."""
    checklist = [
        {"requirement_id": "r1", "critical": True, "status": "cumple",
         "citations": [{"doc_id": "1"}]},
        {"requirement_id": "r2", "critical": False, "status": "cumple",
         "citations": [{"doc_id": "1"}]},
        {"requirement_id": "r3", "critical": False, "status": "falta_evidencia",
         "citations": []},
    ]
    retrieval_scores = [0.030, 0.025, 0.020]

    # Estático: 2/3 = 66.7% < 70% -> falla G3
    static_allow, static_reasons = evaluate_gating(checklist, retrieval_scores)
    assert static_allow is False
    assert any("[G3]" in r for r in static_reasons)

    # Dinámico con módulo pagaré: 2/3 = 66.7% >= 65% -> pasa G3
    dyn_allow, dyn_reasons = evaluate_gating(
        checklist, retrieval_scores,
        module="pagare",
        use_dynamic_thresholds=True,
    )
    assert dyn_allow is True
    assert not any("[G3]" in r for r in dyn_reasons)


def test_evaluate_gating_dynamic_arrendamiento_more_permissive():
    """Arrendamiento con cobertura 60% pasa G3 dinámico (umbral 0.60)."""
    checklist = [
        {"requirement_id": "r1", "critical": True, "status": "cumple",
         "citations": [{"doc_id": "1"}]},
        {"requirement_id": "r2", "critical": False, "status": "cumple",
         "citations": [{"doc_id": "1"}]},
        {"requirement_id": "r3", "critical": False, "status": "cumple",
         "citations": [{"doc_id": "1"}]},
        {"requirement_id": "r4", "critical": False, "status": "falta_evidencia",
         "citations": []},
        {"requirement_id": "r5", "critical": False, "status": "falta_evidencia",
         "citations": []},
    ]
    retrieval_scores = [0.030, 0.025]

    # 3/5 = 60% — exactamente el umbral dinámico de arrendamiento (0.60)
    dyn_allow, dyn_reasons = evaluate_gating(
        checklist, retrieval_scores,
        module="arrendamiento",
        use_dynamic_thresholds=True,
    )
    assert dyn_allow is True


def test_evaluate_gating_dynamic_g5_high_volume():
    """G5 dinámico exige más rigor cuando hay más de 10 citas."""
    checklist = [
        {"requirement_id": "r1", "critical": True, "status": "cumple",
         "citations": [{"doc_id": "1"}]},
    ]
    retrieval_scores = [0.030]

    # 7 verificadas de 12 = 58% — pasa estático (50%) pero falla dinámico (60%)
    static_allow, _ = evaluate_gating(
        checklist, retrieval_scores,
        citation_verification=(12, 7),
    )
    assert static_allow is True

    dyn_allow, dyn_reasons = evaluate_gating(
        checklist, retrieval_scores,
        citation_verification=(12, 7),
        module="general",
        use_dynamic_thresholds=True,
    )
    assert dyn_allow is False
    assert any("[G5]" in r for r in dyn_reasons)


def test_evaluate_gating_backward_compatible():
    """Sin use_dynamic_thresholds, comportamiento idéntico al previo."""
    checklist = [
        {"requirement_id": "r1", "critical": True, "status": "cumple",
         "citations": [{"doc_id": "1"}]},
    ]
    retrieval_scores = [0.030]

    # Llamada con la firma original
    allow, reasons = evaluate_gating(
        checklist, retrieval_scores,
        min_coverage_threshold=0.70,
        min_score_threshold=0.015,
        min_citation_verified_ratio=0.5,
    )
    assert allow is True
    assert reasons == []
