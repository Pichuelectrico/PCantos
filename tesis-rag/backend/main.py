import os
import sys
import asyncio
import json
from datetime import datetime, timezone
from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from sse_starlette.sse import EventSourceResponse
from dotenv import load_dotenv

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from contracts.schemas import AnalysisOutput, Fact, ChecklistItem, Decision, Abstain, Citation, MetaInfo
from core.gating import evaluate_gating
from core.retrieval import (
    generate_doc_id, build_milvus_records, build_case_pack,
    retrieve_legal_references,
    format_context_for_llm, format_references_for_llm,
    validate_citations, generate_context_pack_id,
    RAG_COLLECTION, LEGAL_REF_COLLECTION,
)
from core.ocr import run_ingestion
from core.llm_client import extract_structured, DEFAULT_MODEL as ANTHROPIC_DEFAULT_MODEL

from pydantic import BaseModel
from typing import List, Literal, Optional

# Sub-esquema para que Claude genere la informacion + razonamiento
class LLMExtraction(BaseModel):
    module_detected: Literal["pagare", "prescripcion", "arrendamiento", "unknown"]
    facts: List[Fact]
    checklist: List[ChecklistItem]
    reasoning_summary: str = ""
    limitations: List[str] = []

load_dotenv(override=True)
MILVUS_URI = os.getenv("MILVUS_URI", "http://standalone:19530")

app = FastAPI(title="LegalTech Reasoning API", version="3.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =====================================================================
# SANDBOX ENDPOINTS
# =====================================================================

@app.get("/health")
async def health():
    """Healthcheck del backend. Verifica que la app responde y reporta dependencias."""
    deps = {"app": "ok"}
    try:
        from pymilvus import MilvusClient
        client = MilvusClient(uri=MILVUS_URI)
        deps["milvus"] = "ok" if client.has_collection(LEGAL_REF_COLLECTION) or True else "ok"
    except Exception as e:
        deps["milvus"] = f"error: {type(e).__name__}"
    deps["langfuse"] = "configured" if os.getenv("LANGFUSE_PUBLIC_KEY") else "disabled"
    deps["anthropic_key"] = "set" if os.getenv("ANTHROPIC_API_KEY", "").startswith("sk-ant-") else "missing"
    return {"status": "healthy", "deps": deps, "model": ANTHROPIC_DEFAULT_MODEL}


@app.post("/sandbox/docling")
async def sandbox_docling_extract(file: UploadFile = File(...)):
    if not file.filename.endswith(".pdf") and not file.filename.endswith(".md"):
        raise HTTPException(status_code=400, detail="Solo se permiten archivos PDF o MD.")
    temp_path = f"outputs/sandbox_{file.filename}"
    os.makedirs("outputs", exist_ok=True)
    with open(temp_path, "wb") as f:
        f.write(await file.read())
    try:
        from docling.document_converter import DocumentConverter, PdfFormatOption
        from docling.datamodel.pipeline_options import PdfPipelineOptions
        from docling.datamodel.base_models import InputFormat
        from docling.chunking import HierarchicalChunker
        from docling.datamodel.pipeline_options import TesseractCliOcrOptions
        pipeline_options = PdfPipelineOptions()
        pipeline_options.do_ocr = True
        pipeline_options.ocr_options = TesseractCliOcrOptions()
        pipeline_options.do_table_structure = True
        converter = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)})
        doc_result = await asyncio.to_thread(converter.convert, temp_path)
        markdown_text = doc_result.document.export_to_markdown()
        chunker = HierarchicalChunker()
        chunks_raw = list(chunker.chunk(doc_result.document))
        formatted_chunks = [{"chunk_id": f"chunk_{i}", "text": c.text, "metadata": c.meta.export_json_dict() if hasattr(c, 'meta') else {}} for i, c in enumerate(chunks_raw)]
        return {"status": "success", "file_name": file.filename, "total_chunks": len(formatted_chunks), "markdown_preview": markdown_text[:1500], "chunks": formatted_chunks[:100]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

@app.post("/sandbox/milvus")
async def sandbox_milvus_search(query: str):
    try:
        from sentence_transformers import SentenceTransformer
        from pymilvus import MilvusClient
        model = SentenceTransformer("paraphrase-multilingual-mpnet-base-v2")
        client = MilvusClient(uri=MILVUS_URI)
        collection = None
        for coll_name in [RAG_COLLECTION, LEGAL_REF_COLLECTION, "documentos_reales", "documentos_legales"]:
            if client.has_collection(coll_name):
                collection = coll_name
                break
        if collection is None:
            return {"status": "error", "message": "No hay documentos indexados."}
        qvec = model.encode([query], normalize_embeddings=True)[0].tolist()
        results = client.search(collection_name=collection, data=[qvec], limit=5, output_fields=["text", "chunk_id", "doc_id", "page_start", "source_type"])
        hits = [{"id": h.get("id"), "score": round(h.get("distance", 0), 4), "text": h.get("entity", {}).get("text", ""), "chunk_id": h.get("entity", {}).get("chunk_id", ""), "source_type": h.get("entity", {}).get("source_type", "")} for h in results[0]]
        return {"status": "success", "query": query, "collection": collection, "results": hits}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/sandbox/gating")
async def sandbox_gating_test(payload: dict):
    try:
        checklist = payload.get("checklist", [])
        scores = payload.get("scores", [0.99])
        allow_decision, reasons = evaluate_gating(checklist, scores)
        if allow_decision:
            result = {"action": "DECISION AUTORIZADA", "color": "green", "rationale": "Todos los requisitos criticos tienen evidencia y el score es alto."}
        else:
            result = {"action": "ABSTENCION FORZADA", "color": "red", "reasons": reasons, "missing": [r.get("missing", []) for r in checklist if r.get("status") == "falta_evidencia"]}
        return {"status": "success", "allow_decision": allow_decision, "gating_result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# =====================================================================
# INGESTA DE REFERENCIA JURIDICA (coleccion separada)
# =====================================================================

@app.post("/reference/ingest")
async def ingest_legal_reference(
    file: UploadFile = File(...),
    source_label: str = Form(default="Documento de referencia"),
    doc_type: str = Form(default="norma"),
    module: str = Form(default="general"),
):
    """Indexa un documento de referencia juridica en coleccion separada."""
    if not file.filename.endswith(".pdf") and not file.filename.endswith(".md"):
        raise HTTPException(status_code=400, detail="Solo PDF o MD.")

    temp_path = f"outputs/ref_{file.filename}"
    os.makedirs("outputs", exist_ok=True)
    content_bytes = await file.read()
    with open(temp_path, "wb") as f:
        f.write(content_bytes)

    try:
        from sentence_transformers import SentenceTransformer
        from pymilvus import MilvusClient

        ref_ocr = os.getenv("OCR_ENGINE", "paddle")
        chunks, engine_used = await run_ingestion(temp_path, ocr_engine=ref_ocr)

        if not chunks:
            raise HTTPException(status_code=400, detail="No se extrajeron chunks del documento.")

        doc_id = generate_doc_id(content_bytes)
        embed_model = SentenceTransformer("paraphrase-multilingual-mpnet-base-v2")
        dim = embed_model.get_sentence_embedding_dimension()
        vectors = embed_model.encode([c.text for c in chunks], normalize_embeddings=True)

        milvus_records, _ = build_milvus_records(
            chunks, doc_id, source_label, vectors,
            source_type="referencia_juridica",
            doc_type=doc_type,
            module=module,
        )

        client = MilvusClient(uri=MILVUS_URI)
        if not client.has_collection(LEGAL_REF_COLLECTION):
            client.create_collection(collection_name=LEGAL_REF_COLLECTION, dimension=dim, metric_type="IP")

        client.upsert(collection_name=LEGAL_REF_COLLECTION, data=milvus_records)
        try:
            client.flush(collection_name=LEGAL_REF_COLLECTION)
        except Exception:
            pass

        return {
            "status": "success",
            "doc_id": doc_id,
            "source_label": source_label,
            "doc_type": doc_type,
            "module": module,
            "chunks_indexed": len(milvus_records),
            "collection": LEGAL_REF_COLLECTION,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

@app.get("/reference/status")
async def reference_status():
    """Estado del corpus de referencia juridica."""
    from pymilvus import MilvusClient
    client = MilvusClient(uri=MILVUS_URI)
    if not client.has_collection(LEGAL_REF_COLLECTION):
        return {"status": "empty", "collection": LEGAL_REF_COLLECTION, "count": 0}
    stats = client.get_collection_stats(LEGAL_REF_COLLECTION)
    row_count = stats.get("row_count", 0)
    return {"status": "active", "collection": LEGAL_REF_COLLECTION, "count": row_count}

# =====================================================================
# PIPELINE PRINCIPAL (RAG DUAL: caso + referencia)
# =====================================================================

@app.post("/analyze/{client_id}")
async def analyze_legal_doc(client_id: str, file: UploadFile = File(...)):
    if not file.filename.endswith(".pdf") and not file.filename.endswith(".md"):
        raise HTTPException(status_code=400, detail="Solo se permiten archivos PDF o MD.")
    temp_path = f"outputs/temp_{client_id}_{file.filename}"
    os.makedirs("outputs", exist_ok=True)
    with open(temp_path, "wb") as f:
        f.write(await file.read())
    return {"status": "Ready", "client_id": client_id, "file_path": temp_path}

@app.get("/stream/{client_id}")
async def stream_agent_progress(
    client_id: str,
    ocr: str = None,
    model: str = None,
    disable_rag: bool = False,
    disable_gating: bool = False,
):
    """
    Stream SSE del análisis. Params para ablation/benchmark:
      - model: override del modelo Claude (e.g. claude-opus-4-7).
      - disable_rag: si True, salta retrieval del corpus (config A baseline).
      - disable_gating: si True, salta G3/G4/G5 (config B). G1/G2 siguen aplicando.
    """
    ocr_engine = ocr or os.getenv("OCR_ENGINE", "paddle")
    model_override = model
    rag_disabled = disable_rag
    gating_disabled = disable_gating
    async def event_generator():
        print(f"[{client_id}] Pipeline (OCR={ocr_engine}, model={model_override or 'default'}, "
              f"rag={'OFF' if rag_disabled else 'ON'}, gating={'OFF' if gating_disabled else 'ON'})")

        import glob as glob_mod
        archivos_cliente = glob_mod.glob(f"outputs/temp_{client_id}_*")
        if not archivos_cliente:
            yield {"event": "error", "data": json.dumps({"stage": "ERROR", "message": "No se encontro el archivo subido para esta sesion."})}
            return

        file_path = archivos_cliente[0]
        original_filename = os.path.basename(file_path).split(f"temp_{client_id}_", 1)[-1]

        with open(file_path, "rb") as fb:
            file_bytes = fb.read()
        doc_id = generate_doc_id(file_bytes)

        try:
            # --- 1. INGESTA (OCR configurable) ---
            yield {"event": "progress", "data": json.dumps({"stage": "INGESTA", "message": f"Iniciando ingesta (OCR={ocr_engine})...", "time": datetime.now(timezone.utc).isoformat()})}

            chunks, engine_used = await run_ingestion(file_path, ocr_engine=ocr_engine)

            if not chunks:
                raise ValueError("Ingesta no produjo chunks.")

            yield {"event": "progress", "data": json.dumps({"stage": "INGESTA", "message": f"Ingesta ({engine_used}): {len(chunks)} chunks extraidos.", "time": datetime.now(timezone.utc).isoformat()})}

            # --- 2. CASE PACK DIRECTO (sin vectorizacion) + RETRIEVAL DE REFERENCIA ---
            #
            # Decision arquitectonica 2026-04-26: el expediente del caso NO se vectoriza
            # ni se indexa en Milvus. Se manda completo a la ventana de contexto del LLM
            # (long-context). Esto preserva el flujo narrativo del documento, evita
            # fragmentacion artificial y aprovecha la ventana de 1M de Claude Sonnet 4.6.
            # El RAG (Milvus + dense + BM25 + RRF) se mantiene SOLO para el corpus de
            # referencia juridica, que si es reusable y de gran escala.
            yield {"event": "progress", "data": json.dumps({"stage": "RETRIEVAL", "message": "Construyendo case pack (long-context) y recuperando marco juridico...", "time": datetime.now(timezone.utc).isoformat()})}

            case_pack = build_case_pack(chunks, doc_id, original_filename)
            if not case_pack:
                raise ValueError("Extraccion del caso no produjo chunks.")
            case_scores = []  # No aplica: el caso no se recupera, va completo al contexto.

            yield {"event": "progress", "data": json.dumps({"stage": "RETRIEVAL", "message": f"Caso: {len(case_pack)} chunks (al contexto directo). Buscando referencia juridica...", "time": datetime.now(timezone.utc).isoformat()})}

            # Retrieval del corpus (omitido si disable_rag=True)
            if rag_disabled:
                ref_pack, ref_scores = [], []
                yield {"event": "progress", "data": json.dumps({"stage": "RETRIEVAL", "message": "RAG deshabilitado (config baseline sin corpus).", "time": datetime.now(timezone.utc).isoformat()})}
            else:
                from sentence_transformers import SentenceTransformer
                from pymilvus import MilvusClient
                embed_model = SentenceTransformer("paraphrase-multilingual-mpnet-base-v2")
                milvus_client = MilvusClient(uri=MILVUS_URI)

                ref_pack, ref_scores = retrieve_legal_references(
                    milvus_client=milvus_client, embed_model=embed_model, module="general", hybrid=True,
                )

                ref_msg = f"Referencia juridica: {len(ref_pack)} chunks." if ref_pack else "Sin corpus de referencia indexado."
                yield {"event": "progress", "data": json.dumps({"stage": "RETRIEVAL", "message": ref_msg, "time": datetime.now(timezone.utc).isoformat()})}

            context_pack_id = generate_context_pack_id(case_pack)

            # --- 3. LLM (CLAUDE) CON CASO COMPLETO + MARCO JURIDICO ---
            # El expediente entero llega al contexto del LLM (long-context).
            # Structured output via tool use forzado con Pydantic schema.
            yield {"event": "progress", "data": json.dumps({"stage": "AGENTES", "message": f"Invocando Claude ({ANTHROPIC_DEFAULT_MODEL}) con expediente completo + marco juridico...", "time": datetime.now(timezone.utc).isoformat()})}

            case_text = format_context_for_llm(case_pack)
            ref_text = format_references_for_llm(ref_pack)
            chunk_ids_str = ", ".join(c["chunk_id"] for c in case_pack)

            # System prompt ESTABLE (cacheable): instrucciones generales de
            # trazabilidad. NO incluye chunk_ids específicos del caso (eso
            # rompería el cache entre requests). El listado de chunk_ids
            # válidos se inyecta al inicio del user_content.
            system_prompt = """Eres un asistente juridico experto en Derecho Civil de Ecuador.
Se te presenta evidencia de DOS fuentes separadas:
1) EVIDENCIA DEL EXPEDIENTE: el documento completo del caso, particionado en chunks identificables (todos presentes, sin recuperacion).
2) MARCO JURIDICO DE REFERENCIA: normas, jurisprudencia y doctrina recuperadas del corpus indexado.

Tu tarea:
1. Determinar el tipo de tramite: 'pagare', 'prescripcion', 'arrendamiento' o 'unknown'.
2. Extraer hechos comprobables del expediente (montos, fechas, partes).
3. Evaluar el checklist de requisitos legales.
4. En 'reasoning_summary': explicar como la evidencia del caso se relaciona con el marco juridico. Si hay referencia, citala. Si no hay, indicalo.
5. En 'limitations': listar que fuentes faltan o que gaps detectas.

REGLAS DE TRAZABILIDAD:
1. SOLO puedes citar chunks del EXPEDIENTE en facts y checklist. Usa el CHUNK_ID EXACTO entre los listados al inicio del mensaje del usuario.
2. doc_id, doc_type, page_start, page_end: tomar del chunk citado.
3. quote: DEBE ser un fragmento TEXTUAL EXACTO copiado del chunk, caracter por caracter.
   - NO uses "..." ni elipsis.
   - NO recortes ni parafrasees.
   - Copia un fragmento continuo tal cual aparece en el chunk.
   - Si el texto relevante es muy largo, copia solo las primeras 150 palabras del fragmento relevante.
4. Si un requisito NO tiene evidencia en ningun chunk, status = 'falta_evidencia', citations = [].
5. SOLO usa 'no_cumple' si hay texto explicito que contradiga el requisito.
6. NO mezcles referencias juridicas como prueba de hechos del expediente. Las referencias informan requisitos, no prueban hechos.
7. En reasoning_summary puedes mencionar las referencias juridicas por su REF_ID, pero NO las pongas en citations de facts/checklist."""

            user_content = f"""CHUNK_IDS VALIDOS DEL EXPEDIENTE (debes citar exclusivamente entre estos):
{chunk_ids_str}

---

EVIDENCIA DEL EXPEDIENTE ({len(case_pack)} chunks, documento completo):

{case_text}

---

MARCO JURIDICO DE REFERENCIA ({len(ref_pack)} chunks):

{ref_text}"""

            llm_extraction, llm_usage = await extract_structured(
                schema=LLMExtraction,
                system_prompt=system_prompt,
                user_content=user_content,
                model=model_override,
                cache_system=True,
                trace_metadata={
                    "client_id": client_id,
                    "module_disabled_rag": rag_disabled,
                    "module_disabled_gating": gating_disabled,
                    "case_chunks": len(case_pack),
                    "ref_chunks": len(ref_pack),
                },
            )

            cache_msg = ""
            if llm_usage.get("cache_creation_input_tokens", 0) > 0:
                cache_msg = f" cache_create={llm_usage['cache_creation_input_tokens']}"
            if llm_usage.get("cache_read_input_tokens", 0) > 0:
                cache_msg += f" cache_read={llm_usage['cache_read_input_tokens']}"
            yield {"event": "progress", "data": json.dumps({"stage": "AGENTES", "message": f"Claude: modulo={llm_extraction.module_detected.upper()} (in={llm_usage['input_tokens']} out={llm_usage['output_tokens']}{cache_msg} tokens, {llm_usage.get('latency_s', 0):.1f}s). Validando citas...", "time": datetime.now(timezone.utc).isoformat()})}

            # --- 4. VALIDACION + GATING ---
            yield {"event": "progress", "data": json.dumps({"stage": "GATING", "message": "Validando trazabilidad y gating...", "time": datetime.now(timezone.utc).isoformat()})}

            checklist_dicts = [item.model_dump() for item in llm_extraction.checklist]
            facts_dicts = [fact.model_dump() for fact in llm_extraction.facts]

            cit_result = validate_citations(checklist_dicts, facts_dicts, case_pack)

            if cit_result["violations"]:
                print(f"[{client_id}] Violaciones: {cit_result['violations']}")

            all_scores = case_scores + ref_scores
            # Heurística de densidad técnica: el módulo de prescripción
            # introduce terminología más técnica (posesión, ánimo de dueño,
            # plazos, interrupción) que justifica un umbral G4 más estricto.
            high_technical_density = llm_extraction.module_detected == "prescripcion"
            if gating_disabled:
                # Config B (RAG sin gating): sólo evalúa G1/G2 estructurales,
                # ignora G3, G4 y G5. Si hay críticos sin evidencia (G1) la
                # serialización Pydantic los detecta de todas formas.
                allow, reasons = True, []
                # Aplicar G1 manualmente para evitar romper el validador Pydantic.
                for item in checklist_dicts:
                    if item.get("critical") and item.get("status") == "falta_evidencia":
                        allow = False
                        reasons.append(f"[G1] Requisito crítico sin evidencia: {item.get('requirement_id', '?')}")
            else:
                allow, reasons = evaluate_gating(
                    checklist_dicts, all_scores if all_scores else case_scores,
                    citation_verification=(cit_result["total"], cit_result["fully_verified"]),
                    module=llm_extraction.module_detected,
                    high_technical_density=high_technical_density,
                    use_dynamic_thresholds=True,
                )

            # Construir limitaciones
            limitations = list(llm_extraction.limitations)
            if not ref_pack:
                limitations.append("No hay corpus de referencia juridica indexado. Analisis basado solo en evidencia del expediente.")

            if allow:
                decision_citations = []
                for item in llm_extraction.checklist:
                    if item.citations:
                        decision_citations = item.citations[:1]
                        break
                if not decision_citations:
                    for fact in llm_extraction.facts:
                        if fact.citations:
                            decision_citations = fact.citations[:1]
                            break
                decision = Decision(outcome="Procedente", rationale="El documento cumple con los requisitos verificados.", citations=decision_citations) if decision_citations else None
                abstain = None
                if decision is None:
                    abstain = Abstain(reason="Gating aprobado pero sin citas verificables para decision.", missing=[])
            else:
                decision = None
                missing_items = []
                for req in checklist_dicts:
                    if req["status"] == "falta_evidencia":
                        missing_items.extend(req.get("missing", []))
                abstain = Abstain(reason="Gating Fallido: " + " | ".join(reasons), missing=missing_items)

            # Serializar packs para el output
            evidence_case = [{"chunk_id": c["chunk_id"], "doc_id": c["doc_id"], "text": c["text"][:200], "page_start": c["page_start"], "score": c["score"]} for c in case_pack]
            legal_refs = [{"chunk_id": c["chunk_id"], "source_label": c.get("source_label", ""), "doc_type": c.get("doc_type", ""), "text": c["text"][:200], "score": c["score"]} for c in ref_pack]

            output = AnalysisOutput(
                module_detected=llm_extraction.module_detected,
                facts=llm_extraction.facts,
                checklist=llm_extraction.checklist,
                decision=decision,
                abstain=abstain,
                context_pack_id=context_pack_id,
                meta=MetaInfo(
                    model_versions={
                        "llm": llm_usage["model"],
                        "llm_input_tokens": llm_usage["input_tokens"],
                        "llm_output_tokens": llm_usage["output_tokens"],
                        "llm_cache_creation_tokens": llm_usage.get("cache_creation_input_tokens", 0),
                        "llm_cache_read_tokens": llm_usage.get("cache_read_input_tokens", 0),
                        "llm_latency_s": llm_usage.get("latency_s", 0),
                        "embed": "paraphrase-multilingual-mpnet-base-v2",
                        "ocr": engine_used,
                        "case_strategy": "long_context_full_document",
                        "ref_strategy": "rag_hybrid_dense_bm25_rrf",
                    },
                    retrieval_k=len(case_pack),
                    rerank_used=False,
                    created_at=datetime.now(timezone.utc).isoformat(),
                    citations_total=cit_result["total"],
                    citations_chunk_id_verified=cit_result["chunk_id_verified"],
                    citations_quote_verified=cit_result["quote_verified"],
                    citations_page_verified=cit_result["page_verified"],
                    citations_fully_verified=cit_result["fully_verified"],
                ),
                evidence_case=evidence_case,
                legal_references=legal_refs,
                reasoning_summary=llm_extraction.reasoning_summary or None,
                limitations=limitations,
            )

            print(f"[{client_id}] RAG dual completado. Caso:{len(case_pack)} Ref:{len(ref_pack)} Citas:{cit_result['fully_verified']}/{cit_result['total']} full")
            yield {"event": "final_result", "data": output.model_dump_json()}

        except Exception as e:
            print(f"[{client_id}] Error: {str(e)}")
            yield {"event": "error", "data": json.dumps({"stage": "ERROR", "message": str(e)})}
        finally:
            if os.path.exists(file_path):
                os.remove(file_path)

    return EventSourceResponse(event_generator())

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
