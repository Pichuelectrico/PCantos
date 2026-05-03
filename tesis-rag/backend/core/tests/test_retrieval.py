import pytest
from core.retrieval import (
    generate_doc_id,
    generate_chunk_id,
    chunk_id_to_milvus_pk,
    validate_citations,
    generate_context_pack_id,
    format_context_for_llm,
    normalize_text,
)


# =====================================================================
# CHUNK IDs: estabilidad y no colisión
# =====================================================================

def test_doc_id_from_content_stable():
    """Mismo contenido = mismo doc_id."""
    b = b"contenido del pdf"
    assert generate_doc_id(b) == generate_doc_id(b)


def test_doc_id_from_content_different():
    """Contenido distinto = doc_id distinto."""
    assert generate_doc_id(b"archivo A") != generate_doc_id(b"archivo B")


def test_doc_id_same_name_different_content():
    """Mismo nombre de archivo pero contenido distinto → doc_ids distintos."""
    # Este es el bug que se corrigió: antes dependía del nombre
    d1 = generate_doc_id(b"version 1 del pdf")
    d2 = generate_doc_id(b"version 2 del pdf")
    assert d1 != d2


def test_chunk_id_stable():
    id1 = generate_chunk_id("abc123", 0)
    id2 = generate_chunk_id("abc123", 0)
    assert id1 == id2
    assert id1 == "abc123_c0"


def test_chunk_id_different_docs():
    assert generate_chunk_id("doc_aaa", 0) != generate_chunk_id("doc_bbb", 0)


def test_chunk_id_different_indices():
    assert generate_chunk_id("doc_aaa", 0) != generate_chunk_id("doc_aaa", 1)


def test_milvus_pk_stable():
    pk1 = chunk_id_to_milvus_pk("abc_c0")
    pk2 = chunk_id_to_milvus_pk("abc_c0")
    assert pk1 == pk2
    assert isinstance(pk1, int)


def test_milvus_pk_no_collision():
    pks = set()
    for i in range(100):
        pk = chunk_id_to_milvus_pk(f"doc123_c{i}")
        assert pk not in pks, f"Colisión en chunk {i}"
        pks.add(pk)


# =====================================================================
# NORMALIZACIÓN DE TEXTO
# =====================================================================

def test_normalize_text_basic():
    assert normalize_text("  Hola   Mundo  ") == "hola mundo"


def test_normalize_text_newlines():
    assert normalize_text("línea 1\nlínea 2\t tab") == "línea 1 línea 2 tab"


# =====================================================================
# VALIDACIÓN DE CITAS (chunk_id + quote + page)
# =====================================================================

def _make_context_pack(chunks):
    """Helper: crea context pack mínimo."""
    return [{"chunk_id": c[0], "text": c[1], "page_start": c[2]} for c in chunks]


def test_validate_all_valid():
    """Cita con chunk_id real, quote que existe, y page_start correcto."""
    pack = _make_context_pack([
        ("d_c0", "El monto es $10,000 USD.", 1),
        ("d_c1", "Firma del deudor: Juan Pérez.", 2),
    ])
    checklist = [{
        "requirement_id": "req_monto",
        "status": "cumple",
        "citations": [{"chunk_id": "d_c0", "quote": "El monto es $10,000 USD.", "page_start": 1}],
    }]
    facts = [{
        "id": "f1",
        "citations": [{"chunk_id": "d_c1", "quote": "Firma del deudor: Juan Pérez.", "page_start": 2}],
    }]
    r = validate_citations(checklist, facts, pack)
    assert r["total"] == 2
    assert r["chunk_id_verified"] == 2
    assert r["quote_verified"] == 2
    assert r["page_verified"] == 2
    assert r["fully_verified"] == 2
    assert r["violations"] == []


def test_validate_chunk_id_invalid():
    """chunk_id inventado: falla todo."""
    pack = _make_context_pack([("d_c0", "texto", 1)])
    checklist = [{
        "requirement_id": "r1",
        "status": "cumple",
        "citations": [{"chunk_id": "INVENTADO", "quote": "texto", "page_start": 1}],
    }]
    r = validate_citations(checklist, [], pack)
    assert r["chunk_id_verified"] == 0
    assert r["quote_verified"] == 0
    assert r["page_verified"] == 0
    assert r["fully_verified"] == 0
    assert len(r["violations"]) == 1
    assert "INVENTADO" in r["violations"][0]


def test_validate_quote_not_found():
    """chunk_id existe pero quote no es substring del texto."""
    pack = _make_context_pack([("d_c0", "El monto es $10,000 USD.", 1)])
    checklist = [{
        "requirement_id": "r1",
        "status": "cumple",
        "citations": [{"chunk_id": "d_c0", "quote": "CITA COMPLETAMENTE INVENTADA", "page_start": 1}],
    }]
    r = validate_citations(checklist, [], pack)
    assert r["chunk_id_verified"] == 1
    assert r["quote_verified"] == 0
    assert r["page_verified"] == 1
    assert r["fully_verified"] == 0
    assert any("quote" in v for v in r["violations"])


def test_validate_quote_normalized():
    """Quote con diferencias de whitespace debe pasar si el contenido coincide."""
    pack = _make_context_pack([("d_c0", "El monto  es\n$10,000  USD.", 1)])
    checklist = [{
        "requirement_id": "r1",
        "status": "cumple",
        "citations": [{"chunk_id": "d_c0", "quote": "El monto es $10,000 USD.", "page_start": 1}],
    }]
    r = validate_citations(checklist, [], pack)
    assert r["quote_verified"] == 1
    assert r["fully_verified"] == 1


def test_validate_page_mismatch():
    """chunk_id y quote OK pero page_start no coincide con metadata."""
    pack = _make_context_pack([("d_c0", "texto del chunk", 5)])
    checklist = [{
        "requirement_id": "r1",
        "status": "cumple",
        "citations": [{"chunk_id": "d_c0", "quote": "texto del chunk", "page_start": 99}],
    }]
    r = validate_citations(checklist, [], pack)
    assert r["chunk_id_verified"] == 1
    assert r["quote_verified"] == 1
    assert r["page_verified"] == 0
    assert r["fully_verified"] == 0
    assert any("page_start=99" in v for v in r["violations"])


def test_validate_page_unknown_not_penalized():
    """Si metadata del chunk tiene page=0 (desconocida), no penalizar."""
    pack = _make_context_pack([("d_c0", "texto", 0)])  # page_start=0 = unknown
    checklist = [{
        "requirement_id": "r1",
        "status": "cumple",
        "citations": [{"chunk_id": "d_c0", "quote": "texto", "page_start": 3}],
    }]
    r = validate_citations(checklist, [], pack)
    assert r["page_verified"] == 1  # No penaliza
    assert r["fully_verified"] == 1


def test_validate_falta_evidencia_no_citations():
    """Items con falta_evidencia no tienen citas, cero violations."""
    pack = _make_context_pack([("d_c0", "texto", 1)])
    checklist = [{
        "requirement_id": "r1",
        "status": "falta_evidencia",
        "citations": [],
    }]
    r = validate_citations(checklist, [], pack)
    assert r["total"] == 0
    assert r["fully_verified"] == 0
    assert r["violations"] == []


def test_validate_mixed_results():
    """Mezcla de citas válidas e inválidas."""
    pack = _make_context_pack([
        ("d_c0", "Monto: $10,000.", 1),
        ("d_c1", "Firma presente.", 2),
    ])
    checklist = [
        {
            "requirement_id": "r1",
            "status": "cumple",
            "citations": [{"chunk_id": "d_c0", "quote": "Monto: $10,000.", "page_start": 1}],  # OK
        },
        {
            "requirement_id": "r2",
            "status": "cumple",
            "citations": [{"chunk_id": "d_c1", "quote": "INVENTADA", "page_start": 2}],  # quote falla
        },
    ]
    r = validate_citations(checklist, [], pack)
    assert r["total"] == 2
    assert r["chunk_id_verified"] == 2
    assert r["quote_verified"] == 1
    assert r["fully_verified"] == 1


# =====================================================================
# CONTEXT PACK
# =====================================================================

def test_context_pack_id_deterministic():
    pack = [{"chunk_id": "a_c0"}, {"chunk_id": "a_c1"}]
    assert generate_context_pack_id(pack) == generate_context_pack_id(pack)


def test_context_pack_id_order_independent():
    pack_a = [{"chunk_id": "a_c1"}, {"chunk_id": "a_c0"}]
    pack_b = [{"chunk_id": "a_c0"}, {"chunk_id": "a_c1"}]
    assert generate_context_pack_id(pack_a) == generate_context_pack_id(pack_b)


def test_context_pack_id_different_packs():
    assert generate_context_pack_id([{"chunk_id": "a"}]) != generate_context_pack_id([{"chunk_id": "b"}])


def test_format_context_for_llm():
    pack = [{
        "chunk_id": "doc1_c0",
        "text": "El monto es $10,000 USD.",
        "doc_id": "doc1",
        "doc_type": "caso_usuario",
        "page_start": 1,
        "section": "Cuerpo",
    }]
    result = format_context_for_llm(pack)
    assert "CHUNK_ID: doc1_c0" in result
    assert "Pagina 1" in result
    assert "El monto es $10,000 USD." in result


def test_format_context_unknown_page():
    pack = [{
        "chunk_id": "x_c0", "text": "texto", "doc_id": "x",
        "doc_type": "caso_usuario", "page_start": 0, "section": "",
    }]
    assert "Pagina desconocida" in format_context_for_llm(pack)
