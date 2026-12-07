"""Carga y guardado de los datos de la API en app/db/empleados.json."""

import json
import os
import tempfile
import threading
import time
from datetime import date
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from app.models import Contrato, Empleado

RUTA_DATOS = Path(__file__).resolve().parent / "db" / "empleados.json"

CERROJO = threading.Lock()

PAUSAS_REINTENTO = (0.05, 0.1, 0.2, 0.4)

empleados: list[Empleado] = []
contratos: list[Contrato] = []


def _corrupto(motivo: str) -> RuntimeError:
    """Crea el error de un fichero de datos corrupto."""
    return RuntimeError(f"Fichero de datos corrupto ({RUTA_DATOS}): {motivo}")


def _leer_modelos(datos: object) -> tuple[list[Empleado], list[Contrato]]:
    """Valida el contenido del fichero y devuelve sus empleados y contratos."""
    if not isinstance(datos, dict):
        raise _corrupto("no es un objeto JSON")
    en_empleados = datos.get("empleados")
    en_contratos = datos.get("contratos")
    if not isinstance(en_empleados, list) or not isinstance(en_contratos, list):
        raise _corrupto("faltan las listas empleados y contratos")
    try:
        nuevos_empleados = [Empleado.model_validate(e) for e in en_empleados]
        nuevos_contratos = [Contrato.model_validate(c) for c in en_contratos]
    except ValidationError as error:
        raise _corrupto(str(error)) from error
    return nuevos_empleados, nuevos_contratos


def _comprobar_invariantes(
    nuevos_empleados: list[Empleado], nuevos_contratos: list[Contrato]
) -> None:
    """Lanza RuntimeError si los datos rompen los invariantes de la API."""
    ids = {e.id for e in nuevos_empleados}
    emails = {e.email.lower() for e in nuevos_empleados}
    if len(ids) != len(nuevos_empleados):
        raise _corrupto("ids de empleado repetidos")
    if len(emails) != len(nuevos_empleados):
        raise _corrupto("emails de empleado repetidos")
    if len({c.id_contrato for c in nuevos_contratos}) != len(nuevos_contratos):
        raise _corrupto("ids de contrato repetidos")
    if any(c.id_empleado not in ids for c in nuevos_contratos):
        raise _corrupto("contrato de un empleado que no existe")


def cargar() -> None:
    """Carga en memoria los empleados y contratos guardados en RUTA_DATOS."""
    empleados.clear()
    contratos.clear()
    if not RUTA_DATOS.exists():
        return
    try:
        datos = json.loads(RUTA_DATOS.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, ValueError) as error:
        raise _corrupto(str(error)) from error
    nuevos_empleados, nuevos_contratos = _leer_modelos(datos)
    _comprobar_invariantes(nuevos_empleados, nuevos_contratos)
    empleados.extend(nuevos_empleados)
    contratos.extend(nuevos_contratos)


def _sustituir(origen: str, destino: Path) -> None:
    """Sustituye el destino con os.replace, reintentando ante PermissionError."""
    for pausa in PAUSAS_REINTENTO:
        try:
            os.replace(origen, destino)
            return
        except PermissionError:
            time.sleep(pausa)
    os.replace(origen, destino)


def guardar() -> None:
    """Guarda en RUTA_DATOS los empleados y contratos que hay en memoria."""
    ruta = RUTA_DATOS
    datos: dict[str, Any] = {
        "empleados": [e.model_dump(mode="json") for e in empleados],
        "contratos": [c.model_dump(mode="json") for c in contratos],
    }
    texto = json.dumps(datos, ensure_ascii=False, indent=2)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporal = tempfile.mkstemp(dir=ruta.parent, suffix=".tmp")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as fichero:
            fichero.write(texto)
        _sustituir(temporal, ruta)
    except BaseException:
        Path(temporal).unlink(missing_ok=True)
        raise


def buscar_empleado(id_empleado: int) -> Empleado | None:
    """Devuelve el empleado con ese id, o None si no existe."""
    return next((e for e in empleados if e.id == id_empleado), None)


def hoy() -> date:
    """Devuelve la fecha de hoy; los tests la sustituyen para fijar el día."""
    return date.today()
