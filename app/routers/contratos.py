"""Endpoints de contratos de un empleado."""

from fastapi import APIRouter, HTTPException

from app import storage
from app.models import Contrato, ContratoCrear
from app.routers.empleados import ERROR_GUARDADO, NO_ENCONTRADO

router = APIRouter(prefix="/empleados/{id}/contratos", tags=["contratos"])


@router.post("", response_model=Contrato, status_code=201)
def crear_contrato(id: int, datos: ContratoCrear) -> Contrato:
    """Registra un contrato para un empleado activo."""
    with storage.CERROJO:
        empleado = storage.buscar_empleado(id)
        if empleado is None:
            raise HTTPException(status_code=404, detail=NO_ENCONTRADO)
        if not empleado.activo:
            raise HTTPException(status_code=409, detail="El empleado está dado de baja")
        nuevo = Contrato(
            id_contrato=max((c.id_contrato for c in storage.contratos), default=0) + 1,
            id_empleado=id,
            fecha_inicio=datos.fecha_inicio,
            fecha_fin=datos.fecha_fin,
            salario_anual=datos.salario_anual,
            tipo=datos.tipo,
        )
        storage.contratos.append(nuevo)
        try:
            storage.guardar()
        except OSError:
            storage.contratos.pop()
            raise HTTPException(status_code=500, detail=ERROR_GUARDADO) from None
        return nuevo.model_copy()


@router.get("", response_model=list[Contrato])
def listar_contratos(id: int, vencidos: bool | None = None) -> list[Contrato]:
    """Lista los contratos de un empleado, con filtro opcional de vencidos."""
    with storage.CERROJO:
        if storage.buscar_empleado(id) is None:
            raise HTTPException(status_code=404, detail=NO_ENCONTRADO)
        hoy = storage.hoy()
        return [
            c.model_copy()
            for c in sorted(storage.contratos, key=lambda c: c.id_contrato)
            if c.id_empleado == id
            and (
                vencidos is None
                or (c.fecha_fin is not None and c.fecha_fin < hoy) == vencidos
            )
        ]
