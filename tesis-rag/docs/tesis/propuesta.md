COLEGIO DE CIENCIAS E INGENIERÍAS
INGENIERÍA EN CIENCIAS DE LA COMPUTACIÓN
Planificación para el Desarrollo del Proyecto Integrador
Tutor: Felipe Grijalva
Autor: Paulo Cantos
Quito – Ecuador
2026
 UNIVERSIDAD SAN FRANCISCO DE QUITO
Ingeniería en Ciencias de la Computación
1
1. Título del Proyecto:
Sistema de apoyo tecnológico para la estructuración y análisis del razonamiento jurídico en
procesos de derecho civil
2. Relevancia y Justificación:
En el día a día del derecho civil, jueces y abogados nos enfrentamos a una carga masiva de análisis
documental: identificar hechos, validar requisitos y estructurar la lógica jurídica antes de escribir una
sola línea de sentencia. Si bien cada litigio es un mundo, la práctica revela una realidad agotadora: los
escenarios se repiten. Siempre volvemos a lo mismo: revisar fechas, validar requisitos procesales y
asegurar la coherencia mínima del alegato.
En Ecuador, además, la carga de trabajo y los tiempos de respuesta suelen ser un problema real. Muchas
veces el tiempo empleado para resolver casos no está solo en la etapa de decisión, sino en tareas previas
que consumen energía y atención: leer grandes cantidades de texto, ubicar lo importante, detectar qué
falta y estructurar el análisis con orden. Esto no significa que el derecho sea mecánico ni que se pueda
reemplazar a un juez o un abogado, sino que hay partes del proceso que se podrían apoyar con
herramientas tecnológicas para ahorrar tiempo y reducir la carga mental.
Por eso, la motivación de este proyecto es construir una herramienta LegalTech que sirva como apoyo
en esa etapa previa: ayudar a ordenar la información, guiar el análisis y señalar qué datos faltan para
poder razonar con claridad. El sistema no busca tomar decisiones por el usuario, ni decidir un ganador,
sino funcionar como una herramienta de apoyo, donde el operador jurídico siempre mantiene el control
y la responsabilidad final.
Este trabajo es relevante porque une computación y derecho en un problema práctico: mejorar la
eficiencia del análisis y la redacción jurídica sin afectar la independencia del criterio humano. Como
contribución, el proyecto propone un prototipo funcional que puede ser probado con usuarios reales del
ámbito jurídico, para obtener retroalimentación sobre qué aporta, en qué falla y qué tan útil resulta en
escenarios concretos.
3. Objetivos
a. Generales
Optimizar la fase de análisis jurídico en procesos civiles repetitivos mediante una herramienta
tecnológica que sistematice el razonamiento, detecte información relevante y señale vacíos
críticos, garantizando que la tecnología actúe exclusivamente como soporte y nunca como
sustituto del criterio final del operador jurídico
Específicos
• Modelar un flujo de trabajo que replique la lógica real (y no solo teórica) utilizada por
jueces y abogados civiles al enfrentarse a un expediente, capturando los pasos
informales de su razonamiento.
• Construir un prototipo web que procese demandas o sentencias para
estructurar el caso y alertar automáticamente sobre la ausencia de datos
críticos o requisitos de forma.
 UNIVERSIDAD SAN FRANCISCO DE QUITO
Ingeniería en Ciencias de la Computación
2
• Implementar listas de comprobación (checklists) que fuercen una pausa reflexiva antes
de la redacción, asegurando que el usuario valide los requisitos legales manualmente
sin delegar la decisión a la máquina.
• Someter el prototipo a prueba con operadores jurídicos en activo para identificar no
solo su utilidad, sino sus fricciones, puntos ciegos y limitaciones en un juzgado real.
• Medir el impacto real de la herramienta comparando la claridad del análisis y la carga
cognitiva del usuario frente al método manual, más allá de la simple reducción de
tiempo.
4. Estado del Arte
La evolución del LegalTech ha sido radical: hemos pasado de usar software para la simple gestión
administrativa a integrar Inteligencia Artificial en tareas cognitivas complejas como la comparación
normativa y la redacción de borradores jurídicos (World Bank, 2023). Este salto tecnológico se
cimenta en el Procesamiento de Lenguaje Natural Legal (Legal NLP), que ya no solo clasifica
documentos, sino que extrae entidades y predice resultados (Chalkidis et al., 2022).
Para lograrlo, la industria se apoya en arquitecturas robustas como LEGAL-BERT (Chalkidis et al.,
2020) y en técnicas avanzadas de razonamiento guiado (chain-of-thought) que permiten a los modelos
"pensar" paso a paso ante la complejidad de un expediente (Wei et al., 2022; Wang et al., 2022). A
esto se suma el uso de RAG (Retrieval-Augmented Generation), una técnica crucial para anclar las
respuestas de la IA en documentos reales y reducir la invención de datos (Lewis et al., 2020).
Sin embargo, la tecnología no está exenta de peligros críticos. Los modelos generativos pueden sufrir
'alucinaciones', inventando precedentes legales o citas con total confianza, un fenómeno que ya ha
derivado en sanciones reales para abogados (Mata v. Avianca, Inc., 2023),. Además, la inyección de
instrucciones maliciosas (prompt injection) en documentos PDF plantea serios riesgos de seguridad y
confidencialidad (Greshake et al., 2023; NIST, 2023). Por ello, el consenso científico es claro: la
supervisión humana (human-in-the-loop) no es opcional, es obligatoria.
La evidencia científica que respalda este proyecto se articula en cuatro ejes clave:
1. Evaluación especializada: Benchmarks como LexGLUE y LegalBench confirman que el derecho
requiere métricas de evaluación propias, muy distintas a las del lenguaje general (Guha et al., 2023).
2. Análisis contractual: Datasets como CUAD demuestran la viabilidad de extraer cláusulas
automáticamente, una funcionalidad directa para nuestro sistema (Hendrycks et al., 2021).
3. Recuperación de información: Competiciones como COLIEE validan el uso de sistemas para
buscar jurisprudencia pertinente (COLIEE, n.d.).
4. Consistencia lógica: El uso de plantillas de razonamiento estructurado (hechos, norma,
subsunción) es la vía más prometedora para generar borradores verificables (Wei et al., 2022).
Aunque el mercado ofrece asistentes potentes como Lexis+ AI o Harvey, estos presentan una
limitación fundamental para nosotros: están diseñados para el Common Law anglosajón. Carecen de
un entrenamiento profundo en el derecho civil ecuatoriano y priorizan la fluidez de la respuesta sobre
la auditoría paso a paso. Este proyecto busca llenar ese vacío, priorizando la trazabilidad local y la
seguridad jurídica sobre la automatización ciega.
 UNIVERSIDAD SAN FRANCISCO DE QUITO
Ingeniería en Ciencias de la Computación
3
El marco de responsabilidad y cumplimiento en sistemas de justicia incluye gestión de riesgo (NIST,
2023), principios éticos (CEPEJ, 2018), y regulación como el EU AI Act que clasifica ciertos usos
como alto riesgo (European Parliament and Council, 2024), aspectos que en Ecuador requieren atención
especial a tratamiento de datos, privacidad y control de acceso pese a la accesibilidad de información
judicial. El aporte esperado del proyecto llena este vacío mediante un prototipo específico para derecho
civil ecuatoriano con flujo guiado por el usuario, extracción automática de información desde
documentos, verificación de requisitos jurídicos por etapas secuenciales (hechos > norma > requisitos
> pruebas > subsunción > borrador), trazabilidad obligatoria de fuentes y "human-in-the-loop" como
control indispensable, buscando reducir tiempos de análisis y estructuración sin sustituir la decisión
profesional.
5. Metodología de Trabajo
El desarrollo de este proyecto se aleja de una ejecución lineal simple para adoptar una estrategia de
ingeniería iterativa y modular, estructurada en cinco fases críticas que transforman la teoría jurídica
en una herramienta funcional y auditable:
Fase 1: Deconstrucción Jurídica y Preparación de Datos (Ingesta)
El punto de partida no será una revisión bibliográfica pasiva, sino una deconstrucción activa del
estado del arte en LegalTech y Legal NLP. Definiremos los requisitos funcionales diseccionando tres
procesos civiles de alta fricción: ejecución de pagarés, terminación de contratos de arrendamiento y
prescripción. Para que el sistema "entienda" estos casos, implementaremos una ingesta de
documentos quirúrgica: utilizaremos herramientas como Docling y Unstructured para descomponer
PDFs complejos en fragmentos (chunks) "AI-ready", normalizándolos a JSON y activando OCR solo
cuando sea estrictamente necesario. Este paso es vital para evitar que la "basura de entrada" genere
"basura de salida", un principio básico para mitigar errores en modelos de lenguaje.
Fase 2: Arquitectura de Búsqueda Vectorial (El Cerebro)
Una vez estructurada la información, construiremos un motor de búsqueda híbrido capaz de
"semantizar" el derecho. No nos limitaremos a guardar texto; utilizaremos Milvus como base de datos
vectorial para indexar la normativa y jurisprudencia curada. Aquí, pondremos a competir modelos de
embeddings de alto rendimiento (como VoyageAI, OpenAI y BAAI) para determinar cuál captura
mejor los matices del derecho civil ecuatoriano. El objetivo es crear índices que permitan una
recuperación de información precisa, combinando la búsqueda vectorial con filtros de metadatos,
asegurando que el sistema tenga una "memoria" fiable y no invente referencias.
Fase 3: Recuperación de Evidencia y "Grounding" (Anclaje)
Para combatir las alucinaciones —ese riesgo crítico donde la IA inventa precedentes,—,
implementaremos un sistema RAG (Recuperación Aumentada por Generación) estricto. El sistema no
responderá de memoria; ante cada consulta, ejecutará una búsqueda híbrida y aplicará un re-ranking
agresivo (evaluando tecnologías como Cohere o Voyage) para filtrar el ruido. Si el "paquete de
contexto" recuperado no contiene evidencia suficiente (entre 8 y 15 chunks validados), el sistema
estará programado para detenerse y alertar al usuario sobre la falta de información, en lugar de
intentar fabular una respuesta plausible pero falsa.
 UNIVERSIDAD SAN FRANCISCO DE QUITO
Ingeniería en Ciencias de la Computación
4
Fase 4: Orquestación Agéntica y Control Humano (HITL)
El núcleo del razonamiento no será un simple chat, sino un flujo de trabajo orquestado por
LangGraph que coordina "mini-agentes" especializados. Diseñaremos un Agente de Hechos para
extraer datos, un Agente de Checklist para validar requisitos procesales y un Agente de Decisión que
solo se activará si la evidencia está completa. Para garantizar salidas estructuradas y evitar la
verborrea típica de los LLMs, forzaremos el formato de respuesta mediante JSON Schema y
validaciones con Pydantic. Todo este flujo opera bajo la filosofía de interacción crítica escalonada
(Human-in-the-Loop): la IA propone y estructura, pero el operador jurídico es quien valida cada paso,
manteniendo la responsabilidad ética y legal de la decisión final.
Fase 5: Evaluación de Estrés y Métricas de Fidelidad
Finalmente, someteremos el prototipo a un escrutinio riguroso. No bastará con que "parezca que
funciona"; utilizaremos marcos de evaluación como Ragas y OpenEvals para medir matemáticamente
la fidelidad (¿la respuesta se apega al texto recuperado?) y la precisión de las citas. Compararemos el
desempeño del sistema frente a un "Golden Set" de casos controlados y realizaremos pruebas piloto
con jueces y abogados reales. Estas pruebas medirán no solo la reducción de tiempos, sino la carga
cognitiva y la capacidad del sistema para señalar vacíos de información, asegurando que la
herramienta cumpla con los estándares de transparencia y explicabilidad exigidos en el ámbito legal.
6. Sumario de Contenidos
Introducción
1. Contexto del problema en el derecho civil ecuatoriano y motivación del proyecto.
2. Planteamiento del problema y brecha entre herramientas administrativas y apoyo al
razonamiento jurídico.
3. Objetivo general y objetivos específicos.
4. Alcance y delimitaciones del proyecto prescripción, pagarés, terminación de contrato de
arrendamiento; enfoque human-in-the-loop; uso restringido a fuentes públicas y casos
cerrados).
5. Metodología general del proyecto y criterios de evaluación.
6. Estructura del documento.
Estado del arte
1. Evolución de LegalTech y uso de IA en tareas jurídicas (búsqueda, resumen, borradores).
2. Se analizará cómo el Procesamiento de Lenguaje Natural (NLP) ha saltado de la simple
clasificación de documentos a tareas complejas como la extracción de argumentos y
entidades legales. No nos limitaremos a modelos generales, sino que revisaremos
arquitecturas especializadas y el auge de la generación controlada para evitar alucinaciones.
3. Modelos y enfoques relevantes: modelos especializados en derecho, LLMs y generación
controlada.
4. Recuperación y generación con trazabilidad (RAG) aplicada a derecho: beneficios, límites y
riesgos.
5. Benchmarks y datasets relevantes (por ejemplo, evaluación de comprensión legal, extracción
contractual, recuperación de jurisprudencia).
 UNIVERSIDAD SAN FRANCISCO DE QUITO
Ingeniería en Ciencias de la Computación
5
6. Riesgos y consideraciones éticas, privacidad y seguridad (alucinaciones, confidencialidad,
prompt injection, control humano).
7. Soluciones comerciales existentes y limitaciones para el contexto ecuatoriano.
8. Síntesis del vacío y contribución del proyecto.
Descripción de la propuesta
1. Visión de producto: herramienta web de apoyo al razonamiento jurídico, sin reemplazar
decisiones.
2. Usuarios objetivo y escenarios de uso (abogados, jueces, asistentes jurídicos; análisis previo a
la redacción).
3. Alcance por módulos y justificación de selección (prescripción, pagarés, terminación de
contrato de arrendamiento).
4. Flujo funcional del sistema: ingreso de texto/PDF, extracción, clasificación o selección de
módulo, preguntas de seguimiento, checklist, generación de análisis estructurado y
borradores.
5. Modelo de razonamiento estructurado por etapas y reglas para detección de información
faltante.
6. Diseño de trazabilidad y advertencias (qué puede concluirse y qué no; fuentes y soporte).
7. Uso de RAG: propósito, tipo de fuentes, criterios de curación y límites (anclar y explicar, no
decidir).
8. Requisitos no funcionales: seguridad, privacidad, control de acceso, costos, rendimiento y
mantenibilidad.
9. Principios de diseño de ingeniería y estándares de referencia considerados.
Desarrollo del prototipo
1. Arquitectura general y componentes principales (frontend, backend, base de datos, módulo de
extracción, módulo de razonamiento, módulo de RAG, exportación).
2. Diseño de interfaz y experiencia guiada (modo “sé el módulo” y modo “no sé qué tengo”).
3. Implementación del procesamiento de documentos (PDF/texto), extracción de datos y
normalización.
4. Implementación de los tres módulos jurídicos:
a) Prescripción: variables de tiempo, interrupción/suspensión y salidas.
b) Pagarés: requisitos del título, legitimación, exigibilidad y salidas.
c) Terminación de contrato de arrendamiento: causales de procedencia, estructura de análisis
y borradores.
5. Implementación de RAG: indexación/consulta, formato de citas y trazabilidad en la respuesta.
6. Exportación de resultados (texto/PDF) y registro de interacciones para auditoría básica.
7. Controles de seguridad y privacidad (acceso, retención de datos, mitigaciones ante prompt
injection, límites de uso).
8. Pruebas técnicas (unitarias e integración) y criterios de aceptación del prototipo.
Experimentos y análisis de resultados
1. Diseño experimental y preguntas de evaluación (utilidad, tiempo, completitud, trazabilidad,
usabilidad).
 UNIVERSIDAD SAN FRANCISCO DE QUITO
Ingeniería en Ciencias de la Computación
6
2. Conjunto de casos de prueba y criterios de selección (documentos públicos/casos cerrados o
ejemplos controlados).
3. Protocolo de evaluación con operadores jurídicos (tareas, tiempos, instrumentos de encuesta).
4. Métricas cuantitativas: tiempo de análisis, número de faltantes detectados, consistencia de
outputs, tasa de errores críticos (p. ej. citas inexistentes).
5. Evidencia cualitativa: percepción de utilidad, claridad del flujo, facilidad de uso, confianza
calibrada y límites.
6. Resultados por módulo y comparación entre módulos.
7. Discusión: interpretación de resultados, principales fallos, amenazas a la validez y
limitaciones.
Conclusiones y trabajo futuro
1. Conclusiones respecto a los objetivos y al aporte del proyecto en el contexto ecuatoriano.
2. Resumen de hallazgos del piloto y del desempeño del prototipo (fortalezas y debilidades).
3. Implicaciones prácticas y consideraciones éticas (human-in-the-loop, uso responsable, control
de acceso).
4. Trabajo futuro: ampliación de módulos, mejora de extracción y detección de faltantes,
mejores estrategias de trazabilidad, mejora UX, evaluación con muestras mayores y otros
operadores, adaptación a nuevas fuentes y mejoras de seguridad.
5. Recomendaciones para despliegue real y sostenibilidad (costos, gobernanza del corpus,
mantenimiento).
7. Recursos
a. Humanos
La ejecución del proyecto se sustenta en una tríada de supervisión académica, validación
experta e inmersión contextual:
• Dirección Académica: El desarrollo técnico y metodológico estará bajo la supervisión
directa de Felipe Grijalva, mi tutor de tesis, asegurando que la arquitectura del software
cumpla con el rigor de la ingeniería.
• Validación en "Trinchera": Para la prueba funcional, cuento con un activo invaluable: el
respaldo de una jueza de lo civil en activo. Esta colaboración tiene un matiz personal
clave: al ser mi madre, actuará como una usuaria beta crítica y sin filtros, sometiendo el
flujo de razonamiento de la herramienta a un escrutinio real y severo, lejos de la
complacencia de un tester estándar.
• Inmersión LegalTech: Para afinar el "olfato" jurídico del sistema, complemento mi
formación técnica asistiendo como oyente activo a cátedras especializadas en LegalTech,
capturando de primera mano las fricciones reales entre el derecho y la tecnología.
b. Materiales
Para el desarrollo del proyecto utilizaré mi computador personal para diseño,
implementación, pruebas y documentación. Adicionalmente, cuento con acceso autorizado a
infraestructura de cómputo con GPU (DGX, A100 y H200), que se utilizará para pruebas
 UNIVERSIDAD SAN FRANCISCO DE QUITO
Ingeniería en Ciencias de la Computación
7
específicas y experimentación técnica si se requiere evaluar alternativas locales o
comparativas, sin que el funcionamiento base del prototipo dependa obligatoriamente de ese
hardware. Como el sistema se presentará como un servicio web disponible en línea para
pruebas con usuarios externos, se empleará infraestructura de servidor para despliegue y
acceso remoto, junto con almacenamiento y herramientas necesarias para mantener el corpus
curado de normativa y jurisprudencia y su indexación para recuperación. En el diseño se
considera que los documentos cargados por los usuarios se procesarán únicamente para
generar el resultado y no se conservarán como almacenamiento permanente
c. Económicos
Este es un proyecto de autofinanciación estratégica. He proyectado un presupuesto techo de
300 USD, gestionado bajo principios de eficiencia:
• Destino del Capital: La inversión se inyectará quirúrgicamente en el consumo de tokens para
las APIs de los modelos de lenguaje (costos de inferencia) y en servicios de hosting para el
despliegue del piloto.
• Optimización: No habrá gasto en hardware (aprovechando la infraestructura de laboratorio
disponible). El uso de servicios de pago se activará exclusivamente durante la ventana de
evaluación piloto, priorizando en las fases tempranas el uso de alternativas open source o capas
gratuitas para maximizar la sostenibilidad del desarrollo.
8. Cronograma de Actividades
2026
Actividades 1 2 3 4 5
A1: Documento de planificación (plantilla completa) X
A2: Estado del arte (lectura, matriz de fuentes, síntesis) X X
A3: Delimitación jurídica y diseño de módulos (M1–
M3) X X
A4: Curación del corpus (normativa/jurisprudencia
seleccionada) X X
A5: Diseño de la solución (arquitectura, flujo UX
guiado, trazabilidad) X X
A6: Desarrollo del prototipo web (base funcional) X X
A7: Implementación de módulos en el prototipo (M1–
M3) X X
A8: Pruebas técnicas y ajustes (calidad, seguridad
básica, costos) X X
 UNIVERSIDAD SAN FRANCISCO DE QUITO
Ingeniería en Ciencias de la Computación
8
A9: Piloto con usuarios (mamá jueza + jueces/amigos)
y feedback X X
A10: Documento final y anexos (resultados, discusión,
conclusiones) X X X
A11: Preparación de presentación (diapositivas + demo
+ ensayo) X
9. Entregables
Durante el período de trabajo se entregarán productos verificables que evidencien el avance del
proyecto. En primer lugar, se entregará el documento de planificación completo, incluyendo el
planteamiento del problema, objetivos, alcance, metodología, cronograma, recursos y presupuesto.
Como soporte del marco teórico, se entregará una matriz de estado del arte con las fuentes revisadas y
una síntesis del análisis realizado (vacíos identificados y decisiones de diseño derivadas). Para sustentar
el enfoque jurídico del sistema, se entregarán fichas de diseño de los tres módulos seleccionados
(prescripción, pagarés y terminación de contrato de arrendamiento), que incluirán los datos mínimos
requeridos, listas de verificación de requisitos, preguntas de seguimiento y estructura estándar de salida.
En la etapa de desarrollo, se entregará un prototipo web funcional con acceso mediante enlace, que
permita ingresar texto o documentos, guiar al usuario con preguntas cuando falte información y generar
un resultado estructurado con borradores de redacción, advertencias y trazabilidad. También se
entregará el corpus curado de normativa y jurisprudencia utilizado para el sistema de recuperación
(RAG), junto con la documentación de su proceso de selección y preparación. Como evidencia de
calidad, se entregará un conjunto de casos de prueba y resultados de pruebas técnicas básicas
(funcionalidad, consistencia y controles mínimos de seguridad y costos). Finalmente, se entregará el
informe de evaluación piloto con retroalimentación de usuarios (jueces/abogados), el análisis de
resultados, el documento final del proyecto integrador y los anexos necesarios (capturas, flujos,
instrucciones de uso y evidencias de funcionamiento).
 UNIVERSIDAD SAN FRANCISCO DE QUITO
Ingeniería en Ciencias de la Computación
9
10. Referencias
[1] .R. Maroz, “Digitizing Court Systems: Benefits and Limitations,” Global Indicators Briefs, no. 25,
World Bank, Dec. 22, 2023. [Online]. Available:
https://documents1.worldbank.org/curated/en/099825001082425972/pdf/IDU1f91ae60616eb614f
d61866c1278bcc8c700e.pdf. Accessed: Jan. 28, 2026.
[2] I. Chalkidis et al., “LexGLUE: A Benchmark Dataset for Legal Language Understanding in
English,” in Proc. 60th Annu. Meeting Assoc. Comput. Linguist. (ACL), 2022, pp. 4310–4330.
[Online]. Available: https://aclanthology.org/2022.acl-long.297/. Accessed: Jan. 28, 2026.
[3] I. Chalkidis, M. Fergadiotis, P. Malakasiotis, N. Aletras, and I. Androutsopoulos, “LEGAL-BERT:
The Muppets straight out of Law School,” in Findings of the Assoc. for Comput. Linguist.: EMNLP
2020, 2020, pp. 2898–2904. [Online]. Available: https://aclanthology.org/2020.findingsemnlp.261.pdf. Accessed: Jan. 28, 2026.
[4] J. Wei, X. Wang, D. Schuurmans, M. Bosma, B. Ichter, F. Xia, E. Chi, Q. Le, and D. Zhou, “Chainof-Thought Prompting Elicits Reasoning in Large Language Models,” arXiv:2201.11903, 2022.
[Online]. Available: https://arxiv.org/abs/2201.11903. Accessed: Jan. 28, 2026.
[5] X. Wang, J. Wei, D. Schuurmans, Q. Le, E. Chi, S. Narang, A. Chowdhery, and D. Zhou, “SelfConsistency Improves Chain of Thought Reasoning in Language Models,” arXiv:2203.11171,
2022. [Online]. Available: https://arxiv.org/abs/2203.11171. Accessed: Jan. 28, 2026.
[6] P. Lewis et al., “Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks,”
arXiv:2005.11401, 2020. [Online]. Available: https://arxiv.org/abs/2005.11401. Accessed: Jan. 28,
2026.
[7] Mata v. Avianca, Inc., 678 F. Supp. 3d 443 (S.D.N.Y. Jun. 22, 2023).
[8] K. Greshake, S. Abdelnabi, S. Mishra, C. Endres, T. Holz, and M. Fritz, “Not what you’ve signed
up for: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection,”
arXiv:2302.12173, 2023. [Online]. Available: https://arxiv.org/abs/2302.12173. Accessed: Jan. 28,
2026.
[9] National Institute of Standards and Technology (NIST), “Artificial Intelligence Risk Management
Framework (AI RMF 1.0),” NIST AI 100-1, Jan. 2023. [Online]. Available:
https://www.nist.gov/itl/ai-risk-management-framework. Accessed: Jan. 28, 2026.
[10] N. Guha et al., “LegalBench: A Collaboratively Built Benchmark for Measuring Legal Reasoning
in Large Language Models,” arXiv:2308.11462, 2023. [Online]. Available:
https://arxiv.org/abs/2308.11462. Accessed: Jan. 28, 2026.
[11] D. Hendrycks, C. Burns, A. Chen, and S. Ball, “CUAD: An Expert-Annotated NLP Dataset
for Legal Contract Review,” arXiv:2103.06268, 2021. [Online]. Available:
https://arxiv.org/abs/2103.06268. Accessed: Jan. 28, 2026.
[12] COLIEE, “Competition on Legal Information Extraction and Entailment (COLIEE).”
[Online]. Available: https://coliee.org/. Accessed: Jan. 28, 2026.
[13] LexisNexis, “Lexis+ AI.” [Online]. Available: https://www.lexisnexis.com/enus/products/lexis-plus-ai.page. Accessed: Jan. 28, 2026.
[14] Thomson Reuters, “Westlaw (Legal Research Platforms).” [Online]. Available:
https://legal.thomsonreuters.com/en/westlaw. Accessed: Jan. 28, 2026.
[15] Thomson Reuters, “CoCounsel Legal.” [Online]. Available:
https://legal.thomsonreuters.com/en/products/cocounsel-legal. Accessed: Jan. 28, 2026.
[16] Harvey, “Harvey (Legal AI).” [Online]. Available: https://www.harvey.ai/. Accessed: Jan.
28, 2026.
 UNIVERSIDAD SAN FRANCISCO DE QUITO
Ingeniería en Ciencias de la Computación
10
[17] Council of Europe, European Commission for the Efficiency of Justice (CEPEJ),
“European Ethical Charter on the Use of Artificial Intelligence in Judicial Systems and their
Environment,” Dec. 2018. [Online]. Available: https://rm.coe.int/ethical-charter-en-forpublication-4-december-2018/16808f699c. Accessed: Jan. 28, 2026.
[18] European Parliament and Council of the European Union, “Regulation (EU) 2024/1689
(Artificial Intelligence Act),” 2024. [Online]. Available: https://eurlex.europa.eu/eli/reg/2024/1689/oj. Accessed: Jan. 28, 2026.
11. Revisión y firma del tutor del proyecto
Yo, Felipe Grijalva, profesor de la carrera de Ingeniería en Ciencias de la Computación, hago constar
que he revisado y, por lo tanto, apruebo el documento de planificación del proyecto titulado “Sistema
de apoyo tecnológico para la estructuración y análisis del razonamiento jurídico en procesos de
derecho civil” propuesto por el estudiante Paulo Cantos. Por otra parte, me comprometo a proporcionar
al estudiante el soporte necesario y oportuno para el buen desarrollo del proyecto antes mencionado.
Fdo: Felipe Grijalva
Quito, 28 de Enero de 2026
