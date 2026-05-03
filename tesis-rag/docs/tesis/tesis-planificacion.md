# TESIS PAULO CANTOS

## Fase 1 — Ingesta y preparación

**Consta de**

1. Subida del PDF (validar tipo/tamaño).
2. Extracción estructurada (texto + orden + elementos cuando se pueda).
3. OCR solo si hace falta.
4. Normalización a formato interno (JSON).
5. Chunking para RAG.
6. Guardar chunks + metadata mínima.

herramientas

- **Docling (Python)**: extracción/estructuración.
- **Docling Serve** (opcional): servicio de extracción.
- **OCR**: OCR en pipeline + **Tesseract** (fallback local, opcional).
- **Unstructured (Python)**: partitioning/chunking.

---

## Fase 2 — Embeddings + Vector DB

**Consta de**

1. Definir esquema de chunk + metadata.
2. Generar embeddings (A/B/C).
3. Insertar en vector DB (vector + texto + metadata).
4. Crear índices (ANN + filtros).
5. Query por embeddings (top-k).
6. Híbrido: vectorial + BM25.

Herramientas

- **Milvus**: vector DB + full-text/BM25 + híbrido.
- **PyMilvus**: SDK.
- **Embeddings (3 a probar)**:
    - VoyageAI **`voyage-law-2`**
    - OpenAI **`text-embedding-3-large`**
    - BAAI **`bge-m3`**

---

## Fase 3 — Recuperación de evidencia

**Consta de**

1. Detectar modo (puntual vs juicio).
2. Ejecutar búsqueda híbrida (dense + BM25).
3. Re-ranking del top-k.
4. Armar context pack (8–15 chunks + metadatos).
5. Chequeo: si falta evidencia → listar faltantes / respuesta con advertencia.

Herramientas

- **Milvus + PyMilvus**: híbrido y filtros por metadata.
- **Reranker (elige 1)**:
    - **Voyage** (rerank-2.5)
    - **Cohere** (rerank-v4.0-pro)
    - **BGE** (fallback gratis)

## Fase 4 — Orquestación + mini-agentes

**Consta de**

1. Gating: si evidencia insuficiente → no concluye.
2. Mini-agente Hechos (con fuente/página).
3. Mini-agente Checklist (probado/no probado/falta evidencia + fuente).
4. Mini-agente Decisión (solo si checklist completo).
5. (Opcional) Mini-agente Redacción (borrador con lo estructurado).

Herramientas

- **LangGraph**: workflow con estado + ramas + human-in-the-loop.
- LLM API (para cada mini-agente): OpenAI Responses API (server-side)
- **Structured Outputs (JSON Schema)**: outputs rígidos en pasos 2–5.
- **Pydantic / PydanticAI**: validación + retry.

## Fase 5 — Evaluación, métricas y pruebas (A/B y regresión)

**Consta de**

1. Golden set (preguntas + casos + criterios + fuentes esperadas).
2. Correr Fase 1→4 con variantes.
3. Medir métricas (faithfulness, citas, abstención, precision/recall@k, % schema ok).
4. Tests de regresión (si empeora, falla).
5. Elegir stack ganador.

Herramientas

- **Ragas**: métricas RAG.
- **OpenEvals**: reglas como tests.
- **Opik o Langfuse**: tracing/observabilidad + A/B.

DOCUMENTACIÓN

Docling (Python) — Documentación:
https://docling-project.github.io/docling/

Docling (Python) — Repositorio:
https://github.com/docling-project/docling

Docling Serve (API) — Repositorio:
https://github.com/docling-project/docling-serve

Docling Serve (PyPI):
https://pypi.org/project/docling-serve/

Unstructured (Python) — Documentación (Partitioning):
https://docs.unstructured.io/open-source/core-functionality/partitioning

Unstructured (Python) — Documentación (Chunking):
https://docs.unstructured.io/open-source/core-functionality/chunking

Unstructured (Python) — Repositorio:
https://github.com/Unstructured-IO/unstructured

Tesseract OCR — Documentación:
https://tesseract-ocr.github.io/

Tesseract OCR — Repositorio:
https://github.com/tesseract-ocr/tesseract

Milvus — Documentación (Home):
https://milvus.io/docs

Milvus — Documentación (Full Text Search / BM25):
https://milvus.io/docs/full-text-search.md

Milvus — Documentación (Hybrid Search):
https://milvus.io/docs/multi-vector-search.md

Milvus — Repositorio:
https://github.com/milvus-io/milvus

PyMilvus (SDK) — Repositorio:
https://github.com/milvus-io/pymilvus

OpenAI embeddings (text-embedding-3-large) — Docs del modelo:
https://platform.openai.com/docs/models/text-embedding-3-large

VoyageAI (voyage-law-2) — Docs (portal):
https://docs.voyageai.com/

BAAI bge-m3 — Model card (Hugging Face):
https://huggingface.co/BAAI/bge-m3

Milvus (búsqueda híbrida) — Documentación:
https://milvus.io/docs/multi-vector-search.md

Milvus (BM25 / full-text) — Documentación:
https://milvus.io/docs/full-text-search.md

VoyageAI Rerank (rerank-2.5) — Docs (portal):
https://docs.voyageai.com/

Cohere Rerank (rerank-v4.0-pro) — Docs:
https://docs.cohere.com/

BGE Reranker (fallback) — Model cards (Hugging Face, BAAI):
https://huggingface.co/BAAI/bge-reranker-v2-m3

LangGraph — Docs (Human-in-the-loop / Interrupts):
https://docs.langchain.com/oss/python/langgraph/interrupts

OpenAI Responses API — API reference:
https://platform.openai.com/docs/api-reference/responses

OpenAI Structured Outputs (JSON Schema) — Guía:
https://platform.openai.com/docs/guides/structured-outputs

JSON Schema (estándar):
https://json-schema.org/

Pydantic — Documentación:
https://docs.pydantic.dev/

PydanticAI — Documentación:
https://ai.pydantic.dev/

Ragas — Documentación:
https://docs.ragas.io/

OpenEvals — Repositorio:
https://github.com/langchain-ai/openevals

Langfuse — Documentación:
https://langfuse.com/docs

Langfuse — API reference:
https://api.reference.langfuse.com/

Opik (Comet) — Documentación:
https://www.comet.com/docs/opik

Opik (Comet) — Repositorio:
https://github.com/comet-ml/opik
