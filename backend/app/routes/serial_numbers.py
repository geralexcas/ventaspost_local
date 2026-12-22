"""
Endpoints de números de serie para la Spec 005.
RF-021: consulta (admin y vendedor), alta de seriales y retiro (solo admin).
Constitución: Punto 5 - Lógica fuera de la interfaz.
"""

from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.db import get_db
from backend.app.models import Article, InventoryMovement, SerialNumber, User
from backend.app.routes.auth import get_usuario_actual
from backend.app.routes.users import verificar_admin
from backend.app.services.serial_numbers import dar_de_alta_seriales, retirar_serial

router = APIRouter(prefix="/api/v1", tags=["serial-numbers"])


class SerialIn(BaseModel):
    serial_numbers: List[str]


class SerialResponse(BaseModel):
    id: int
    article_id: int
    serial: str
    status: str
    created_at: str


class SerialListResponse(BaseModel):
    serials: List[SerialResponse]


def _a_respuesta(registro: SerialNumber) -> SerialResponse:
    creado = registro.created_at
    if isinstance(creado, datetime):
        creado = creado.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") \
            if creado.tzinfo else creado.strftime("%Y-%m-%dT%H:%M:%SZ")
    return SerialResponse(
        id=registro.id,
        article_id=registro.article_id,
        serial=registro.serial,
        status=registro.status,
        created_at=str(creado),
    )


def _articulo_o_404(db: Session, article_id: int) -> Article:
    articulo = db.query(Article).filter(Article.id == article_id).first()
    if articulo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Artículo con ID {article_id} no encontrado",
        )
    return articulo


@router.get(
    "/articles/{article_id}/serials",
    response_model=SerialListResponse,
    summary="Listar números de serie de un artículo",
)
def listar_seriales(
    article_id: int,
    status_filtro: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    usuario: User = Depends(get_usuario_actual),
):
    """RF-021: admin y vendedor pueden consultar los seriales de un artículo."""
    _articulo_o_404(db, article_id)
    consulta = db.query(SerialNumber).filter(SerialNumber.article_id == article_id)
    if status_filtro:
        consulta = consulta.filter(SerialNumber.status == status_filtro)
    registros = consulta.order_by(SerialNumber.id.asc()).all()
    return SerialListResponse(serials=[_a_respuesta(r) for r in registros])


@router.post(
    "/articles/{article_id}/serials",
    response_model=SerialListResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Agregar números de serie a un artículo rastreable",
)
def agregar_seriales(
    article_id: int,
    entrada: SerialIn,
    db: Session = Depends(get_db),
    admin: User = Depends(verificar_admin),
):
    """
    RF-021: solo admin. Requiere que el artículo sea rastreable.
    Cada serial genera un registro `in_stock` y la entrada correspondiente al stock.
    """
    articulo = _articulo_o_404(db, article_id)
    if not articulo.serial_tracked:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="El artículo no está marcado para rastreo por número de serie",
        )
    try:
        registros = dar_de_alta_seriales(db, article_id, entrada.serial_numbers)

        cantidad = Decimal(len(registros))
        stock_previo = Decimal(str(articulo.stock))
        stock_nuevo = stock_previo + cantidad
        db.add(InventoryMovement(
            article_id=article_id,
            type="entrada",
            quantity=cantidad,
            unit_cost=Decimal(str(articulo.cost)),
            previous_stock=stock_previo,
            new_stock=stock_nuevo,
            user_id=admin.id,
            date=datetime.now(timezone.utc),
            reference="Alta de seriales",
        ))
        articulo.stock = stock_nuevo
        articulo.updated_at = datetime.now(timezone.utc)
        db.commit()
    except HTTPException:
        db.rollback()
        raise

    for registro in registros:
        db.refresh(registro)
    return SerialListResponse(serials=[_a_respuesta(r) for r in registros])


@router.delete(
    "/serials/{serial_id}",
    summary="Retirar un número de serie en inventario",
)
def retirar_numero_serie(
    serial_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(verificar_admin),
):
    """RF-021: solo admin. Solo retira seriales `in_stock`; genera movimiento `ajuste`."""
    try:
        registro = retirar_serial(db, serial_id, usuario_id=admin.id)
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    return {"message": "Número de serie retirado", "id": registro.id, "status": registro.status}
