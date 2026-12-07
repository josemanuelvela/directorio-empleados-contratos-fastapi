"""Endpoints de empleados."""

from fastapi import APIRouter, HTTPException

from app import storage
from app.models import Cargo, Empleado, EmpleadoActualizar, EmpleadoCrear

router = APIRouter(prefix="/empleados", tags=["empleados"])

NO_ENCONTRADO = "Empleado no encontrado"
ERROR_GUARDADO = "No se pudieron guardar los datos"


def _email_en_uso(email: str, excepto_id: int | None = None) -> bool:
    """Indica si otro empleado usa ya ese email, sin distinguir mayúsculas."""
    return any(
        e.email.lower() == email.lower() and e.id != excepto_id
        for e in storage.empleados
    )


def _posicion(id_empleado: int) -> int:
    """Devuelve la posición del empleado en el almacén o lanza 404."""
    for posicion, empleado in enumerate(storage.empleados):
        if empleado.id == id_empleado:
            return posicion
    raise HTTPException(status_code=404, detail=NO_ENCONTRADO)


def _reemplazar_y_guardar(posicion: int, nuevo: Empleado) -> Empleado:
    """Sustituye el empleado, guarda y deshace el cambio si falla el guardado."""
    anterior = storage.empleados[posicion]
    storage.empleados[posicion] = nuevo
    try:
        storage.guardar()
    except OSError:
        storage.empleados[posicion] = anterior
        raise HTTPException(status_code=500, detail=ERROR_GUARDADO) from None
    return nuevo.model_copy()


@router.post("", response_model=Empleado, status_code=201)
def crear_empleado(datos: EmpleadoCrear) -> Empleado:
    """Da de alta un empleado activo."""
    with storage.CERROJO:
        if _email_en_uso(datos.email):
            raise HTTPException(
                status_code=409, detail="Ya existe un empleado con ese email"
            )
        nuevo = Empleado(
            id=max((e.id for e in storage.empleados), default=0) + 1,
            nombre=datos.nombre,
            email=datos.email,
            cargo=datos.cargo,
            activo=True,
        )
        storage.empleados.append(nuevo)
        try:
            storage.guardar()
        except OSError:
            storage.empleados.pop()
            raise HTTPException(status_code=500, detail=ERROR_GUARDADO) from None
        return nuevo.model_copy()


@router.get("", response_model=list[Empleado])
def listar_empleados(
    cargo: Cargo | None = None, activo: bool | None = None
) -> list[Empleado]:
    """Lista los empleados, con filtros opcionales por cargo y estado."""
    with storage.CERROJO:
        return [
            e.model_copy()
            for e in sorted(storage.empleados, key=lambda e: e.id)
            if (cargo is None or e.cargo == cargo)
            and (activo is None or e.activo == activo)
        ]


@router.get("/{id}", response_model=Empleado)
def obtener_empleado(id: int) -> Empleado:
    """Devuelve el detalle de un empleado."""
    with storage.CERROJO:
        return storage.empleados[_posicion(id)].model_copy()


@router.put("/{id}", response_model=Empleado)
def actualizar_empleado(id: int, datos: EmpleadoActualizar) -> Empleado:
    """Sustituye nombre, email y cargo de un empleado y, si se indica, su estado."""
    with storage.CERROJO:
        posicion = _posicion(id)
        if _email_en_uso(datos.email, excepto_id=id):
            raise HTTPException(
                status_code=409, detail="Ya existe un empleado con ese email"
            )
        cambios: dict[str, object] = {
            "nombre": datos.nombre,
            "email": datos.email,
            "cargo": datos.cargo,
        }
        if datos.activo is not None:
            cambios["activo"] = datos.activo
        nuevo = storage.empleados[posicion].model_copy(update=cambios)
        return _reemplazar_y_guardar(posicion, nuevo)


@router.delete("/{id}", response_model=Empleado)
def dar_de_baja_empleado(id: int) -> Empleado:
    """Da de baja lógicamente a un empleado."""
    with storage.CERROJO:
        posicion = _posicion(id)
        nuevo = storage.empleados[posicion].model_copy(update={"activo": False})
        return _reemplazar_y_guardar(posicion, nuevo)
