# satje-scraper

Scraper en Python (asíncrono) para el **Sistema Automático de Trámite Judicial Ecuatoriano (SATJE / E-SATJE 2020)**, mantenido por el Consejo de la Judicatura del Ecuador.

Diseñado para alimentar pipelines RAG legal: extrae causas de un juez (con filtros por materia, provincia, cantón, fechas), recupera datos del proceso, incidentes, litigantes, y el **texto completo** de cada actuación (demanda, autos, sentencias, resoluciones) — todo en JSONL listo para chunkar y embedear, más una base SQLite con todo el `raw` para análisis.

## Hallazgos del reverse-engineering

Documentación detallada en [docs/endpoints.md](docs/endpoints.md).

- **No hay autenticación.** La API es pública por mandato del Art. 168 #5 de la Constitución del Ecuador (publicidad procesal).
- **No hay captcha en el backend.** El reCAPTCHA visible en el SPA es gating puramente client-side; las llamadas directas funcionan sin token.
- **El texto de las sentencias viene como HTML inline** en el campo `actividad` de cada actuación — no requiere OCR ni descarga de PDFs.
- **Endpoint de actuaciones** descubierto: `POST .../EXPEL-CONSULTA-CAUSAS-SERVICE/api/consulta-causas/informacion/actuacionesJudiciales`.

## Aviso legal y ético

Esta herramienta accede únicamente a información pública. Aun así:

- Respeta el rate-limit por defecto (2 req/s) y no lo subas sin razón. El servidor es compartido con la operación judicial.
- No publiques datos personales identificatorios (cédulas de partes, nombres de menores en causas de niñez, etc.) sin consentimiento o desidentificación.
- No utilices este corpus para identificar, perfilar o discriminar a personas naturales con fines no jurídicos.
- En causas de violencia, niñez/adolescencia, y otras protegidas por reserva, evita extraer texto que comprometa la dignidad de las víctimas.

## Instalación

```bash
git clone <repo>
cd satje-scraper
python -m venv .venv && source .venv/bin/activate  # (Windows: .venv\Scripts\activate)
pip install -e ".[dev]"
```

Requiere **Python 3.11+** (probado con 3.13).

## Uso rápido (CLI)

### 1. Listar materias para conocer los IDs

```bash
satje-catalogs materias
```

```json
[
  {"idMateria": 32, "nombreMateria": "CIVIL"},
  {"idMateria": 1,  "nombreMateria": "PENAL"},
  ...
]
```

### 2. Buscar las causas civiles de un juez

```bash
# por nombre (substring) — error si hay ambigüedad
satje-scrape-juez --nombre-juez "RIERA  PALLCHISACA ROMELIA" --materia 32 --dry-run

# por cédula directa
satje-scrape-juez --cedula-juez 0103599049 --materia 32 --max-pages 2 --dry-run
```

`--dry-run` lista las causas sin descargar actuaciones (útil para chequear filtros).

### 3. Scrape completo

```bash
satje-scrape-juez \
    --cedula-juez 0103599049 \
    --materia 32 \
    --desde 01/01/2023 --hasta 31/12/2024 \
    --concurrency 4 --rate 2 \
    --out-dir data/riera_civil
```

Salida en `data/riera_civil/`:

- `satje.sqlite3` — `causas`, `incidentes`, `actuaciones`, `state`. Re-ejecutar resume desde donde quedó.
- `actuaciones.0000.jsonl`, `actuaciones.0001.jsonl`, ... — JSONL por shard (5 000 líneas cada uno por defecto).

### Opciones

| Opción | Default | Descripción |
|---|---|---|
| `--cedula-juez` / `--nombre-juez` | — | Identificación del juez (uno requerido) |
| `--materia` | — | IDs separados por coma. Ej `32,2` |
| `--id-tipo-accion`, `--id-delito` | None | Sólo si `--materia` tiene 1 valor |
| `--id-provincia`, `--id-canton` | "" | Vacío = todo el país |
| `--desde`, `--hasta` | "" | `DD/MM/YYYY` |
| `--page-size` | 10 | Tamaño de página del listado |
| `--max-pages` | None | Tope (debug) |
| `--concurrency` | 4 | Procesos en paralelo por causa |
| `--rate` | 2.0 | Req/s globales |
| `--shard-lines` | 5000 | Líneas por shard JSONL (`0` = sin shards) |
| `-v/--verbose` | off | Logs DEBUG |

## Esquema del JSONL

Una línea por actuación, con metadata derivada:

```json
{
  "id": "01333202311549_240117883",
  "numero_proceso": "01333202311549",
  "materia": "CIVIL",
  "tipo_accion": "EJECUTIVO",
  "asunto": "COBRO DE PAGARÉ A LA ORDEN",
  "judicatura": "UNIDAD JUDICIAL CIVIL CUENCA",
  "juez": "RIERA  PALLCHISACA ROMELIA ENRIQUETA",
  "cedula_juez": "0103599049",
  "fecha_acto": "2024-05-28T15:17:32+00:00",
  "tipo_acto_raw": "SENTENCIA (RESOLUCION)",
  "tipo_acto_normalizado": "SENTENCIA",
  "es_input": false,
  "es_ground_truth": true,
  "es_administrativo": false,
  "decision": "procedente",
  "normas_citadas": ["Art. 348 COGEP", "Art. 352 COGEP", "Art. 187 Código de Comercio"],
  "cuantia_usd": 5000.0,
  "actores": ["COOPERATIVA DE AHORRO Y CREDITO MULTIEMPRESARIAL"],
  "demandados": ["SUQUISUPA FLORES BRYAN ISRAEL"],
  "nombre_archivo": "01333202311549_X.pdf",
  "texto": "La Unidad Judicial de lo Civil del cantón Cuenca, a cargo de la Dra. ...",
  "fetched_at": "2026-05-01T19:30:52Z"
}
```

### Filtros útiles para RAG

Tres flags se calculan automáticamente desde `tipo_acto_normalizado`:

- `es_input` → `DEMANDA`, `AUTO_INICIAL`. Define el problema procesal.
- `es_ground_truth` → `SENTENCIA`, `RESOLUCION`, `AUTO_PAGO`, `EJECUTORIA`. La decisión final.
- `es_administrativo` → `NOTIFICACION`, `RAZON`, `OFICIO`, `AUTO_SUSTANCIACION`, `CITACION`. Bajo valor para RAG; recomendado descartar al chunkar.

Para entrenar con pares input→output podés filtrar:
```bash
jq 'select(.es_ground_truth)' actuaciones.0000.jsonl > sentencias.jsonl
jq 'select(.es_input)' actuaciones.0000.jsonl > demandas.jsonl
```

## API programática

```python
import asyncio
from satje_scraper.api import SatjeClient, SearchByJuezPayload

async def demo():
    async with SatjeClient(rate_per_second=2) as c:
        jueces = await c.find_juez_by_name("RIERA")
        ced = jueces[0].identificacionjuez

        resp = await c.search_by_juez(
            SearchByJuezPayload(identificacionJuez=ced, idMateria=[32]),
            page=1, size=10,
        )
        print(f"{resp.totalRegistros} causas")
        for causa in resp.resultadoProcesosResueltos:
            groups = await c.get_incidentes(causa.idJuicio)
            for g in groups:
                for inc in g.lstIncidenteJudicatura:
                    actuaciones = await c.get_actuaciones(
                        id_juicio=causa.idJuicio,
                        id_judicatura=g.idJudicatura,
                        id_incidente_judicatura=inc.idIncidenteJudicatura,
                        id_movimiento_juicio_incidente=inc.idMovimientoJuicioIncidente,
                        nombre_judicatura=g.nombreJudicatura or "",
                        incidente=inc.incidente,
                    )
                    print(f"  {causa.idJuicio}: {len(actuaciones)} actuaciones")

asyncio.run(demo())
```

## Tests

```bash
pytest                             # 46 tests, ~5 segundos
pytest -m "not network"            # sólo unitarios
mypy satje_scraper/                # type-check estricto
```

Los tests de cliente usan **respx** para mockear httpx — no tocan la red.

## Estructura del repo

```
satje_scraper/
├── api/
│   ├── client.py        # SatjeClient async (httpx + tenacity + rate limiter)
│   └── models.py        # Pydantic models (Causa, Actuacion, etc.)
├── etl/
│   └── pipeline.py      # ScrapeJob + run_juez() — orquestación
├── normalize/
│   └── acto.py          # ActoTipo enum, decision detector, cuantía, normas
├── storage/
│   ├── db.py            # SQLite store (idempotente, resumible)
│   └── jsonl.py         # JSONL writer con sharding
└── cli/
    ├── scrape_juez.py   # CLI principal
    └── catalogs.py      # Helper para dumpear materias/provincias/etc.

docs/
└── endpoints.md         # Mapa exhaustivo de la API SATJE

tests/
├── test_client.py       # respx-mocked
├── test_normalize.py    # offline
└── test_storage.py      # SQLite tmp
```

## Limitaciones conocidas

- El endpoint `procesos-judiciales-resueltos` requiere al menos un `idMateria`. Para descargar TODAS las materias de un juez hay que hacer N runs (uno por materia) y unir las salidas.
- `tipoAccion` y `delito` sólo se pueden filtrar cuando hay exactamente una materia.
- La detección de cuantía es heurística (regex sobre texto plano). Buena para órdenes de magnitud; no apta para liquidaciones contables exactas.
- El campo `decision` se infiere del cuerpo de la sentencia. Casos con redacción atípica caen en `desconocida`.

## Roadmap

- [ ] Modo "delta": sólo descargar actuaciones nuevas desde el último run (filtrar por `fecha > last_seen`).
- [ ] Indexar JSONL en `lance` o `chroma` desde la propia herramienta.
- [ ] Detectar `tiene_recurso_posterior` cruzando con un endpoint de instancias superiores (cuando el SATJE lo exponga).
- [ ] CLI `satje-search-causa` para flujos cédula/RUC/nombre (no por juez).
