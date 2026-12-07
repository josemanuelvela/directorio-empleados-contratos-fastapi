"""Tests de robustez de la entrada (CA-53 a CA-56, CA-64 y CA-65)."""

import json
from typing import Any

import pytest
from fastapi.testclient import TestClient
from httpx import Response

from app import storage
from tests.ayudas import (
    EMPLEADO_CREADO,
    bytes_fichero,
    leer_fichero,
    preparar_empleado,
)


def objeto_json(defecto: dict[str, str], crudos: dict[str, str]) -> str:
    """Construye texto JSON literal; los valores se insertan sin codificar."""
    campos = {**defecto, **crudos}
    return "{" + ", ".join(f'"{k}": {v}' for k, v in campos.items()) + "}"


def empleado_json(**crudos: str) -> str:
    """Texto JSON de un empleado valido con los valores crudos indicados."""
    defecto = {
        "nombre": '"Ana García"',
        "email": '"ana@empresa.com"',
        "cargo": '"desarrollador"',
    }
    return objeto_json(defecto, crudos)


def contrato_json(**crudos: str) -> str:
    """Texto JSON de un contrato valido con los valores crudos indicados."""
    defecto = {
        "fecha_inicio": '"2024-01-01"',
        "fecha_fin": '"2999-12-31"',
        "salario_anual": "30000.0",
        "tipo": '"temporal"',
    }
    return objeto_json(defecto, crudos)


def enviar(
    client: TestClient, metodo: str, url: str, texto: str | bytes, tipo: str
) -> Response:
    """Envia el cuerpo tal cual, con el Content-Type indicado."""
    contenido = texto.encode("utf-8") if isinstance(texto, str) else texto
    return client.request(
        metodo, url, content=contenido, headers={"Content-Type": tipo}
    )


def enviar_json(client: TestClient, metodo: str, url: str, texto: str) -> Response:
    """Envia texto JSON literal como application/json."""
    return enviar(client, metodo, url, texto, "application/json")


def comprobar_422_serializable(respuesta: Response) -> list[dict[str, Any]]:
    """Comprueba el 422 con JSON valido y devuelve la lista de errores."""
    assert respuesta.status_code == 422
    errores: list[dict[str, Any]] = respuesta.json()["detail"]
    assert isinstance(errores, list)
    assert errores
    for error in errores:
        assert isinstance(error, dict)
        assert {"type", "loc", "msg"} <= error.keys()
    return errores


def estado(client: TestClient) -> tuple[bytes | None, Any]:
    """Foto del estado: bytes del fichero y listado de empleados."""
    return bytes_fichero(), client.get("/empleados").json()


def preparar_si_hace_falta(client: TestClient, url: str) -> None:
    """Crea el empleado 1 salvo en el alta, que no lo necesita."""
    if url != "/empleados":
        preparar_empleado(client)


# ---------------------------------------------------------------- CA-53


@pytest.mark.parametrize(
    ("literal", "esperado"),
    [
        ("NaN", "NaN"),
        ("Infinity", "Infinity"),
        ("-Infinity", "-Infinity"),
        ("1e999", "Infinity"),
    ],
)
def test_salario_no_finito_da_422(
    client: TestClient, literal: str, esperado: str
) -> None:
    # CA-53
    preparar_empleado(client)
    antes = estado(client)
    texto = contrato_json(salario_anual=literal)
    errores = comprobar_422_serializable(
        enviar_json(client, "POST", "/empleados/1/contratos", texto)
    )
    assert any(
        e["loc"] == ["body", "salario_anual"] and e.get("input") == esperado
        for e in errores
    )
    assert estado(client) == antes
    assert leer_fichero()["contratos"] == []


# ---------------------------------------------------------------- CA-54


@pytest.mark.parametrize(
    ("metodo", "url", "texto"),
    [
        ("POST", "/empleados", empleado_json(email="Infinity")),
        ("POST", "/empleados", empleado_json(cargo="-Infinity")),
        ("POST", "/empleados", "NaN"),
        ("POST", "/empleados", '{"otro": NaN}'),
        ("PUT", "/empleados/1", empleado_json(activo="NaN")),
        ("POST", "/empleados/1/contratos", contrato_json(fecha_inicio="NaN")),
        ("POST", "/empleados/1/contratos", contrato_json(tipo="Infinity")),
    ],
    ids=[
        "email_infinito",
        "cargo_menos_infinito",
        "cuerpo_nan",
        "campo_desconocido_nan",
        "put_activo_nan",
        "contrato_fecha_nan",
        "contrato_tipo_infinito",
    ],
)
def test_valores_no_finitos_dan_422_serializable(
    client: TestClient, metodo: str, url: str, texto: str
) -> None:
    # CA-54
    preparar_si_hace_falta(client, url)
    antes = estado(client)
    comprobar_422_serializable(enviar_json(client, metodo, url, texto))
    assert estado(client) == antes


def test_nombre_nan_informa_el_input_como_texto(client: TestClient) -> None:
    # CA-54
    antes = estado(client)
    errores = comprobar_422_serializable(
        enviar_json(client, "POST", "/empleados", empleado_json(nombre="NaN"))
    )
    assert any(
        e["loc"] == ["body", "nombre"] and e.get("input") == "NaN" for e in errores
    )
    assert estado(client) == antes


# ---------------------------------------------------------------- CA-55


@pytest.mark.parametrize(
    ("metodo", "url", "texto"),
    [
        ("POST", "/empleados", empleado_json(nombre='"\\ud800"')),
        ("POST", "/empleados", empleado_json(email='"ana\\ud800@empresa.com"')),
        ("POST", "/empleados", empleado_json(cargo='"\\ud800"')),
        ("POST", "/empleados", '{"\\ud800": "x"}'),
        ("PUT", "/empleados/1", empleado_json(nombre='"\\ud800"')),
        ("POST", "/empleados/1/contratos", contrato_json(tipo='"\\ud800"')),
    ],
    ids=["nombre", "email", "cargo", "clave_del_cuerpo", "put_nombre", "contrato_tipo"],
)
def test_sustitutos_unicode_dan_422_serializable(
    client: TestClient, metodo: str, url: str, texto: str
) -> None:
    # CA-55
    preparar_si_hace_falta(client, url)
    antes = estado(client)
    comprobar_422_serializable(enviar_json(client, metodo, url, texto))
    assert estado(client) == antes


def test_sustituto_en_nombre_informa_el_input_escapado(client: TestClient) -> None:
    # CA-55
    texto = empleado_json(nombre='"\\ud800"')
    errores = comprobar_422_serializable(
        enviar_json(client, "POST", "/empleados", texto)
    )
    assert any(
        e["loc"] == ["body", "nombre"] and e.get("input") == "\\ud800" for e in errores
    )
    assert not storage.RUTA_DATOS.exists()


# ---------------------------------------------------------------- CA-56


def test_campos_desconocidos_con_valores_raros_se_ignoran(
    client: TestClient,
) -> None:
    # CA-56
    texto = empleado_json(extra="NaN", otro='"\\ud800"')
    respuesta = enviar_json(client, "POST", "/empleados", texto)
    assert respuesta.status_code == 201
    assert respuesta.json() == EMPLEADO_CREADO
    contenido = storage.RUTA_DATOS.read_text(encoding="utf-8")
    assert json.loads(contenido)["empleados"] == [EMPLEADO_CREADO]
    assert "extra" not in contenido
    assert "otro" not in contenido


# ---------------------------------------------------------------- CA-64 / CA-65

NO_UTF8 = b"\xc3\x28"
ENDPOINTS_CUERPO = [
    ("POST", "/empleados"),
    ("PUT", "/empleados/1"),
    ("POST", "/empleados/1/contratos"),
]


@pytest.mark.parametrize("tipo", ["text/plain", "application/octet-stream"])
@pytest.mark.parametrize(("metodo", "url"), ENDPOINTS_CUERPO)
def test_cuerpo_no_utf8_no_json_da_422(
    client: TestClient, metodo: str, url: str, tipo: str
) -> None:
    # CA-64
    preparar_si_hace_falta(client, url)
    antes = estado(client)
    errores = comprobar_422_serializable(enviar(client, metodo, url, NO_UTF8, tipo))
    assert any(e.get("input") == "\\xc3(" for e in errores)
    assert estado(client) == antes


@pytest.mark.parametrize(("metodo", "url"), ENDPOINTS_CUERPO)
def test_cuerpo_no_utf8_como_json_da_400(
    client: TestClient, metodo: str, url: str
) -> None:
    # CA-65
    preparar_si_hace_falta(client, url)
    antes = estado(client)
    respuesta = enviar(client, metodo, url, NO_UTF8, "application/json")
    assert respuesta.status_code == 400
    assert respuesta.json() == {"detail": "There was an error parsing the body"}
    assert estado(client) == antes
