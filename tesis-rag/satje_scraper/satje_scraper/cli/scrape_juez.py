"""CLI: scrape one judge's caseload into SQLite + JSONL."""

from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path

import click
import structlog

from satje_scraper.api.client import SatjeClient
from satje_scraper.etl.pipeline import ScrapeJob, run_juez


def _configure_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(level=level, format="%(message)s", stream=sys.stderr)
    structlog.configure(
        processors=[
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(level),
    )


def _parse_int_csv(ctx: click.Context, param: click.Parameter, value: str | None) -> list[int]:
    if not value:
        return []
    out: list[int] = []
    for part in value.split(","):
        part = part.strip()
        if not part:
            continue
        try:
            out.append(int(part))
        except ValueError as e:
            raise click.BadParameter(f"'{part}' is not an integer") from e
    return out


async def _resolve_juez(cedula: str | None, nombre: str | None) -> tuple[str, str]:
    """Return (cedula, nombre). If only nombre is given, search the public list."""

    if cedula:
        if not nombre:
            async with SatjeClient() as c:
                jueces = [j for j in await c.list_jueces() if j.identificacionjuez == cedula]
            nombre = jueces[0].nombrejuez if jueces else ""
        return cedula, nombre or ""

    if not nombre:
        raise click.UsageError("Debe proveer --cedula-juez o --nombre-juez.")

    async with SatjeClient() as c:
        candidates = await c.find_juez_by_name(nombre)
    if not candidates:
        raise click.ClickException(f"No se encontró ningún juez con nombre que contenga '{nombre}'.")
    if len(candidates) > 1:
        msg = "\n  - ".join(f"{j.identificacionjuez}  {j.nombrejuez}" for j in candidates[:20])
        raise click.ClickException(
            f"Múltiples coincidencias. Usá --cedula-juez para desambiguar:\n  - {msg}"
        )
    j = candidates[0]
    return j.identificacionjuez, j.nombrejuez


@click.command()
@click.option("--cedula-juez", "cedula_juez", default=None, help="Cédula (10 dígitos) del juez.")
@click.option("--nombre-juez", "nombre_juez", default=None, help="Apellidos+nombres (substring).")
@click.option(
    "--materia", "materia",
    default="",
    callback=_parse_int_csv,
    help="IDs de materia separados por coma. Ej: 32 (CIVIL).",
)
@click.option("--id-tipo-accion", "id_tipo_accion", type=int, default=None)
@click.option("--id-delito", "id_delito", type=int, default=None)
@click.option("--id-provincia", "id_provincia", default="")
@click.option("--id-canton", "id_canton", default="")
@click.option("--desde", "fecha_inicio", default="", help="DD/MM/YYYY")
@click.option("--hasta", "fecha_fin", default="", help="DD/MM/YYYY")
@click.option("--page-size", default=10, type=int)
@click.option("--max-pages", default=None, type=int, help="Tope de páginas (debug).")
@click.option("--concurrency", default=4, type=int, help="Procesos en paralelo.")
@click.option("--rate", "rate_per_second", default=2.0, type=float, help="Req/s.")
@click.option(
    "--out-dir", "out_dir",
    type=click.Path(file_okay=False, path_type=Path),
    default=Path("data"),
)
@click.option("--db-name", default="satje.sqlite3")
@click.option("--jsonl-name", default="actuaciones.jsonl")
@click.option("--shard-lines", default=5000, type=int, help="Líneas por shard JSONL (0 = sin shards).")
@click.option("--download-pdfs", "download_pdfs", is_flag=True,
              help="Descargar PDF de cada actuación con ieDocumentoAdjunto=S (a <out>/pdfs/<idJuicio>/).")
@click.option("--dry-run", is_flag=True, help="Sólo lista las causas, no descarga actuaciones.")
@click.option("-v", "--verbose", is_flag=True)
def main(
    cedula_juez: str | None,
    nombre_juez: str | None,
    materia: list[int],
    id_tipo_accion: int | None,
    id_delito: int | None,
    id_provincia: str,
    id_canton: str,
    fecha_inicio: str,
    fecha_fin: str,
    page_size: int,
    max_pages: int | None,
    concurrency: int,
    rate_per_second: float,
    out_dir: Path,
    db_name: str,
    jsonl_name: str,
    shard_lines: int,
    download_pdfs: bool,
    dry_run: bool,
    verbose: bool,
) -> None:
    """Descarga las causas, movimientos y actuaciones de un juez en SQLite + JSONL."""

    _configure_logging(verbose)
    cedula, nombre = asyncio.run(_resolve_juez(cedula_juez, nombre_juez))
    if not materia:
        click.echo(
            "ADVERTENCIA: el endpoint requiere al menos una materia. "
            "Reintentá con --materia 32 (CIVIL) u otra. Catálogo: "
            "https://api.funcionjudicial.gob.ec/EXPEL-CATALOGO-JURIDICO-SERVICE/api/catalogo/materia/getAllNemonico",
            err=True,
        )
        sys.exit(2)

    job = ScrapeJob(
        cedula_juez=cedula,
        nombre_juez=nombre,
        id_materia=materia,
        id_tipo_accion=id_tipo_accion,
        id_delito=id_delito,
        id_provincia=id_provincia,
        id_canton=id_canton,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        page_size=page_size,
        max_pages=max_pages,
        concurrency=concurrency,
        rate_per_second=rate_per_second,
        out_dir=out_dir,
        db_filename=db_name,
        jsonl_filename=jsonl_name,
        lines_per_shard=shard_lines if shard_lines > 0 else None,
        download_pdfs=download_pdfs,
    )
    stats = asyncio.run(run_juez(job, dry_run=dry_run))
    click.echo("\n=== SCRAPE STATS ===", err=True)
    for k, v in stats.items():
        click.echo(f"{k:>22}: {v}", err=True)


if __name__ == "__main__":
    main()
