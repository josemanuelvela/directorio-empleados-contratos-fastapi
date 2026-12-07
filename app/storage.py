"""Carga y guardado de los datos de la API en app/db/empleados.json."""

import threading
from datetime import date
from pathlib import Path

RUTA_DATOS = Path(__file__).resolve().parent / "db" / "empleados.json"

CERROJO = threading.Lock()


def cargar() -> None:
    """Carga en memoria los empleados y contratos guardados en RUTA_DATOS."""
    pass


def guardar() -> None:
    """Guarda en RUTA_DATOS los empleados y contratos que hay en memoria."""
    pass


def hoy() -> date:
    """Devuelve la fecha de hoy; los tests la sustituyen para fijar el día."""
    return date.today()
