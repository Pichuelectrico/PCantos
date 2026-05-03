import hashlib
import math
import re
from collections import Counter
from typing import List, Dict, Tuple, Optional

# =====================================================================
# RETRIEVAL HIBRIDO (DENSE + BM25), CONTEXT PACK, CITATION VALIDATION
# =====================================================================
#
# DECISION ARQUITECTONICA (2026-04-26):
# El caso (expediente del usuario) YA NO se vectoriza ni se indexa en Milvus.
# Se construye `case_pack` directamente desde los chunks extraidos por OCR
# y se manda completo a la ventana de contexto del LLM (long-context).
#
# El RAG (Milvus + dense + BM25 + RRF) se mantiene SOLO para el corpus de
# referencia juridica (`legal_reference`), que si es reusable y de gran escala.
#
# Las siguientes piezas quedan como CODIGO LEGACY (deshabilitado en el pipeline
# principal pero conservado para evaluacion comparativa o reactivacion futura):
#   - LEGAL_QUERIES (queries genericas para retrieval del caso)
#   - RAG_COLLECTION (coleccion Milvus para chunks del caso)
#   - retrieve_context_pack(...) (retrieval hibrido del caso)
#
# Para la nueva arquitectura usar build_case_pack(...) (sin vectorizacion).
# =====================================================================

# DEPRECATED 2026-04-26: queries para retrieval del caso. Solo lo usaba
# retrieve_context_pack(). Ya no se invocan en el pipeline activo.
LEGAL_QUERIES = [
    "monto valor económico cantidad de dinero obligación pago",
    "firma firmante suscripción rúbrica",
    "fecha de emisión otorgamiento suscripción del documento",
    "fecha de vencimiento plazo expiración caducidad prescripción",
    "partes involucradas actor demandado acreedor deudor",
    "juez competente jurisdicción fuero domicilio tribunal",
    "requisitos formales título ejecutivo validez",
    "contrato arrendamiento canon renta alquiler inmueble",
    "posesión dominio propiedad inmueble predio terreno",
    "citación demandado notificación boleta edicto",
    "prueba testimonial pericial inspección judicial",
    "certificado registro propiedad inscripción",
]

REFERENCE_QUERIES = {
    "prescripcion": [
        "prescripción adquisitiva de dominio requisitos",
        "posesión pública pacífica ininterrumpida ánimo de dueño",
        "plazo prescripción ordinaria extraordinaria años",
        "demanda prescripción requisitos formales COGEP",
    ],
    "pagare": [
        "pagaré a la orden requisitos formales título ejecutivo",
        "firma monto fecha vencimiento pagaré título valor",
        "juicio ejecutivo procedimiento vía ejecutiva",
    ],
    "arrendamiento": [
        "contrato arrendamiento terminación requisitos",
        "canon renta mora desahucio inquilinato",
        "inquilino arrendatario arrendador obligaciones",
    ],
    "general": [
        "competencia juez jurisdicción domicilio",
        "demanda requisitos formales COGEP",
        "prueba documental testimonial pericial",
    ],
}

RETRIEVAL_TOP_K = 10
CONTEXT_PACK_MAX_DENSE = 15
CONTEXT_PACK_MAX_HYBRID = 20

# DEPRECATED 2026-04-26: coleccion para chunks del caso. Vacia en pipeline activo.
# Se preserva el nombre para no romper sandbox/milvus ni codigo legacy.
RAG_COLLECTION = "rag_chunks_v2"
LEGAL_REF_COLLECTION = "legal_reference"


# =====================================================================
# IDs ESTABLES
# =====================================================================

def generate_doc_id(file_bytes: bytes) -> str:
    return hashlib.sha256(file_bytes).hexdigest()[:12]

def generate_chunk_id(doc_id: str, index: int) -> str:
    return f"{doc_id}_c{index}"

def chunk_id_to_milvus_pk(chunk_id: str) -> int:
    return int(hashlib.sha256(chunk_id.encode()).hexdigest()[:15], 16)


# =====================================================================
# BM25 LOCAL (sin dependencias externas)
# =====================================================================

class LocalBM25:
    """BM25 puro en Python. Trabaja sobre una lista de dicts con campo 'text'."""

    def __init__(self, documents: List[dict], k1: float = 1.5, b: float = 0.75):
        self.docs = documents
        self.k1 = k1
        self.b = b
        self.doc_tokens = [self._tokenize(d.get("text", "")) for d in documents]
        self.doc_lens = [len(t) for t in self.doc_tokens]
        self.avgdl = sum(self.doc_lens) / max(len(self.doc_lens), 1)
        self.n_docs = len(documents)
        self.df = Counter()
        for tokens in self.doc_tokens:
            for term in set(tokens):
                self.df[term] += 1

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        text = re.sub(r'[^\w\sáéíóúñüÁÉÍÓÚÑÜ]', ' ', text.lower())
        return text.split()

    def _idf(self, term: str) -> float:
        df = self.df.get(term, 0)
        return math.log((self.n_docs - df + 0.5) / (df + 0.5) + 1)

    def search(self, query: str, top_k: int = 10) -> List[Tuple[int, float]]:
        query_tokens = self._tokenize(query)
        scores = []
        for i, doc_tokens in enumerate(self.doc_tokens):
            score = 0.0
            dl = self.doc_lens[i]
            tf_dict = Counter(doc_tokens)
            for term in query_tokens:
                if term not in tf_dict:
                    continue
                tf = tf_dict[term]
                idf = self._idf(term)
                num = tf * (self.k1 + 1)
                den = tf + self.k1 * (1 - self.b + self.b * dl / self.avgdl)
                score += idf * num / den
            if score > 0:
                scores.append((i, score))
        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:top_k]


# =====================================================================
# RECIPROCAL RANK FUSION
# =====================================================================

def reciprocal_rank_fusion(
    ranked_lists: List[List[dict]],
    id_key: str = "chunk_id",
    k: int = 60,
) -> List[dict]:
    """RRF: combina multiples listas rankeadas en una sola."""
    rrf_scores = {}
    items_by_id = {}
    for ranked_list in ranked_lists:
        for rank, item in enumerate(ranked_list):
            item_id = item[id_key]
            rrf_scores[item_id] = rrf_scores.get(item_id, 0) + 1.0 / (k + rank + 1)
            if item_id not in items_by_id:
                items_by_id[item_id] = item.copy()
    result = []
    for item_id, rrf_score in rrf_scores.items():
        item = items_by_id[item_id].copy()
        item["score"] = round(rrf_score, 6)
        result.append(item)
    result.sort(key=lambda x: x["score"], reverse=True)
    return result


# =====================================================================
# METADATA DE CHUNKS
# =====================================================================

def extract_chunk_metadata(chunk, doc_id: str, index: int, filename: str,
                           source_type: str = "caso_usuario",
                           doc_type: str = "caso_usuario",
                           module: str = "general") -> dict:
    chunk_id = generate_chunk_id(doc_id, index)
    page_start = 0
    section = ""
    try:
        meta_dict = chunk.meta.export_json_dict() if hasattr(chunk, 'meta') else {}
        if 'doc_items' in meta_dict:
            for item in meta_dict['doc_items']:
                prov = item.get('prov', [])
                if isinstance(prov, list):
                    for p in prov:
                        if 'page_no' in p:
                            page_start = p['page_no']
                            break
                if page_start > 0:
                    break
        if 'headings' in meta_dict and meta_dict['headings']:
            section = " > ".join(meta_dict['headings'])
    except Exception:
        pass
    # Fallback: PaddleChunk expone page_start como atributo directo
    if page_start == 0 and hasattr(chunk, 'page_start') and chunk.page_start:
        page_start = chunk.page_start
    return {
        "pk": chunk_id_to_milvus_pk(chunk_id),
        "chunk_id": chunk_id,
        "doc_id": doc_id,
        "source_type": source_type,
        "doc_type": doc_type,
        "page_start": page_start,
        "section": section,
        "source_label": filename,
        "module": module,
        "text": chunk.text,
    }


def build_milvus_records(chunks: list, doc_id: str, filename: str, vectors,
                         source_type: str = "caso_usuario",
                         doc_type: str = "caso_usuario",
                         module: str = "general") -> Tuple[List[dict], List[dict]]:
    records = []
    metadata_list = []
    for i, (chunk, vec) in enumerate(zip(chunks, vectors)):
        meta = extract_chunk_metadata(chunk, doc_id, i, filename,
                                      source_type=source_type, doc_type=doc_type, module=module)
        metadata_list.append(meta)
        records.append({
            "id": meta["pk"],
            "vector": vec.tolist(),
            "text": meta["text"],
            "chunk_id": meta["chunk_id"],
            "doc_id": meta["doc_id"],
            "source_type": meta["source_type"],
            "doc_type": meta["doc_type"],
            "page_start": meta["page_start"],
            "section": meta["section"],
            "source_label": meta["source_label"],
            "module": meta["module"],
        })
    return records, metadata_list


# =====================================================================
# DENSE RETRIEVAL (Milvus, filtrado por doc_id)
# =====================================================================

def _dense_search(milvus_client, collection, embed_model, queries, doc_id, top_k):
    """Dense retrieval puro via Milvus. Retorna lista rankeada de chunks."""
    seen_ids = set()
    results_list = []
    for query in queries:
        qvec = embed_model.encode([query], normalize_embeddings=True)[0].tolist()
        search_kwargs = {
            "collection_name": collection,
            "data": [qvec],
            "limit": top_k,
            "output_fields": ["text", "chunk_id", "doc_id", "doc_type", "page_start", "section", "source_type"],
        }
        if doc_id:
            search_kwargs["filter"] = f'doc_id == "{doc_id}"'
        try:
            results = milvus_client.search(**search_kwargs)
        except Exception:
            if "filter" in search_kwargs:
                del search_kwargs["filter"]
            results = milvus_client.search(**search_kwargs)
            if doc_id:
                results = [[h for h in results[0] if h.get("entity", {}).get("doc_id", "") == doc_id]]
        for hit in results[0]:
            entity = hit.get("entity", {})
            chunk_id = entity.get("chunk_id", str(hit.get("id", "")))
            score = hit.get("distance", 0.0)
            if chunk_id not in seen_ids:
                seen_ids.add(chunk_id)
                results_list.append({
                    "chunk_id": chunk_id,
                    "text": entity.get("text", ""),
                    "doc_id": entity.get("doc_id", ""),
                    "doc_type": entity.get("doc_type", "caso_usuario"),
                    "source_type": entity.get("source_type", "caso_usuario"),
                    "page_start": entity.get("page_start", 0),
                    "section": entity.get("section", ""),
                    "score": round(score, 4),
                })
    results_list.sort(key=lambda x: x["score"], reverse=True)
    return results_list


# =====================================================================
# BM25 RETRIEVAL (local, sobre chunks en memoria)
# =====================================================================

def _bm25_search(chunk_metadata: List[dict], queries: List[str], top_k: int = 10) -> List[dict]:
    """BM25 retrieval local sobre chunks en memoria. Retorna lista rankeada."""
    if not chunk_metadata:
        return []
    bm25 = LocalBM25(chunk_metadata)
    seen_ids = set()
    all_results = []
    for query in queries:
        hits = bm25.search(query, top_k=top_k)
        for idx, score in hits:
            doc = chunk_metadata[idx]
            cid = doc.get("chunk_id", f"bm25_{idx}")
            if cid not in seen_ids:
                seen_ids.add(cid)
                all_results.append({
                    "chunk_id": cid,
                    "text": doc.get("text", ""),
                    "doc_id": doc.get("doc_id", ""),
                    "doc_type": doc.get("doc_type", "caso_usuario"),
                    "source_type": doc.get("source_type", "caso_usuario"),
                    "page_start": doc.get("page_start", 0),
                    "section": doc.get("section", ""),
                    "score": round(score, 4),
                })
    all_results.sort(key=lambda x: x["score"], reverse=True)
    return all_results


# =====================================================================
# CASE PACK (NUEVO, sin vectorizacion - long-context al LLM)
# =====================================================================

def build_case_pack(chunks: list, doc_id: str, filename: str) -> List[dict]:
    """
    Construye el case_pack directamente desde los chunks extraidos por OCR
    (PaddleOCR o Docling/Tesseract). NO vectoriza ni indexa en Milvus.

    Cada elemento conserva chunk_id estable, page_start y section para que
    la verificacion de citas (validate_citations) siga funcionando: el LLM
    cita por chunk_id y nosotros validamos contra esta misma lista.

    El case_pack completo se envia a la ventana de contexto del LLM.
    """
    case_pack = []
    for i, chunk in enumerate(chunks):
        meta = extract_chunk_metadata(chunk, doc_id, i, filename)
        case_pack.append({
            "chunk_id": meta["chunk_id"],
            "text": meta["text"],
            "doc_id": meta["doc_id"],
            "doc_type": meta["doc_type"],
            "source_type": meta["source_type"],
            "page_start": meta["page_start"],
            "section": meta["section"],
            "score": 0.0,  # placeholder; sin retrieval no aplica.
        })
    return case_pack


# =====================================================================
# RETRIEVAL HIBRIDO DEL CASO -- DEPRECATED 2026-04-26
# =====================================================================
#
# Esta funcion se mantiene por:
#   - Compatibilidad con tests existentes (test_retrieval.py).
#   - Posibilidad de reactivar el modo "RAG sobre caso" para evaluacion
#     comparativa long-context vs RAG en la tesis.
#   - Endpoints sandbox/milvus que pueden inspeccionar la coleccion.
#
# NO usar en el pipeline principal. Usar build_case_pack(...) en su lugar.
# =====================================================================

def retrieve_context_pack(
    milvus_client,
    collection: str,
    embed_model,
    doc_id: str,
    chunk_metadata: List[dict] = None,
    queries: List[str] = None,
    top_k: int = RETRIEVAL_TOP_K,
    max_chunks: int = None,
    hybrid: bool = True,
) -> Tuple[List[dict], List[float]]:
    """
    DEPRECATED 2026-04-26.

    Retrieval del caso. Si hybrid=True y chunk_metadata disponible, combina
    dense (Milvus) + BM25 (local) via Reciprocal Rank Fusion.

    Reemplazada por build_case_pack(chunks, doc_id, filename), que envia el
    documento completo al contexto del LLM sin vectorizacion.
    """
    if queries is None:
        queries = LEGAL_QUERIES
    if max_chunks is None:
        max_chunks = CONTEXT_PACK_MAX_HYBRID if hybrid else CONTEXT_PACK_MAX_DENSE

    # Dense retrieval (siempre)
    dense_results = _dense_search(milvus_client, collection, embed_model, queries, doc_id, top_k)

    if hybrid and chunk_metadata:
        # BM25 retrieval (local)
        bm25_results = _bm25_search(chunk_metadata, queries, top_k=top_k)
        # RRF fusion
        context_pack = reciprocal_rank_fusion([dense_results, bm25_results])
    else:
        context_pack = dense_results

    context_pack = context_pack[:max_chunks]
    scores = [c["score"] for c in context_pack]
    return context_pack, scores


# =====================================================================
# RETRIEVAL HIBRIDO DE REFERENCIA JURIDICA
# =====================================================================

def retrieve_legal_references(
    milvus_client,
    embed_model,
    module: str = "general",
    collection: str = LEGAL_REF_COLLECTION,
    top_k: int = 5,
    max_chunks: int = 8,
    hybrid: bool = True,
) -> Tuple[List[dict], List[float]]:
    """Retrieval del corpus de referencia juridica con opcion hibrida."""
    if not milvus_client.has_collection(collection):
        return [], []

    queries = REFERENCE_QUERIES.get(module, []) + REFERENCE_QUERIES.get("general", [])
    if not queries:
        queries = REFERENCE_QUERIES["general"]

    # Dense retrieval
    dense_results = _dense_search(milvus_client, collection, embed_model, queries, doc_id=None, top_k=top_k)

    if hybrid and dense_results:
        # Para BM25, usar los chunks que ya recuperamos via dense como corpus
        # (el corpus de referencia es pequenio, asi que esto cubre bien)
        try:
            all_refs = milvus_client.query(
                collection_name=collection, filter="", limit=500,
                output_fields=["text", "chunk_id", "doc_id", "doc_type", "page_start",
                               "section", "source_label", "module", "source_type"],
            )
            ref_metadata = [{
                "chunk_id": r.get("chunk_id", ""),
                "text": r.get("text", ""),
                "doc_id": r.get("doc_id", ""),
                "doc_type": r.get("doc_type", "norma"),
                "source_type": "referencia_juridica",
                "source_label": r.get("source_label", ""),
                "module": r.get("module", "general"),
                "page_start": r.get("page_start", 0),
                "section": r.get("section", ""),
            } for r in all_refs]
            bm25_results = _bm25_search(ref_metadata, queries, top_k=top_k)
            fused = reciprocal_rank_fusion([dense_results, bm25_results])
        except Exception:
            fused = dense_results
    else:
        fused = dense_results

    fused = fused[:max_chunks]
    scores = [c["score"] for c in fused]
    return fused, scores


# =====================================================================
# FORMATEO PARA LLM
# =====================================================================

def format_context_for_llm(context_pack: List[dict]) -> str:
    parts = []
    for c in context_pack:
        page_info = f"Pagina {c['page_start']}" if c['page_start'] > 0 else "Pagina desconocida"
        section_info = f" | Seccion: {c['section']}" if c['section'] else ""
        header = f"[CHUNK_ID: {c['chunk_id']} | doc_id: {c['doc_id']} | doc_type: {c.get('doc_type', 'caso_usuario')} | {page_info}{section_info}]"
        parts.append(f"{header}\n{c['text']}")
    return "\n\n---\n\n".join(parts)


def format_references_for_llm(ref_pack: List[dict]) -> str:
    if not ref_pack:
        return "(No se encontraron documentos de referencia juridica indexados para este modulo.)"
    parts = []
    for c in ref_pack:
        label = c.get("source_label", "Referencia")
        page_info = f"Pagina {c['page_start']}" if c['page_start'] > 0 else ""
        section_info = f" | Seccion: {c['section']}" if c['section'] else ""
        header = f"[REF_ID: {c['chunk_id']} | fuente: {label} | tipo: {c.get('doc_type', 'norma')}{f' | {page_info}' if page_info else ''}{section_info}]"
        parts.append(f"{header}\n{c['text']}")
    return "\n\n---\n\n".join(parts)


# =====================================================================
# VALIDACION DE CITAS
# =====================================================================

def normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r'\s+', ' ', text)
    text = text.strip()
    return text


def _repair_quote(quote: str, chunk_text: str) -> str:
    """
    Si la quote del LLM no matchea exacto pero el chunk_id es correcto,
    intenta encontrar el span real en el chunk que mejor corresponda.
    Estrategia: buscar la subcadena mas larga de la quote que aparezca en el chunk.
    """
    nq = normalize_text(quote)
    nc = normalize_text(chunk_text)
    if nq in nc:
        return quote  # Ya matchea

    # Limpiar elipsis y recortes comunes del LLM
    cleaned = re.sub(r'\.{2,}', '', quote)  # quitar "..."
    cleaned = re.sub(r'\s*\[\.\.\.\]\s*', ' ', cleaned)  # quitar "[...]"
    cleaned = cleaned.strip()
    if cleaned and normalize_text(cleaned) in nc:
        return cleaned

    # Buscar las primeras N palabras de la quote en el chunk
    words = nq.split()
    if len(words) < 3:
        return quote  # Muy corta, no reparar

    # Buscar prefijo mas largo que matchee
    for end in range(len(words), 2, -1):
        prefix = " ".join(words[:end])
        pos = nc.find(prefix)
        if pos >= 0:
            # Extraer el span real del chunk (en texto original, no normalizado)
            # Buscar posicion aproximada en texto original
            orig_lower = chunk_text.lower()
            real_pos = orig_lower.find(prefix[:40])
            if real_pos >= 0:
                span_end = min(real_pos + len(prefix) + 50, len(chunk_text))
                return chunk_text[real_pos:span_end].strip()
            return quote

    return quote  # No se pudo reparar


def repair_all_citations(checklist_dicts: List[dict], facts_dicts: List[dict], lookup: dict):
    """Post-proceso: repara quotes truncadas en todas las citas."""
    for item in checklist_dicts:
        for cit in item.get("citations", []):
            cid = cit.get("chunk_id", "")
            if cid in lookup and cit.get("quote"):
                cit["quote"] = _repair_quote(cit["quote"], lookup[cid]["text"])
    for fact in facts_dicts:
        for cit in fact.get("citations", []):
            cid = cit.get("chunk_id", "")
            if cid in lookup and cit.get("quote"):
                cit["quote"] = _repair_quote(cit["quote"], lookup[cid]["text"])


def validate_citations(checklist_dicts, facts_dicts, context_pack):
    lookup = {c["chunk_id"]: {"text": c["text"], "page_start": c["page_start"]} for c in context_pack}

    # Post-proceso: reparar quotes truncadas antes de validar
    repair_all_citations(checklist_dicts, facts_dicts, lookup)

    total = 0
    chunk_id_ok = 0
    quote_ok = 0
    page_ok = 0
    fully_ok = 0
    violations = []

    def _check(cit, label):
        nonlocal total, chunk_id_ok, quote_ok, page_ok, fully_ok
        total += 1
        cid = cit.get("chunk_id", "") if isinstance(cit, dict) else getattr(cit, "chunk_id", "")
        quote = cit.get("quote", "") if isinstance(cit, dict) else getattr(cit, "quote", "")
        page = cit.get("page_start", -1) if isinstance(cit, dict) else getattr(cit, "page_start", -1)
        id_valid = cid in lookup
        q_valid = False
        p_valid = False
        if id_valid:
            chunk_id_ok += 1
            cd = lookup[cid]
            if quote and cd["text"]:
                q_valid = normalize_text(quote) in normalize_text(cd["text"])
            if q_valid:
                quote_ok += 1
            else:
                violations.append(f"{label}: quote no encontrada en chunk '{cid}'")
            rp = cd["page_start"]
            if rp == 0 or page == rp:
                p_valid = True
                page_ok += 1
            else:
                violations.append(f"{label}: page_start={page} pero chunk '{cid}' tiene page={rp}")
        else:
            violations.append(f"{label}: chunk_id '{cid}' no existe en context pack")
        if id_valid and q_valid and p_valid:
            fully_ok += 1

    for item in checklist_dicts:
        for cit in item.get("citations", []):
            _check(cit, f"Checklist '{item.get('requirement_id', '?')}'")
    for fact in facts_dicts:
        for cit in fact.get("citations", []):
            _check(cit, f"Fact '{fact.get('id', '?')}'")

    return {"total": total, "chunk_id_verified": chunk_id_ok, "quote_verified": quote_ok,
            "page_verified": page_ok, "fully_verified": fully_ok, "violations": violations}


def generate_context_pack_id(context_pack: List[dict]) -> str:
    content = "|".join(sorted(c["chunk_id"] for c in context_pack))
    return hashlib.sha256(content.encode()).hexdigest()[:16]
