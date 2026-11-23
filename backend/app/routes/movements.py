"""
Endpoints para Movimientos de Inventario.
RF-014: Registro de Movimientos de Inventario
Constitución: Punto 5 - Lógica fuera de la interfaz.
Constitución: Punto 12 - Roles (solo admin para listado general).
"""

from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.db import get_db
from backend.app.models import User
from backend.app.services.inventory import InventoryService
from backend.app.routes.users import verificar_admin
from backend.app.schemas.movements import MovementListResponse

router = APIRouter(prefix="/api/v1/inventory-movements", tags=["movements"])


@router.get(
    "",
    response_model=MovementListResponse,
    summary="Listado general de movimientos de inventario"
)
def listar_movimientos(
    article_id: Optional[int] = Query(None, description="Filtrar por artículo"),
    type: Optional[str] = Query(None, description="Filtrar por tipo (entrada, salida, ajuste)"),
    user_id: Optional[int] = Query(None, description="Filtrar por usuario que registró"),
    date_from: Optional[datetime] = Query(None, description="Fecha inicial"),
    date_to: Optional[datetime] = Query(None, description="Fecha final"),
    page: int = Query(1, ge=1, description="Número de página"),
    per_page: int = Query(50, ge=1, le=100, description="Elementos por página"),
    db: Session = Depends(get_db),
    admin: User = Depends(verificar_admin)
):
    """
    Lista todos los movimientos de inventario registrados en el sistema.
    RF-014: GET /api/v1/inventory-movements.
    Solo administradores.
    """
    return InventoryService.listar_movimientos(
        db=db,
        article_id=article_id,
        type=type,
        user_id=user_id,
        date_from=date_from,
        date_to=date_to,
        page=page,
        per_page=per_page
    )
