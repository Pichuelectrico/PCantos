"""Unit tests for normalize/acto.py — runs offline, no network."""

from __future__ import annotations

import pytest

from satje_scraper.normalize import (
    ActoTipo,
    Decision,
    classify_relevance,
    detect_cuantia,
    detect_decision,
    extract_normas_citadas,
    extract_text_from_html,
    normalize_acto_tipo,
)


@pytest.mark.parametrize(
    "raw, expected",
    [
        # Outer-wins: SENTENCIA (RESOLUCION) is the actual sentence.
        ("SENTENCIA (RESOLUCION) ", ActoTipo.SENTENCIA),
        # Outer-loses: SENTENCIA (RAZON DE NOTIFICACION) is the notification.
        ("SENTENCIA (RAZON DE NOTIFICACION) ", ActoTipo.NOTIFICACION),
        # Generic envelope, inner wins.
        ("ATENDER PETICION (AUTO DE SUSTANCIACION) ", ActoTipo.AUTO_SUSTANCIACION),
        ("ATENDER PETICION (RAZON DE NOTIFICACION) ", ActoTipo.NOTIFICACION),
        ("RAZON (RAZON) ", ActoTipo.RAZON),
        # Outer-wins headlines.
        ("AUTO DE PAGO", ActoTipo.AUTO_PAGO),
        ("AUTO DE PAGO (RESOLUCION)", ActoTipo.AUTO_PAGO),
        ("MANDAMIENTO DE EJECUCIÓN", ActoTipo.MANDAMIENTO_EJECUCION),
        ("MANDAMIENTO DE EJECUCIÓN (PROVIDENCIA)", ActoTipo.MANDAMIENTO_EJECUCION),
        ("AUTO DE CALIFICACIÓN DE LA DEMANDA", ActoTipo.AUTO_INICIAL),
        ("DEMANDA", ActoTipo.DEMANDA),
        ("RECURSO DE APELACIÓN", ActoTipo.RECURSO),
        ("OFICIO                   ", ActoTipo.OFICIO),
        ("RAZON DE EJECUTORIA", ActoTipo.EJECUTORIA),
        ("foo bar baz", ActoTipo.OTROS),
        ("", ActoTipo.OTROS),
    ],
)
def test_normalize_acto_tipo(raw: str, expected: ActoTipo) -> None:
    assert normalize_acto_tipo(raw) is expected


def test_extract_text_strips_html() -> None:
    html = "<p>Hola <strong>mundo</strong>&nbsp;legal</p>\n<br><p>Otra línea.</p>"
    assert extract_text_from_html(html) == "Hola mundo legal Otra línea."


def test_extract_text_passthrough_plain() -> None:
    assert extract_text_from_html("Sin etiquetas\n  con   espacios") == "Sin etiquetas con espacios"


def test_extract_text_empty() -> None:
    assert extract_text_from_html("") == ""


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Se declara procedente la demanda y se acepta el reclamo", Decision.PROCEDENTE),
        ("DECLARO parcialmente procedente la acción", Decision.PARCIALMENTE_PROCEDENTE),
        ("Se acepta la demanda en lo principal", Decision.PROCEDENTE),
        ("Se declara improcedente la pretensión", Decision.IMPROCEDENTE),
        ("Niégase la apelación", Decision.NEGADA),
        ("Inadmisible por extemporáneo", Decision.INADMISIBLE),
        ("Archívese la causa", Decision.ARCHIVO),
        ("Texto neutro sin decisión", Decision.DESCONOCIDA),
    ],
)
def test_detect_decision(text: str, expected: Decision) -> None:
    assert detect_decision(text) is expected


def test_extract_normas() -> None:
    text = (
        "Conforme al Art. 348 del COGEP y el Art. 187 del Código de Comercio, "
        "y de acuerdo al Art. 76 numeral 7 de la Constitución de la República del Ecuador..."
    )
    normas = extract_normas_citadas(text)
    assert "Art. 348 COGEP" in normas
    assert any("Comercio" in n for n in normas)
    assert any("Constitución" in n for n in normas)


def test_extract_normas_dedupe() -> None:
    text = "Art. 352 COGEP. Pero también Art. 352 COGEP repetido."
    normas = extract_normas_citadas(text)
    assert normas.count("Art. 352 COGEP") == 1


@pytest.mark.parametrize(
    "text, expected_min, expected_max",
    [
        ("Por la suma de USD 3.893,97 dólares americanos", 3893.96, 3893.98),
        ("La cuantía es de $1,234.56", 1234.55, 1234.57),
        ("La cuantía es de 1.500.000,00 dólares", 1499999.99, 1500000.01),
        ("Sin cuantía mencionada", None, None),
    ],
)
def test_detect_cuantia(text: str, expected_min: float | None, expected_max: float | None) -> None:
    result = detect_cuantia(text)
    if expected_min is None:
        assert result is None
    else:
        assert result is not None
        assert expected_min <= result <= expected_max  # type: ignore[operator]


def test_classify_relevance() -> None:
    sent = classify_relevance(ActoTipo.SENTENCIA)
    assert sent.es_ground_truth and not sent.es_input

    dem = classify_relevance(ActoTipo.DEMANDA)
    assert dem.es_input and not dem.es_ground_truth

    notif = classify_relevance(ActoTipo.NOTIFICACION)
    assert notif.es_administrativo and not notif.es_ground_truth
