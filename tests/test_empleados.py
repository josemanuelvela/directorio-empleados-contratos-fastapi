"""Tests de los endpoints de /empleados (CA-01 a CA-29)."""

from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app import storage
from app.main import app
from tests.ayudas import (
    EMPLEADO,
    EMPLEADO_CREADO,
    MENSAJE_404,
    MENSAJE_409_EMAIL,
    bytes_fichero,
    crear_empleado,
    ids_de,
    leer_fichero,
    preparar_empleado,
)

# ---------------------------------------------------------------- A. Alta


def test_alta_empleado_correcta(client: TestClient) -> None:
    # CA-01
    respuesta = crear_empleado(client)
    assert respuesta.status_code == 201
    assert respuesta.json() == EMPLEADO_CREADO
    assert storage.RUTA_DATOS.exists()
    assert leer_fichero() == {"empleados": [EMPLEADO_CREADO], "contratos": []}


def test_alta_tres_empleados_ids_consecutivos(client: TestClient) -> None:
    # CA-02
    for i in (1, 2, 3):
        respuesta = crear_empleado(client, email=f"empleado{i}@empresa.com")
        assert respuesta.status_code == 201
        assert respuesta.json()["id"] == i
    respuesta = client.get("/empleados")
    assert respuesta.status_code == 200
    assert [e["id"] for e in respuesta.json()] == [1, 2, 3]


def test_alta_ignora_id_y_activo_del_cuerpo(client: TestClient) -> None:
    # CA-03
    respuesta = client.post("/empleados", json={**EMPLEADO, "id": 99, "activo": False})
    assert respuesta.status_code == 201
    assert respuesta.json()["id"] == 1
    assert respuesta.json()["activo"] is True
    guardado = leer_fichero()["empleados"][0]
    assert guardado["id"] == 1
    assert guardado["activo"] is True


@pytest.mark.parametrize("cargo", ["desarrollador", "analista", "manager", "soporte"])
def test_alta_con_cada_cargo(client: TestClient, cargo: str) -> None:
    # CA-04
    respuesta = crear_empleado(client, cargo=cargo)
    assert respuesta.status_code == 201
    assert respuesta.json()["cargo"] == cargo


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("email", "no-es-un-email"),
        ("email", "ana@"),
        ("email", "@empresa.com"),
        ("email", "ana@empresa"),
        ("cargo", "gerente"),
        ("cargo", "Desarrollador"),
        ("cargo", "MANAGER"),
        ("cargo", ""),
    ],
)
def test_alta_empleado_rechazada(client: TestClient, campo: str, valor: str) -> None:
    # CA-05
    respuesta = crear_empleado(client, **{campo: valor})
    assert respuesta.status_code == 422
    assert client.get("/empleados").json() == []
    assert not storage.RUTA_DATOS.exists()


@pytest.mark.parametrize(
    "faltan",
    [["nombre"], ["email"], ["cargo"], ["nombre", "email", "cargo"]],
    ids=["sin_nombre", "sin_email", "sin_cargo", "vacio"],
)
def test_alta_con_campos_obligatorios_ausentes(
    client: TestClient, faltan: list[str]
) -> None:
    # CA-06
    cuerpo = {k: v for k, v in EMPLEADO.items() if k not in faltan}
    respuesta = client.post("/empleados", json=cuerpo)
    assert respuesta.status_code == 422
    ausentes = {
        tuple(error["loc"])
        for error in respuesta.json()["detail"]
        if error["type"] == "missing"
    }
    assert ausentes == {("body", campo) for campo in faltan}
    assert not storage.RUTA_DATOS.exists()


@pytest.mark.parametrize(
    "nombre",
    ["", "   ", "a" * 101, 123],
    ids=["vacio", "espacios", "101_letras", "numero"],
)
def test_alta_con_nombre_invalido(client: TestClient, nombre: Any) -> None:
    # CA-07
    respuesta = crear_empleado(client, nombre=nombre)
    assert respuesta.status_code == 422
    assert not storage.RUTA_DATOS.exists()


@pytest.mark.parametrize(
    ("enviado", "esperado"),
    [
        ("  Ana  ", "Ana"),
        ("a" * 100, "a" * 100),
        ("  " + "a" * 100 + "  ", "a" * 100),
    ],
    ids=["recorta", "limite_100", "recorta_y_limite_100"],
)
def test_alta_con_nombre_valido_se_recorta(
    client: TestClient, enviado: str, esperado: str
) -> None:
    # CA-08
    respuesta = crear_empleado(client, nombre=enviado)
    assert respuesta.status_code == 201
    assert respuesta.json()["nombre"] == esperado


@pytest.mark.parametrize("email", ["ana@empresa.com", "ANA@empresa.com"])
def test_alta_con_email_repetido_da_409(client: TestClient, email: str) -> None:
    # CA-09
    preparar_empleado(client)
    respuesta = crear_empleado(client, nombre="Otra Ana", email=email, cargo="analista")
    assert respuesta.status_code == 409
    assert respuesta.json() == MENSAJE_409_EMAIL
    assert len(client.get("/empleados").json()) == 1


def test_arranque_sin_fichero_ni_carpeta(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # CA-10
    ruta = tmp_path / "db" / "empleados.json"
    monkeypatch.setattr(storage, "RUTA_DATOS", ruta)
    with TestClient(app) as client:
        respuesta = client.get("/empleados")
        assert respuesta.status_code == 200
        assert respuesta.json() == []
        assert not ruta.exists()
        assert crear_empleado(client).status_code == 201
        assert ruta.exists()
        assert leer_fichero()["empleados"] == [EMPLEADO_CREADO]


# ---------------------------------------------------------------- B. Detalle


def test_detalle_empleado(client: TestClient) -> None:
    # CA-11
    preparar_empleado(client)
    respuesta = client.get("/empleados/1")
    assert respuesta.status_code == 200
    assert respuesta.json() == EMPLEADO_CREADO


@pytest.mark.parametrize("id_empleado", ["999", "0", "-1"])
def test_detalle_inexistente_da_404(client: TestClient, id_empleado: str) -> None:
    # CA-12
    respuesta = client.get(f"/empleados/{id_empleado}")
    assert respuesta.status_code == 404
    assert respuesta.json() == MENSAJE_404


@pytest.mark.parametrize("id_empleado", ["abc", "1.5"])
def test_detalle_con_id_no_entero_da_422(client: TestClient, id_empleado: str) -> None:
    # CA-13
    respuesta = client.get(f"/empleados/{id_empleado}")
    assert respuesta.status_code == 422
    assert isinstance(respuesta.json()["detail"], list)


# ---------------------------------------------------------------- C. Baja


def test_baja_logica(client: TestClient) -> None:
    # CA-14
    preparar_empleado(client)
    respuesta = client.delete("/empleados/1")
    assert respuesta.status_code == 200
    assert respuesta.json() == {**EMPLEADO_CREADO, "activo": False}
    assert client.get("/empleados/1").json()["activo"] is False
    listado = client.get("/empleados").json()
    assert [e["id"] for e in listado] == [1]
    assert leer_fichero()["empleados"] == [{**EMPLEADO_CREADO, "activo": False}]


def test_baja_repetida_es_idempotente(client: TestClient) -> None:
    # CA-15
    preparar_empleado(client)
    assert client.delete("/empleados/1").status_code == 200
    respuesta = client.delete("/empleados/1")
    assert respuesta.status_code == 200
    assert respuesta.json()["activo"] is False


def test_baja_de_empleado_inexistente_da_404(client: TestClient) -> None:
    # CA-16
    respuesta = client.delete("/empleados/999")
    assert respuesta.status_code == 404
    assert respuesta.json() == MENSAJE_404
    assert not storage.RUTA_DATOS.exists()


def test_email_de_empleado_de_baja_sigue_ocupado(client: TestClient) -> None:
    # CA-17
    preparar_empleado(client)
    assert client.delete("/empleados/1").status_code == 200
    respuesta = crear_empleado(client)
    assert respuesta.status_code == 409
    assert respuesta.json() == MENSAJE_409_EMAIL


# ---------------------------------------------------------------- D. Filtros


def preparar_listado(client: TestClient) -> None:
    """Crea los cuatro empleados de la seccion D y da de baja al 2."""
    datos = [
        ("Ana", "ana@empresa.com", "desarrollador"),
        ("Luis", "luis@empresa.com", "analista"),
        ("Marta", "marta@empresa.com", "desarrollador"),
        ("Pedro", "pedro@empresa.com", "analista"),
    ]
    for nombre, email, cargo in datos:
        respuesta = crear_empleado(client, nombre=nombre, email=email, cargo=cargo)
        assert respuesta.status_code == 201
    assert client.delete("/empleados/2").status_code == 200


def test_listado_sin_filtros_incluye_los_de_baja(client: TestClient) -> None:
    # CA-18
    preparar_listado(client)
    respuesta = client.get("/empleados")
    assert ids_de(respuesta) == [1, 2, 3, 4]
    assert respuesta.json()[1]["activo"] is False


@pytest.mark.parametrize(
    ("params", "esperados"),
    [
        ({"cargo": "analista"}, [2, 4]),
        ({"cargo": "desarrollador"}, [1, 3]),
        ({"activo": "false"}, [2]),
        ({"activo": "true"}, [1, 3, 4]),
    ],
    ids=["analista", "desarrollador", "inactivos", "activos"],
)
def test_listado_filtra_por_cargo_y_activo(
    client: TestClient, params: dict[str, str], esperados: list[int]
) -> None:
    # CA-19
    preparar_listado(client)
    assert ids_de(client.get("/empleados", params=params)) == esperados


@pytest.mark.parametrize(
    ("params", "esperados"),
    [
        ({"cargo": "analista", "activo": "true"}, [4]),
        ({"cargo": "analista", "activo": "false"}, [2]),
        ({"cargo": "desarrollador", "activo": "false"}, []),
        ({"cargo": "manager"}, []),
    ],
    ids=["analista_activo", "analista_baja", "desarrollador_baja", "manager"],
)
def test_listado_combina_filtros_con_y(
    client: TestClient, params: dict[str, str], esperados: list[int]
) -> None:
    # CA-20
    preparar_listado(client)
    assert ids_de(client.get("/empleados", params=params)) == esperados


@pytest.mark.parametrize(
    "params",
    [{"cargo": "gerente"}, {"cargo": "Analista"}, {"activo": "quizas"}],
)
def test_listado_con_filtro_invalido_da_422(
    client: TestClient, params: dict[str, str]
) -> None:
    # CA-21
    preparar_listado(client)
    respuesta = client.get("/empleados", params=params)
    assert respuesta.status_code == 422
    assert isinstance(respuesta.json()["detail"], list)


# ---------------------------------------------------------------- E. PUT


def test_actualizar_empleado(client: TestClient) -> None:
    # CA-22
    preparar_empleado(client)
    nuevo = {
        "nombre": "Ana María García",
        "email": "ana.garcia@empresa.com",
        "cargo": "manager",
    }
    esperado = {"id": 1, **nuevo, "activo": True}
    respuesta = client.put("/empleados/1", json=nuevo)
    assert respuesta.status_code == 200
    assert respuesta.json() == esperado
    assert client.get("/empleados/1").json() == esperado
    assert leer_fichero()["empleados"] == [esperado]


def test_actualizar_manteniendo_el_propio_email(client: TestClient) -> None:
    # CA-23
    preparar_empleado(client)
    nuevo = {"nombre": "Ana G.", "email": "ana@empresa.com", "cargo": "analista"}
    respuesta = client.put("/empleados/1", json=nuevo)
    assert respuesta.status_code == 200
    assert respuesta.json() == {"id": 1, **nuevo, "activo": True}


def test_actualizar_activo_da_de_baja_y_reactiva(client: TestClient) -> None:
    # CA-24
    preparar_empleado(client)
    respuesta = client.put("/empleados/1", json={**EMPLEADO, "activo": False})
    assert respuesta.status_code == 200
    assert respuesta.json()["activo"] is False
    assert leer_fichero()["empleados"][0]["activo"] is False
    respuesta = client.put("/empleados/1", json={**EMPLEADO, "activo": True})
    assert respuesta.status_code == 200
    assert respuesta.json()["activo"] is True
    assert leer_fichero()["empleados"][0]["activo"] is True
    # Tambien se reactiva uno dado de baja con DELETE.
    assert client.delete("/empleados/1").status_code == 200
    respuesta = client.put("/empleados/1", json={**EMPLEADO, "activo": True})
    assert respuesta.status_code == 200
    assert respuesta.json()["activo"] is True


@pytest.mark.parametrize(
    "extra", [{}, {"activo": None}], ids=["sin_activo", "activo_null"]
)
def test_actualizar_empleado_de_baja_sigue_de_baja(
    client: TestClient, extra: dict[str, Any]
) -> None:
    # CA-25
    preparar_empleado(client)
    assert client.delete("/empleados/1").status_code == 200
    nuevo = {"nombre": "Ana Nueva", "email": "ana@empresa.com", "cargo": "soporte"}
    respuesta = client.put("/empleados/1", json={**nuevo, **extra})
    assert respuesta.status_code == 200
    assert respuesta.json() == {"id": 1, **nuevo, "activo": False}


def test_actualizar_nunca_cambia_el_id(client: TestClient) -> None:
    # CA-26
    preparar_empleado(client)
    respuesta = client.put("/empleados/1", json={**EMPLEADO, "id": 99})
    assert respuesta.status_code == 200
    assert respuesta.json()["id"] == 1
    assert client.get("/empleados/99").status_code == 404
    listado = client.get("/empleados").json()
    assert [e["id"] for e in listado] == [1]


def test_actualizar_empleado_inexistente_da_404(client: TestClient) -> None:
    # CA-27
    respuesta = client.put("/empleados/999", json=EMPLEADO)
    assert respuesta.status_code == 404
    assert respuesta.json() == MENSAJE_404


@pytest.mark.parametrize(
    "cuerpo",
    [
        {"email": EMPLEADO["email"], "cargo": EMPLEADO["cargo"]},
        {**EMPLEADO, "email": "no-es-un-email"},
        {**EMPLEADO, "cargo": "gerente"},
        {**EMPLEADO, "nombre": "   "},
        {**EMPLEADO, "activo": "quizas"},
    ],
    ids=["sin_nombre", "email_invalido", "cargo_invalido", "nombre_espacios", "activo"],
)
def test_actualizar_con_datos_invalidos_da_422(
    client: TestClient, cuerpo: dict[str, Any]
) -> None:
    # CA-28
    preparar_empleado(client)
    antes = bytes_fichero()
    respuesta = client.put("/empleados/1", json=cuerpo)
    assert respuesta.status_code == 422
    assert client.get("/empleados/1").json() == EMPLEADO_CREADO
    assert bytes_fichero() == antes


@pytest.mark.parametrize(
    ("email", "ana_de_baja"),
    [
        ("ana@empresa.com", False),
        ("ANA@empresa.com", False),
        ("ana@empresa.com", True),
    ],
    ids=["igual", "mayusculas", "ana_de_baja"],
)
def test_actualizar_con_email_de_otro_da_409(
    client: TestClient, email: str, ana_de_baja: bool
) -> None:
    # CA-29
    preparar_empleado(client)
    luis = {"nombre": "Luis", "email": "luis@empresa.com", "cargo": "analista"}
    assert client.post("/empleados", json=luis).status_code == 201
    if ana_de_baja:
        assert client.delete("/empleados/1").status_code == 200
    respuesta = client.put("/empleados/2", json={**luis, "email": email})
    assert respuesta.status_code == 409
    assert respuesta.json() == MENSAJE_409_EMAIL
    assert client.get("/empleados/2").json() == {"id": 2, **luis, "activo": True}
