# SATJE / E-SATJE 2020 — Mapa de endpoints

Reverse-engineered del SPA Angular en `https://procesosjudiciales.funcionjudicial.gob.ec`
(versión `v4.0.1`, bundles inspeccionados el 2026-05-01).

## Hallazgos clave

- **Toda la API es pública**, sin login. Entrega información procesal por mandato del Art. 168 #5 de la Constitución del Ecuador (publicidad procesal).
- **No hay captcha en el backend.** El reCAPTCHA v2 (siteKey `6LfjVAcUAAAAANT1V80aWoeJusJ9flay5wTKvr0i`) está implementado solo en el cliente: la lógica `requestCount % numeroConsultasCapcha == 0` decide si mostrar el widget, pero el token resultante **no viaja al backend** (no se inyecta como header ni en el body). Llamadas directas vía `curl`/`httpx` funcionan sin token.
- **CORS abierto** a `https://procesosjudiciales.funcionjudicial.gob.ec`. No es estrictamente necesario imitar Origin/Referer pero lo hacemos por buena ciudadanía.
- Cada respuesta deja cookies `CJ` y `TS01f5c323` que **no son obligatorias** para la siguiente petición (probado).
- Todas las respuestas son `application/json`, los textos legales (sentencias, autos, razones) vienen como **HTML embebido inline** en el campo `actividad`. **No requiere OCR.**

## Servicios y URL bases

```
https://api.funcionjudicial.gob.ec/
├── MANTICORE-SERVICE/api/manticore/                    (search engine)
├── EXPEL-CONSULTA-CAUSAS-SERVICE/api/consulta-causas/  (datos de proceso, actuaciones)
├── EXPEL-CONSULTA-CAUSAS-CLEX-SERVICE/api/consulta-causas-clex/ (incidentes, anexos)
├── EXPEL-CATALOGO-JURIDICO-SERVICE/api/catalogo/       (materias, tipos acción, delitos)
├── EXPEL-UBICACION-SERVICE/api/ubicacion/              (provincias, cantones)
├── EXPEL-JUDICATURAS-SERVICE/api/judicaturas/          (judicaturas por provincia/cantón)
└── CJ-DOCUMENTO-SERVICE/api/document/                  (descarga de PDFs)
```

## Headers comunes

```
User-Agent:    Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 ...
Origin:        https://procesosjudiciales.funcionjudicial.gob.ec
Referer:       https://procesosjudiciales.funcionjudicial.gob.ec/<ruta-spa>
Accept:        application/json
Content-Type:  application/json   (sólo en POST)
```

---

## 1. Búsqueda por juez

### 1.1 Listado completo de jueces (autocomplete)

```
GET https://api.funcionjudicial.gob.ec/MANTICORE-SERVICE/api/manticore/consulta/jueces
```

**Sin parámetros.** Devuelve TODOS los jueces de Ecuador (~300 KB JSON).

```json
[
  {"idjuez": null, "identificacionjuez": "0103599049",
   "nombrejuez": "RIERA  PALLCHISACA ROMELIA ENRIQUETA"},
  ...
]
```

### 1.2 Búsqueda paginada por juez

```
POST https://api.funcionjudicial.gob.ec/MANTICORE-SERVICE/api/manticore/consulta/procesos-judiciales-resueltos?page={N}&size={M}
```

Pese al nombre, devuelve **todos** los procesos del juez (no sólo "resueltos"; en castellano ecuatoriano-judicial "resueltos" significa "que arrojan resultado").

**Body:**
```json
{
  "resultadoSearch": {
    "identificacionJuez": "0103599049",
    "idMateria": [32],
    "idTipoAccion": null,
    "idDelito": null,
    "idProvincia": "",
    "idCanton": "",
    "fechaInicio": "",
    "fechaFin": ""
  }
}
```

| Campo | Tipo | Notas |
|---|---|---|
| `identificacionJuez` | string | Cédula del juez (10 dígitos). **Requerido** |
| `idMateria` | int[] | Lista de IDs de materia (ver §5.1). **Requerido**, al menos 1 |
| `idTipoAccion` | int / null | Sólo permitido si `idMateria` tiene exactamente 1 elemento |
| `idDelito` | int / null | Sólo si hay tipoAccion |
| `idProvincia` | string | Vacío = todo el país, o id (ej. "01") |
| `idCanton` | string | Vacío o id (ej. "0103") |
| `fechaInicio`, `fechaFin` | string | Formato `DD/MM/YYYY`, ambos vacíos = sin filtro |

**Response:**
```json
{
  "totalRegistros": 1614,
  "resultadoProcesosResueltos": [
    {
      "fechaIngreso": "2023-11-23 14:59:31.807",
      "idJuicio": "01333202311549",
      "nombreDelito": "COBRO DE PAGARÉ A LA ORDEN",
      "estadoActual": "A"
    },
    ...
  ]
}
```

`size` máximo verificado: `10` (es lo que usa el frontend). Confirmar si admite más antes de subir.

---

## 2. Datos generales del proceso (movimientos)

### 2.1 Información del juicio

```
GET https://api.funcionjudicial.gob.ec/EXPEL-CONSULTA-CAUSAS-SERVICE/api/consulta-causas/informacion/getInformacionJuicio/{idJuicio}
```

**Response (lista de longitud 0 ó 1+):**
```json
[
  {
    "id": 1, "idJuicio": "01333202311549",
    "idMateria": 32, "nombreMateria": "CIVIL",
    "nombreDelito": "COBRO DE PAGARÉ A LA ORDEN",
    "nombreTipoAccion": "EJECUTIVO",
    "fechaIngreso": "2023-11-23T19:59:31.807+00:00",
    "iedocumentoAdjunto": "N",
    "estadoActual": null, "idProvincia": null, "idCanton": null,
    "idJudicatura": null, "nombre": null, "cedula": null,
    "idEstadoJuicio": null, "nombreEstadoJuicio": null,
    "nombreJudicatura": null, "nombreTipoResolucion": null,
    "fechaProvidencia": null, "nombreProvidencia": null,
    "nombreProvincia": null
  }
]
```

### 2.2 Incidentes y litigantes

```
GET https://api.funcionjudicial.gob.ec/EXPEL-CONSULTA-CAUSAS-CLEX-SERVICE/api/consulta-causas-clex/informacion/getIncidenteJudicatura/{idJuicio}
```

> **Atención:** este es el servicio **CLEX**, no el regular. Devuelve un array agrupado por judicatura. Cada judicatura tiene `lstIncidenteJudicatura` con los incidentes (incidente=1 es el principal).

```json
[
  {
    "idJudicatura": "01333",
    "nombreJudicatura": "UNIDAD JUDICIAL CIVIL CUENCA",
    "ciudad": "CUENCA",
    "lstIncidenteJudicatura": [
      {
        "idIncidenteJudicatura": 27043096,
        "idMovimientoJuicioIncidente": 25673594,
        "idJudicaturaDestino": "01333",
        "fechaCrea": "2023-11-23T14:59:31.807",
        "incidente": 1,
        "lstLitiganteActor": [
          {"tipoLitigante": "ACTOR",
           "nombresLitigante": "COOPERATIVA DE AHORRO Y CREDITO MULTIEMPRESARIAL",
           "representadoPor": "...", "idLitigante": 36850180}
        ],
        "lstLitiganteDemandado": [...]
      }
    ]
  }
]
```

---

## 3. Actuaciones (texto completo de la sentencia)

```
POST https://api.funcionjudicial.gob.ec/EXPEL-CONSULTA-CAUSAS-SERVICE/api/consulta-causas/informacion/actuacionesJudiciales
```

**Body** (combinando datos de §1.2 + §2.2):
```json
{
  "idMovimientoJuicioIncidente": 25673594,
  "idJuicio": "01333202311549",
  "idJudicatura": "01333",
  "idIncidenteJudicatura": 27043096,
  "aplicativo": "web",
  "nombreJudicatura": "UNIDAD JUDICIAL CIVIL CUENCA",
  "incidente": 1
}
```

**Response (array, en este caso 70 actuaciones):**
```json
[
  {
    "codigo": 241767728,
    "idJudicatura": "01333",
    "idJuicio": "01333202311549 ",
    "fecha": "2026-03-12T21:46:46.000+00:00",
    "tipo": "RAZON (RAZON) ",
    "actividad": "<p>...HTML inline con texto completo...</p>",
    "visible": "A", "origen": "ProvPrimera",
    "idMovimientoJuicioIncidente": 25673594,
    "ieTablaReferencia": "ProvPrimera",
    "ieDocumentoAdjunto": "S",
    "uuid": "20260312-164677929428-...",
    "alias": "HBA01",
    "nombreArchivo": "01333202311549_286658685_16_46_50_P20.pdf",
    "tipoIngreso": "O",
    "idTablaReferencia": "25673594"
  },
  ...
]
```

Notas:
- `tipo` viene con espacios al final y entre paréntesis: `"ATENDER PETICION (AUTO DE SUSTANCIACION) "`. Normalizar con strip().
- `actividad` es HTML; usar BeautifulSoup para extraer texto plano.
- `ieDocumentoAdjunto = "S"` indica que hay PDF descargable (ver §4).

---

## 4. Descarga de PDFs (opcional)

```
GET https://api.funcionjudicial.gob.ec/CJ-DOCUMENTO-SERVICE/api/document/query/hba?code={alias o nombreArchivo}
```

> Documentado pero **no necesario para RAG** porque el HTML inline ya contiene todo el texto.

---

## 5. Catálogos

### 5.1 Materias (con nemónico)

```
GET https://api.funcionjudicial.gob.ec/EXPEL-CATALOGO-JURIDICO-SERVICE/api/catalogo/materia/getAllNemonico
```

```json
[
  {"idMateria": 32, "nombreMateria": "CIVIL"},
  {"idMateria": 1, "nombreMateria": "PENAL"},
  {"idMateria": 27, "nombreMateria": "PENAL COIP"},
  ...
]
```

(También existe `materia/getAll` con más metadatos.)

### 5.2 Tipos de acción por materia

```
GET https://api.funcionjudicial.gob.ec/EXPEL-CATALOGO-JURIDICO-SERVICE/api/catalogo/tipoAccion/obtenerPorIdMateria/{idMateria}
```

### 5.3 Delitos / Asuntos

```
GET https://api.funcionjudicial.gob.ec/EXPEL-CATALOGO-JURIDICO-SERVICE/api/catalogo/delito/obtenerPorIdMateriaIdTipoAccion/{idMateria}/{idTipoAccion}
```

### 5.4 Provincias

```
GET https://api.funcionjudicial.gob.ec/EXPEL-UBICACION-SERVICE/api/ubicacion/provincia/getAll
```

### 5.5 Cantones por provincia

```
GET https://api.funcionjudicial.gob.ec/EXPEL-UBICACION-SERVICE/api/ubicacion/canton/byProvinciaId/{idProvincia}
```

### 5.6 Judicaturas

```
GET https://api.funcionjudicial.gob.ec/EXPEL-JUDICATURAS-SERVICE/api/judicaturas/judicatura/byIdProvincia/{idProvincia}
GET https://api.funcionjudicial.gob.ec/EXPEL-JUDICATURAS-SERVICE/api/judicaturas/judicatura/byIdCanton/{idCanton}
POST .../judicatura/byIdCantonIdMateria   body {idCanton, idMateria}
```

---

## 6. Búsqueda por causa (cédula / nombre / RUC)

Endpoints alternativos no usados en el flujo "por juez", documentados por completitud.

```
POST .../EXPEL-CONSULTA-CAUSAS-SERVICE/api/consulta-causas/informacion/buscarCausas?page=N&size=M
POST .../EXPEL-CONSULTA-CAUSAS-SERVICE/api/consulta-causas/informacion/contarCausas
POST .../MANTICORE-SERVICE/api/manticore/consulta/coincidencias?page=N&size=M  (búsqueda inteligente)
```

---

## 7. Estructura del número de proceso

`01333202311549`  →  `01333` (judicatura) `2023` (año) `11549` (secuencial).

- `01333` = UNIDAD JUDICIAL CIVIL CUENCA. Los dos primeros dígitos son la provincia (`01` = Azuay).
- Para procesos antiguos pueden venir con guiones: `01333-2023-11549`.

## 8. Rate limiting observado

- 10+ requests consecutivos sin throttling.
- Recomendación inicial: 2 req/s con jitter; reintentos exponenciales en 429/5xx.
- El servidor responde 500 con cuerpo JSON `{timestamp, message, details}` cuando el body no valida.
