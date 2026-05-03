# tesis-rag — LegalTech RAG+HITL para Derecho Civil ecuatoriano

Sistema asistente para análisis estructurado del razonamiento jurídico en procesos civiles ecuatorianos. Combina contexto extendido (long-context) sobre el expediente, recuperación aumentada por generación (RAG) sobre un corpus jurídico curado, gateo neurosimbólico con umbrales dinámicos, y validación de citas verificable extremo a extremo.

> **Documentos vivos**: este `README` es el entry point operativo. Para detalles técnicos del pipeline ver [ARCHITECTURE.md](./ARCHITECTURE.md). Para hitos históricos del proyecto ver [TIMELINE.md](./TIMELINE.md). Para el archivo académico (tesis, propuesta, auditoría) ver [`docs/`](./docs/).

---

## Stack

- **Backend**: FastAPI + Anthropic Claude Sonnet 4.6 (configurable) + Milvus 2.4 + PaddleOCR PP-OCRv4
- **Frontend**: Next.js 16 + React 19 + Tailwind CSS 4
- **Infraestructura**: Docker Compose (5 servicios — etcd, minio, milvus standalone, backend, frontend)
- **Lenguaje principal del backend**: Python 3.12

---

## Cómo correr

### 1. Configurar credenciales

Copiar `.env.example` a `.env` y completar:

```bash
cp .env.example .env
```

Editar `.env`:

```
ANTHROPIC_API_KEY="sk-ant-..."
ANTHROPIC_MODEL="claude-sonnet-4-6"   # opcional. valores: claude-haiku-4-5 | claude-sonnet-4-6 | claude-opus-4-7
OPENAI_API_KEY="..."                  # legacy, no se usa en pipeline activo
```

### 2. Levantar el stack

```bash
docker compose up -d --build backend
```

Esto resuelve dependencias (`etcd`, `minio`, `milvus standalone`) y construye el contenedor `legal-backend`. La primera ejecución toma ~5 min por la descarga de modelos OCR.

### 3. Acceder al sistema

| Servicio | URL                              | Notas                                        |
|----------|----------------------------------|----------------------------------------------|
| Frontend | http://localhost:18006           | Dashboard principal y portal HITL `/juez`    |
| Swagger  | http://localhost:18005/docs      | Documentación interactiva de la API          |
| Milvus   | localhost:19531                  | Solo si te conectas con clientes externos    |

### 4. Indexar corpus de referencia (opcional, recomendado)

Antes de analizar un caso, conviene poblar la colección `legal_reference` con normas pertinentes:

```bash
curl -X POST http://localhost:18005/reference/ingest \
  -F "file=@backend/eval/reference/prescripcion_adquisitiva_ecuador.md" \
  -F "doc_type=norma" -F "module=prescripcion" \
  -F "source_label=Código Civil EC - Prescripción Adquisitiva"
```

Verificar el estado del corpus:

```bash
curl http://localhost:18005/reference/status
```

### 5. Analizar un caso

Subir un PDF y abrir el stream SSE:

```bash
curl -X POST "http://localhost:18005/analyze/cliente1" \
  -F "file=@test_data/caso_pagare_sintetico.pdf"

curl -N -m 300 "http://localhost:18005/stream/cliente1"
```

O usar el frontend en http://localhost:18006.

---

## Estructura del repositorio

```
tesis-rag/
├── README.md                         entry point operativo
├── ARCHITECTURE.md                   pipeline y decisiones técnicas
├── TIMELINE.md                       hitos cronológicos del proyecto
├── docker-compose.yml                stack de 5 servicios
├── Dockerfile.ocr-benchmark          imagen CUDA para benchmark de OCR
├── requirements.txt                  dependencias Python del backend
├── .env / .env.example               variables de entorno
│
├── backend/                          servidor FastAPI + RAG + LLM + Gating
│   ├── main.py                       endpoints /analyze, /stream, /reference/*, /sandbox/*
│   ├── core/
│   │   ├── llm_client.py             wrapper Anthropic con tool use forzado
│   │   ├── retrieval.py              build_case_pack + retrieval híbrido sobre corpus
│   │   ├── gating.py                 5 reglas G1-G5 con umbrales dinámicos
│   │   ├── ocr.py                    PaddleOCR + Tesseract con configuración por env
│   │   └── tests/                    tests unitarios (51 casos)
│   ├── contracts/
│   │   ├── schemas.py                Pydantic: AnalysisOutput, Fact, Citation, etc.
│   │   ├── export_schemas.py         exporta JSON Schema a backend/schemas/
│   │   └── tests/                    tests de validadores Pydantic
│   ├── agents/
│   │   ├── legal_graph.py            grafo LangGraph (Extractor → Auditor → Decisor) con HITL
│   │   └── tests/                    smoke tests del grafo
│   ├── eval/
│   │   ├── run_eval.py               framework de evaluación reproducible
│   │   ├── ocr_benchmark.py          benchmark OCR local
│   │   ├── ocr_benchmark_docker.py   benchmark OCR con GPU CUDA
│   │   └── reference/                referencias jurídicas iniciales
│   ├── docs/
│   │   └── corpus_policy.md          política de curación del corpus
│   └── outputs/                      outputs runtime (sandbox)
│
├── frontend/                         Next.js 16 + 5 vistas (dashboard, juez, 3 sandboxes)
│
├── scripts/                          utilidades de desarrollo y testing
│   ├── test_anthropic.py             prueba de conexión a 3 modelos Claude
│   ├── test_claude_extraction.py     test E2E del wrapper extract_structured
│   ├── test_robot.py                 test E2E concurrente upload + SSE stream
│   └── generar_pdf.py                regenera caso_pagare_sintetico.pdf
│
├── test_data/                        PDFs de prueba con nombres semánticos
│   ├── caso_pagare_sintetico.pdf     pagaré sintético generado, 1 página
│   ├── caso_demanda_real.pdf         demanda judicial real, ~50 páginas
│   └── caso_prescripcion_real.pdf    caso de prescripción adquisitiva, ~30 páginas
│
├── docs/                             archivo académico
│   ├── tesis/                        documento de tesis y planificación
│   ├── auditorias/                   AUDITORIA_TECNICA del 23-mar-2026
│   └── entregables/                  entregables firmados al tutor
│
└── volumes/                          datos persistentes Docker (Milvus, MinIO, etcd)
```

---

## Tests rápidos

```bash
# Tests unitarios del backend (56 casos, ~1 segundo)
cd backend && pytest core/tests/ contracts/tests/ agents/tests/ -v

# Conexión a Anthropic (prueba 3 modelos)
.venv/bin/python scripts/test_anthropic.py

# Pipeline E2E del wrapper con caso simulado (no requiere docker)
.venv/bin/python scripts/test_claude_extraction.py

# Pipeline E2E con backend corriendo + SSE
.venv/bin/python scripts/test_robot.py
```

---

## Variables de entorno relevantes

| Variable                   | Default                             | Descripción                                         |
|----------------------------|-------------------------------------|-----------------------------------------------------|
| `ANTHROPIC_API_KEY`        | (requerida)                         | Clave de la API de Anthropic                        |
| `ANTHROPIC_MODEL`          | `claude-sonnet-4-6`                 | Modelo de Claude (haiku/sonnet/opus)                |
| `ANTHROPIC_MAX_TOKENS`     | `8192`                              | Máximo de tokens de salida del LLM                  |
| `OCR_ENGINE`               | `paddle`                            | `paddle` o `tesseract`                              |
| `PADDLE_USE_GPU`           | `false`                             | Activar GPU para PaddleOCR si CUDA disponible       |
| `MILVUS_URI`               | `http://standalone:19530`           | Endpoint de Milvus (interno al network Docker)      |

---

## Para más detalles

- **Pipeline detallado, decisiones arquitectónicas y servicios**: [ARCHITECTURE.md](./ARCHITECTURE.md)
- **Historia del proyecto y entregables académicos**: [TIMELINE.md](./TIMELINE.md)
- **Documento de tesis, propuesta, auditoría**: carpeta [`docs/`](./docs/)
- **API interactiva**: http://localhost:18005/docs (con backend corriendo)

---

**Autor**: Paulo Sebastian Cantos Riera · **Tutor**: Felipe Grijalva, Ph.D. · USFQ — Ingeniería en Ciencias de la Computación.
