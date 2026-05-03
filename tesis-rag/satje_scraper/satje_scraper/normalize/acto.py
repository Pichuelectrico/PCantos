"""Normalization helpers for actuaciones judiciales.

The SATJE backend returns the raw `tipo` field with whitespace, parentheses
and inconsistent casing. This module groups acto types into a stable enum,
extracts text from the HTML `actividad` field, and detects citation patterns
useful for downstream RAG / analytics.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum

from bs4 import BeautifulSoup


class ActoTipo(StrEnum):
    """Stable, normalized enum of acto types worth distinguishing."""

    DEMANDA = "DEMANDA"
    AUTO_INICIAL = "AUTO_INICIAL"  # auto de calificación / admisión
    AUTO_SUSTANCIACION = "AUTO_SUSTANCIACION"
    CITACION = "CITACION"
    NOTIFICACION = "NOTIFICACION"
    PROVIDENCIA = "PROVIDENCIA"
    AUDIENCIA = "AUDIENCIA"
    SENTENCIA = "SENTENCIA"
    RESOLUCION = "RESOLUCION"
    AUTO_PAGO = "AUTO_PAGO"
    MANDAMIENTO_EJECUCION = "MANDAMIENTO_EJECUCION"
    RAZON = "RAZON"
    OFICIO = "OFICIO"
    ESCRITO = "ESCRITO"
    RECURSO = "RECURSO"
    EJECUTORIA = "EJECUTORIA"
    OTROS = "OTROS"


# Order matters: more specific patterns first.
_TIPO_PATTERNS: list[tuple[ActoTipo, re.Pattern[str]]] = [
    (ActoTipo.MANDAMIENTO_EJECUCION, re.compile(r"MANDAMIENTO\s+DE\s+EJECUCI[OÓ]N", re.I)),
    (ActoTipo.AUTO_PAGO, re.compile(r"AUTO\s+DE\s+PAGO", re.I)),
    (ActoTipo.EJECUTORIA, re.compile(r"RAZ[OÓ]N\s+DE\s+EJECUTORIA|EJECUTORIADO", re.I)),
    (ActoTipo.SENTENCIA, re.compile(r"SENTENCIA", re.I)),
    (ActoTipo.RESOLUCION, re.compile(r"RESOLUCI[OÓ]N", re.I)),
    (ActoTipo.AUTO_INICIAL, re.compile(r"AUTO\s+(DE\s+)?(CALIFICACI[OÓ]N|ADMISI[OÓ]N|INICIAL)", re.I)),
    (ActoTipo.AUTO_SUSTANCIACION, re.compile(r"AUTO\s+DE\s+SUSTANCIACI[OÓ]N", re.I)),
    (ActoTipo.AUDIENCIA, re.compile(r"AUDIENCIA", re.I)),
    (ActoTipo.CITACION, re.compile(r"CITACI[OÓ]N", re.I)),
    (ActoTipo.NOTIFICACION, re.compile(r"NOTIFICACI[OÓ]N", re.I)),
    (ActoTipo.DEMANDA, re.compile(r"\bDEMANDA\b", re.I)),
    (ActoTipo.RECURSO, re.compile(r"RECURSO\s+DE\s+(APELACI[OÓ]N|CASACI[OÓ]N|REVISI[OÓ]N|HECHO)", re.I)),
    (ActoTipo.PROVIDENCIA, re.compile(r"PROVIDENCIA", re.I)),
    (ActoTipo.RAZON, re.compile(r"\bRAZ[OÓ]N\b", re.I)),
    (ActoTipo.OFICIO, re.compile(r"OFICIO", re.I)),
    (ActoTipo.ESCRITO, re.compile(r"ESCRITO", re.I)),
]


_PAREN_RE = re.compile(r"\(([^()]+)\)")

# When the OUTER label matches one of these, the inner parenthesized part is
# usually just the document subtype (e.g. "(RESOLUCION)") and we should keep
# the outer label as the canonical class.
_OUTER_WINS_PATTERNS: list[tuple[ActoTipo, re.Pattern[str]]] = [
    (ActoTipo.MANDAMIENTO_EJECUCION, re.compile(r"^MANDAMIENTO\s+DE\s+EJECUCI[OÓ]N", re.I)),
    (ActoTipo.AUTO_PAGO, re.compile(r"^AUTO\s+DE\s+PAGO", re.I)),
    (ActoTipo.SENTENCIA, re.compile(r"^SENTENCIA\b", re.I)),
    (ActoTipo.RECURSO, re.compile(r"^RECURSO\s+DE\s+", re.I)),
    (ActoTipo.DEMANDA, re.compile(r"^DEMANDA\b", re.I)),
    (ActoTipo.AUTO_INICIAL, re.compile(r"^AUTO\s+(?:DE\s+)?(?:CALIFICACI[OÓ]N|ADMISI[OÓ]N|INICIAL)", re.I)),
    (ActoTipo.EJECUTORIA, re.compile(r"^RAZ[OÓ]N\s+DE\s+EJECUTORIA", re.I)),
]


def normalize_acto_tipo(tipo_raw: str) -> ActoTipo:
    """Map the raw `tipo` field to a stable ActoTipo enum value.

    SATJE encodes the type as ``"<EVENTO> (<ACTO REAL>)"``. Two patterns:

    - Outer is a *headline* type (SENTENCIA, MANDAMIENTO DE EJECUCION, AUTO DE
      PAGO, etc.): outer wins because inner is just the document subtype
      (e.g. ``"SENTENCIA (RESOLUCION)"`` is the sentence itself).
    - Outer is a generic envelope (ATENDER PETICION, RAZON, NOTIFICACION):
      inner wins because that's where the real acto class is encoded
      (e.g. ``"ATENDER PETICION (AUTO DE SUSTANCIACION)"``).

    Special note: ``"SENTENCIA (RAZON DE NOTIFICACION)"`` is the notification
    *of* a sentence — outer says SENTENCIA but the actual document is a
    notification. Inner wins in that case (it's not in the outer-wins list
    by accident: SENTENCIA-prefixed entries get demoted to NOTIFICACION when
    the inner explicitly says so).
    """

    if not tipo_raw:
        return ActoTipo.OTROS

    stripped = tipo_raw.strip()

    # Inner = parenthesized contents, if present.
    m = _PAREN_RE.search(stripped)
    inner = m.group(1).strip() if m else ""
    outer = stripped[: m.start()].strip() if m else stripped

    # Outer-wins shortcut, but yield to inner if inner is a NOTIFICACION/RAZON
    # (i.e. envelope wrapping a SENTENCIA reference, not the sentencia itself).
    inner_is_envelope = bool(
        inner and re.search(r"RAZ[OÓ]N\s+DE\s+NOTIFICACI[OÓ]N|NOTIFICACI[OÓ]N", inner, re.I)
    )
    if not inner_is_envelope:
        for kind, pattern in _OUTER_WINS_PATTERNS:
            if pattern.search(outer):
                return kind

    # Otherwise inner part wins.
    if inner:
        for kind, pattern in _TIPO_PATTERNS:
            if pattern.search(inner):
                return kind

    # Fallback to full string.
    for kind, pattern in _TIPO_PATTERNS:
        if pattern.search(stripped):
            return kind
    return ActoTipo.OTROS


# ---------- Text extraction ----------

_WS_RE = re.compile(r"\s+")


def extract_text_from_html(html_or_text: str) -> str:
    """Strip HTML tags from `actividad`. Returns clean whitespace-collapsed text.

    Robust to plain-text input (some actuaciones come as plain strings).
    """

    if not html_or_text:
        return ""
    if "<" not in html_or_text:
        return _WS_RE.sub(" ", html_or_text).strip()
    soup = BeautifulSoup(html_or_text, "lxml")
    text = soup.get_text(separator=" ")
    return _WS_RE.sub(" ", text).strip()


# ---------- Decision detection ----------

class Decision(StrEnum):
    PROCEDENTE = "procedente"
    PARCIALMENTE_PROCEDENTE = "parcialmente_procedente"
    IMPROCEDENTE = "improcedente"
    NEGADA = "negada"
    INADMISIBLE = "inadmisible"
    DESIERTO = "desierto"
    ARCHIVO = "archivo"
    DESCONOCIDA = "desconocida"


_DECISION_PATTERNS: list[tuple[Decision, re.Pattern[str]]] = [
    # parcialmente before procedente so "parcialmente procedente" wins
    (Decision.PARCIALMENTE_PROCEDENTE,
     re.compile(r"parcialmente\s+procedente|parcialmente\s+con\s+lugar", re.I)),
    (Decision.PROCEDENTE,
     re.compile(r"\b(declaro|declara|se\s+declara)\b[^.]{0,80}?\b(procedente|con\s+lugar|fundada)\b", re.I)),
    (Decision.PROCEDENTE, re.compile(r"\bse\s+acepta\s+la\s+demanda\b", re.I)),
    (Decision.IMPROCEDENTE,
     re.compile(r"\b(improcedente|sin\s+lugar|infundada)\b", re.I)),
    (Decision.NEGADA, re.compile(r"\b(negada|niegase|niégase|se\s+niega)\b", re.I)),
    (Decision.INADMISIBLE, re.compile(r"\binadmis[ií]ble\b", re.I)),
    (Decision.DESIERTO, re.compile(r"\bdesierto\b", re.I)),
    (Decision.ARCHIVO, re.compile(r"\barch[ií]vese\b|\bse\s+ordena\s+el\s+archivo\b", re.I)),
]


def detect_decision(plain_text: str) -> Decision:
    if not plain_text:
        return Decision.DESCONOCIDA
    for dec, pattern in _DECISION_PATTERNS:
        if pattern.search(plain_text):
            return dec
    return Decision.DESCONOCIDA


# ---------- Citation extraction ----------

_NORMA_RE = re.compile(
    r"""
    (?:Art[íi]?culo|Art\.?|Arts?\.?)        # Art / Artículo / Arts.
    \s+
    (?P<num>\d+(?:\.\d+)?(?:\s*[A-Z])?)      # número (puede tener letra)
    (?:\s*(?:numeral|num\.?|n\.?o?\.?|inc\.?|inciso|literal|lit\.?)\s*[\dA-Za-z]+)?
    \s*
    (?:del?\s+|de\s+l[ao]s?\s+)?
    (?P<cuerpo>
        C[oó]digo\s+(?:Org[áa]nico\s+)?(?:de\s+)?
            (?:Comercio|Comercial|Civil|Procedimiento\s+Civil|General\s+de\s+Procesos|
               COGEP|Penal|COIP|Trabajo|Tributario|Mon[eé]tario|
               de\s+la\s+Ni[ñn]ez\s+y\s+Adolescencia)
        | C\.?P\.?C\.?  | C\.?C\.?  | C\.?O\.?G\.?E\.?P\.?  | C\.?O\.?I\.?P\.?
        | Constituci[oó]n(?:\s+de\s+la\s+Rep[uú]blica(?:\s+del\s+Ecuador)?)?
        | CRE
        | Ley\s+(?:Org[áa]nica\s+)?[A-Za-zÁÉÍÓÚáéíóúÑñ\s]{3,80}?
        | Reglamento\s+[A-Za-zÁÉÍÓÚáéíóúÑñ\s]{3,80}?
    )
    """,
    re.VERBOSE | re.IGNORECASE,
)


def extract_normas_citadas(plain_text: str) -> list[str]:
    """Extract canonical citations like 'Art. 348 COGEP' from a plain-text body.

    Deduplicates while preserving order of appearance.
    """

    if not plain_text:
        return []
    seen: set[str] = set()
    ordered: list[str] = []
    for m in _NORMA_RE.finditer(plain_text):
        cuerpo = re.sub(r"\s+", " ", m.group("cuerpo")).strip().rstrip(",.;")
        norma = f"Art. {m.group('num').strip()} {cuerpo}"
        norma_key = norma.upper()
        if norma_key not in seen:
            seen.add(norma_key)
            ordered.append(norma)
    return ordered


# ---------- Cuantía detection ----------

_CUANTIA_RE = re.compile(
    r"""
    (?:cuant[íi]a|capital|monto|valor|saldo\s+adeudado|deuda|
       suma\s+de|por\s+la\s+suma\s+de|paga[r]?\s+(?:la\s+suma\s+de|el\s+valor\s+de))
    [^0-9\$]{0,40}
    (?:USD|US\$|\$|d[oó]lares(?:\s+de\s+los\s+Estados\s+Unidos)?)?
    \s*
    (?P<amount>\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})?|\d+(?:[.,]\d{2})?)
    (?:\s*(?:USD|d[oó]lares|americanos))?
    """,
    re.VERBOSE | re.IGNORECASE,
)


def _parse_amount(raw: str) -> float | None:
    """Parse Ecuadorian/Spanish formatted numbers (1.234,56 or 1,234.56)."""

    raw = raw.strip()
    if "," in raw and "." in raw:
        # The rightmost separator is the decimal one
        if raw.rfind(",") > raw.rfind("."):
            raw = raw.replace(".", "").replace(",", ".")
        else:
            raw = raw.replace(",", "")
    elif "," in raw:
        # ambiguous: 1,234 -> thousand sep; 12,34 -> decimal
        # Heuristic: comma followed by 1-2 digits at end == decimal
        if re.match(r"^\d{1,3}(,\d{3})+$", raw):
            raw = raw.replace(",", "")
        else:
            raw = raw.replace(",", ".")
    try:
        return float(raw)
    except ValueError:
        return None


def detect_cuantia(plain_text: str) -> float | None:
    """Return the largest plausible cuantía (USD) found in the text, or None."""

    if not plain_text:
        return None
    candidates: list[float] = []
    for m in _CUANTIA_RE.finditer(plain_text):
        amount = _parse_amount(m.group("amount"))
        if amount is None:
            continue
        # filter sub-1.0 noise (page numbers, "1 de 2") and absurd outliers
        if 1.0 <= amount <= 1e10:
            candidates.append(amount)
    if not candidates:
        return None
    # heuristic: pick the maximum (the principal capital is usually the biggest amount cited)
    return max(candidates)


# ---------- Relevance classification ----------

@dataclass(frozen=True, slots=True)
class Relevance:
    """Flags that downstream RAG uses to decide which actuaciones to ingest."""

    es_input: bool  # demanda + auto inicial — define el problema
    es_ground_truth: bool  # sentencia / resolución final
    es_administrativo: bool  # razones, oficios, notificaciones — bajo valor RAG


def classify_relevance(tipo: ActoTipo) -> Relevance:
    es_input = tipo in {ActoTipo.DEMANDA, ActoTipo.AUTO_INICIAL}
    es_ground_truth = tipo in {
        ActoTipo.SENTENCIA,
        ActoTipo.RESOLUCION,
        ActoTipo.AUTO_PAGO,
        ActoTipo.EJECUTORIA,
    }
    es_administrativo = tipo in {
        ActoTipo.NOTIFICACION,
        ActoTipo.RAZON,
        ActoTipo.OFICIO,
        ActoTipo.AUTO_SUSTANCIACION,
        ActoTipo.CITACION,
    }
    return Relevance(es_input, es_ground_truth, es_administrativo)
