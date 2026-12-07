"""Fixtures comunes: fichero de datos temporal y cliente con lifespan."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import storage
from app.main import app


@pytest.fixture
def ruta_datos(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Sustituye RUTA_DATOS por un fichero temporal que todavia no existe."""
    ruta = tmp_path / "empleados.json"
    monkeypatch.setattr(storage, "RUTA_DATOS", ruta)
    return ruta


@pytest.fixture
def client(ruta_datos: Path) -> Iterator[TestClient]:
    """Cliente con el lifespan ejecutado y datos aislados en un temporal."""
    with TestClient(app) as client:
        yield client
