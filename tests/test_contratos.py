"""Tests de los endpoints de /empleados/{id}/contratos (CA-30 a CA-52)."""

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app import storage
from app.main import app
from tests.ayudas import (
    CONTRATO,
    CONTRATO_CREADO,
    EMPLEADO,
    EMPLEADO_CREADO,
    MENSAJE_404,
    MENSAJE_409_BAJA,
    MENSAJE_422_1,
    MENSAJE_422_2,
    bytes_fichero,
    crear_contrato,
    crear_empleado,
    ids_de,
    leer_fichero,
    nombres_carpeta,
    preparar_empleado,
)


def sin_contratos_guardados() -> bool:
    """Indica si el fichero existe y su lista de contratos esta vacia."""
    return storage.RUTA_DATOS.exists() and leer_fichero()["contratos"] == []


def mensajes_422(respuesta: Any) -> list[str]:
    """Devuelve los `msg` de los errores de una respuesta 422."""
    assert respuesta.status_code == 422
    return [error["msg"] for error in respuesta.json()["detail"]]


# ---------------------------------------------------------------- F. Alta


def test_registrar_contrato_empleado_existente(client: TestClient) -> None:
    # CA-30
    preparar_empleado(client)
    respuesta = crear_contrato(client, 1)
    assert respuesta.status_code == 201
    assert respuesta.json() == CONTRATO_CREADO
    assert CONTRATO_CREADO in leer_fichero()["contratos"]


def test_id_contrato_es_un_contador_global(client: TestClient) -> None:
    # CA-31
    preparar_empleado(client)
    assert crear_empleado(client, email="luis@empresa.com").status_code == 201
    esperados = [(1, 1), (2, 2), (1, 3)]
    for id_empleado, id_contrato in esperados:
        respuesta = crear_contrato(client, id_empleado)
        assert respuesta.status_code == 201
        assert respuesta.json()["id_contrato"] == id_contrato
        assert respuesta.json()["id_empleado"] == id_empleado


def test_contrato_ignora_ids_del_cuerpo(client: TestClient) -> None:
    # CA-32
    preparar_empleado(client)
    cuerpo = {**CONTRATO, "id_contrato": 99, "id_empleado": 999}
    respuesta = client.post("/empleados/1/contratos", json=cuerpo)
    assert respuesta.status_code == 201
    assert respuesta.json()["id_contrato"] == 1
    assert respuesta.json()["id_empleado"] == 1


@pytest.mark.parametrize(
    "cuerpo",
    [
        {"fecha_inicio": "2024-01-01", "salario_anual": 25000, "tipo": "indefinido"},
        {
            "fecha_inicio": "2024-01-01",
            "fecha_fin": None,
            "salario_anual": 25000,
            "tipo": "indefinido",
        },
    ],
    ids=["sin_fecha_fin", "fecha_fin_null"],
)
def test_contrato_indefinido_sin_fecha_fin(
    client: TestClient, cuerpo: dict[str, Any]
) -> None:
    # CA-33
    preparar_empleado(client)
    respuesta = client.post("/empleados/1/contratos", json=cuerpo)
    assert respuesta.status_code == 201
    assert respuesta.json()["fecha_fin"] is None


def test_contrato_indefinido_con_fecha_fin(client: TestClient) -> None:
    # CA-33
    preparar_empleado(client)
    respuesta = crear_contrato(client, 1, tipo="indefinido", fecha_fin="2030-12-31")
    assert respuesta.status_code == 201
    assert respuesta.json()["fecha_fin"] == "2030-12-31"


def test_contrato_practicas_con_tilde(client: TestClient) -> None:
    # CA-33
    preparar_empleado(client)
    respuesta = crear_contrato(client, 1, tipo="prácticas")
    assert respuesta.status_code == 201
    assert respuesta.json()["tipo"] == "prácticas"


@pytest.mark.parametrize("tipo", ["practicas", "Temporal", "fijo", ""])
def test_contrato_con_tipo_invalido_da_422(client: TestClient, tipo: str) -> None:
    # CA-34
    preparar_empleado(client)
    assert crear_contrato(client, 1, tipo=tipo).status_code == 422
    assert sin_contratos_guardados()


@pytest.mark.parametrize("tipo", ["temporal", "prácticas"])
@pytest.mark.parametrize("forma", ["ausente", "null"])
def test_contrato_con_termino_sin_fecha_fin_da_422(
    client: TestClient, tipo: str, forma: str
) -> None:
    # CA-35
    preparar_empleado(client)
    cuerpo = {**CONTRATO, "tipo": tipo}
    if forma == "ausente":
        del cuerpo["fecha_fin"]
    else:
        cuerpo["fecha_fin"] = None
    respuesta = client.post("/empleados/1/contratos", json=cuerpo)
    assert any(MENSAJE_422_1 in msg for msg in mensajes_422(respuesta))
    assert sin_contratos_guardados()


@pytest.mark.parametrize("tipo", ["indefinido", "temporal", "prácticas"])
def test_contrato_con_fecha_fin_anterior_da_422(client: TestClient, tipo: str) -> None:
    # CA-36
    preparar_empleado(client)
    respuesta = crear_contrato(
        client, 1, tipo=tipo, fecha_inicio="2024-06-01", fecha_fin="2024-05-31"
    )
    assert any(MENSAJE_422_2 in msg for msg in mensajes_422(respuesta))
    assert sin_contratos_guardados()


@pytest.mark.parametrize("tipo", ["indefinido", "temporal", "prácticas"])
def test_contrato_que_termina_el_dia_que_empieza(client: TestClient, tipo: str) -> None:
    # CA-36
    preparar_empleado(client)
    respuesta = crear_contrato(
        client, 1, tipo=tipo, fecha_inicio="2024-06-01", fecha_fin="2024-06-01"
    )
    assert respuesta.status_code == 201


@pytest.mark.parametrize("salario", [0, -1, -30000.5, "mucho"])
def test_contrato_con_salario_invalido_da_422(client: TestClient, salario: Any) -> None:
    # CA-37
    preparar_empleado(client)
    assert crear_contrato(client, 1, salario_anual=salario).status_code == 422
    assert sin_contratos_guardados()


def test_contrato_con_salario_minimo_valido(client: TestClient) -> None:
    # CA-37
    preparar_empleado(client)
    respuesta = crear_contrato(client, 1, salario_anual=0.01)
    assert respuesta.status_code == 201
    assert respuesta.json()["salario_anual"] == 0.01


@pytest.mark.parametrize("campo", ["fecha_inicio", "salario_anual", "tipo"])
def test_contrato_con_campo_obligatorio_ausente_da_422(
    client: TestClient, campo: str
) -> None:
    # CA-38
    preparar_empleado(client)
    cuerpo = {k: v for k, v in CONTRATO.items() if k != campo}
    respuesta = client.post("/empleados/1/contratos", json=cuerpo)
    assert respuesta.status_code == 422
    assert any(
        error["type"] == "missing" and error["loc"] == ["body", campo]
        for error in respuesta.json()["detail"]
    )
    assert sin_contratos_guardados()


@pytest.mark.parametrize(
    "cambios",
    [{"fecha_inicio": "2024-02-30"}, {"fecha_fin": "no-es-una-fecha"}],
    ids=["fecha_inicio_imposible", "fecha_fin_no_fecha"],
)
def test_contrato_con_fecha_invalida_da_422(
    client: TestClient, cambios: dict[str, str]
) -> None:
    # CA-38
    preparar_empleado(client)
    assert crear_contrato(client, 1, **cambios).status_code == 422
    assert sin_contratos_guardados()


def test_contrato_futuro_y_contratos_identicos(client: TestClient) -> None:
    # CA-39
    preparar_empleado(client)
    fechas = {"fecha_inicio": "2999-01-01", "fecha_fin": "2999-12-31"}
    for esperado in (1, 2):
        respuesta = crear_contrato(client, 1, **fechas)
        assert respuesta.status_code == 201
        assert respuesta.json()["id_contrato"] == esperado


def test_contrato_de_empleado_inexistente(client: TestClient) -> None:
    # CA-40
    respuesta = crear_contrato(client, 999)
    assert respuesta.status_code == 404
    assert respuesta.json() == MENSAJE_404
    assert client.post("/empleados/999/contratos", json={}).status_code == 422
    assert not storage.RUTA_DATOS.exists()


def test_contrato_de_empleado_de_baja_da_409(client: TestClient) -> None:
    # CA-41
    preparar_empleado(client)
    assert client.delete("/empleados/1").status_code == 200
    respuesta = crear_contrato(client, 1)
    assert respuesta.status_code == 409
    assert respuesta.json() == MENSAJE_409_BAJA
    assert sin_contratos_guardados()
    reactivar = client.put("/empleados/1", json={**EMPLEADO, "activo": True})
    assert reactivar.status_code == 200
    assert crear_contrato(client, 1).status_code == 201


def test_formato_del_fichero_con_contratos(client: TestClient) -> None:
    # CA-42
    preparar_empleado(client)
    primero = {
        "fecha_inicio": "2024-01-01",
        "fecha_fin": "2024-06-30",
        "salario_anual": 9000.5,
        "tipo": "prácticas",
    }
    segundo = {
        "fecha_inicio": "2024-07-01",
        "salario_anual": 28000,
        "tipo": "indefinido",
    }
    assert client.post("/empleados/1/contratos", json=primero).status_code == 201
    assert client.post("/empleados/1/contratos", json=segundo).status_code == 201
    texto = storage.RUTA_DATOS.read_text(encoding="utf-8")
    assert json.loads(texto) == {
        "empleados": [EMPLEADO_CREADO],
        "contratos": [
            {"id_contrato": 1, "id_empleado": 1, **primero},
            {"id_contrato": 2, "id_empleado": 1, **segundo, "fecha_fin": None},
        ],
    }
    assert '"prácticas"' in texto
    assert '"Ana García"' in texto
    assert nombres_carpeta() == ["empleados.json"]


# ---------------------------------------------------------------- G. Listado


def preparar_tres_contratos(client: TestClient) -> None:
    """Crea los empleados 1 y 2 y los contratos A (1), B (2) y C (1)."""
    preparar_empleado(client)
    assert crear_empleado(client, email="luis@empresa.com").status_code == 201
    for id_empleado in (1, 2, 1):
        assert crear_contrato(client, id_empleado).status_code == 201


def test_listado_de_contratos_solo_del_empleado(client: TestClient) -> None:
    # CA-43
    preparar_tres_contratos(client)
    primero = client.get("/empleados/1/contratos")
    assert ids_de(primero, "id_contrato") == [1, 3]
    assert {c["id_empleado"] for c in primero.json()} == {1}
    segundo = client.get("/empleados/2/contratos")
    assert ids_de(segundo, "id_contrato") == [2]


def test_listado_de_contratos_vacio(client: TestClient) -> None:
    # CA-44
    preparar_empleado(client)
    respuesta = client.get("/empleados/1/contratos")
    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_listado_de_contratos_de_empleado_inexistente(client: TestClient) -> None:
    # CA-45
    respuesta = client.get("/empleados/999/contratos")
    assert respuesta.status_code == 404
    assert respuesta.json() == MENSAJE_404
    assert client.get("/empleados/abc/contratos").status_code == 422


def test_baja_no_modifica_los_contratos(client: TestClient) -> None:
    # CA-46
    preparar_empleado(client)
    assert crear_contrato(client, 1).status_code == 201
    assert crear_contrato(client, 1, tipo="indefinido").status_code == 201
    antes = client.get("/empleados/1/contratos").json()
    contratos_antes = leer_fichero()["contratos"]
    assert len(antes) == 2
    assert client.delete("/empleados/1").status_code == 200
    despues = client.get("/empleados/1/contratos")
    assert despues.status_code == 200
    assert despues.json() == antes
    assert leer_fichero()["contratos"] == contratos_antes


def preparar_contratos_de_vencimiento(client: TestClient) -> None:
    """Crea el empleado 1 con un contrato vencido, uno vigente y uno sin fin."""
    preparar_empleado(client)
    cuerpos = [
        {
            "fecha_inicio": "2000-01-01",
            "fecha_fin": "2000-12-31",
            "salario_anual": 20000,
            "tipo": "temporal",
        },
        {
            "fecha_inicio": "2024-01-01",
            "fecha_fin": "2999-12-31",
            "salario_anual": 30000,
            "tipo": "temporal",
        },
        {"fecha_inicio": "2024-01-01", "salario_anual": 40000, "tipo": "indefinido"},
    ]
    for cuerpo in cuerpos:
        assert client.post("/empleados/1/contratos", json=cuerpo).status_code == 201


def test_filtro_vencidos_true(client: TestClient) -> None:
    # CA-47
    preparar_contratos_de_vencimiento(client)
    respuesta = client.get("/empleados/1/contratos", params={"vencidos": "true"})
    assert ids_de(respuesta, "id_contrato") == [1]


@pytest.mark.parametrize(
    ("params", "esperados"),
    [({"vencidos": "false"}, [2, 3]), ({}, [1, 2, 3])],
    ids=["false", "sin_parametro"],
)
def test_filtro_vencidos_false_y_sin_filtro(
    client: TestClient, params: dict[str, str], esperados: list[int]
) -> None:
    # CA-48
    preparar_contratos_de_vencimiento(client)
    respuesta = client.get("/empleados/1/contratos", params=params)
    assert ids_de(respuesta, "id_contrato") == esperados


def test_frontera_de_vencido_respecto_a_hoy(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # CA-49
    monkeypatch.setattr(storage, "hoy", lambda: date(2030, 6, 15))
    preparar_empleado(client)
    base = {"fecha_inicio": "2030-01-01", "salario_anual": 20000, "tipo": "temporal"}
    termina_hoy = {**base, "fecha_fin": "2030-06-15"}
    termino_ayer = {**base, "fecha_fin": "2030-06-14"}
    assert client.post("/empleados/1/contratos", json=termina_hoy).status_code == 201
    assert client.post("/empleados/1/contratos", json=termino_ayer).status_code == 201
    vencidos = client.get("/empleados/1/contratos", params={"vencidos": "true"})
    assert ids_de(vencidos, "id_contrato") == [2]
    vigentes = client.get("/empleados/1/contratos", params={"vencidos": "false"})
    assert ids_de(vigentes, "id_contrato") == [1]


def test_filtro_vencidos_invalido_da_422(client: TestClient) -> None:
    # CA-50
    preparar_empleado(client)
    respuesta = client.get("/empleados/1/contratos", params={"vencidos": "quizas"})
    assert respuesta.status_code == 422
    assert isinstance(respuesta.json()["detail"], list)


def test_persistencia_tras_reiniciar(ruta_datos: Path) -> None:
    # CA-51
    with TestClient(app) as primero:
        preparar_empleado(primero)
        assert crear_contrato(primero, 1).status_code == 201
        empleados = primero.get("/empleados").json()
        contratos = primero.get("/empleados/1/contratos").json()
    assert empleados == [EMPLEADO_CREADO]
    assert contratos == [CONTRATO_CREADO]
    with TestClient(app) as segundo:
        assert segundo.get("/empleados").json() == empleados
        assert segundo.get("/empleados/1/contratos").json() == contratos


def test_ids_continuan_tras_cargar_un_fichero_existente(ruta_datos: Path) -> None:
    # CA-52
    datos = {
        "empleados": [
            {
                "id": 5,
                "nombre": "Eva",
                "email": "eva@empresa.com",
                "cargo": "soporte",
                "activo": True,
            },
            {**EMPLEADO_CREADO, "activo": False},
        ],
        "contratos": [
            {
                "id_contrato": 3,
                "id_empleado": 5,
                "fecha_inicio": "2024-01-01",
                "fecha_fin": None,
                "salario_anual": 30000.0,
                "tipo": "indefinido",
            }
        ],
    }
    ruta_datos.write_text(json.dumps(datos), encoding="utf-8")
    with TestClient(app) as client:
        assert ids_de(client.get("/empleados")) == [1, 5]
        nuevo = crear_empleado(client, email="luis@empresa.com")
        assert nuevo.status_code == 201
        assert nuevo.json()["id"] == 6
        contrato = crear_contrato(client, 5)
        assert contrato.status_code == 201
        assert contrato.json()["id_contrato"] == 4


def test_bytes_del_fichero_no_cambian_en_lecturas(client: TestClient) -> None:
    # RN-14: las lecturas nunca escriben (apoya CA-44 y CA-47).
    preparar_empleado(client)
    assert crear_contrato(client, 1).status_code == 201
    antes = bytes_fichero()
    assert client.get("/empleados").status_code == 200
    assert client.get("/empleados/1").status_code == 200
    assert client.get("/empleados/1/contratos").status_code == 200
    assert antes is not None
    assert bytes_fichero() == antes
