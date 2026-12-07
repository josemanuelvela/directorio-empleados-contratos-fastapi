"""Punto de entrada de la API del directorio de empleados y contratos."""

import math
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app import storage
from app.routers import contratos, empleados


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Carga los datos al arrancar."""
    storage.cargar()
    yield


app = FastAPI(title="Directorio de empleados y contratos", lifespan=lifespan)
app.include_router(empleados.router)
app.include_router(contratos.router)


def sanear(valor: Any) -> Any:
    """Sustituye lo que no se puede serializar a JSON por texto equivalente."""
    if isinstance(valor, float) and not math.isfinite(valor):
        return (
            "NaN" if math.isnan(valor) else ("Infinity" if valor > 0 else "-Infinity")
        )
    if isinstance(valor, str):
        return valor.encode("utf-8", "backslashreplace").decode("utf-8")
    if isinstance(valor, bytes):
        return valor.decode("utf-8", "backslashreplace")
    if isinstance(valor, dict):
        return {sanear(k): sanear(v) for k, v in valor.items()}
    if isinstance(valor, list | tuple):
        return [sanear(v) for v in valor]
    return valor


@app.exception_handler(RequestValidationError)
async def errores_de_validacion(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Devuelve el 422 habitual con los errores saneados para JSON."""
    errores = jsonable_encoder(sanear(exc.errors()))
    return JSONResponse(status_code=422, content={"detail": errores})
