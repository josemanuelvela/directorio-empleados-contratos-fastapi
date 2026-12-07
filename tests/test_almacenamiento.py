"""Tests del almacenamiento, la concurrencia y los fallos de disco (CA-57 a CA-63)."""

import json
import os
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from httpx import Response

from app import storage
from app.main import app
from tests.ayudas import (
    CONTRATO,
    EMPLEADO,
    EMPLEADO_CREADO,
    MENSAJE_500,
    bytes_fichero,
    crear_contrato,
    crear_empleado,
    ids_de,
    leer_fichero,
    nombres_carpeta,
    preparar_empleado,
)

# ---------------------------------------------------------------- CA-57 y CA-62

E1: dict[str, Any] = {
    "id": 1,
    "nombre": "Ana",
    "email": "ana@empresa.com",
    "cargo": "analista",
    "activo": True,
}
E2: dict[str, Any] = {
    "id": 2,
    "nombre": "Luis",
    "email": "luis@empresa.com",
    "cargo": "soporte",
    "activo": True,
}
C1: dict[str, Any] = {
    "id_contrato": 1,
    "id_empleado": 1,
    "fecha_inicio": "2024-01-01",
    "fecha_fin": None,
    "salario_anual": 30000.0,
    "tipo": "indefinido",
}


def fichero(empleados: list[Any], contratos: list[Any]) -> bytes:
    """Serializa un contenido de fichero de datos."""
    datos = {"empleados": empleados, "contratos": contratos}
    return json.dumps(datos).encode("utf-8")


def sin(base: dict[str, Any], clave: str) -> dict[str, Any]:
    """Copia de un diccionario sin una clave."""
    return {k: v for k, v in base.items() if k != clave}


def comprobar_arranque_corrupto(ruta: Path, contenido: bytes) -> None:
    """Comprueba que arrancar con ese contenido falla citando la ruta y no lo toca."""
    ruta.write_bytes(contenido)
    with pytest.raises(RuntimeError, match="corrupto") as error:
        with TestClient(app):
            pass
    assert str(ruta) in str(error.value)
    assert ruta.read_bytes() == contenido


@pytest.mark.parametrize(
    "contenido",
    [
        b"{no es json",
        b"",
        b"[]",
        b'{"empleados": []}',
        b'{"empleados": [{"id": 1}], "contratos": []}',
        b"\xc3\x28",
    ],
    ids=[
        "no_json",
        "vacio",
        "lista",
        "falta_contratos",
        "empleado_incompleto",
        "no_utf8",
    ],
)
def test_fichero_corrupto_impide_arrancar(ruta_datos: Path, contenido: bytes) -> None:
    # CA-57
    comprobar_arranque_corrupto(ruta_datos, contenido)


@pytest.mark.parametrize(
    "contenido",
    [
        fichero([E1, {**E2, "id": 1}], []),
        fichero([E1, {**E2, "email": "ANA@empresa.com", "activo": False}], []),
        fichero([E1], [C1, C1]),
        fichero([E1], [{**C1, "id_empleado": 2}]),
        fichero([E1], [{**C1, "tipo": "temporal"}]),
        fichero([E1], [{**sin(C1, "fecha_fin"), "tipo": "prácticas"}]),
        fichero(
            [E1], [{**C1, "fecha_inicio": "2024-06-01", "fecha_fin": "2024-05-31"}]
        ),
        fichero([sin(E1, "activo")], []),
    ],
    ids=[
        "ids_empleado_repetidos",
        "email_repetido",
        "id_contrato_repetido",
        "contrato_sin_empleado",
        "temporal_sin_fecha_fin",
        "practicas_sin_clave_fecha_fin",
        "fecha_fin_anterior",
        "empleado_sin_activo",
    ],
)
def test_fichero_que_rompe_invariantes_impide_arrancar(
    ruta_datos: Path, contenido: bytes
) -> None:
    # CA-62
    comprobar_arranque_corrupto(ruta_datos, contenido)


def test_fichero_valido_arranca(ruta_datos: Path) -> None:
    # CA-62
    ruta_datos.write_bytes(fichero([E1, E2], [C1]))
    with TestClient(app) as client:
        assert ids_de(client.get("/empleados")) == [1, 2]
        assert ids_de(client.get("/empleados/1/contratos"), "id_contrato") == [1]


def test_temporal_que_termina_el_dia_que_empieza_arranca(ruta_datos: Path) -> None:
    # CA-62
    contrato = {**C1, "tipo": "temporal", "fecha_fin": "2024-01-01"}
    ruta_datos.write_bytes(fichero([E1], [contrato]))
    with TestClient(app) as client:
        assert ids_de(client.get("/empleados")) == [1]
        assert client.get("/empleados/1/contratos").json() == [contrato]


# ---------------------------------------------------------------- CA-58


def test_altas_simultaneas_con_emails_distintos(client: TestClient) -> None:
    # CA-58 (a)
    def alta(i: int) -> Response:
        return crear_empleado(client, email=f"empleado{i}@empresa.com")

    with ThreadPoolExecutor(max_workers=20) as pool:
        respuestas = list(pool.map(alta, range(1, 21)))
    assert [r.status_code for r in respuestas] == [201] * 20
    assert {r.json()["id"] for r in respuestas} == set(range(1, 21))
    assert {e["id"] for e in leer_fichero()["empleados"]} == set(range(1, 21))


def test_altas_simultaneas_con_el_mismo_email(client: TestClient) -> None:
    # CA-58 (b)
    with ThreadPoolExecutor(max_workers=10) as pool:
        respuestas = list(pool.map(lambda _: crear_empleado(client), range(10)))
    codigos = sorted(r.status_code for r in respuestas)
    assert codigos == [201] + [409] * 9
    assert len(client.get("/empleados").json()) == 1
    assert len(leer_fichero()["empleados"]) == 1


def test_contratos_simultaneos(client: TestClient) -> None:
    # CA-58 (c)
    preparar_empleado(client)
    with ThreadPoolExecutor(max_workers=20) as pool:
        respuestas = list(pool.map(lambda _: crear_contrato(client, 1), range(20)))
    assert [r.status_code for r in respuestas] == [201] * 20
    assert {r.json()["id_contrato"] for r in respuestas} == set(range(1, 21))
    assert len(leer_fichero()["contratos"]) == 20


# ---------------------------------------------------------------- CA-59 a CA-61

REPLACE_REAL = os.replace


class FalloDeDisco:
    """Sustituye os.replace y time.sleep registrando las llamadas."""

    def __init__(
        self, fallos: int | None, error: type[OSError] = PermissionError
    ) -> None:
        self.fallos = fallos  # None: falla siempre
        self.error = error
        self.llamadas = 0
        self.pausas: list[float] = []

    def replace(self, origen: Any, destino: Any) -> None:
        self.llamadas += 1
        if self.fallos is None or self.llamadas <= self.fallos:
            raise self.error("disco lleno" if self.error is OSError else "bloqueado")
        REPLACE_REAL(origen, destino)

    def sleep(self, segundos: float) -> None:
        self.pausas.append(segundos)

    def instalar(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(os, "replace", self.replace)
        monkeypatch.setattr(time, "sleep", self.sleep)


def test_guardado_reintenta_ante_permission_error(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # CA-59
    fallo = FalloDeDisco(fallos=2)
    fallo.instalar(monkeypatch)
    respuesta = crear_empleado(client)
    assert respuesta.status_code == 201
    assert fallo.llamadas == 3
    assert fallo.pausas == pytest.approx([0.05, 0.1])
    assert leer_fichero()["empleados"] == [EMPLEADO_CREADO]
    assert nombres_carpeta() == ["empleados.json"]


PETICIONES_CA60: list[tuple[str, str, str, dict[str, Any] | None, bool]] = [
    ("alta", "POST", "/empleados", EMPLEADO, False),
    (
        "put",
        "PUT",
        "/empleados/1",
        {"nombre": "Otro", "email": "otro@empresa.com", "cargo": "soporte"},
        True,
    ),
    ("delete", "DELETE", "/empleados/1", None, True),
    ("contrato", "POST", "/empleados/1/contratos", CONTRATO, True),
]


@pytest.mark.parametrize(
    ("metodo", "url", "cuerpo", "previo"),
    [caso[1:] for caso in PETICIONES_CA60],
    ids=[caso[0] for caso in PETICIONES_CA60],
)
def test_guardado_agotado_da_500_y_deshace(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    metodo: str,
    url: str,
    cuerpo: dict[str, Any] | None,
    previo: bool,
) -> None:
    # CA-60
    if previo:
        preparar_empleado(client)
    antes = bytes_fichero()
    fallo = FalloDeDisco(fallos=None)
    with monkeypatch.context() as parche:
        fallo.instalar(parche)
        respuesta = client.request(metodo, url, json=cuerpo)
    assert respuesta.status_code == 500
    assert respuesta.json() == MENSAJE_500
    assert fallo.llamadas == 5
    assert fallo.pausas == pytest.approx([0.05, 0.1, 0.2, 0.4])
    assert nombres_carpeta() == (["empleados.json"] if previo else [])
    assert bytes_fichero() == antes
    if not previo:
        assert client.get("/empleados").json() == []
    elif metodo == "PUT":
        assert client.get("/empleados/1").json() == EMPLEADO_CREADO
    elif metodo == "DELETE":
        assert client.get("/empleados/1").json()["activo"] is True
    else:
        assert client.get("/empleados/1/contratos").json() == []


def test_otro_oserror_no_se_reintenta(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # CA-61
    fallo = FalloDeDisco(fallos=None, error=OSError)
    with monkeypatch.context() as parche:
        fallo.instalar(parche)
        respuesta = crear_empleado(client)
    assert respuesta.status_code == 500
    assert respuesta.json() == MENSAJE_500
    assert fallo.llamadas == 1
    assert fallo.pausas == []
    assert client.get("/empleados").json() == []
    assert nombres_carpeta() == []


# ---------------------------------------------------------------- CA-63


class CerrojoEspia:
    """Cerrojo que avisa si alguien llega mientras otro lo tiene tomado."""

    def __init__(self, lector_esperando: threading.Event) -> None:
        self.real = threading.Lock()
        self.lector_esperando = lector_esperando

    def __enter__(self) -> "CerrojoEspia":
        if self.real.locked():
            self.lector_esperando.set()
        self.real.acquire()
        return self

    def __exit__(self, *args: object) -> bool:
        self.real.release()
        return False


def comprobar_lectura_espera_a_la_escritura(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    escritura: Callable[[], Response],
    lectura: Callable[[], Response],
) -> tuple[Response, Response]:
    """Lanza escritura y lectura en hilos, con el disco fallando al guardar."""
    lector_esperando = threading.Event()
    escritor_dentro = threading.Event()

    def replace_que_falla(origen: Any, destino: Any) -> None:
        escritor_dentro.set()
        lector_esperando.wait(5)
        raise OSError("disco lleno")

    monkeypatch.setattr(storage, "CERROJO", CerrojoEspia(lector_esperando))
    monkeypatch.setattr(os, "replace", replace_que_falla)
    with ThreadPoolExecutor(max_workers=2) as pool:
        futuro_escritura = pool.submit(escritura)
        dentro = escritor_dentro.wait(5)
        futuro_lectura = pool.submit(lectura)
        resultado = (futuro_escritura.result(), futuro_lectura.result())
    assert dentro
    assert lector_esperando.is_set()
    return resultado


def test_lectura_espera_al_cerrojo_en_alta(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # CA-63 (a)
    escritura, lectura = comprobar_lectura_espera_a_la_escritura(
        client,
        monkeypatch,
        lambda: crear_empleado(client),
        lambda: client.get("/empleados"),
    )
    assert escritura.status_code == 500
    assert escritura.json() == MENSAJE_500
    assert lectura.status_code == 200
    assert lectura.json() == []


def test_lectura_espera_al_cerrojo_en_baja(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # CA-63 (b)
    preparar_empleado(client)
    escritura, lectura = comprobar_lectura_espera_a_la_escritura(
        client,
        monkeypatch,
        lambda: client.delete("/empleados/1"),
        lambda: client.get("/empleados/1"),
    )
    assert escritura.status_code == 500
    assert escritura.json() == MENSAJE_500
    assert lectura.status_code == 200
    assert lectura.json() == EMPLEADO_CREADO


def test_lectura_espera_al_cerrojo_en_contrato(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # CA-63 (c)
    preparar_empleado(client)
    escritura, lectura = comprobar_lectura_espera_a_la_escritura(
        client,
        monkeypatch,
        lambda: crear_contrato(client, 1),
        lambda: client.get("/empleados/1/contratos"),
    )
    assert escritura.status_code == 500
    assert escritura.json() == MENSAJE_500
    assert lectura.status_code == 200
    assert lectura.json() == []
