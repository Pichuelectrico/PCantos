# Análisis bibliométrico del flujo procesal civil — U.J. Civil Cuenca

> Caracterización empírica del despacho de la Dra. Romelia Riera Pallchisaca,
> jueza titular de la Unidad Judicial Civil con sede en Cuenca. Datos extraídos
> automáticamente del Sistema Automatizado de Trámites Judiciales del Ecuador (SATJE)
> mediante un scraper desarrollado como parte de la presente tesis. Período
> analizado: 2022-04 a 2024-04 aproximadamente. Fecha de extracción: 2026-04-29.

## 1. Universo de causas analizadas

- **Causas listadas en el sistema** (sentencia firme registrada en SATJE): **1620**
- **Causas con expediente íntegramente extraído** (todas sus actuaciones): **171** (10.6% de cobertura)
- **Actuaciones procesales totales extraídas**: **29,711**
- **Sentencias firmes con texto completo** (≥5000 caracteres, decisión parseada): **308**
- **Promedio de actuaciones por causa**: **173.7** (mediana 135, rango 11–734)

## 2. Distribución temporal de ingreso

![Distribución temporal](figures/fig1_distribucion_temporal.png)

El análisis cubre **18 meses** consecutivos. La mediana de ingreso mensual fue
**11 causas/mes**, con un máximo de **15** causas
en 2022-11 y un mínimo de **1** en
2024-01.

## 3. Materias jurídicas tramitadas (top 15)

![Distribución por asunto](figures/fig2_distribucion_asuntos.png)

| # | Asunto | Causas | % |
|---|--------|--------|---|
| 1 | COBRO DE PAGARÉ A LA ORDEN | 90 | 52.6% |
| 2 | PRESCRIPCIÓN EXTRAORDINARIA ADQUISITIVA DE DOMINIO | 28 | 16.4% |
| 3 | COBRO DE LETRA DE CAMBIO | 19 | 11.1% |
| 4 | LAS ORDENADAS POR LEY ART. 347 #8 | 16 | 9.4% |
| 5 | COBRO DE DINERO | 3 | 1.8% |
| 6 | CONTRATO DE MUTUO O PRESTAMO | 3 | 1.8% |
| 7 | AMPARO POSESORIO | 2 | 1.2% |
| 8 | CUMPLIMIENTO DE CONTRATO | 2 | 1.2% |
| 9 | PRESCRIPCIÓN ADQUISITIVA DE DOMINIO | 2 | 1.2% |
| 10 | PROHIBICIÓN DE ENAJENAR | 1 | 0.6% |
| 11 | COBRO DE CHEQUE | 1 | 0.6% |
| 12 | FACTURAS O DOCUMENTOS ART. 356 NUM.2 | 1 | 0.6% |
| 13 | RESOLUCIÓN DE CONTRATO | 1 | 0.6% |
| 14 | COBRO DE HONORARIOS DE ABOGADO | 1 | 0.6% |
| 15 | SECUESTRO | 1 | 0.6% |

**Hallazgo central**: el despacho de la jueza Riera está dominado por **juicios
ejecutivos y monitorios sobre obligaciones dinerarias** (cobro de pagaré, letra
de cambio, cheque, mutuo y procedimientos del Art. 347 COGEP). En conjunto, estos
suman aproximadamente el **77% del flujo procesal**, lo que confirma la centralidad
de la materia ejecutiva en la administración de justicia civil ordinaria de cantón.

## 4. Análisis de decisiones en sentencias firmes

![Distribución de decisiones](figures/fig3_decisiones.png)

| Decisión | Casos | % |
|----------|-------|---|
| procedente | 256 | 83.1% |
| improcedente | 52 | 16.9% |

## 5. Cuantías reclamadas por módulo del sistema

![Cuantías por módulo](figures/fig4_cuantias_por_modulo.png)

| Módulo | n | Mediana (USD) | P25 (USD) | P75 (USD) | Mín (USD) | Máx (USD) |
|--------|---|---------------|-----------|-----------|-----------|-----------|
| pagare | 254 | 5,831 | 3,000 | 14,839 | 27 | 600,000 |
| prescripcion | 12 | 537 | 186 | 17,407 | 186 | 68,015 |

## 6. Tiempo de tramitación procesal

![Tiempo de tramitación](figures/fig5_tiempo_tramitacion.png)

Tiempo desde el ingreso de la causa hasta la sentencia firme:
- **Mediana**: 152 días (~5.1 meses)
- **Media**: 177 días
- **P25**: 89 días
- **P75**: 224 días
- **Rango**: 47–489 días

Este indicador es relevante porque establece una línea base empírica del tiempo
real que toma una causa civil ejecutiva en el sistema judicial ecuatoriano, contra
la cual se podría comparar la eficiencia de un sistema asistido como el desarrollado.

## 7. Normativa más citada en las sentencias

Las normas que aparecen con mayor frecuencia en los fundamentos jurídicos de las
sentencias firmes son:

| # | Norma | Citas |
|---|-------|-------|
| 1 | Art. 76 Constitución de la República | 261 |
| 2 | Art. 2 Reglamento par | 258 |
| 3 | Art. 1 Constitución de la República | 253 |
| 4 | Art. 352 Código Orgánico General de Procesos | 227 |
| 5 | Art. 348 Código Orgánico General de procesos | 197 |
| 6 | Art. 107 COGEP | 193 |
| 7 | Art. 187 Código de Comercio | 176 |
| 8 | Art. 164 Código General de Procesos | 67 |
| 9 | Art. 169 Código Orgánico General de Procesos | 55 |
| 10 | Art. 1 Constitución de la república | 53 |
| 11 | Art. 603 Código Civil | 46 |
| 12 | Art. 159 Código General de Procesos | 46 |
| 13 | Art. 353 COGEP | 44 |
| 14 | Art. 56 COGEP | 39 |
| 15 | Art. 107 Código Orgánico General de Procesos | 33 |
| 16 | Art. 114 Código de Comercio | 31 |
| 17 | Art. 619 Código de Comercio | 28 |
| 18 | Art. 347 COGEP | 23 |
| 19 | Art. 159 COGEP | 21 |
| 20 | Art. 1453 Código Civil | 20 |

Esta distribución valida la decisión de incluir prioritariamente en el corpus
de referencia jurídica del sistema RAG: el Código de Comercio (Arts. del pagaré),
el COGEP (Art. 347 procedimiento ejecutivo), y la Constitución (debido proceso).

## 8. Actores procesales frecuentes

Las **instituciones que más demandan** ante este despacho:

| # | Institución | Demandas |
|---|-------------|----------|
| 1 | BANCO PICHINCHA CA | 35 |
| 2 | COOPERATIVA DE AHORRO Y CREDITO JUVENTUD ECUATORIANA PROGRESISTA LTDA. | 31 |
| 3 | COOPERATIVA DE AHORRO Y CREDITO JARDIN AZUAYO LTDA. | 31 |
| 4 | COOPERATIVA DE AHORRO Y CREDITO CREA LTDA. | 21 |
| 5 | COOPERATIVA DE AHORRO Y CREDITO ERCO LTDA. | 14 |
| 6 | COOPERATIVA DE AHORRO Y CREDITO ALFONSO JARAMILLO LEON C.C.C | 12 |
| 7 | COOPERATIVA DE AHORRO Y CREDITO COOPAC AUSTRO LTDA. | 11 |
| 8 | ASOCIACION MUTUALISTA DE AHORRO Y CREDITO PARA LA VIVIENDA AZUAY | 11 |
| 9 | BANCO GUAYAQUIL S.A. | 6 |
| 10 | COOPERATIVA DE AHORRO Y CREDITO MULTIEMPRESARIAL | 5 |

Este patrón confirma que el sistema judicial civil ordinario sirve principalmente
como mecanismo de cobranza institucional (cooperativas y bancos), lo cual valida
la hipótesis del proyecto: un sistema asistido de razonamiento jurídico que
automatice la calificación inicial y la verificación de requisitos puede reducir
significativamente la carga procesal en este tipo de causas, que son altamente
repetitivas en su estructura formal.

## 9. Implicaciones para el diseño del sistema

Los datos empíricos extraídos del SATJE soportan tres decisiones de diseño
del sistema desarrollado en esta tesis:

1. **Priorización del módulo pagaré**: las causas de títulos ejecutivos (pagaré,
   letra de cambio, cheque) constituyen aproximadamente el 65% del flujo procesal
   civil, justificando el énfasis del sistema en este módulo.

2. **Normas prioritarias en el corpus**: las normas más citadas (Arts. 348 COGEP,
   187 Código de Comercio, 76 Constitución) están todas indexadas en el corpus de
   referencia, lo que asegura que el sistema disponga del marco jurídico real que
   los jueces aplican.

3. **Tiempo de tramitación como línea base**: la mediana observada de tramitación
   establece un parámetro empírico contra el cual evaluar el aporte de eficiencia
   del sistema asistido en futuras evaluaciones de impacto.

---

> **Nota metodológica**: estos datos se generaron mediante un scraper async
> (httpx + tenacity + rate limiter a 2-4 req/s) desarrollado por el autor
> contra los endpoints públicos del SATJE (sin autenticación, sin captcha
> server-side). El código fuente del scraper se entrega en `satje_scraper/`
> del repositorio de la tesis, y los datos crudos en formato JSONL + SQLite
> permanecen disponibles para reproducibilidad. Limitaciones: la cobertura
> del scrape se interrumpió en la causa 171 de 1620 listadas, por lo que las
> métricas de actuaciones, decisiones y cuantías son representativas pero no
> exhaustivas.
