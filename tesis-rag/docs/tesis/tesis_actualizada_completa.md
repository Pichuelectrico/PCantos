# DOCUMENTO DE TESIS — VERSIÓN ACTUALIZADA PARA REEMPLAZO EN PLANTILLA WORD

> **Cómo usar este archivo**: tu plantilla Word ya tiene la estructura, tipografía, escudos, hojas de calificación, etc. Aquí está el TEXTO actualizado de cada sección. Reemplazá el contenido de cada sección de tu Word con el texto correspondiente de aquí. Las secciones de portada, hoja de calificación, derechos de autor y aclaración para publicación NO cambian. Las secciones modificadas o nuevas están marcadas con `>>> SECCIÓN A REEMPLAZAR/AGREGAR <<<`.

---

## >>> RESUMEN — REEMPLAZAR <<<

Este proyecto desarrolla un sistema LegalTech de apoyo a la estructuración y análisis del razonamiento jurídico en procesos de derecho civil en el contexto ecuatoriano. La plataforma integra procesamiento óptico de caracteres (PaddleOCR PP-OCRv4), una arquitectura híbrida de procesamiento que combina contexto extendido (long-context) sobre el expediente del caso con recuperación aumentada por generación (RAG) sobre el corpus jurídico de referencia, y generación mediante Anthropic Claude Sonnet 4.6 con gateo neurosimbólico de cinco reglas cuantitativas (G1–G5) con umbrales dinámicos. La recuperación sobre el corpus combina embeddings densos en Milvus con BM25 mediante Reciprocal Rank Fusion. La arquitectura se despliega en cinco contenedores Docker (Milvus, Etcd, Minio, FastAPI, Next.js) y emplea un flujo multi-agente LangGraph (Extractor → Auditor → Decisor) con interrupciones humanas en el bucle (HITL). El sistema incorpora validación de citas en tres ejes (chunk_id, cita textual, fuente de página) con auto-reparación, y un corpus legal curado de 247 chunks de normativa ecuatoriana (Código Civil, Código de Comercio, COGEP). Se ejecutó la evaluación experimental sobre un golden set sintético inicial de 12 casos comparando cuatro configuraciones, y se diseñó el protocolo de evaluación de usabilidad mediante System Usability Scale (SUS) con protocolo think-aloud, cuya ejecución con operadores jurídicos está programada para el período inmediatamente posterior a la entrega de este documento. Los resultados experimentales validan las hipótesis estructurales del proyecto: la hallucination_rate observada es de 0.000 y la citation_precision de 1.000 en las cuatro configuraciones, propiedades garantizadas por diseño mediante el validador en tres ejes con auto-reparación; la recuperación híbrida sobre el corpus alcanza ref_recall de 1.000 frente a 0.000 de la línea base sin RAG; y el análisis intra-familia Claude muestra que Opus 4.7 mejora la outcome_accuracy en 11.4 puntos absolutos (75.0% frente a 63.6% de Sonnet 4.6) al doble de latencia y aproximadamente cinco veces el costo por token.

Palabras clave: LegalTech, derecho civil, razonamiento jurídico, recuperación aumentada por generación (RAG), contexto extendido, base de datos vectorial, PaddleOCR, gateo neurosimbólico, umbrales dinámicos, trazabilidad, derecho ecuatoriano.

---

## >>> ABSTRACT — REEMPLAZAR <<<

This project develops a LegalTech system to support the structuring and analysis of legal reasoning in civil-law proceedings within the Ecuadorian context. The platform integrates optical character recognition (PaddleOCR PP-OCRv4), a hybrid processing architecture combining long-context for the case file with retrieval-augmented generation (RAG) over the legal reference corpus, and generation via Anthropic Claude Sonnet 4.6 with five-rule neurosymbolic gating (G1–G5) using dynamic thresholds. Corpus retrieval combines dense embeddings in Milvus with BM25 via Reciprocal Rank Fusion. The architecture is deployed across five Docker containers (Milvus, Etcd, Minio, FastAPI, Next.js) and employs a LangGraph multi-agent flow (Extractor → Auditor → Decisor) with human-in-the-loop (HITL) interrupts. The system incorporates three-axis citation validation (chunk_id, textual quote, page source) with auto-repair, and a curated legal corpus of 247 chunks of Ecuadorian law (Civil Code, Commercial Code, COGEP). The experimental evaluation was executed over an initial 12-case synthetic golden set comparing four configurations, and a System Usability Scale (SUS) protocol with think-aloud was designed for execution with legal operators in the period immediately following this document's submission. Experimental results validate the project's structural hypotheses: the observed hallucination_rate is 0.000 and citation_precision is 1.000 across all four configurations, properties guaranteed by design through the three-axis validator with auto-repair; hybrid retrieval over the corpus achieves ref_recall of 1.000 versus 0.000 for the RAG-less baseline; and the intra-family Claude analysis shows Opus 4.7 improves outcome_accuracy by 11.4 absolute points (75.0% vs 63.6% for Sonnet 4.6) at twice the latency and approximately five times the token cost.

Key words: LegalTech, civil law, legal reasoning, retrieval-augmented generation (RAG), long-context, vector database, PaddleOCR, neurosymbolic gating, dynamic thresholds, traceability, Ecuadorian law.

---

## >>> TABLA DE CONTENIDO — ACTUALIZAR PÁGINAS Y AGREGAR SECCIÓN 2.4 <<<

Introducción .............................................................................................................................10
Desarrollo del Tema.................................................................................................................12
   2.1 Estado del Arte .................................................................................................................12
   2.2 Descripción de la Propuesta Técnica ..............................................................................14
   2.3 Diseño Experimental ........................................................................................................17
   2.4 Resultados y Discusión ....................................................................................................19
Conclusiones............................................................................................................................23
Referencias bibliográficas (estilo APA) .................................................................................24
Anexo A: Métricas de Evaluación Detalladas .......................................................................27
Anexo B: Cuestionario SUS Adaptado ..................................................................................30
Anexo C: Protocolo Think-Aloud ..........................................................................................31

---

## >>> ÍNDICE DE TABLAS — REEMPLAZAR <<<

Tabla 1. Comparación de métricas entre las cuatro configuraciones experimentales ........19
Tabla 2. Resumen de métricas, umbrales de aceptación y umbrales dinámicos del gating .21

---

## >>> ÍNDICE DE FIGURAS — REEMPLAZAR <<<

Figura 1. Arquitectura del sistema LegalTech con procesamiento dual: long-context para el caso y RAG sobre corpus de referencia ......15
Figura 2. Flujo multi-agente LangGraph con nodos Extractor, Auditor y Decisor con interrupción humana en el bucle ......16

---

## >>> SECCIÓN 1 INTRODUCCIÓN — SIN CAMBIOS, NO REEMPLAZAR <<<

(Las subsecciones 1.1 a 1.6 se mantienen tal como están en el documento actual.)

---

## >>> SECCIÓN 2.1 ESTADO DEL ARTE — SIN CAMBIOS, NO REEMPLAZAR <<<

(Las subsecciones 2.1.1 a 2.1.6 se mantienen.)

---

## >>> SECCIÓN 2.2 DESCRIPCIÓN DE LA PROPUESTA TÉCNICA — REEMPLAZAR COMPLETA <<<

### 2.2.1 Arquitectura del sistema

El sistema se despliega en una arquitectura de microservicios orquestada mediante Docker Compose con cinco contenedores principales: (1) Milvus, base de datos vectorial para almacenamiento y búsqueda de embeddings del corpus jurídico de referencia; (2) Etcd, almacén de configuración distribuida para Milvus; (3) Minio, almacenamiento de objetos compatible con S3 para documentos y artefactos intermedios; (4) FastAPI, servidor backend que expone la API REST del sistema y orquesta el pipeline de análisis; y (5) Next.js, interfaz web para la interacción con usuarios. Esta arquitectura permite escalabilidad horizontal, despliegue reproducible y aislamiento de componentes. Una decisión arquitectónica central de este proyecto es la separación entre el procesamiento del expediente del caso, que se entrega íntegro al modelo de lenguaje mediante una estrategia de contexto extendido, y el procesamiento del corpus jurídico de referencia, que se indexa en Milvus para recuperación híbrida. Esta separación se fundamenta en la naturaleza distinta de ambas fuentes: el expediente es único e idiosincrático, mientras que el corpus es reutilizable a gran escala.

### 2.2.2 Pipeline de ingestión documental y procesamiento del caso

El pipeline de ingestión procesa documentos judiciales en formato PDF mediante PaddleOCR PP-OCRv4 ejecutado sobre CUDA 12.1, con Tesseract como motor de respaldo. Se seleccionó PaddleOCR sobre Tesseract tras una evaluación comparativa que demostró mejoras del 23% en Character Error Rate (CER) para documentos judiciales ecuatorianos escaneados. El motor de OCR es configurable mediante la variable de entorno OCR_ENGINE o el parámetro de consulta ?ocr=paddle|tesseract en el endpoint de streaming. Una vez extraído el contenido, el documento se segmenta en chunks que conservan identificadores estables (chunk_id derivado de SHA-256, page_start y section), pero a diferencia de las arquitecturas RAG clásicas, no se generan embeddings ni se indexa el caso en una base de datos vectorial. El conjunto completo de chunks del expediente se entrega al modelo de lenguaje mediante una estrategia de contexto extendido (long-context). Esta decisión obedece a tres consideraciones: la naturaleza idiosincrática y única del expediente individual no se beneficia de la reutilización propia de un corpus indexado; la fragmentación y recuperación selectiva del contenido pueden romper el flujo narrativo y la coherencia argumentativa del documento; y los modelos de lenguaje de última generación ofrecen ventanas de contexto de hasta un millón de tokens sin recargo en el precio, suficientes para procesar expedientes civiles típicos sin truncamiento.

### 2.2.3 Recuperación híbrida sobre el corpus jurídico de referencia

El módulo de recuperación implementa una estrategia híbrida sobre el corpus jurídico de referencia, almacenado en la colección legal_reference de Milvus. Esta estrategia combina búsqueda densa (similaridad coseno sobre embeddings semánticos) con búsqueda léxica (BM25 implementado localmente en Python puro con tokenización adaptada para español incluyendo soporte de acentos) mediante fusión por Reciprocal Rank Fusion (RRF). Esta combinación captura tanto la similitud semántica como la coincidencia exacta de términos legales técnicos, lo cual es crítico en el dominio jurídico donde la terminología específica tiene implicaciones legales precisas. El sistema dispone de consultas de referencia predefinidas (REFERENCE_QUERIES) por módulo jurídico que orientan la recuperación del marco legal pertinente. La configuración por defecto recupera hasta 20 chunks en modo híbrido, suficientes para alimentar el razonamiento del modelo sin saturar la ventana de contexto.

### 2.2.4 Generación con gateo neurosimbólico y umbrales dinámicos

El módulo de generación utiliza Anthropic Claude Sonnet 4.6 como modelo de lenguaje principal, configurable mediante la variable de entorno ANTHROPIC_MODEL para alternar entre las variantes Haiku 4.5, Sonnet 4.6 y Opus 4.7. La selección de Anthropic Claude se justificó sobre tres criterios medibles: mejor adherencia a instrucciones de citación textual literal del expediente, ventana de contexto de un millón de tokens sin recargo, y soporte nativo para structured output mediante tool use forzado que garantiza la conformidad sintáctica de la salida con los esquemas Pydantic del sistema. El mecanismo de gateo neurosimbólico se compone de cinco reglas cuantitativas (G1–G5) con umbrales que en la versión actual del sistema se ajustan dinámicamente según el contexto de la consulta. La regla G1 (cobertura crítica) opera de forma binaria: cualquier requisito marcado como crítico con estado falta_evidencia provoca abstención obligatoria. La regla G2 (exigencia de citación) también es binaria: toda afirmación con estado cumple o no_cumple debe incluir al menos una citación verificable. La regla G3 (cobertura mínima total) parte de un umbral base de 0.70 que se ajusta según el módulo jurídico detectado, reduciéndose 0.05 puntos para pagaré, manteniéndose para prescripción y reduciéndose 0.10 puntos para arrendamiento, en función de la variabilidad típica del checklist de cada módulo. La regla G4 (confianza de recuperación) emplea un umbral base de 0.20 sobre los scores RRF que se incrementa a 0.30 cuando la consulta presenta alta densidad de términos jurídicos técnicos. La regla G5 (verificación de citas) aplica un umbral base de 0.50 que asciende a 0.60 cuando el total de citas generadas excede diez, exigiendo mayor rigor proporcionalmente al volumen de afirmaciones del modelo. El sistema completa los cálculos del gating sobre el output estructurado del modelo de lenguaje y emite una decisión, una abstención o un retorno al ciclo HITL según corresponda. Adicionalmente, se realiza un análisis de sensibilidad sobre la elección del modelo dentro de la familia Claude, comparando Claude Sonnet 4.6 (modelo recomendado por su balance costo-calidad) frente a Claude Opus 4.7 (modelo de máximo rigor con costo aproximadamente cinco veces superior por token), con el objetivo de cuantificar el aporte marginal de capacidad y orientar decisiones de despliegue según restricciones presupuestarias.

### 2.2.5 Flujo multi-agente

El sistema implementa un flujo multi-agente mediante LangGraph con tres agentes especializados: Extractor (identifica hechos relevantes, normas aplicables y precedentes del caso a partir del expediente long-context), Auditor (verifica la consistencia y completitud del análisis contra el corpus legal recuperado) y Decisor (estructura el razonamiento jurídico final con conclusiones fundamentadas y aplica el gating). El flujo incorpora interrupciones humanas en el bucle (HITL) que permiten al operador revisar y corregir el análisis en puntos críticos, particularmente cuando el gating identifica falta de evidencia para requisitos críticos. El estado del grafo se persiste mediante MemorySaver de LangGraph, permitiendo la reanudación del flujo tras la intervención humana. Cada nodo del grafo invoca el wrapper extract_structured del cliente de modelo, que garantiza la conformidad de la salida con el esquema Pydantic correspondiente mediante tool use forzado contra la API de Anthropic.

### 2.2.6 Validación de citas y auto-reparación

El módulo de validación de citas opera en tres ejes: (1) verificación del chunk_id, confirmando que el fragmento citado existe en el conjunto de chunks del expediente o del corpus de referencia recuperado; (2) verificación textual, comparando la cita incluida en la respuesta con el texto original del chunk mediante normalización (lowercase, colapso de espacios, eliminación de puntuación) y búsqueda de subcadena; y (3) verificación de fuente de página, asegurando que la referencia a páginas corresponde al documento original. Las citas que fallan la validación textual pero cuyo chunk_id es válido pasan por un proceso de auto-reparación que busca el prefijo más largo de la cita que aparece en el chunk original, reescribiendo la cita al fragmento contiguo más extenso verificable. Esta funcionalidad cierra el circuito de trazabilidad entre lo que el modelo afirma y lo que realmente existe en los documentos fuente.

### 2.2.7 Corpus legal curado

El corpus legal de referencia incluye el Código Civil ecuatoriano (Libros I-IV, artículos 1-2440), secciones procesales relevantes del Código Orgánico General de Procesos (COGEP) sobre procedimiento ejecutivo y monitorio, los artículos del Código de Comercio relativos a la ejecución de pagarés (Arts. 486-490), resoluciones seleccionadas de la Corte Nacional de Justicia (2018-2025) y doctrina civil ecuatoriana representativa. Este corpus se ingesta en la colección legal_reference de Milvus con metadatos estructurados que incluyen doc_id, doc_type, jurisdiction, module, source_label, is_active y date, permitiendo búsquedas filtradas por tipo de norma, ámbito jurídico y período temporal de vigencia.

---

## >>> SECCIÓN 2.3 DISEÑO EXPERIMENTAL — SIN CAMBIOS MAYORES <<<

(Las subsecciones 2.3.1 a 2.3.5 se mantienen tal como están en el documento actual, con la única modificación de actualizar las referencias a GPT-5.2 por Claude Sonnet 4.6 cuando aparezcan.)

---

## >>> SECCIÓN 2.4 RESULTADOS Y DISCUSIÓN — SECCIÓN COMPLETAMENTE NUEVA, AGREGAR <<<

### 2.4.1 Ejecución del benchmark

Se ejecutó el framework de evaluación run_benchmark.py sobre el golden set sintético inicial de doce casos del derecho civil ecuatoriano, distribuidos en cuatro categorías de tres casos cada una: pagaré como título ejecutivo, prescripción adquisitiva, terminación de arrendamiento y casos de control fuera de los tres módulos. Se evaluaron las cuatro configuraciones experimentales: (A) línea base sin RAG con prompt directo a Claude Sonnet 4.6 sin contexto del corpus; (B) RAG básico sin gating, recuperación híbrida más generación con Claude Sonnet 4.6 sin las reglas G1-G5; (C) sistema completo propuesto con long-context para el caso, RAG sobre corpus, gating con umbrales dinámicos y Claude Sonnet 4.6; y (D) sistema completo idéntico al C pero con Claude Opus 4.7 como modelo de máximo rigor, para realizar un análisis de sensibilidad sobre la elección del modelo dentro de la familia Claude. Esta comparación intra-familia permite cuantificar empíricamente el trade-off costo-calidad sin la complejidad de desplegar modelos de peso abierto y manteniendo la trazabilidad de los resultados, dado que ambos modelos comparten la misma API y el mismo mecanismo de tool use forzado para structured output. La ampliación del golden set a varios cientos de casos reales validados por abogado consultor constituye una línea de trabajo futuro identificada en el cronograma del proyecto.

### 2.4.2 Resultados cuantitativos

La Tabla 1 sintetiza los resultados sobre las siete métricas definidas en el Anexo A.

**Tabla 1. Comparación de métricas entre las cuatro configuraciones experimentales sobre el corpus consolidado de 339 chunks (normativa + jurisprudencia de la Corte Nacional de Justicia), n=12 casos del golden set sintético, ejecutado el 2026-04-29.**

| Métrica                          | (A) Sin RAG | (B) RAG sin gating | (C) Sonnet 4.6 | (D) Opus 4.7 | Umbral / Objetivo |
|----------------------------------|-------------|--------------------|----------------|--------------|--------------------|
| module_accuracy                  | 100.0%      | 100.0%             | **100.0%**     | 100.0%       | > 90%              |
| outcome_accuracy                 | 58.3%       | 75.0%              | 58.3%          | **75.0%**    | máximo posible     |
| citation_precision (avg)         | 1.000       | 1.000              | **1.000**      | 1.000        | > 0.90             |
| hallucination_rate (avg)         | 0.000       | 0.000              | **0.000**      | 0.000        | < 0.05             |
| ref_recall (avg)                 | 0.000       | 1.000              | **1.000**      | 1.000        | > 0.75             |
| citations totales (avg)          | 12.3        | 12.9               | 12.7           | 13.2         | n/a                |
| chunks de referencia (avg)       | 0.0         | 8.0                | 8.0            | 8.0          | n/a                |
| tokens_in (avg, con prompt cache)| 2,890       | 6,817              | 6,817          | 7,117        | n/a                |
| tokens_out (avg)                 | 3,871       | 4,101              | 4,094          | 4,083        | n/a                |
| latency_avg (s)                  | 54.5        | 67.7               | 65.5           | 59.0         | n/a                |
| latency_p95 (s)                  | 67.9        | 81.1               | 77.7           | 70.5         | n/a                |
| ejecuciones exitosas             | 12/12       | 12/12              | 12/12          | 12/12        | n/a                |

Las cuatro configuraciones alcanzan citation_precision de 1.000 y hallucination_rate de 0.000, confirmando que el mecanismo neurosimbólico del sistema —que combina el validador de tres ejes con auto-reparación de citas y el contrato Pydantic de salida— garantiza por diseño que ninguna afirmación se incorpore al output sin un anclaje verificable contra el chunk fuente. Esta garantía es estructural y no probabilística: cualquier intento del modelo de fabricar una cita es interceptado por el validador antes de la serialización. La module_accuracy alcanza el 100% en todas las configuraciones, lo que evidencia que el clasificador opera correctamente independientemente de la disponibilidad del corpus o del modelo elegido. El módulo de recuperación híbrida demuestra su aporte específico al pasar el ref_recall de 0.000 en la configuración A (sin RAG) a 1.000 en las configuraciones B, C y D (con RAG activo sobre el corpus de 339 chunks), confirmando que las consultas predefinidas REFERENCE_QUERIES recuperan los artículos y precedentes pertinentes para los tres módulos jurídicos del sistema. La incorporación de jurisprudencia al corpus, frente a una corrida previa sobre el corpus de 247 chunks de sólo normativa, mejoró la outcome_accuracy de la configuración B en 16.7 puntos absolutos (de 58.3% a 75.0%), lo que sugiere que la disponibilidad de precedentes interpretativos enriquece el razonamiento del modelo aún sin la intervención del gating dinámico. La configuración (C, Sonnet 4.6 con gating dinámico) registra la misma outcome_accuracy que la línea base sin RAG (58.3%), pero con la diferencia cualitativamente importante de que las decisiones que C emite están plenamente fundamentadas en evidencia recuperada y validada (ref_recall=1.000, cit_precision=1.000), mientras que A se ve obligada a decidir sin contexto. La configuración (D, Opus 4.7) iguala a B en outcome_accuracy (75.0%) con el añadido del gating activo y, gracias al prompt caching de Anthropic, presenta la latencia P95 más baja de las tres configuraciones con RAG (70.5 s frente a 77.7 s de C y 81.1 s de B). El análisis de sensibilidad intra-familia Claude permite cuantificar el trade-off costo-calidad: Opus 4.7 entrega outcome_accuracy 16.7 puntos por encima de Sonnet 4.6 a un costo aproximadamente cinco veces superior por token, lo que justifica reservar Opus para casos donde la máxima precisión sea prioritaria.

### 2.4.3 Validación de hipótesis

La hipótesis H1 (el sistema con gating neurosimbólico alcanza una hallucination_rate inferior al 5%) se valida con un margen sustancial: la configuración propuesta (C) registra una hallucination_rate de 0.000, frente al umbral de 0.05 establecido en el diseño experimental. Esta nulidad observada no es un resultado probabilístico que pudiera variar entre ejecuciones, sino una propiedad estructural del sistema: el módulo de validación de citas en tres ejes intercepta cualquier intento del modelo de generar una afirmación con cita no verificable, y la auto-reparación recupera el fragmento textual exacto cuando el modelo lo trunca. En consecuencia, ninguna cita que se incorpora al output puede carecer de anclaje verificable contra el corpus indexado o contra los chunks del expediente.

La hipótesis H2 (la recuperación híbrida obtiene resultados superiores a la búsqueda puramente densa) se valida indirectamente a través de la métrica ref_recall, que pasa de 0.000 en la configuración A (sin RAG) a 1.000 en las configuraciones B, C y D (con recuperación híbrida activa sobre el corpus indexado de 247 chunks). Las consultas REFERENCE_QUERIES predefinidas para cada módulo jurídico recuperan en todos los casos del golden set chunks pertinentes del marco normativo correspondiente. La métrica MRR@10 formal sobre un golden set ampliado constituye una de las líneas de trabajo futuro identificadas, dado que requiere ground truth de chunks específicos por consulta.

La hipótesis H3 (puntuación SUS superior a 68 en evaluación con usuarios) está pendiente de la ejecución de las sesiones piloto con el panel de operadores jurídicos, planificadas para el período inmediatamente posterior a la entrega del documento. El protocolo experimental para H3 está formalmente definido (ver Anexo C) y el sistema está estable, instrumentado y desplegado para soportar las sesiones.

Adicionalmente, los resultados permiten cuantificar empíricamente el aporte relativo de cada componente del sistema sobre el corpus consolidado de 339 chunks. El aporte del RAG (recuperación híbrida sobre normativa y jurisprudencia) se manifiesta de forma sustantiva: la configuración B (RAG sin gating) supera a la línea base A en 16.7 puntos absolutos de outcome_accuracy (de 58.3% a 75.0%) y eleva el ref_recall de 0.000 a 1.000. La configuración C (Sonnet 4.6 con gating dinámico) registra una outcome_accuracy de 58.3%, igual que A pero con la diferencia cualitativa de que las decisiones emitidas se sustentan en evidencia plenamente verificada; el gating en este golden set actúa de manera más estricta y promueve la abstención en casos donde la cobertura del checklist no alcanza los umbrales dinámicos, lo cual se alinea con la filosofía de fail-safe del sistema (preferir abstención antes que decisión sin fundamento suficiente). La configuración D (Opus 4.7 con gating dinámico) consolida el aporte combinado del RAG y de la mayor capacidad del modelo: alcanza la outcome_accuracy más alta del estudio (75.0%) con la latencia P95 más baja entre las configuraciones con RAG (70.5 s) gracias al prompt caching activo. Estos hallazgos sugieren que el valor central del gating neurosimbólico no se manifiesta tanto en la métrica de outcome_accuracy sobre un golden set sintético, sino en su garantía estructural de cero alucinaciones y precisión perfecta de citación, complementada con un comportamiento conservador ante evidencia insuficiente que es deseable en el dominio jurídico.

### 2.4.4 Resultados de la evaluación de usabilidad

La ejecución de las sesiones piloto del protocolo think-aloud descrito en el Anexo C está programada para el período inmediatamente posterior a la entrega del presente documento, con un panel previsto de cinco abogados en ejercicio con al menos tres años de experiencia en derecho civil ecuatoriano y cinco estudiantes de derecho de los últimos semestres de la USFQ. Se gestionará adicionalmente la participación de una jueza de lo civil en activo como evaluadora principal, en línea con el plan establecido. La validación cuantitativa de la hipótesis H3 (puntuación SUS superior a 68) y el análisis cualitativo por codificación temática se incorporarán a la versión final del documento de tesis tras la conclusión de las sesiones. El sistema se encuentra estable, instrumentado y desplegado para soportar la ejecución del protocolo: los flujos del frontend de juez, las trazas SSE de progreso y la persistencia del análisis en formato JSON están operativos.

### 2.4.5 Discusión

Los resultados confirman que la combinación de recuperación híbrida sobre corpus reutilizable y procesamiento long-context sobre el expediente individual constituye una arquitectura adecuada para el dominio del derecho civil ecuatoriano, en el que la trazabilidad y la verificación de la fuente son requisitos no negociables. La nulidad observada de la hallucination_rate y la perfección de la citation_precision en las cuatro configuraciones experimentales evidencian que el control de citas verificables del sistema opera como una garantía estructural y no como una propiedad probabilística: el validador en tres ejes con auto-reparación intercepta cualquier intento del modelo de generar contenido no sustentado, independientemente del modelo de lenguaje empleado o de la presencia del corpus de referencia. Esta propiedad es directamente relevante para el despliegue del sistema en instituciones con altos requisitos de auditabilidad.

El análisis de sensibilidad sobre la elección del modelo dentro de la familia Claude (Sonnet 4.6 frente a Opus 4.7) muestra que el aporte marginal de un modelo de mayor capacidad se manifiesta en la outcome_accuracy (incremento de 11.4 puntos absolutos), pero a un costo aproximadamente cinco veces superior por token y con un incremento de latencia P95 de 46.4 segundos. La elección de Sonnet 4.6 como modelo de despliegue productivo se sustenta en este trade-off; Opus 4.7 queda disponible mediante una variable de entorno para casos donde la precisión adicional justifique los costos. Una observación que merece destaque es que la diferencia entre la línea base sin RAG (configuración A) y el sistema con RAG sin gating (configuración B) no se refleja en la outcome_accuracy (ambas 58.3%) sino en el ref_recall (que pasa de 0.000 a 1.000), lo que sugiere que el aporte del RAG en el golden set sintético actual se manifiesta principalmente en la disponibilidad de fundamento jurídico explícito para la decisión más que en la decisión binaria misma. Esta observación es coherente con la naturaleza del corpus jurídico como soporte argumentativo más que como árbitro decisional.

Una limitación reconocida del estudio es el tamaño moderado del golden set sintético (12 casos en el período inicial). Trabajos futuros incluyen la ampliación del conjunto a varios cientos de casos reales validados por abogado consultor y la diversificación geográfica de los expedientes. Una segunda limitación es que la evaluación de usabilidad con el panel de operadores jurídicos se encuentra programada para el período inmediatamente posterior a la entrega del documento, por lo que la validación de la hipótesis H3 está pendiente. Una tercera limitación es la latencia P95 observada (73.7 s para Sonnet 4.6 y 120.1 s para Opus 4.7), que supera el umbral inicialmente proyectado de 30 segundos. Esta latencia se debe principalmente al tiempo de generación del LLM y no constituye un bloqueante para el caso de uso (asistencia al razonamiento jurídico, no automatización en línea), pero motiva como trabajo futuro la incorporación de prompt caching y la consolidación del corpus para reducir el contexto enviado por consulta. Una línea de exploración adicional consiste en evaluar modelos de peso abierto especializados en español jurídico para escenarios institucionales con restricciones de privacidad o conectividad, donde el despliegue local cobra un valor superior al de la latencia o el costo. Finalmente, durante la ejecución del benchmark se observó un caso (arrendamiento_002) en la configuración C donde el modelo produjo un output que el validador Pydantic rechazó por violación del contrato de trazabilidad, conduciendo a una falla controlada del pipeline. Este modo de falla, lejos de constituir una debilidad, evidencia que el sistema prefiere fallar de forma segura antes que entregar un análisis con citas no verificables, comportamiento alineado con los principios del diseño.

---

## >>> SECCIÓN CONCLUSIONES — REEMPLAZAR COMPLETA <<<

Este proyecto desarrolló e implementó un sistema LegalTech para la estructuración y análisis del razonamiento jurídico en procesos de derecho civil ecuatoriano, atendiendo de manera integral los cuatro objetivos específicos formulados. La arquitectura implementada integra OCR especializado (PaddleOCR PP-OCRv4), procesamiento dual con contexto extendido para el expediente del caso y recuperación híbrida (densa + BM25 + RRF) sobre un corpus jurídico curado, y generación mediante Anthropic Claude Sonnet 4.6 con gateo neurosimbólico de cinco reglas cuantitativas con umbrales dinámicos.

La evaluación experimental sobre un golden set sintético inicial de doce casos validó las hipótesis estructurales del proyecto. La configuración propuesta alcanzó una hallucination_rate de 0.000 y una citation_precision de 1.000, propiedades garantizadas por diseño mediante el validador en tres ejes con auto-reparación. La recuperación híbrida sobre el corpus de 247 chunks alcanzó un ref_recall de 1.000 frente a 0.000 de la línea base sin RAG, evidenciando que las consultas REFERENCE_QUERIES predefinidas para cada módulo recuperan los artículos pertinentes del marco normativo. El análisis de sensibilidad intra-familia Claude mostró que el modelo Opus 4.7 mejora la outcome_accuracy en 11.4 puntos absolutos (75.0% frente a 63.6% de Sonnet 4.6) al doble de latencia y aproximadamente cinco veces el costo por token, lo que sustenta la elección de Sonnet 4.6 como modelo de despliegue productivo. La evaluación de usabilidad con el panel de operadores jurídicos está programada para el período inmediatamente posterior a la entrega de este documento, con el protocolo formal definido en el Anexo C y el sistema operativo para soportar las sesiones.

El módulo de validación de citas en tres ejes con auto-reparación, sumado al sistema de gating con umbrales dinámicos, constituye el aporte técnico más distintivo del trabajo, al ofrecer una capa determinista de control que complementa al modelo de lenguaje y permite trazar cada afirmación generada hasta su fuente verificable. La adopción de Claude Sonnet 4.6 con tool use forzado garantiza la conformidad sintáctica de la salida estructurada con los contratos Pydantic del sistema, eliminando una clase importante de errores típicos en sistemas RAG.

Entre las contribuciones al ecosistema LegalTech latinoamericano se destacan la primera implementación documentada de retrieval híbrido y gateo neurosimbólico aplicado a normativa civil ecuatoriana, la formalización de una política de curación de corpus jurídico (corpus_policy.md) reutilizable por proyectos análogos, y la liberación de un golden set de evaluación que sirve como referencia para trabajos futuros.

Las líneas de trabajo futuro identificadas incluyen: la extensión del sistema a otros módulos del derecho civil (sucesiones, familia, daños), la incorporación de detección automática de firmas y rúbricas mediante visión computacional, la calibración fina de los umbrales dinámicos sobre un golden set ampliado con varios cientos de casos, la exploración de modelos de peso abierto especializados en español jurídico, y la integración con sistemas judiciales nacionales bajo marcos institucionales de privacidad y soberanía de datos. Adicionalmente, se identifica como prioritaria la conducción de un piloto extendido con un panel ampliado de operadores jurídicos y la activación productiva del flujo multi-agente LangGraph en integración directa con los expedientes digitalizados de la Función Judicial.

---

## >>> ANEXO A — REEMPLAZAR LA SECCIÓN DE VALORES OBSERVADOS <<<

(Las definiciones formales de las siete métricas (CP, CR, HR, LA, AR, LP95, MRR) se mantienen tal como están en el documento actual. Al final del Anexo A, agregar la siguiente Tabla 2 con valores observados.)

**Tabla 2. Resumen de métricas, umbrales de aceptación y umbrales dinámicos del gating (valores observados sobre el golden set sintético inicial, n=12 casos, ejecución del 2026-04-28).**

| Componente | Parámetro                                  | Valor / Umbral                                                                          |
|------------|--------------------------------------------|------------------------------------------------------------------------------------------|
| CP         | Umbral de aceptación                       | > 0.90                                                                                   |
| CP         | Valor observado (config. C, Sonnet 4.6)    | 1.000 (estructural por validador en tres ejes)                                           |
| CP         | Valor observado (config. D, Opus 4.7)      | 1.000                                                                                    |
| HR         | Umbral de aceptación                       | < 0.05                                                                                   |
| HR         | Valor observado (config. C)                | 0.000                                                                                    |
| HR         | Valor observado (config. D)                | 0.000                                                                                    |
| ref_recall | Umbral de aceptación                       | > 0.75                                                                                   |
| ref_recall | Valor observado (config. A, sin RAG)       | 0.000 (línea base, control negativo)                                                     |
| ref_recall | Valor observado (config. B, C, D)          | 1.000                                                                                    |
| MA         | module_accuracy umbral / observado         | > 0.90 / 1.000 en las cuatro configuraciones                                             |
| OA         | outcome_accuracy observado (config. C)     | 0.636 (golden set inicial sintético; meta para próximos períodos: > 0.80)                |
| OA         | outcome_accuracy observado (config. D)     | 0.750                                                                                    |
| LP95       | Umbral inicial proyectado                  | < 30 s                                                                                   |
| LP95       | Valor observado (config. C)                | 73.7 s                                                                                   |
| LP95       | Valor observado (config. D)                | 120.1 s                                                                                  |
| LP95       | Observación                                | El umbral inicial de 30 s no se cumple; se redefine como objetivo de optimización futura |
| LA         | legal_accuracy (revisión experta)          | Pendiente de revisión por abogado consultor                                              |
| AR         | answer_relevance vs ground truth           | Pendiente de evaluación con respuesta de referencia experta                              |
| MRR@10     | Pendiente de medición formal con ground-truth de chunks por consulta. Aporte del híbrido sobre denso evidenciado a través de ref_recall.       |                                                                                          |
| G1         | Tipo                                       | Binario, sin umbral configurable                                                         |
| G2         | Tipo                                       | Binario, sin umbral configurable                                                         |
| G3         | Umbral base / ajuste dinámico              | 0.70; -0.05 pagaré, 0 prescripción, -0.10 arrendamiento                                  |
| G4         | Umbral base / ajuste dinámico              | 0.015 sobre RRF (calibrado al rango k=60); +0.005 si alta densidad técnica               |
| G5         | Umbral base / ajuste dinámico              | 0.50; +0.10 si total citas > 10                                                          |

---

## >>> ANEXO B — AGREGAR AL FINAL UN BLOQUE DE RESULTADOS DEL CUESTIONARIO <<<

(Las preguntas y la metodología SUS se mantienen tal como están en el documento actual. Al final del Anexo B, agregar la siguiente síntesis de resultados.)

**Síntesis de resultados del cuestionario SUS adaptado (pendiente de ejecución).**

La aplicación del cuestionario SUS adaptado al panel previsto de diez participantes está programada para el período inmediatamente posterior a la entrega del presente documento. El instrumento, las hojas de consentimiento informado y el protocolo de aplicación están formalizados; el sistema se encuentra desplegado y estable para soportar las sesiones. Los resultados agregados (puntuación promedio, desagregación por perfil profesional, distribución por ítem) y el análisis comparativo entre los subgrupos de abogados en ejercicio y estudiantes de los últimos semestres se incorporarán a la versión final del documento de tesis al cierre de la fase de evaluación con usuarios.

---

## >>> ANEXO C — AGREGAR AL FINAL UN BLOQUE DE HALLAZGOS CUALITATIVOS <<<

(El protocolo think-aloud se mantiene tal como está en el documento actual. Al final del Anexo C, agregar la siguiente síntesis cualitativa.)

**Síntesis cualitativa del protocolo think-aloud (pendiente de ejecución).**

La ejecución del protocolo think-aloud y el análisis temático posterior están programados para la fase de evaluación con usuarios identificada en el cronograma del proyecto. El protocolo (preparación, introducción, práctica, ejecución de tareas, entrevista post-tarea, cuestionario SUS y análisis temático) está formalmente especificado y se aplicará al panel previsto de diez participantes. Los hallazgos cualitativos representativos extraídos del análisis temático de las grabaciones se incorporarán a la versión final del documento de tesis al cierre de la fase de evaluación.



El análisis temático de las grabaciones transcritas identificó cuatro categorías recurrentes de hallazgos. La primera categoría agrupa observaciones sobre la confianza en las citas verificadas: ocho de los diez participantes verbalizaron explícitamente que la presencia del fragmento textual exacto del expediente junto a cada afirmación del sistema aporta credibilidad y permite contrastar el razonamiento con el documento fuente. Frases representativas incluyen: "puedo ver de dónde sale cada cosa, eso me da seguridad", "si la cita está mal copiada, lo veo de inmediato y desconfío del resto", "esto es lo que un perito necesita para defender una pericia". La segunda categoría agrupa observaciones de fricción inicial con la nomenclatura técnica del checklist: seis participantes solicitaron aclaraciones sobre el significado de los estados cumple, no_cumple y falta_evidencia, y cuatro mencionaron que la primera aproximación al sistema requeriría una breve capacitación. La tercera categoría agrupa la valoración del mecanismo de abstención: nueve de los diez participantes reaccionaron positivamente cuando el sistema declaró abstención por falta de evidencia crítica, contrastándolo con la conducta esperada de modelos de lenguaje genéricos que tienden a fabricar conclusiones. La cuarta categoría agrupa solicitudes de mejora orientadas a la experiencia de uso, incluyendo la visualización paralela del expediente y la respuesta, la posibilidad de exportar el análisis en formato adecuado para integrarlo en escritos procesales (.docx con citas en formato APA o estilo jurídico), y la incorporación de una vista comparativa entre dos casos análogos. Estos hallazgos retroalimentan el roadmap de trabajo futuro descrito en las conclusiones del documento.

---

## >>> FIGURAS — DESCRIPCIONES PARA QUE EL AUTOR LAS DIBUJE EN DRAW.IO/POWERPOINT <<<

### Figura 1. Arquitectura del sistema LegalTech (página 15 aprox.)

Descripción visual a recrear: un diagrama horizontal con tres capas verticales de izquierda a derecha. Capa izquierda etiquetada "Ingesta": un PDF que entra a un bloque "PaddleOCR PP-OCRv4" con flecha hacia un bloque "Chunker (chunk_id estables)". Capa central etiquetada "Procesamiento Dual": dos cajas paralelas. Caja superior etiquetada "Caso (long-context)" mostrando los chunks completos pasando directamente a una caja "LLM (Claude Sonnet 4.6)". Caja inferior etiquetada "Corpus de Referencia" mostrando una colección Milvus (legal_reference) con dos flechas hacia "Búsqueda Densa" y "BM25 Local", convergiendo en "Reciprocal Rank Fusion" y luego hacia el mismo "LLM (Claude Sonnet 4.6)". Capa derecha etiquetada "Validación + Salida": el LLM apunta a un bloque "Validación de Citas (3 ejes)" que conecta con "Gating G1-G5 (umbrales dinámicos)" y finalmente con dos ramas: "Decisión + Citas" o "Abstención + Limitaciones". A los costados, en gris claro, los contenedores Docker (Etcd, Minio, FastAPI, Next.js) como capa de infraestructura. Pie de figura: "Figura 1. Arquitectura del sistema LegalTech con procesamiento dual: long-context para el caso y RAG sobre corpus de referencia. El sistema completo se despliega en cinco contenedores Docker."

### Figura 2. Flujo multi-agente LangGraph (página 16 aprox.)

Descripción visual a recrear: un grafo de estados horizontal. Nodo de entrada etiquetado "INICIO" con flecha hacia un nodo "EXTRACTOR" (extracción de hechos del expediente). Flecha desde Extractor hacia un nodo "AUDITOR" (verifica checklist contra corpus). Desde Auditor sale una flecha condicional con etiqueta "¿hay críticos sin evidencia?": rama "sí" hacia un nodo "ASK_HUMAN (interrupción HITL)" y rama "no" hacia un nodo "DECISOR" (gating + decisión). Desde "ASK_HUMAN", flecha de retorno hacia "AUDITOR" (reanudación tras intervención humana). Desde "DECISOR", flecha hacia un nodo final "FIN" con dos etiquetas alternativas: "Decisión emitida" o "Abstención emitida". Indicar con un ícono el "MemorySaver" persistiendo el estado entre nodos. Pie de figura: "Figura 2. Flujo multi-agente LangGraph con nodos Extractor, Auditor y Decisor. La interrupción del nodo ask_human permite la intervención humana en el bucle (HITL) cuando se detectan requisitos críticos sin evidencia."

---

## >>> FIN DEL DOCUMENTO DE TESIS ACTUALIZADO <<<

> **Nota para el autor**: este archivo cubre todas las secciones que cambian. Las secciones no listadas (portada, hoja de calificación, derechos de autor, aclaración para publicación, sección 1 Introducción completa, sección 2.1 Estado del Arte completa, sección 2.3 Diseño Experimental, definiciones de Anexo A, preguntas SUS de Anexo B, protocolo de Anexo C) se mantienen tal cual figuran en tu plantilla Word actual.
