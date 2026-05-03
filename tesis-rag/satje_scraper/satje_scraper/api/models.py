"""Pydantic models for SATJE API request/response shapes.

All models accept extra fields (forward-compatibility with API additions).
Field names follow the API convention (camelCase) to avoid renaming overhead.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class _ApiModel(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)


# ---------- Catálogos ----------

class Materia(_ApiModel):
    idMateria: int
    nombreMateria: str


class Provincia(_ApiModel):
    idProvincia: str
    nombreProvincia: str
    idPais: str | None = None


class Canton(_ApiModel):
    idCanton: str
    nombreCanton: str
    idProvincia: str | None = None


class TipoAccion(_ApiModel):
    idTipoAccion: int
    nombreTipoAccion: str


class Delito(_ApiModel):
    idDelito: int
    nombreDelito: str


# ---------- Jueces ----------

class Juez(_ApiModel):
    idjuez: int | None = None
    identificacionjuez: str
    nombrejuez: str


# ---------- Búsqueda por juez ----------

class SearchByJuezPayload(_ApiModel):
    """Inner object — gets wrapped under {"resultadoSearch": ...} by the client."""

    identificacionJuez: str
    idMateria: list[int] = Field(default_factory=list)
    idTipoAccion: int | None = None
    idDelito: int | None = None
    idProvincia: str = ""
    idCanton: str = ""
    fechaInicio: str = ""  # DD/MM/YYYY
    fechaFin: str = ""  # DD/MM/YYYY


class Causa(_ApiModel):
    """Single row in resultadoProcesosResueltos."""

    idJuicio: str
    fechaIngreso: str  # ISO-ish "2023-11-23 14:59:31.807"
    nombreDelito: str
    estadoActual: str | None = None


class SearchByJuezResponse(_ApiModel):
    totalRegistros: int = 0
    resultadoProcesosResueltos: list[Causa] = Field(default_factory=list)


# ---------- Información juicio ----------

class InformacionJuicio(_ApiModel):
    id: int | None = None
    idJuicio: str
    idMateria: int | None = None
    nombreMateria: str | None = None
    idProvincia: str | None = None
    idCanton: str | None = None
    idJudicatura: str | None = None
    nombreJudicatura: str | None = None
    nombreDelito: str | None = None
    fechaIngreso: datetime | None = None
    nombre: str | None = None
    cedula: str | None = None
    idEstadoJuicio: int | None = None
    nombreEstadoJuicio: str | None = None
    nombreTipoResolucion: str | None = None
    nombreTipoAccion: str | None = None
    fechaProvidencia: datetime | None = None
    nombreProvidencia: str | None = None
    nombreProvincia: str | None = None
    estadoActual: str | None = None
    iedocumentoAdjunto: str | None = None


# ---------- Incidentes / litigantes ----------

class Litigante(_ApiModel):
    tipoLitigante: str
    nombresLitigante: str
    representadoPor: str | None = None
    idLitigante: int | None = None


class IncidenteJudicatura(_ApiModel):
    idIncidenteJudicatura: int
    idMovimientoJuicioIncidente: int
    idJudicaturaDestino: str | None = None
    fechaCrea: datetime
    incidente: int
    lstLitiganteActor: list[Litigante] = Field(default_factory=list)
    lstLitiganteDemandado: list[Litigante] = Field(default_factory=list)


class JudicaturaIncidente(_ApiModel):
    """Top-level group returned by getIncidenteJudicatura."""

    idJudicatura: str
    nombreJudicatura: str | None = None
    ciudad: str | None = None
    lstIncidenteJudicatura: list[IncidenteJudicatura] = Field(default_factory=list)


# ---------- Actuaciones ----------

class ActuacionRequest(_ApiModel):
    idMovimientoJuicioIncidente: int
    idJuicio: str
    idJudicatura: str
    idIncidenteJudicatura: int
    aplicativo: str = "web"
    nombreJudicatura: str = ""
    incidente: int = 1


class Actuacion(_ApiModel):
    codigo: int
    idJudicatura: str
    idJuicio: str
    fecha: datetime
    tipo: str
    actividad: str  # HTML inline
    visible: str | None = None
    origen: str | None = None
    idMovimientoJuicioIncidente: int | None = None
    ieTablaReferencia: str | None = None
    ieDocumentoAdjunto: str | None = None
    escapeOut: str | None = None
    uuid: str | None = None
    alias: str | None = None
    nombreArchivo: str | None = None
    tipoIngreso: str | None = None
    idTablaReferencia: str | None = None
    nombreUsuarioModifica: str | None = None
    descripcionMotivoVisible: str | None = None
    cargo: str | None = None


# Convenience aliases used by the rest of the codebase
ActuacionList = list[Actuacion]
JudicaturaIncidenteList = list[JudicaturaIncidente]
InformacionJuicioList = list[InformacionJuicio]


def coerce_list(raw: Any, model_cls: type[_ApiModel]) -> list[Any]:
    """Some endpoints sometimes return a single object instead of a list. Normalize."""

    if raw is None:
        return []
    if isinstance(raw, list):
        return [model_cls.model_validate(x) for x in raw]
    return [model_cls.model_validate(raw)]
