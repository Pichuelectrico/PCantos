# TIMELINE — Proyecto Integrador

**Sistema de apoyo tecnológico para la estructuración y análisis del razonamiento jurídico en procesos de derecho civil.**

- Autor: Paulo Cantos
- Tutor: Felipe Grijalva
- Carrera: Ingeniería en Ciencias de la Computación, USFQ
- Repositorio: `tesis-rag`

Este documento consolida los hitos cronológicos del proyecto. Reemplaza los archivos `ENTREGABLE.md` y `ENTREGABLE_2.md`, conservando fielmente su contenido firmado pero unificando narrativa para evitar fragmentación.

---

## Resumen cronológico

| Hito | Fecha | Resumen | Sigue pendiente al cierre del hito |
|---|---|---|---|
| 1. Planificación inicial | 2026-02-20 | Definición del problema, objetivos y alcance. 5 fases técnicas + estructura de tesis. | Implementación |
| 2. Entregable 1 (Período Marzo) | 2026-03-01 | Arquitectura microservicios Docker. Ingesta Docling + Tesseract. Milvus desplegado. Contratos Pydantic. Gating básico. UI con 3 vistas. LLM = OpenAI gpt-5.2. | RAG real (LLM aún recibía documento completo), validación de citas, golden set, HITL real. |
| 3. Entregable 2 (Período Abril) | 2026-04-01 | PaddleOCR PP-OCRv4 primario + Tesseract fallback. Hybrid retrieval (dense + BM25 + RRF). Dual-RAG (caso vs corpus). Gating G1–G5. Validación + auto-repair de citas. Marco de evaluación reproducible. Auditoría técnica con 8 brechas y plan de remediación. LangGraph diseñado (sin activar). | Migración del LLM, refinamiento de embeddings en español, HITL conectado al backend, golden set con datos reales, reranking. |
| 4. Cambio arquitectónico | 2026-04-26 | **Caso ya no se vectoriza**: el expediente extraído va completo a la ventana de contexto del LLM (long-context). RAG/Milvus se reserva exclusivamente para el corpus de referencia jurídica. **Migración LLM** OpenAI gpt-5.2 → Anthropic Claude Sonnet 4.6 (configurable vía `ANTHROPIC_MODEL`). Wrapper `core/llm_client.py` con tool use forzado para structured output Pydantic. Gating G4 ajustado para aplicar solo a scores de referencia. Test E2E con `pagare_muestra.pdf`: 16/16 citas verificadas (100% en el gate G5). | Migración de `legal_graph.py` a Claude, golden set, HITL conectado al backend, reranking, integración del corpus de referencia con casos reales. |

---

## Hito 1 — Planificación inicial (2026-02-20)

Documento(s) base: `docs/tesis/propuesta.md`, `docs/tesis/tesis-planificacion.md`, `docs/tesis/tesis.md`.

Se delimitaron tres módulos jurídicos prioritarios para Ecuador: (1) pagaré como título ejecutivo, (2) prescripción adquisitiva de dominio, (3) terminación de arrendamiento. Se definió un pipeline de cinco fases técnicas: ingesta layout-aware, indexación vectorial, recuperación + paquete de contexto, motor de razonamiento estructurado y evaluación. Se estableció el principio de citation-first y un sistema de abstención obligatoria ante evidencia insuficiente para mitigar alucinaciones. La estructura del documento de tesis quedó organizada en seis capítulos (introducción, estado del arte, descripción de la propuesta, desarrollo del prototipo, experimentos y conclusiones).

---

## Hito 2 — Entregable 1, Período Marzo (2026-03-01)

> **Resumen original firmado por Felipe Grijalva el 1 de Marzo de 2026.**
> *Reproducido tal cual del archivo ENTREGABLE.md original.*

Durante el período marzo 2026 se migró la lógica teórica a un entorno de ejecución real:

1. **Arquitectura de Microservicios**: ecosistema de 5 contenedores Docker (Milvus, Etcd, Minio, FastAPI, Next.js) con énfasis en portabilidad y soberanía de datos (LOPDP).
2. **Ingesta Semántica (Fase 1)**: integración de IBM Docling con Tesseract en español. Procesa demandas escaneadas reales de la Función Judicial generando fragmentos jerárquicos sin depender de internet.
3. **Base de Datos Vectorial (Fase 2)**: Milvus configurado para indexación dinámica de documentos del usuario y búsqueda semántica de evidencia (firmas, cláusulas de cuantía).
4. **Contratos y Gating Neurosimbólico (Fase 4)**: esquemas estrictos en Pydantic + motor de validación matemático que bloquea decisiones sin citas textuales o con vacíos en requisitos críticos.
5. **Razonamiento Agéntico**: integración de OpenAI gpt-5.2 con ventana de contexto ampliada a 400k caracteres.
6. **Interfaces Multimodal (UI/UX)**: dashboard técnico, portal comercial para jueces con chat HITL, y tres sandboxes para auditoría aislada por fase.

**Capítulos del documento final desarrollados**: arquitectura del sistema, protocolo de trazabilidad y seguridad, metodología de ingesta layout-aware, diseño de interacción HITL.

---

## Hito 3 — Entregable 2, Período Abril (2026-04-01)

> **Resumen original firmado por Felipe Grijalva el 1 de Abril de 2026.**
> *Reproducido fielmente del archivo ENTREGABLE_2.md original.*

Durante el período se consolidó el prototipo funcional con énfasis en cambios respecto al Entregable 1:

1. **Sustitución del motor de OCR primario por PaddleOCR PP-OCRv4**: motor primario con soporte opcional GPU (CUDA), Tesseract como fallback. Decisión basada en benchmark comparativo (Tesseract vs PaddleOCR vs GOT-OCR 2.0) sobre documentos judiciales reales. Configurable via `OCR_ENGINE` o `?ocr=paddle|tesseract`. Imagen Docker especializada `Dockerfile.ocr-benchmark` (CUDA 12.1).

2. **Recuperación híbrida (dense + BM25) con Reciprocal Rank Fusion**: BM25 local en Python puro, sin dependencias externas, con tokenización adaptada a español (acentos). Fusión por RRF que combina retrieval denso (Milvus) y léxico (BM25). Cobertura: hasta 20 chunks en modo híbrido vs 15 en modo denso.

3. **Arquitectura Dual-RAG con separación de corpus**: dos colecciones Milvus independientes (`rag_chunks_v2` para caso, `legal_reference` para corpus curado). Endpoints `POST /reference/ingest` y `GET /reference/status`. System prompt distingue "evidencia del caso" vs "marco jurídico de referencia". Cada módulo tiene `REFERENCE_QUERIES` predefinidas.

4. **Gating neurosimbólico G1–G5**: cinco reglas matemáticas con umbrales configurables.
   - G1 — Cobertura Crítica: requisito `critical=true` con `falta_evidencia` → abstención.
   - G2 — Exigencia de Citación: afirmaciones `cumple`/`no_cumple` requieren ≥1 cita verificable.
   - G3 — Cobertura Mínima Total: ≥70% del checklist con evidencia.
   - G4 — Confianza de Recuperación: promedio top-3 scores > umbral.
   - G5 — Verificación de Citas: ratio de citas plenamente verificadas ≥50%.

5. **Validación y reparación automática de citas en tres ejes** (chunk_id + cita textual + página de origen). Cuando el LLM trunca una cita, el sistema busca el prefijo más largo coincidente. Genera informe de violaciones que alimenta G5.

6. **Expansión del esquema de contratos Pydantic**: `AnalysisOutput` integra Fact, ChecklistItem, Decision/Abstain mutuamente excluyentes, MetaInfo con conteos de verificación, evidencia del caso vs referencias legales separadas, reasoning_summary y limitations. `model_validator` aplica G1+G6 en serialización. Tres ejemplos canónicos: case_decision, case_abstention, case_attack.

7. **Marco de evaluación reproducible**: `run_eval.py` ejecuta el pipeline sobre golden set y recolecta métricas estandarizadas. Modo `--compare baseline.json` cuantifica deltas entre configuraciones. Benchmark de OCR (`ocr_benchmark.py` y versión Docker GPU) compara motores con métricas de tiempo, conteo de chunks, ratio de espacios, encabezados y cobertura alfabética.

8. **Pruebas unitarias y de integración**: tests de las 5 reglas de gating, retrieval y chunk_ids estables, validación de schemas con gating. Test E2E con threads para validar SSE.

9. **Auditoría técnica integral**: `AUDITORIA_TECNICA.md` documentó 8 brechas. Las críticas se remediaron en este mismo período (RAG real, validación de citas, refuerzo del gating). Las medias se incluyeron en plan de trabajo futuro.

10. **Política de curación del corpus jurídico**: `corpus_policy.md` formaliza criterios de selección, metadatos obligatorios (doc_id, doc_type, jurisdiction, module, source_label, is_active, date), tipología documental y esquema de versionado.

11. **Flujo multiagente con LangGraph**: grafo con tres nodos (Extractor, Auditor, Decisor) y enrutamiento condicional con nodo `ask_human` para HITL. Estado persistido vía `MemorySaver`. **Diseñado pero no activado en main.py.**

**Capítulos del documento final desarrollados**: desarrollo del prototipo, experimentos y análisis, descripción de la propuesta (actualizada), controles de seguridad y trazabilidad.

---

## Hito 4 — Cambio arquitectónico (2026-04-26)

Documentado en detalle en [ARCHITECTURE.md](./ARCHITECTURE.md). Resumen ejecutivo:

**El expediente del caso ya no se vectoriza.** Se construye `case_pack` directamente desde los chunks extraídos por OCR (manteniendo `chunk_id`, `page_start`, `section`) y se envía completo a la ventana de contexto del LLM. El RAG (Milvus + dense + BM25 + RRF) se reserva exclusivamente para el corpus de referencia jurídica (`legal_reference`).

**Justificación**: el caso es único, idiosincrático y de tamaño mediano (típicamente <200k tokens). Vectorizarlo introducía ruido y pérdida de flujo narrativo. El corpus jurídico, en cambio, es reusable y de gran escala — ahí RAG aporta valor. Esta decisión refleja la madurez del proyecto: usar RAG donde aporta y long-context donde aporta, no asumir que RAG resuelve todo.

**Migración del LLM**: OpenAI gpt-5.2 → **Anthropic Claude Sonnet 4.6** (configurable vía variable de entorno `ANTHROPIC_MODEL`, valores válidos: `claude-haiku-4-5`, `claude-sonnet-4-6`, `claude-opus-4-7`). Razón principal: mejor adherencia a instrucciones literales sobre quotes textuales del expediente, métrica medible directamente en `citations_fully_verified` (G5). Adicionalmente, ventana de 1M tokens sin surcharge para Sonnet/Opus.

**Wrapper nuevo**: `backend/core/llm_client.py:extract_structured(schema, system_prompt, user_content)` invoca a Claude con tool use forzado y devuelve una instancia validada de la schema Pydantic + métricas de uso (tokens, modelo, stop_reason).

**Cambios complementarios**:
- `core/retrieval.py:build_case_pack(chunks, doc_id, filename)` — nueva función para construir el case pack sin vectorización.
- `core/retrieval.py:retrieve_context_pack`, `LEGAL_QUERIES`, `RAG_COLLECTION` — marcados DEPRECATED 2026-04-26 con docstring explicando la decisión. No se eliminan: quedan como código de referencia para evaluación comparativa long-context vs RAG-sobre-caso.
- `core/gating.py` — G4 ajustado: ya no falla cuando `retrieval_scores` está vacío. Solo aplica si hay scores (caso del corpus de referencia).
- `main.py` — `/stream` reescrito: 30 líneas de embedding/upsert/`retrieve_context_pack` reemplazadas por una llamada a `build_case_pack`. Llamada OpenAI reemplazada por `extract_structured`. `MetaInfo` reporta modelo Claude usado, `case_strategy=long_context_full_document` y `ref_strategy=rag_hybrid_dense_bm25_rrf`.
- `requirements.txt` — agregado `anthropic>=0.40.0`. OpenAI queda como legacy.

**Verificación E2E** (con `caso_pagare_sintetico.pdf`):
- Detección de módulo: `pagare` ✓
- Hechos extraídos: 8 (deudor, beneficiario, monto, fechas, firma)
- Checklist: 10 ítems (PAG-01 a PAG-10)
- **Citaciones plenamente verificadas: 16/16 (100%)** — el gate G5 alcanzó el techo, validando la hipótesis del cambio de modelo.
- Decisión: Procedente
- Tokens: 2458 in / 3886 out
- Latencia LLM: ~38s

**Limitaciones reconocidas al cierre del hito**:
- LangGraph (`backend/agents/legal_graph.py`) sigue como skeleton; queda pendiente la migración a Claude (en este mismo plan de limpieza se aborda).
- HITL real en backend sigue pendiente (frontend lo simula con `setTimeout`).
- Reranking no implementado.
- Golden set con casos reales y métricas comparativas long-context vs RAG-sobre-caso pendiente.
- VoyageAI y Cohere declarados en requirements pero no usados en pipeline activo.

---

## Cambios estructurales del repositorio (2026-04-26)

Como parte del Hito 4 se realizó una limpieza estructural documentada en `/home/pcantos/.claude/plans/necesito-limpiar-esta-carpeta-calm-waterfall.md`:

- Documentación stale eliminada (`arreglos.md`, `plantilla.md`, `contexto-tecnico.md`).
- Demos obsoletos eliminados (`demo_rag.py`, `demo_rag_mvp.py`, `test_keys.py`).
- PDFs renombrados con nombres semánticos y movidos a `/test_data/`.
- Scripts utilitarios consolidados en `/scripts/`.
- Documentación académica histórica archivada en `/docs/`.
- `README.md` y `ARCHITECTURE.md` creados como entry points para nuevos lectores.

---

## Próximos pasos académicos (post-Hito 4)

1. **Defensa de tesis** — material principal: ARCHITECTURE.md, AUDITORIA_TECNICA.md, golden set evaluado. Argumento académico fuerte: arquitectura híbrida (long-context para caso + RAG para corpus) basada en evidencia empírica, no en modas.
2. **Activación de LangGraph** — convertir el skeleton migrado en orquestación productiva con HITL real.
3. **Golden set ampliado** — al menos 5–10 casos reales por módulo con etiquetado manual del outcome esperado.
4. **Métricas comparativas** — ejecutar el pipeline en modo long-context (actual) vs modo RAG-sobre-caso (legacy) sobre el mismo golden set para cuantificar el impacto del cambio arquitectónico.
