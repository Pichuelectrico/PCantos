# Arquitectura del sistema

Documento técnico vivo. Estado al 2026-04-27. Para hitos cronológicos ver [TIMELINE.md](./TIMELINE.md), para entry point operativo ver [README.md](./README.md).

---

## 1. Visión general

El sistema asiste a profesionales jurídicos (abogados, jueces) en el análisis estructurado de expedientes civiles ecuatorianos. Detecta el módulo (pagaré, prescripción, arrendamiento), extrae hechos comprobables, evalúa un checklist de requisitos legales contra evidencia citada, y emite una decisión o una abstención justificada según un sistema neurosimbólico de cinco gates con umbrales dinámicos.

Toda afirmación generada por el modelo de lenguaje pasa por validación de citas en tres ejes (`chunk_id` + cita textual + página de origen) antes de ser incorporada al output. El sistema se rehúsa a emitir decisiones cuando los umbrales de cobertura, citación o verificación no se satisfacen.

---

## 2. Pipeline actual (post 2026-04-26)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                              INGESTA OCR                                      │
│   PDF/MD ─► PaddleOCR PP-OCRv4 (default) ─► chunks con chunk_id estables     │
│                          ▲                                                    │
│                          └─ fallback Tesseract si Paddle falla               │
└──────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                  PROCESAMIENTO DUAL (decisión arquitectónica clave)           │
│                                                                               │
│   ┌─────────────────────────┐         ┌──────────────────────────────────┐  │
│   │ CASO (long-context)     │         │ CORPUS REFERENCIA (RAG híbrido)  │  │
│   │ build_case_pack()       │         │ Milvus dense + BM25 local + RRF  │  │
│   │ documento completo      │         │ retrieve_legal_references()      │  │
│   │ con chunk_id, page      │         │ módulo-aware                     │  │
│   └─────────────────────────┘         └──────────────────────────────────┘  │
│                  │                                      │                    │
│                  └──────────────────┬──────────────────┘                    │
│                                     ▼                                        │
│              format_context_for_llm + format_references_for_llm              │
└──────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                       LLM (Anthropic Claude Sonnet 4.6)                       │
│                                                                               │
│   core.llm_client.extract_structured()                                        │
│      schema Pydantic ──► JSON Schema ──► tool use forzado                    │
│      output siempre parseable y validado contra LLMExtraction                │
└──────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                  VALIDACIÓN DE CITAS (3 ejes) + AUTO-REPAIR                   │
│   chunk_id válido? + quote textual exacta? + page_start coincide?            │
│   si quote truncada → busca prefijo más largo verificable en chunk           │
└──────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│            GATING NEUROSIMBÓLICO (G1..G5) con umbrales dinámicos              │
│                                                                               │
│   G1  cobertura crítica       (binario)                                       │
│   G2  exigencia de citación   (binario)                                       │
│   G3  cobertura mínima total  (umbral dinámico por módulo)                    │
│   G4  confianza retrieval     (umbral dinámico por densidad técnica)          │
│   G5  verificación de citas   (umbral dinámico por volumen de citas)          │
└──────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                              SALIDA AnalysisOutput                            │
│           Decision (con citas) ──── XOR ──── Abstain (con razones)            │
│           + facts, checklist, evidence_case, legal_references, meta          │
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Decisiones arquitectónicas clave

### 3.1 El expediente del caso NO se vectoriza (long-context)

**Decisión**: el documento del caso, una vez extraído por OCR, se entrega íntegro a la ventana de contexto del LLM, conservando los `chunk_id` estables del extractor pero sin pasar por Milvus.

**Justificación**:
- El expediente individual es **idiosincrático y único**: no se reutiliza entre casos, por lo que la inversión de vectorizarlo no se amortiza.
- La fragmentación y recuperación selectiva del contenido del caso **rompía el flujo narrativo** y la coherencia argumentativa de las demandas.
- Claude Sonnet 4.6 ofrece **1M tokens de contexto sin recargo**, suficiente para expedientes civiles típicos (~30-100 páginas).

**Función**: `core.retrieval.build_case_pack(chunks, doc_id, filename)`.

**Tradeoff**: si el expediente excede ~500k tokens (caso extremo), la estrategia debe revisarse. Hoy se documenta como advertencia en `limitations`.

### 3.2 RAG sobre corpus jurídico de referencia

**Decisión**: el corpus de normativa, jurisprudencia y doctrina ecuatoriana se indexa en la colección Milvus `legal_reference` y se consulta mediante recuperación híbrida (densa + BM25 + RRF).

**Justificación**:
- El corpus jurídico es **reutilizable a gran escala**: una vez indexado, beneficia a todos los casos.
- La terminología legal técnica exige tanto similitud semántica (densa) como coincidencia léxica exacta (BM25).
- Reciprocal Rank Fusion (k=60) combina ambos rankings con scores comparables.

**Funciones**: `core.retrieval.retrieve_legal_references()`, `core.retrieval.LocalBM25`, `core.retrieval.reciprocal_rank_fusion()`.

### 3.3 LLM = Anthropic Claude Sonnet 4.6

**Decisión**: el modelo de lenguaje principal es Claude Sonnet 4.6, configurable vía `ANTHROPIC_MODEL`.

**Justificación**:
- Mejor adherencia a instrucciones de **citación textual literal** (impacto directo en G5).
- Ventana de contexto de 1M tokens sin recargo (habilita la estrategia long-context).
- `tool_use` nativo permite **structured output Pydantic** sin prompts de formato.

**Función**: `core.llm_client.extract_structured(schema, system_prompt, user_content)`. Devuelve una instancia validada de la schema y un dict con métricas de uso.

### 3.4 Gateo neurosimbólico con umbrales dinámicos

**Decisión**: 5 reglas (G1..G5) con umbrales que se ajustan según el contexto del análisis.

| Regla | Tipo            | Umbral base           | Ajuste dinámico                                              |
|-------|-----------------|-----------------------|--------------------------------------------------------------|
| G1    | binaria         | —                     | crítico con falta_evidencia ⇒ abstención                     |
| G2    | binaria         | —                     | cumple/no_cumple sin citas ⇒ abstención                      |
| G3    | umbral cobertura| 0.70                  | -0.05 pagaré, 0 prescripción, -0.10 arrendamiento            |
| G4    | umbral score    | 0.015 (RRF calibrado) | +0.005 si alta densidad técnica (prescripción)               |
| G5    | umbral ratio    | 0.50                  | +0.10 si total_citas > 10                                    |

**Funciones**: `core.gating.compute_dynamic_thresholds()`, `core.gating.evaluate_gating(..., use_dynamic_thresholds=True)`.

### 3.5 Validación de citas en tres ejes con auto-reparación

Cada cita generada se verifica contra el `case_pack` y `ref_pack`:
1. `chunk_id` existe en alguno de los packs.
2. `quote` aparece como subcadena del texto del chunk (con normalización: lowercase, espacios colapsados).
3. `page_start` coincide con el chunk citado.

Cuando la cita textual no matchea pero el `chunk_id` es válido, el sistema busca el prefijo más largo de la cita que sí aparece en el chunk y reescribe la cita al fragmento real. Esto reduce falsos negativos por truncamiento del LLM.

**Función**: `core.retrieval.validate_citations(checklist, facts, context_pack)`.

---

## 4. Servicios Docker

`docker-compose.yml` (raíz) levanta 5 contenedores en la red `legal-net`:

| Servicio        | Imagen                                      | Rol                                            | Puerto host  |
|-----------------|---------------------------------------------|------------------------------------------------|--------------|
| `legal-etcd`    | `quay.io/coreos/etcd:v3.5.18`               | Configuración distribuida para Milvus          | (interno)    |
| `legal-minio`   | `minio/minio:RELEASE.2023-03-20...`         | Almacenamiento S3 para Milvus                  | 19002, 19003 |
| `legal-standalone` | `milvusdb/milvus:v2.4.23`                | Base de datos vectorial                        | 19531        |
| `legal-backend` | build local `tesis-rag-backend`             | API FastAPI + pipeline                         | 18005        |
| `legal-frontend`| build local `tesis-rag-frontend`            | Next.js dashboard + sandboxes                  | 18006        |

Healthchecks definidos en `etcd`, `minio` y `standalone`. Backend depende de `standalone:condition: service_healthy`.

---

## 5. Endpoints clave

| Método | Path                          | Descripción                                                  |
|--------|-------------------------------|--------------------------------------------------------------|
| POST   | `/analyze/{client_id}`        | Sube un PDF/MD y deja el archivo listo para análisis         |
| GET    | `/stream/{client_id}`         | Stream SSE con eventos `progress` + `final_result`           |
| POST   | `/reference/ingest`           | Indexa un documento en `legal_reference`                     |
| GET    | `/reference/status`           | Estado del corpus (count, collection)                        |
| POST   | `/sandbox/docling`            | Test aislado de extracción Docling                           |
| POST   | `/sandbox/milvus`             | Test aislado de búsqueda vectorial                           |
| POST   | `/sandbox/gating`             | Test aislado de evaluación de gating                         |
| GET    | `/docs`                       | Swagger interactivo                                          |

Schemas: ver [`backend/contracts/schemas.py`](./backend/contracts/schemas.py). El output principal es `AnalysisOutput` con validador Pydantic que aplica G1 directamente en serialización.

---

## 6. Flujo multiagente LangGraph (skeleton, no activado)

`backend/agents/legal_graph.py` define un grafo de tres nodos especializados:

- **Extractor** (`node_extract_facts`): identifica módulo + hechos.
- **Auditor** (`node_auditor`): evalúa checklist contra hechos + información HITL.
- **Decisor** (`node_decision`): aplica gating con umbrales dinámicos.

Routing condicional: si el Auditor detecta requisitos críticos sin evidencia, el grafo entra en `ask_human` (interrupción HITL). El estado se persiste vía `MemorySaver`.

**Estado actual**: skeleton migrado a Claude (`extract_structured`), tests de compilación y routing pasan (`agents/tests/test_legal_graph.py`). **NO está activado** en `main.py` — el pipeline principal usa una llamada única a `extract_structured` que cubre el mismo contrato con menor latencia. Activación productiva = trabajo futuro identificado en TIMELINE.md.

---

## 7. Testing

```bash
cd backend && pytest core/tests/ contracts/tests/ agents/tests/ -v
```

| Suite                                | Casos | Cubre                                                    |
|--------------------------------------|-------|----------------------------------------------------------|
| `core/tests/test_gating.py`          | 24    | G1-G5 + umbrales dinámicos + backward compat             |
| `core/tests/test_retrieval.py`       | 22    | doc_id, chunk_id, validación de citas, RRF               |
| `contracts/tests/test_schemas_gating.py` | 4 | Pydantic + interacción con gating                        |
| `agents/tests/test_legal_graph.py`   | 5     | smoke tests del grafo (compila + routing)                |

Tests de integración (requieren backend corriendo o internet): `scripts/test_anthropic.py`, `scripts/test_claude_extraction.py`, `scripts/test_robot.py`.

---

## 8. Trabajo futuro

| # | Tema                                                       | Prioridad | Esfuerzo |
|---|------------------------------------------------------------|-----------|----------|
| 1 | Construir golden set ampliado (40 → varios cientos de casos)| alta      | semanas  |
| 2 | Activar el grafo LangGraph en producción reemplazando la llamada única | alta | 2-3 días |
| 3 | Implementar HITL real en backend (endpoint de chat + reanudación de grafo) | alta | 1 semana |
| 4 | Añadir reranking (Cohere Rerank v3) tras el RRF             | media     | 1 día    |
| 5 | Detección automática de firmas digitales y manuscritas      | media     | 2 semanas|
| 6 | Calibración fina de umbrales dinámicos sobre golden set     | media     | días     |
| 7 | Despliegue de modelo de peso abierto (Llama 3.1 70B local)  | baja      | 1 día    |
| 8 | Healthchecks docker para backend y frontend                 | baja      | 2 horas  |

---

## 9. Referencia rápida de funciones reutilizables

| Función                                          | Archivo                                  | Uso                                       |
|--------------------------------------------------|------------------------------------------|-------------------------------------------|
| `extract_structured(schema, system, user)`       | `backend/core/llm_client.py`             | Llamada async a Claude con tool use       |
| `build_case_pack(chunks, doc_id, filename)`      | `backend/core/retrieval.py`              | Case pack sin vectorización               |
| `retrieve_legal_references(client, embed_model)` | `backend/core/retrieval.py`              | Retrieval híbrido sobre corpus            |
| `validate_citations(checklist, facts, pack)`     | `backend/core/retrieval.py`              | Verificación 3-ejes + auto-repair         |
| `evaluate_gating(checklist, scores, ...)`        | `backend/core/gating.py`                 | Evaluación de las 5 reglas G1-G5          |
| `compute_dynamic_thresholds(module, ...)`        | `backend/core/gating.py`                 | Umbrales por contexto                     |
| `run_ingestion(file_path, ocr_engine)`           | `backend/core/ocr.py`                    | OCR configurable Paddle/Tesseract         |
| `legal_agent_graph`                              | `backend/agents/legal_graph.py`          | Grafo LangGraph compilado (no activado)   |
