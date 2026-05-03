# Política de Curación y Gestión del Corpus Jurídico
**Proyecto:** Sistema de apoyo tecnológico para la estructuración y análisis del razonamiento jurídico en procesos de derecho civil  
**Jurisdicción:** Ecuador

---

## 1. Alcance y Tipología Documental
Para garantizar que el sistema de Recuperación Aumentada (RAG) opere exclusivamente sobre bases legales verificables y evitar la "alucinación" normativa, el corpus base se limitará a tres tipos de fuentes estrictamente seleccionadas:

1. **Normativa Nacional Vigente:** Extractos del Código Civil, Código Orgánico General de Procesos (COGEP) y leyes conexas relevantes a los módulos seleccionados (prescripción, pagarés, arrendamiento).
2. **Jurisprudencia Vinculante y Resoluciones de Triple Reiteración:** Únicamente decisiones emitidas por la Corte Nacional de Justicia del Ecuador que fijen precedentes de observancia obligatoria sobre los temas tratados.
3. **Doctrina Especializada (Secundaria):** Citas académicas de alta reputación o directrices de la judicatura, utilizadas exclusivamente para definir interpretaciones aceptadas en casos de ambigüedad normativa.

---

## 2. Criterios de Inclusión y Exclusión
*   **Inclusión:** 
    *   Documentos procedentes de repositorios oficiales (Lexis, Registro Oficial, portal de la Corte Nacional).
    *   Documentos que contengan reglas explícitas sobre los requisitos de procedibilidad de los 3 procesos objeto de estudio.
*   **Exclusión:** 
    *   Normativa derogada o declarada inconstitucional.
    *   Jurisprudencia de primera o segunda instancia que no constituya precedente obligatorio.
    *   Borradores de proyectos de ley o resoluciones no en firme.

---

## 3. Metadatos Mínimos Obligatorios (Schema Base)
Todo documento o "chunk" introducido en el sistema (Milvus) deberá estar etiquetado con el siguiente esquema de metadatos obligatorio para permitir filtros (pre-filtering) antes de la búsqueda vectorial:

*   `doc_id`: Hash único o identificador inmutable.
*   `doc_type`: `norma` | `jurisprudencia` | `doctrina` | `caso_usuario`.
*   `jurisdiction`: `Ecuador` (o jurisdicción provincial si aplica).
*   `module`: `pagare` | `prescripcion` | `arrendamiento` | `general`.
*   `source_label`: Nombre del cuerpo legal (ej. "Código Civil, Art. X").
*   `is_active`: Booleano que confirma su vigencia legal actual.
*   `date`: Fecha de publicación o última reforma.

---

## 4. Estrategia de Versionado y Actualización (Corpus Lifecycle)
El corpus no es estático y estará sujeto al siguiente modelo de versionado:
1. **Snapshots:** El corpus completo se congelará en *snapshots* (ej. `v1.2026.01`). Cada respuesta generada por el sistema registrará qué versión del corpus utilizó, asegurando reproducibilidad frente a reformas legislativas futuras.
2. **Auditoría:** Cada inserción, actualización o baja lógica de un fragmento de texto deberá registrarse, indicando la razón (ej. "Derogatoria del Art. X mediante Registro Oficial Y").
