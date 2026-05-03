"""CLI: dump SATJE catalogs to stdout (or file). Useful to find idMateria etc."""

from __future__ import annotations

import asyncio
import json
import sys

import click

from satje_scraper.api.client import SatjeClient


async def _dump(kind: str, *, id_materia: int | None, id_tipo_accion: int | None,
                id_provincia: str | None) -> list[dict[str, object]]:
    async with SatjeClient() as c:
        if kind == "materias":
            return [m.model_dump() for m in await c.list_materias()]
        if kind == "tipos-accion":
            if id_materia is None:
                raise click.UsageError("--id-materia requerido para tipos-accion")
            return [t.model_dump() for t in await c.list_tipo_accion(id_materia)]
        if kind == "delitos":
            if id_materia is None or id_tipo_accion is None:
                raise click.UsageError("--id-materia y --id-tipo-accion requeridos para delitos")
            return [d.model_dump() for d in await c.list_delitos(id_materia, id_tipo_accion)]
        if kind == "provincias":
            return [p.model_dump() for p in await c.list_provincias()]
        if kind == "cantones":
            if not id_provincia:
                raise click.UsageError("--id-provincia requerido para cantones")
            return [c2.model_dump() for c2 in await c.list_cantones(id_provincia)]
        if kind == "jueces":
            return [j.model_dump() for j in await c.list_jueces()]
        raise click.UsageError(f"Tipo desconocido: {kind}")


@click.command()
@click.argument(
    "kind",
    type=click.Choice(["materias", "tipos-accion", "delitos", "provincias", "cantones", "jueces"]),
)
@click.option("--id-materia", type=int, default=None)
@click.option("--id-tipo-accion", type=int, default=None)
@click.option("--id-provincia", default=None)
@click.option("--out", "out_path", type=click.Path(dir_okay=False), default=None)
def main(
    kind: str,
    id_materia: int | None,
    id_tipo_accion: int | None,
    id_provincia: str | None,
    out_path: str | None,
) -> None:
    """Imprime un catálogo de SATJE como JSON."""

    data = asyncio.run(_dump(kind, id_materia=id_materia, id_tipo_accion=id_tipo_accion,
                             id_provincia=id_provincia))
    payload = json.dumps(data, ensure_ascii=False, indent=2)
    if out_path:
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(payload)
        sys.stderr.write(f"Wrote {len(data)} entries to {out_path}\n")
    else:
        click.echo(payload)


if __name__ == "__main__":
    main()
