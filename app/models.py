"""Modelos Pydantic y enumerados de empleados y contratos."""

from datetime import date
from enum import StrEnum
from typing import Annotated, Self

from pydantic import (
    BaseModel,
    BeforeValidator,
    EmailStr,
    Field,
    StringConstraints,
    model_validator,
)


class Cargo(StrEnum):
    """Cargos posibles de un empleado."""

    DESARROLLADOR = "desarrollador"
    ANALISTA = "analista"
    MANAGER = "manager"
    SOPORTE = "soporte"


class TipoContrato(StrEnum):
    """Tipos de contrato laboral."""

    INDEFINIDO = "indefinido"
    TEMPORAL = "temporal"
    PRACTICAS = "prácticas"


def _exigir_utf8(valor: object) -> object:
    """Rechaza las cadenas con sustitutos Unicode que no se pueden codificar."""
    if isinstance(valor, str):
        try:
            valor.encode("utf-8")
        except UnicodeEncodeError as error:
            raise ValueError("el texto no se puede codificar en UTF-8") from error
    return valor


def _recortar(valor: object) -> object:
    """Recorta los espacios de los extremos de un texto antes de medirlo."""
    return valor.strip() if isinstance(valor, str) else valor


Nombre = Annotated[
    str,
    BeforeValidator(_exigir_utf8),
    BeforeValidator(_recortar),
    StringConstraints(min_length=1, max_length=100),
]
Email = Annotated[EmailStr, BeforeValidator(_exigir_utf8)]


class EmpleadoCrear(BaseModel):
    """Cuerpo del alta de un empleado."""

    nombre: Nombre
    email: Email
    cargo: Cargo


class EmpleadoActualizar(EmpleadoCrear):
    """Cuerpo de la actualización de un empleado."""

    activo: bool | None = None


class Empleado(EmpleadoCrear):
    """Empleado tal como lo devuelve la API y lo guarda el fichero."""

    id: int = Field(ge=1)
    activo: bool


class ContratoCrear(BaseModel):
    """Cuerpo del alta de un contrato."""

    fecha_inicio: date
    fecha_fin: date | None = None
    salario_anual: float = Field(gt=0, allow_inf_nan=False)
    tipo: TipoContrato

    @model_validator(mode="after")
    def validar_fecha_fin(self) -> Self:
        """Comprueba las reglas de fecha_fin según el tipo de contrato."""
        if self.fecha_fin is None:
            if self.tipo != TipoContrato.INDEFINIDO:
                raise ValueError(
                    "fecha_fin es obligatoria en contratos temporales y de prácticas"
                )
        elif self.fecha_fin < self.fecha_inicio:
            raise ValueError("fecha_fin debe ser igual o posterior a fecha_inicio")
        return self


class Contrato(ContratoCrear):
    """Contrato tal como lo devuelve la API y lo guarda el fichero."""

    id_contrato: int = Field(ge=1)
    id_empleado: int = Field(ge=1)
