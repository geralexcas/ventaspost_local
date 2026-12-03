"""
Router de configuración de la empresa (tasa de IVA).
Spec 007, RF-070 y RF-078. GET: cualquier usuario autenticado. PUT: solo admin.
"""
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.db import get_db
from backend.app.models import User
from backend.app.routes.auth import get_usuario_actual
from backend.app.services.tax import obtener_tasa_iva, cambiar_tasa_iva


router = APIRouter(prefix="/api/v1/settings", tags=["settings"])


class TaxRateResponse(BaseModel):
    tasa_iva: str


class TaxRateUpdate(BaseModel):
    tasa_iva: str = Field(..., description="Tasa entre 0 y 1, como cadena decimal")


async def verificar_admin_settings(usuario: User = Depends(get_usuario_actual)) -> User:
    """Solo administradores pueden cambiar la configuración (RF-078)."""
    if usuario.rol is None or usuario.rol.nombre != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail="Solo el administrador puede cambiar la tasa de IVA")
    return usuario


@router.get("/tax-rate", response_model=TaxRateResponse)
async def leer_tasa_iva(
    usuario: User = Depends(get_usuario_actual),
    db: Session = Depends(get_db),
):
    """Devuelve la tasa de IVA vigente."""
    return TaxRateResponse(tasa_iva=str(obtener_tasa_iva(db)))


@router.put("/tax-rate", response_model=TaxRateResponse)
async def actualizar_tasa_iva(
    datos: TaxRateUpdate,
    usuario: User = Depends(verificar_admin_settings),
    db: Session = Depends(get_db),
):
    """Cambia la tasa de IVA. Solo admin. Rango 0 a 1 (RF-070)."""
    tasa = cambiar_tasa_iva(db, datos.tasa_iva)
    return TaxRateResponse(tasa_iva=str(tasa))
