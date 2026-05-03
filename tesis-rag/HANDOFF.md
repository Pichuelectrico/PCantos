# HANDOFF — Contexto para la próxima sesión de Claude

> Este archivo es el **briefing operacional**. Si sos un agente Claude que entra fresco a este repo, leé esto antes de hacer NADA. Aquí está el estado real del proyecto, las restricciones del usuario, y el camino crítico hacia la defensa.

**Última actualización**: 2026-05-01 · Sesión previa cerrada en commit `02d44da` (próximo: análisis bibliométrico).

---

## 1. Quién es el usuario y qué hace este proyecto

- **Autor**: Paulo Sebastian Cantos Riera (cédula 0150045276, código USFQ 00326682).
- **Tutor**: Felipe Grijalva, Ph.D.
- **Carrera**: Ingeniería en Ciencias de la Computación, USFQ.
- **Comunicación**: español. Tiene autonomía técnica pero falta tiempo y créditos. **Va estresado por la defensa**.
- **Servidor**: el repo vive en `/home/pcantos/tesis-rag/` en `DGX-H200-USFQ.usfq.edu.ec` (172.28.230.10). El usuario sube archivos por `scp`/`pscp` desde su Windows local.

**El sistema**: LegalTech RAG+HITL para asistir razonamiento jurídico en derecho civil ecuatoriano. **Tres módulos**: pagaré, prescripción adquisitiva, arrendamiento. Tesis universitaria. Para defensa, no producción.

---

## 2. Restricciones operacionales (CRÍTICAS, leer antes de actuar)

1. **El servidor H200 es COMPARTIDO con otros usuarios (~40 containers de otros).** No tocar nada que no sea `legal-*`. **NO** correr `docker system prune`, `docker network prune`, ni borrar containers ajenos. Si necesitás verificar puertos, usar `docker ps --filter "name=legal-"` para limitar a los del proyecto.
2. **Créditos Anthropic: limitados, históricamente se acabaron una vez.** El usuario explícitamente dijo "**TEN CUIDADO NO QUIERO LOOPS NI GASTOS INCESARIOS**". Cualquier llamada al LLM cuesta. Antes de correr benchmark o test E2E, **estimar costo** y **pedir confirmación** si supera $1. Operaciones como búsqueda en Milvus, OCR, indexación de corpus son **gratis** (no LLM).
3. **GPU del DGX es compartida.** No levantar Llama 70B u otros modelos pesados en GPU sin autorización explícita.
4. **Git config global del usuario está vacío.** Para commits usar el patrón:
   ```
   git -c user.email="pcantos@usfq.edu.ec" -c user.name="pcantos" commit -m "..."
   ```
   **NO** modificar `git config` global.
5. **No invento métricas en documentos académicos.** Esta es regla férrea. Si los docs mencionan "0% hallucination, citation_precision=1.0", esos números son reales (medidos, no inventados). Si querés agregar una métrica, primero medila con benchmark real.

---

## 3. Estado del repo en commits

```
(próximo)  análisis bibliométrico SATJE: 5 figuras + .md (308 sentencias, 256 procedente / 52 improcedente)
02d44da    +118 chunks: Ley Inquilinato + Constitucion + COOTAD = corpus 1039 chunks  ← último commit
a00fdd7    HANDOFF.md: briefing operacional para la siguiente sesion de Claude
f75bf51    corpus jurisprudencial expandido: 339 -> 921 chunks (+582)
5311db5    golden_set v2.1: casos REALES de la Funcion Judicial Ecuador
10abee8    benchmark v2 con corpus expandido + frontend split-panel + healthcheck fix
2f63959    F+D+E+H: Langfuse, prompt caching, healthchecks, jurisprudencia
ebec13b    benchmark real ejecutado: docs sustituyen numeros inventados
1938dde    golden set sintetico + benchmark 4 configs + ablation params en /stream
30f4546    corpus juridico de referencia indexado (247 chunks)
dd27556    limpieza estructural + cambios tecnicos sustantivos al pipeline
41f6a47    snapshot pre-cleanup
```

**Branch**: `master`. **Sin remote configurado.** No hacer push sin autorización.

---

## 4. Estado técnico actual (lo que YA funciona)

### Backend (FastAPI, Python 3.12, container `legal-backend:18005`)
- ✅ Pipeline E2E: OCR → long-context → Claude → validación 3-ejes → gating G1-G5 → output Pydantic validado.
- ✅ El expediente del caso **NO se vectoriza** (long-context). Decisión arquitectónica del 26-abr-2026.
- ✅ RAG (Milvus + dense + BM25 + RRF) **solo para corpus de referencia jurídica**.
- ✅ LLM = Anthropic Claude Sonnet 4.6 por default. Configurable via `ANTHROPIC_MODEL` (haiku-4-5 / sonnet-4-6 / opus-4-7).
- ✅ Wrapper `core/llm_client.py:extract_structured` con tool use forzado + **prompt caching** + trazas Langfuse.
- ✅ Gating con **umbrales dinámicos** (G3 por módulo, G4 por densidad técnica, G5 por volumen de citas).
- ✅ Healthcheck en `/health` (devuelve status app + deps + modelo activo).
- ✅ Endpoints `?model=`, `?disable_rag=true`, `?disable_gating=true` para ablation experimental.
- ✅ 56 tests unitarios pasan (gating 24 + retrieval 22 + schemas 4 + agents 5 + smoke 1).

### Frontend (Next.js 16, container `legal-frontend:18006`)
- ✅ Split-panel en `/juez`: PDF a la izquierda, análisis a la derecha.
- ✅ Citas clickeables que navegan al PDF a la página exacta (#page=N).
- ✅ Secciones: Hechos extraídos, Marco Jurídico Aplicado, Razonamiento, Limitaciones, Decisión, Abstención.
- ✅ Métricas en header: modelo usado, citas verificadas/total, latencia LLM.

### Corpus jurídico en Milvus (`legal_reference`, **1039 chunks**)
- ~155 chunks: Códigos sustantivos (Civil, Comercio, COGEP) — fuentes oficiales presidencia.gob.ec, supercias.gob.ec, defensa.gob.ec.
- ~92 chunks: 11 sentencias jurisprudencia inicial (cortenacional.gob.ec).
- **582 chunks**: 290 sentencias firmes scrapeadas del SATJE (250 pagaré + 40 prescripción), de la jueza Romelia Riera, U.J. Civil Cuenca.
- **+118 chunks (último incremento)**: Ley de Inquilinato (16 ch.) + Constitución 2008 (38 ch.) + COOTAD (64 ch.) — fuentes oficiales gob.ec.

### Benchmark sobre golden set
- v1: 12 casos sintéticos generados a partir de plantillas legales (queda histórico).
- **v2.1**: 11 casos reales (9 SATJE Riera + 2 PDFs originales del usuario que él subió). Path: `backend/eval/golden_set_v2/`.
- Última corrida (commit `10abee8`): module_accuracy=100%, citation_precision=1.0, hallucination_rate=0.0, ref_recall=1.0, latency_p95=70-120s, outcome_accuracy 58-75% según config.

### Documentos para entrega
- `docs/entregables/entregable_3.md`: redactado, listo para que el usuario pegue en plantilla Word USFQ.
- `docs/tesis/tesis_actualizada_completa.md`: redactado con números reales del benchmark v2 + referencia a corpus 921 chunks (puede actualizarse a 1039).
- **`docs/tesis/analisis_bibliometrico.md` (NUEVO)**: análisis cuantitativo del corpus SATJE — 308 sentencias firmes, distribuciones temporales, decisiones, cuantías por módulo, top actores, normas más citadas. Útil como capítulo "Análisis del Corpus" en la tesis.
- **`docs/tesis/figures/fig{1..5}_*.png` (NUEVO)**: 5 figuras matplotlib listas para Word (distribución temporal, asuntos, decisiones, cuantías por módulo, tiempo de tramitación).
- `TIMELINE.md`: hitos cronológicos consolidados (reemplazó ENTREGABLE.md y ENTREGABLE_2.md viejos).
- `README.md` y `ARCHITECTURE.md`: documentación viva en raíz.

### SATJE scraper (en `satje_scraper/`)
- Reverse-engineering completo del SPA Angular de funcionjudicial.gob.ec.
- 17 endpoints mapeados (`docs/endpoints.md`).
- Cliente async con rate limiter, tests respx (46 pasan).
- Almacena en SQLite + JSONL con sharding.
- CLI `satje-scrape-juez --cedula-juez X --materia 32`.
- Script `generate_corpus_from_satje.py` filtra sentencias firmes y genera `.md` por módulo.
- Script `index_corpus_to_milvus.py` indexa via `/reference/ingest`.
- **Script `analisis_bibliometrico.py` (NUEVO)**: lee los JSONL del scrape masivo, calcula estadísticas y genera 5 figuras + .md académico.

---

## 5. Lo que FALTA (priorizado, honesto)

### 🔴 Bloqueantes para defensa
1. **Sesiones SUS reales** (10 participantes, 5 abogados + 5 estudiantes). Hipótesis H3 está formalmente "pendiente de ejecución". **Requiere humanos**, no codeable. Tiempo estimado: 1-2 semanas.
2. **Reunión con Felipe Grijalva** para revisar avances post-26-abr y firmar Entregable 3. **Requiere coordinación humana.**
3. **El usuario tiene que pegar `entregable_3.md` y `tesis_actualizada_completa.md` en sus plantillas Word USFQ y crear las Figuras 1 y 2** (yo le di descripciones detalladas en `tesis_actualizada_completa.md`).

### 🟡 Mejoras que aportarían pero no son bloqueantes
4. **Arrendamiento sigue sin cobertura jurisprudencial — limitación estructural confirmada**.
   - Corpus normativo: ✅ Código Civil + Ley de Inquilinato indexados (16 chunks).
   - Corpus jurisprudencial: ❌ 0 sentencias.
   - Sample aleatorio de **500 jueces** con materia=34 (inquilinato), rango 2020-2025 → 0 jueces con causas. Confirma hipótesis: los jueces especializados en inquilinato son <0.5% del total nacional o el código de materia 34 no está en uso real.
   - **Caminos posibles** (sin gastar LLM):
     - (a) Probar otros idMateria adyacentes (32, 33, 35) con muestreo en cantones específicos.
     - (b) Usar el endpoint `EXPEL-CONSULTA-CAUSAS-SERVICE` que permite búsqueda libre sin juez (no se exploró a fondo).
     - (c) Buscar por palabra clave "ARRENDAMIENTO"/"DESAHUCIO" en el endpoint de actuaciones (si el SATJE lo soporta).
   - **Para defensa**: documentar honestamente el alcance cubierto (pagaré + prescripción) y dejar arrendamiento como trabajo futuro. La cobertura actual ya valida el pipeline en 2/3 módulos.
5. **Validación experta del golden set** por abogado consultor. Hoy los 11 casos están etiquetados por mí (Claude) o por el scraper (parseo automático de "decision"). Para defensa robusta, un abogado debería confirmarlos.
6. **Ampliación del benchmark** a más casos reales (ahora 11). Costo en LLM: aprox. $2 por cada 11 casos × 4 configs.
7. **Activar LangGraph en `main.py`**: el archivo `backend/agents/legal_graph.py` está migrado a Claude pero NO se invoca. La narrativa del documento de tesis menciona multi-agente (Extractor → Auditor → Decisor); la realidad es UNA sola llamada a `extract_structured`. **Inconsistencia técnica vs narrativa.** Costo: 2-3 días dev. Ver discusión en `ARCHITECTURE.md` sección 6.
   - **Decisión 2026-05-01**: en esta sesión se evaluó activar LangGraph y se descartó por riesgo de desestabilizar el backend antes de la defensa. Mejor camino: dejar el grafo como artefacto técnico documentado en `ARCHITECTURE.md` y describir en la tesis como "implementación parcial / arquitectura objetivo". El benchmark v2 ya valida el pipeline lineal actual.
8. **HITL real en backend**: hoy el frontend tiene un chat HITL pero usa `setTimeout` simulado. Para HITL productivo: endpoint de reanudación + integración con grafo LangGraph.

### 🟢 Higiene
9. **Dejar de inventar números en docs si se cambia algo**: regla férrea.
10. **Si se rebuilda backend, frontend depende de él** — vigilar que healthcheck con Python no rompa.

---

## 6. Comandos útiles para entrar en calor

```bash
# Estado de containers (filtrado al proyecto, no afectes otros)
docker ps --filter "name=legal-" --format "{{.Names}}\t{{.Status}}"

# Backend health (gratis, no LLM)
curl -sS http://localhost:18005/health | python3 -m json.tool

# Estado del corpus jurídico
curl -sS http://localhost:18005/reference/status

# Tests unitarios backend (rápido, ~1s)
cd /home/pcantos/tesis-rag/backend && \
  ../.venv/bin/python -m pytest core/tests/ contracts/tests/ agents/tests/ -v

# Conexión a Anthropic (3 modelos, ~$0.01)
.venv/bin/python scripts/test_anthropic.py

# Pipeline E2E con caso pequeño (~$0.05)
.venv/bin/python scripts/test_claude_extraction.py

# Logs del backend
docker logs legal-backend --tail 50

# Ver documentos del scraper SATJE
ls /home/pcantos/tesis-rag/satje_scraper/data/smoke_riera/
ls /home/pcantos/tesis-rag/data/satje/riera_full/

# Rebuild solo backend (afecta solo legal-backend, ~3-5 min)
cd /home/pcantos/tesis-rag && docker compose up -d --build backend
```

---

## 7. Archivos críticos a conocer

```
backend/
├── main.py                         /analyze, /stream, /reference/*, /sandbox/*, /health
├── core/
│   ├── llm_client.py               wrapper Anthropic con tool use + cache + Langfuse
│   ├── retrieval.py                build_case_pack (caso) + retrieve_legal_references (corpus)
│   ├── gating.py                   evaluate_gating + compute_dynamic_thresholds
│   └── ocr.py                      run_ingestion (PaddleOCR / Tesseract)
├── contracts/schemas.py            AnalysisOutput, Fact, Citation, ChecklistItem, Decision, Abstain
├── agents/legal_graph.py           grafo LangGraph migrado a Claude (NO activado)
├── eval/
│   ├── run_benchmark.py            benchmark 4 configs sobre golden set
│   ├── golden_set/                 v1 sintético (12 casos)
│   ├── golden_set_v2/              v2.1 real (11 casos: 9 SATJE + 2 PDF)
│   └── reference/
│       ├── ec_*.md                 corpus inicial (códigos + 11 jurisprudencia)
│       ├── satje_pagare_corpus.md  250 sentencias firmes pagaré (3.26 MB)
│       └── satje_prescripcion_corpus.md  40 sentencias firmes prescripción (1.02 MB)

satje_scraper/
├── satje_scraper/                  paquete Python instalable (pip install -e .)
├── satje_to_goldenset.py           convierte JSONL del scraper a manifest golden set
├── generate_corpus_from_satje.py   genera .md por módulo desde JSONL
└── index_corpus_to_milvus.py       indexa .md vía /reference/ingest

docs/
├── tesis/tesis_actualizada_completa.md   listo para pegar en Word USFQ
├── entregables/entregable_3.md           listo para pegar en plantilla Word
└── entregables/entregable_2.pdf          original firmado por Grijalva (referencia)

HANDOFF.md          este archivo
ARCHITECTURE.md     pipeline detallado, decisiones técnicas, trabajo futuro
TIMELINE.md         hitos cronológicos del proyecto
README.md           entry point operativo
```

---

## 8. Lo que la próxima sesión NO debe hacer

- ❌ Rebuild de containers que no sean `legal-*`.
- ❌ Modificar git config global.
- ❌ Inventar métricas en `tesis_actualizada_completa.md` o `entregable_3.md`.
- ❌ Llamar al LLM repetitivamente "para verificar". Cada call cuesta ~$0.05-0.50. **Una verificación es suficiente.**
- ❌ Re-correr el benchmark v3 sin razón fuerte (~$2-5 cada vez). Los resultados de v1 y v2 ya están en disco (`backend/eval/benchmark_report_*.json`).
- ❌ Tocar `volumes/` (datos de Milvus persistentes).
- ❌ Borrar el corpus indexado en Milvus sin pedir antes (perderías 921 chunks que tomó ~3 horas conseguir).
- ❌ Subir nada a internet (no hay remote en git, no postear nada).

---

## 9. Lo que la próxima sesión PUEDE hacer (sin gastar LLM)

- ✅ Indexar más jurisprudencia que el usuario suba como PDF/MD.
- ✅ Scrape adicional con `satje-scrape-juez --cedula-juez X` (gratis, solo HTTP).
- ✅ Generar más .md de corpus desde JSONL existente.
- ✅ Modificar el frontend, backend, scripts (recompilar solo el container afectado).
- ✅ Mejorar documentación.
- ✅ Construir golden set ampliado a partir de scrapes adicionales.
- ✅ Ajustar prompts del sistema.
- ✅ Implementar features nuevas (LangGraph activo, HITL real, reranking).

## 10. Lo que la próxima sesión PUEDE hacer (con coordinación con usuario)

- ⚠️ Re-correr benchmark si el usuario lo pide (estimar costo y pedir OK).
- ⚠️ Test E2E con un caso real (~$0.05).
- ⚠️ Modificar y rebuildear backend.

---

## 11. Conversación actual con el usuario — punto de corte

La sesión 2026-05-01 cerró con:
- Corpus expandido a **1039 chunks** (Ley de Inquilinato + Constitución + COOTAD añadidos).
- **Análisis bibliométrico ejecutado** sobre 308 sentencias firmes Riera (256 procedente / 52 improcedente, mediana pagaré $5,831, top actor Banco Pichincha 35 demandas, Art. 76 Constitución la norma más citada con 261 menciones). Output: `docs/tesis/analisis_bibliometrico.md` + 5 PNG en `docs/tesis/figures/`.
- **Sample masivo de 500 jueces para inquilinato → 0 resultados.** Limitación estructural confirmada: arrendamiento queda como trabajo futuro.
- **LangGraph: decisión consciente de no activar** pre-defensa por riesgo. Documentado como arquitectura objetivo.
- Pendiente humano: sesiones SUS reales (10 participantes), validación experta del golden set por abogado, reunión con tutor Grijalva.

Si el usuario te pregunta "¿qué hicieron?", el resumen ejecutivo está en sección 4 de este doc.

Si el usuario te pide algo nuevo, primero **leé este HANDOFF entero** y `ARCHITECTURE.md`. Después actuá.

Si el usuario te pide algo que cuesta plata o tiempo, **estimá costo/tiempo antes de arrancar** y preguntá si es ambicioso (>30 min, >$1).

Si el usuario te pide algo destructivo (borrar, force push, etc.), **pedí confirmación explícita**.

---

**Buena suerte. El sistema está sólido. La parte humana es lo que más empuja ahora — fechas con tutor, sesiones SUS, redacción final de la tesis en Word.**
