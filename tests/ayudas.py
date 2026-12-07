"""Datos de ejemplo y funciones auxiliares compartidas por los tests."""

import json
from typing import Any

from fastapi.testclient import TestClient
from httpx import Response

from app import storage

EMPLEADO: dict[str, Any] = {
    "nombre": "Ana García",
    "email": "ana@empresa.com",
    "cargo": "desarrollador",
}

EMPLEADO_CREADO: dict[str, Any] = {"id": 1, **EMPLEADO, "activo": True}

CONTRATO: dict[str, Any] = {
    "fecha_inicio": "2024-01-01",
    "fecha_fin": "2999-12-31",
    "salario_anual": 30000.0,
    "tipo": "temporal",
}

CONTRATO_CREADO: dict[str, Any] = {"id_contrato": 1, "id_empleado": 1, **CONTRATO}

MENSAJE_404 = {"detail": "Empleado no encontrado"}
MENSAJE_409_EMAIL = {"detail": "Ya existe un empleado con ese email"}
MENSAJE_409_BAJA = {"detail": "El empleado está dado de baja"}
MENSAJE_500 = {"detail": "No se pudieron guardar los datos"}
MENSAJE_422_1 = "fecha_fin es obligatoria en contratos temporales y de prácticas"
MENSAJE_422_2 = "fecha_fin debe ser igual o posterior a fecha_inicio"


def crear_empleado(client: TestClient, **cambios: Any) -> Response:
    """Da de alta un empleado valido, sobrescribiendo los campos indicados."""
    return client.post("/empleados", json={**EMPLEADO, **cambios})


def crear_contrato(client: TestClient, id_empleado: int, **cambios: Any) -> Response:
    """Registra un contrato valido, sobrescribiendo los campos indicados."""
    return client.post(
        f"/empleados/{id_empleado}/contratos", json={**CONTRATO, **cambios}
    )


def preparar_empleado(client: TestClient) -> None:
    """Crea el empleado 1 y comprueba que se ha creado."""
    assert crear_empleado(client).status_code == 201


def leer_fichero() -> dict[str, Any]:
    """Lee y decodifica el fichero de datos temporal."""
    texto = storage.RUTA_DATOS.read_text(encoding="utf-8")
    datos: dict[str, Any] = json.loads(texto)
    return datos


def bytes_fichero() -> bytes | None:
    """Devuelve los bytes del fichero de datos, o None si no existe."""
    if not storage.RUTA_DATOS.exists():
        return None
    return storage.RUTA_DATOS.read_bytes()


def nombres_carpeta() -> list[str]:
    """Lista los nombres que hay en la carpeta del fichero de datos."""
    return sorted(p.name for p in storage.RUTA_DATOS.parent.iterdir())


def ids_de(respuesta: Response, clave: str = "id") -> list[int]:
    """Comprueba que la respuesta es 200 y devuelve los ids de la lista."""
    assert respuesta.status_code == 200
    return [elemento[clave] for elemento in respuesta.json()]
