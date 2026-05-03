# Auditoría Técnica — Sistema RAG/HITL LegalTech
**Fecha:** 2026-03-23
**Auditor:** Claude (Opus 4.6) — rol: Auditor Senior Arquitectura + ML/RAG + LegalTech
**Repo auditado:** `/home/pcantos/tesis-rag`
**Commit base:** sin commits (archivos untracked en branch `master`)

---

## 1. MAPA AS-IS (Arquitectura real desplegada)

### 1.1 Diagrama textual de componentes

```
                         ┌─────────────────────────────────────────────────────┐
                         │              Docker Compose (legal-net)             │
                         │                                                     │
  Usuario               │  ┌──────────┐    SSE/REST     ┌──────────────────┐  │
  (Browser)  ──:18006──►│  │ Frontend │ ──────────────► │    Backend       │  │
                         │  │ Next.js  │                 │    FastAPI       │  │
                         │  │ :3000    │                 │    :8000         │  │
                         │  └──────────┘                 └────────┬─────────┘  │
                         │                                        │            │
                         │                          ┌─────────────┼──────┐     │
                         │                          │             │      │     │
                         │                   ┌──────▼──┐   ┌──────▼──┐  │     │
                         │                   │ Docling  │   │ OpenAI  │  │     │
                         │                   │+Tesseract│   │ API     │  │     │
                         │                   │ (in-proc)│   │ (cloud) │  │     │
                         │                   └─────────┘   └─────────┘  │     │
                         │                                              │     │
                         │                          ┌───────────────────┘     │
                         │                          │                         │
                         │                   ┌──────▼──────┐                  │
                         │                   │   Milvus     │                  │
                         │                   │  Standalone   │                  │
                         │                   │ :19530→:19531 │                  │
                         │                   └──┬────────┬──┘                  │
                         │                      │        │                     │
                         │               ┌──────▼──┐ ┌───▼─────┐              │
                         │               │  Etcd    │ │  MinIO  │              │
                         │               │  :2379   │ │ :9000   │              │
                         │               │ (intern) │ │→:19002  │              │
                         │               └──────────┘ │ :9001   │              │
                         │                            │→:19003  │              │
                         │                            └─────────┘              │
                         └─────────────────────────────────────────────────────┘
```

### 1.2 Servicios, puertos y volúmenes

| Servicio | Imagen | Puerto externo→interno | Volumen | Healthcheck |
|---|---|---|---|---|
| `legal-etcd` | `quay.io/coreos/etcd:v3.5.18` | ninguno (interno) | `./volumes/etcd:/etcd` | **NO** |
| `legal-minio` | `minio/minio:RELEASE.2023-03-20` | `19002→9000`, `19003→9001` | `./volumes/minio:/minio_data` | **NO** |
| `legal-standalone` (Milvus) | `milvusdb/milvus:v2.4.23` | `19531→19530`, `9092→9091` | `./volumes/milvus:/var/lib/milvus` | **NO** |
| `legal-backend` | Build `backend/Dockerfile` | `18005→8000` | ninguno | **NO** |
| `legal-frontend` | Build `frontend/Dockerfile` | `18006→3000` | ninguno | **NO** |

**Hallazgo critico:** El `docker-compose.yml` NO tiene `healthcheck` en ningún servicio. El `depends_on` solo garantiza orden de arranque, no readiness. El contexto-tecnico.md dice "depends_on + healthcheck" pero los healthchecks **no existen** en el compose real. Backend puede arrancar antes de que Milvus esté listo → errores de conexión intermitentes.

### 1.3 Variables de entorno

| Variable | Fuente | Uso real |
|---|---|---|
| `OPENAI_API_KEY` | `.env` (env_file) | LLM en `main.py:276` (GPT-5.2) |
| `VOYAGE_API_KEY` | `.env` | **DECLARADA pero NO usada en ningún archivo .py** |
| `COHERE_API_KEY` | `.env` | **DECLARADA pero NO usada en ningún archivo .py** |
| `MILVUS_URI` | `.env` (default `http://standalone:19530`) | Conexión a Milvus en `main.py:25` |
| `NEXT_PUBLIC_API_URL` | hardcoded en compose | Frontend la **ignora** — usa `window.location.hostname:18005` |
| `PYTHONUNBUFFERED=1` | compose | Logs sin buffer |

**Hallazgo:** `VOYAGE_API_KEY` y `COHERE_API_KEY` están en `.env.example` y `requirements.txt` pero **nunca se importan ni usan** en el código. El embedding real es `all-MiniLM-L6-v2` (384 dim, inglés), NO `voyage-law-2`.

### 1.4 Mapa de componentes por ubicación en código

| Componente | Archivo | Líneas clave | Estado |
|---|---|---|---|
| **Docling + OCR** | `backend/main.py` | L52-75 (sandbox), L210-233 (pipeline) | IMPLEMENTADO — Docling + TesseractCliOcrOptions + HierarchicalChunker |
| **Chunking** | `backend/main.py` | L230-232 | IMPLEMENTADO — `HierarchicalChunker` de Docling (no por tamaño fijo) |
| **Embeddings** | `backend/main.py` | L245-261 | IMPLEMENTADO — `all-MiniLM-L6-v2` (SentenceTransformers). **NO Voyage** |
| **Upsert a Milvus** | `backend/main.py` | L248-265 | IMPLEMENTADO — `MilvusClient.upsert()`, colección `documentos_reales`, dim automático, metric IP |
| **Query a Milvus** | `backend/main.py` | L106-133 (sandbox) | IMPLEMENTADO — dense search con `all-MiniLM-L6-v2` |
| **BM25 / Sparse** | — | — | **NO IMPLEMENTADO. No existe código BM25 en todo el repo** |
| **Reranking** | — | — | **NO IMPLEMENTADO. `rerank_used` siempre es `False` en runtime** |
| **LLM (structured output)** | `backend/main.py` | L272-306 | IMPLEMENTADO — OpenAI `gpt-5.2`, `response_format=LLMExtraction` |
| **Gating (motor reglas)** | `backend/core/gating.py` | L7-63 | IMPLEMENTADO — 4 reglas (G1-G4) |
| **Gating (Pydantic validator)** | `backend/contracts/schemas.py` | L54-80 | IMPLEMENTADO — `model_validator` en AnalysisOutput |
| **SSE streaming** | `backend/main.py` | L190-354 | IMPLEMENTADO — `sse-starlette` con 4 etapas |
| **LangGraph (grafo agéntico)** | `backend/agents/legal_graph.py` | L1-138 | **EXISTE pero NO SE USA.** `main.py` no lo importa |
| **HITL chat** | `frontend/src/app/juez/page.tsx` | L110-133 | **SIMULADO** — `setTimeout` con respuesta fija |
| **Sandboxes** | `frontend/src/app/sandbox/` | 3 archivos | IMPLEMENTADO — Docling, Milvus, Gating aislados |

---

## 2. FLUJO RUNTIME PASO A PASO

### Flujo real (lo que ejecuta el código, no lo que dice la documentación)

```
PASO 1: UPLOAD
  Usuario → Frontend (page.tsx:49-73)
    → POST /analyze/{clientId} con FormData
    → Backend (main.py:178-188) guarda PDF en outputs/temp_{clientId}_{filename}
    → Retorna {"status": "Ready"}

PASO 2: SSE STREAM
  Frontend abre EventSource → GET /stream/{clientId}
  Backend (main.py:190-354) inicia generador asíncrono:

  PASO 2.1: INGESTA (main.py:207-235)
    → Importa Docling (DocumentConverter + PdfFormatOption)
    → pipeline_options.do_ocr = True (siempre, no hay detección scan vs digital)
    → pipeline_options.ocr_options = TesseractCliOcrOptions()
    → pipeline_options.do_table_structure = True
    → converter.convert(file_path) en thread separado
    → HierarchicalChunker().chunk(document) → lista de chunks
    → export_to_markdown() → texto completo
    → SSE event: {"stage": "INGESTA", ...}

  PASO 2.2: EMBEDDINGS + MILVUS (main.py:239-267)
    → SentenceTransformer("all-MiniLM-L6-v2") ← NO Voyage
    → Colección "documentos_reales" (creada si no existe, dim=384, IP)
    → Para cada chunk: encode → vector
    → upsert a Milvus (id=índice secuencial, vector, text)
    → SSE event: {"stage": "RETRIEVAL", ...}
    ⚠ NO HAY QUERY/RETRIEVAL REAL AQUÍ — solo indexación
    ⚠ NO se guardan metadatos (page, section, doc_id) en Milvus

  PASO 2.3: LLM STRUCTURED OUTPUT (main.py:270-307)
    → AsyncOpenAI(api_key=OPENAI_API_KEY)
    → model="gpt-5.2"
    → System prompt con reglas de trazabilidad
    → User message: markdown_text[:400000] (Docling export completo, truncado)
    → response_format=LLMExtraction (module_detected, facts, checklist)
    → SSE event: {"stage": "AGENTES", ...}
    ⚠ EL LLM RECIBE EL MARKDOWN COMPLETO, NO CHUNKS RECUPERADOS
    ⚠ NO HAY RAG REAL — no se hace query → retrieval → context pack
    ⚠ El LLM genera Citation.chunk_id y Citation.page_start pero son INVENTADOS
       (el LLM no tiene acceso a los IDs reales de Milvus)

  PASO 2.4: GATING (main.py:310-342)
    → checklist_dicts = items del LLM
    → evaluate_gating(checklist_dicts, [0.99]) ← SCORE HARDCODED
    → Si allow: Decision(outcome="Procedente", ...)
    → Si !allow: Abstain(reason=..., missing=...)
    → Construye AnalysisOutput y valida con Pydantic
    → SSE event: {"stage": "GATING", ...}
    → SSE final_result: JSON completo
    ⚠ Score de retrieval es siempre [0.99] — G4 nunca falla por score

  PASO 3: FRONTEND RENDER (page.tsx:238-327)
    → Muestra module_detected, checklist con status/citas, decisión o abstención
    → Metadata: models, timestamp, context_pack_id

  PASO 4: CLEANUP
    → Elimina archivo temporal (main.py:352)
```

### Lo que NO ocurre (pero la UI/docs sugieren que sí):

| Lo que dice la UI/docs | Realidad en código |
|---|---|
| "Milvus + VoyageAI" (nodo pipeline frontend) | Embeddings son `all-MiniLM-L6-v2`, no Voyage |
| "Hybrid Search (Dense+BM25)" (nodo pipeline frontend) | Solo dense, BM25 no existe |
| "LangGraph Agentes" (nodo pipeline frontend) | `legal_graph.py` existe pero `main.py` no lo importa ni usa |
| "HITL — chat con agente" (juez/page.tsx) | setTimeout simulado, no conecta a backend |
| "Retrieval" como etapa SSE | Solo indexa chunks, no recupera contra una query |
| `rerank_used: true` en examples JSON | Hardcoded `False` en runtime real |
| Scores de retrieval en gating | Siempre `[0.99]` hardcoded |

---

## 3. BRECHAS CON LA VIDA REAL (priorizadas)

### PRIORIDAD CRITICA

**B1. No hay RAG real — el LLM recibe el documento completo, no evidencia recuperada.**

`main.py:294` pasa `markdown_text[:400000]` al LLM. Nunca se hace: query → Milvus search → top-K → context pack → LLM. Milvus se usa para indexar pero nunca para recuperar en el pipeline principal. Esto invalida la tesis de "RAG" porque el sistema es un LLM con contexto largo, no retrieval-augmented generation.

**Impacto:** El argumento central de la tesis (RAG con trazabilidad) no se sostiene con la implementación actual.

**B2. Citations son fabricadas por el LLM, no trazables a chunks reales.**

El LLM genera `Citation.chunk_id` y `Citation.page_start` como texto libre en su output estructurado. Estos IDs no corresponden a chunks reales indexados en Milvus (que tienen IDs numéricos secuenciales 0,1,2...). No hay validación de que la cita exista en la base.

**Impacto:** La "trazabilidad" es nominal. Un auditor podría verificar que el `chunk_id` devuelto no existe en Milvus.

**B3. HITL es simulado — no hay conexión real al grafo agéntico.**

`frontend/src/app/juez/page.tsx:116-133` usa `setTimeout` para simular respuestas. El `legal_graph.py` con LangGraph existe pero no se invoca desde ningún endpoint. El chat "reanuda" el análisis con datos falsos hardcoded.

**Impacto:** El "Human-in-the-Loop" mostrado en la UI no es funcional.

### PRIORIDAD ALTA

**B4. Evidencia oral/audiencias no contemplada en el modelo.**

El `ChecklistItem.status` solo tiene 3 estados: `cumple | no_cumple | falta_evidencia`. Cuando un requisito depende de una audiencia oral (grabación no disponible), el sistema marca `falta_evidencia` y el gating bloquea toda decisión. En la práctica judicial ecuatoriana, muchas pruebas se producen en audiencia (COGEP art. 79+). El sistema asume incorrectamente que toda evidencia es documental y subible.

**B5. No hay detección de firmas — ni digitales ni manuscritas.**

OCR (Tesseract) puede transcribir texto alrededor de una firma, pero no detecta su presencia. No hay código que:
- Inspeccione objetos/annotations PDF para firma digital (pkcs7/CMS)
- Use CV para detectar trazos de firma manuscrita
El LLM "adivina" si hay firma basándose en texto OCR, lo cual es poco confiable.

**B6. Embeddings en inglés para documentos en español.**

`all-MiniLM-L6-v2` fue entrenado primariamente en inglés. Para documentos jurídicos en español, la calidad semántica de los embeddings es subóptima. `voyage-law-2` está en requirements pero no se usa.

### PRIORIDAD MEDIA

**B7. Metadata de chunks no se guarda en Milvus.**

`main.py:263` solo guarda `{id, vector, text}`. No guarda `page`, `section`, `doc_id`, `doc_type`. El schema de `corpus_policy.md` define 7 campos de metadata obligatorios, pero ninguno se persiste. Esto impide filtrado por metadata en búsquedas.

**B8. Colección Milvus se sobrescribe en cada run.**

`main.py:254-265` hace upsert con IDs secuenciales (0,1,2...) a la misma colección `documentos_reales`. Cada nuevo documento sobrescribe los chunks anteriores porque los IDs colisionan.

**B9. Healthchecks ausentes en Docker Compose.**

El compose declara `depends_on` sin condiciones de health. Milvus puede tardar 30-60s en inicializar. Backend puede fallar al conectarse si Milvus no está listo.

**B10. Score de retrieval hardcoded — G4 es decorativo.**

`main.py:315` pasa `[0.99]` como scores. La regla G4 (confianza de recuperación) nunca puede fallar. El gating tiene 4 reglas pero solo G1, G2, G3 operan con datos reales.

---

## 4. REDISENO MINIMO

### 4.1 Hacer RAG real (cerrar B1 + B2 + B10)

Cambio concreto en `main.py` — reemplazar el paso 2.3 actual:

```python
# ANTES (pseudo-RAG): LLM recibe markdown completo
context_text = markdown_text[:400000]

# DESPUES (RAG real): query → retrieve → context pack → LLM
# 1. Definir query(s) a partir del tipo detectado o pregunta del usuario
queries = generate_queries(markdown_text[:2000])  # extraer preguntas del encabezado

# 2. Retrieve real desde Milvus
retrieved_chunks = []
for q in queries:
    qvec = model.encode([q], normalize_embeddings=True)[0].tolist()
    results = client.search(
        collection_name=collection,
        data=[qvec],
        limit=10,
        output_fields=["text"]
    )
    retrieved_chunks.extend(results[0])

# 3. Deduplicar y armar context pack con scores reales
context_pack, retrieval_scores = build_context_pack(retrieved_chunks)

# 4. Pasar SOLO el context pack al LLM (no el documento completo)
context_text = "\n---\n".join([f"[chunk_{c['id']}] {c['entity']['text']}" for c in context_pack])

# 5. Usar scores reales en gating
allow, reasons = evaluate_gating(checklist_dicts, retrieval_scores)
```

**Esfuerzo:** ~50 líneas de cambio en `main.py`. No requiere nuevas dependencias.

### 4.2 Estados de evidencia extendidos (cerrar B4)

Agregar estados al schema para reflejar la realidad judicial:

```python
# backend/contracts/schemas.py — cambio en ChecklistItem
class ChecklistItem(BaseModel):
    status: Literal[
        "cumple",              # evidencia documental confirma
        "no_cumple",           # evidencia documental contradice
        "falta_evidencia",     # no se encontro en documentos subidos
        "evidencia_oral",      # la prueba esta en audiencia/grabacion (no disponible)
        "requiere_peritaje",   # necesita evaluacion tecnica externa
    ] = Field(...)

    evidence_source: Literal[
        "documental",          # del PDF subido
        "oral_referenciada",   # mencionada en el expediente pero es audiencia
        "no_determinable",     # no se puede establecer la fuente
    ] = Field(default="documental")
```

### 4.3 Gating degradado (no binario)

Cambiar `evaluate_gating` para que retorne niveles, no solo bool:

```python
# backend/core/gating.py — nuevo retorno
class GatingResult:
    level: Literal["FULL", "PARTIAL", "ABSTAIN"]
    # FULL: todo OK, emitir decisión
    # PARTIAL: hay conclusiones posibles pero con gaps documentados
    # ABSTAIN: insuficiente para cualquier conclusión

    conclusions_possible: List[str]   # qué SÍ se puede afirmar
    gaps: List[str]                   # qué NO se puede concluir y por qué
    missing_sources: List[str]        # qué fuentes faltan (audiencia, peritaje, etc.)
    confidence: float                 # 0-1
```

Adaptar el `model_validator` de `AnalysisOutput` para aceptar decisiones parciales:

```python
# Si level == "PARTIAL":
#   decision.outcome = "Parcialmente procedente"
#   decision.caveats = ["Falta verificar firma en audiencia", ...]
#   abstain = None (no se abstiene totalmente)
```

### 4.4 Estrategia de transcripción futura (sin implementar ahora)

Para incorporar audiencias orales en el futuro:

```
1. Nuevo doc_type en metadata: "transcripcion_audiencia"
2. Pipeline de ingesta paralelo:
   Audio (mp3/wav) → Whisper (local o API) → texto timestamped
   → chunking por intervención (juez/actor/demandado)
   → metadata: speaker, timestamp_start, timestamp_end, audiencia_id
3. Indexar en la MISMA colección Milvus con doc_type filtrable
4. El LLM recibe chunks de transcripción y documentales mezclados
5. Citations incluyen: doc_type="transcripcion_audiencia", timestamp
```

Por ahora, el sistema solo necesita **reconocer** que esa evidencia existe pero no está disponible (status `evidencia_oral`), en lugar de bloquear.

---

## 5. FIRMAS Y OCR

### 5.1 Son DOS problemas distintos

```
PROBLEMA A: "OCR no lee bien el documento"
  → Solución: mejor OCR (o complementar Tesseract)
  → Scope: calidad de texto extraído

PROBLEMA B: "No se detecta si hay firma"
  → Solución: detección de firma (NO es OCR)
  → Scope: presencia/ausencia de firma en el documento
```

### 5.2 Firma digital (metadata/objetos PDF)

Las firmas digitales en PDF están en objetos `/Sig` con datos PKCS#7/CMS. Se pueden detectar sin OCR:

```python
# Detección con PyMuPDF (ya en requirements)
import fitz

def detect_digital_signatures(pdf_path: str) -> list:
    doc = fitz.open(pdf_path)
    signatures = []
    for page_num in range(doc.page_count):
        page = doc.load_page(page_num)
        # Buscar widgets tipo firma
        for widget in page.widgets() or []:
            if widget.field_type == fitz.PDF_WIDGET_TYPE_SIGNATURE:
                signatures.append({
                    "page": page_num + 1,
                    "field_name": widget.field_name,
                    "has_value": widget.field_value is not None,
                    # field_value contiene el blob PKCS#7 si está firmado
                })
    return signatures
```

**Validación criptográfica** (verificar que la firma sea válida, no solo que existe):
- Requiere extraer el certificado X.509 y verificar la cadena de confianza
- Librería: `pyhanko` (Python, especializada en firmas PDF)
- Para la tesis: detectar presencia es suficiente; validar es scope adicional

### 5.3 Firma manuscrita (detección visual)

Tesseract **no puede** detectar firmas manuscritas — son garabatos, no texto.

Opciones:

| Approach | Herramienta | Complejidad | Precisión estimada |
|---|---|---|---|
| Heurístico simple | PyMuPDF: buscar regiones con tinta/imagen sin texto OCR asociado | Baja | ~60% |
| Modelo pre-entrenado | `yolov8` fine-tuned en firmas (datasets públicos disponibles) | Media | ~85% |
| Servicio cloud | Azure Form Recognizer / Google Document AI | Baja (API) | ~90% |

**Recomendación para la tesis:** Heurístico simple + fallback a "no determinable":

```python
def detect_handwritten_signature_heuristic(pdf_path: str) -> list:
    """
    Heuristica: buscar imagenes en la ultima pagina o
    regiones con baja densidad de texto OCR pero presencia de trazos.
    """
    doc = fitz.open(pdf_path)
    last_page = doc.load_page(doc.page_count - 1)
    images = last_page.get_images()
    # Si hay imagenes en el ultimo tercio de la pagina, posible firma
    # Complementar con: texto "Firma" o "Fdo" cerca de la imagen
    ...
```

### 5.4 "DeepCig" — clarificación

No existe una herramienta OCR llamada "DeepCig" en el ecosistema conocido. Probablemente se refiere a una de estas:

| Nombre real probable | Qué es |
|---|---|
| **Doctr** (docTR) | OCR deep-learning de Mindee. Mejor que Tesseract en docs difíciles |
| **PaddleOCR** | OCR deep-learning de Baidu. Muy bueno en multi-idioma |
| **EasyOCR** | OCR con PyTorch. Soporta español |
| **Surya** | OCR moderno, buena calidad en layouts complejos |

### 5.5 Cambiar OCR: cuándo sí ayuda y cuándo no

| Problema | Cambiar OCR ayuda? | Por qué |
|---|---|---|
| Texto borroso/escaneado mal | SI | Modelos DL (docTR, PaddleOCR) superan a Tesseract en baja calidad |
| Tablas mal reconstruidas | PARCIAL | Docling ya maneja tablas; el OCR subyacente importa menos |
| Detectar firma manuscrita | NO | Ningún OCR detecta firmas — es un problema de CV/detección de objetos |
| Detectar firma digital | NO | Es metadata PDF, no requiere OCR |
| Texto en español jurídico | SI | `voyage-law-2` + OCR con buen soporte español mejora vs `all-MiniLM` + Tesseract |

### 5.6 Test comparativo mínimo (reproducible)

```
1. Seleccionar 5-10 PDFs judiciales reales (variedad: digital, escaneado, con firma, sin firma)
2. Procesar cada uno con:
   a) Tesseract (actual)
   b) docTR o PaddleOCR
3. Medir:
   - CER (Character Error Rate) vs ground truth transcrito a mano
   - Detección de firma: manual ground truth (tiene/no tiene) vs heurístico
   - Tiempo de procesamiento
4. Tabla comparativa en el capítulo de evaluación
```

---

## 6. PLAN DE CIERRE EN 7 DIAS

### Dia 1 — Hacer RAG real (PRIORIDAD CRITICA)

**Alta prioridad:**
- [ ] Implementar retrieve real en `main.py`: query → Milvus search → top-K → deduplicar → context pack
- [ ] Pasar SOLO context pack al LLM (no el markdown completo)
- [ ] Usar scores reales de Milvus en `evaluate_gating()` (eliminar `[0.99]`)
- [ ] Guardar metadata en chunks de Milvus (page, section_path como mínimo)
- [ ] Generar `chunk_id` estable (hash de texto) en lugar de índice secuencial

**Resultado:** El pipeline es RAG real. La tesis se sostiene.

### Dia 2 — Cerrar trazabilidad de citas (PRIORIDAD CRITICA)

**Alta prioridad:**
- [ ] El LLM debe referenciar chunks por ID real (los que recibe en el context pack)
- [ ] Implementar `validate_citations()`: verificar que cada `chunk_id` en el output existe en los chunks recuperados
- [ ] Si una cita no matchea un chunk real, marcarla como `citation_verified: false`
- [ ] Agregar esta validación antes del gating (nuevo gate: G5 - validación de citas)

**Resultado:** Las citas son verificables contra la base.

### Dia 3 — Estados de evidencia + gating degradado (PRIORIDAD ALTA)

**Alta prioridad:**
- [ ] Agregar `evidencia_oral` y `requiere_peritaje` como estados en `ChecklistItem.status`
- [ ] Agregar campo `evidence_source` a `ChecklistItem`
- [ ] Modificar `evaluate_gating()` para retornar nivel (FULL/PARTIAL/ABSTAIN) en vez de bool
- [ ] Adaptar `model_validator` en `AnalysisOutput` para aceptar decisiones parciales
- [ ] Actualizar tests en `test_gating.py` y `test_schemas_gating.py`

**Resultado:** El sistema no se paraliza cuando falta evidencia documental.

### Dia 4 — Detección de firmas + healthchecks (PRIORIDAD ALTA)

**Alta prioridad:**
- [ ] Implementar `detect_digital_signatures()` con PyMuPDF (ya en deps)
- [ ] Implementar heurístico de firma manuscrita (imágenes en última página + texto "Firma"/"Fdo")
- [ ] Integrar detección de firma como paso pre-LLM: resultado va como metadata al LLM
- [ ] Agregar healthchecks al `docker-compose.yml` para Etcd, MinIO, Milvus

**Media prioridad:**
- [ ] Arreglar `NEXT_PUBLIC_API_URL` para que el frontend lo use (o documentar el workaround)

### Dia 5 — Golden set + evaluación mínima (PRIORIDAD ALTA)

**Alta prioridad:**
- [ ] Crear golden set: 15-20 preguntas/casos con ground truth manual:
  - 5 casos con evidencia completa (esperado: decisión)
  - 5 casos con evidencia parcial (esperado: parcial o abstención)
  - 3 casos con evidencia oral referenciada (esperado: evidencia_oral)
  - 2 casos con firma (esperado: detección correcta)
  - 2-3 casos trampa/injection (esperado: abstención + unknown)
- [ ] Script `eval_golden.py` que corra cada caso y mida:
  - % JSON válido (Pydantic no falla)
  - % citas verificadas contra chunks reales
  - % abstenciones correctas
  - % detección de módulo correcta
  - Recall@K (chunks relevantes en top-K)

### Dia 6 — Ablation study mínimo (PRIORIDAD MEDIA)

**Media prioridad:**
- [ ] Correr golden set en 3 configuraciones:
  1. Sin gating (acepta todo lo que el LLM dice)
  2. Con gating actual (binario)
  3. Con gating degradado (FULL/PARTIAL/ABSTAIN)
- [ ] Medir diferencia en % alucinaciones y % citas válidas
- [ ] (Opcional) Dense-only vs Dense+keyword-filter si hay tiempo
- [ ] Documentar resultados en tabla para el capítulo de evaluación

### Dia 7 — Empaquetado + documentación (PRIORIDAD ALTA)

**Alta prioridad:**
- [ ] Actualizar `contexto-tecnico.md` con la realidad post-arreglos
- [ ] README con instrucciones de reproducción (docker compose up, .env, golden set)
- [ ] Verificar que `docker compose up` funciona end-to-end sin intervención manual
- [ ] Exportar 3 outputs de ejemplo:
  1. Caso con decisión completa (procedente)
  2. Caso con abstención parcial (evidencia oral faltante)
  3. Caso con rechazo (injection o documento no legal)
- [ ] Commit limpio al repo

---

## RESUMEN EJECUTIVO

### Estado real vs percepcion

| Aspecto | Lo que dice la doc/UI | Lo que existe en código |
|---|---|---|
| RAG | Si | **NO** — LLM recibe doc completo, no chunks recuperados |
| Embeddings Voyage | Si | **NO** — usa all-MiniLM-L6-v2 (inglés) |
| BM25 / Hybrid | Si | **NO** — no hay código BM25 |
| Reranking | Si | **NO** — `rerank_used=False` siempre |
| LangGraph agentes | Si | **NO** — archivo existe, no se importa |
| HITL real | Si | **NO** — setTimeout simulado en frontend |
| Healthchecks | Si | **NO** — no hay healthchecks en compose |
| Gating G4 (scores) | Si | **DECORATIVO** — score hardcoded 0.99 |
| Docling + OCR | Si | **SI** — funciona correctamente |
| Chunking jerárquico | Si | **SI** — HierarchicalChunker real |
| Pydantic validation | Si | **SI** — model_validator funciona |
| Gating G1-G3 | Si | **SI** — operan con datos reales |
| SSE streaming | Si | **SI** — 4 etapas en tiempo real |
| Sandboxes aislados | Si | **SI** — 3 sandboxes funcionales |
| Tests unitarios | Si | **SI** — gating + schemas con pytest |

### Las 3 acciones que mas impacto tienen (por orden):

1. **Hacer RAG real** (Dia 1): query → retrieve → context pack → LLM. Sin esto, la tesis no es sobre RAG.
2. **Validar citas contra chunks reales** (Dia 2): Sin esto, la "trazabilidad" es nominal.
3. **Gating degradado + estados de evidencia** (Dia 3): Sin esto, el sistema es irrealista para el dominio judicial.

Los días 4-7 son para firmas, evaluación y documentación — importantes para la defensa, pero los 3 primeros días son los que convierten el prototipo de "demo" a "sistema defendible".
