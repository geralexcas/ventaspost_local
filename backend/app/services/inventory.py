"""
Servicio para la gestión de inventario y movimientos.
RF-012: Valoración de Inventario (Promedio Ponderado)
RF-014: Registro de Movimientos de Inventario
Constitución: Punto 5 - Lógica de negocio en servicios.
Constitución: Punto 8 - Montos exactos con Decimal y redondeo a 2 decimales.
"""

from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timezone
from typing import Optional, Dict, Any, Union
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from backend.app.services.serial_numbers import dar_de_alta_seriales
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from pydantic import ValidationError

from backend.app.models import Article, InventoryMovement
from backend.app.schemas.movements import InventoryAdjustmentRequest


def calcular_costo_promedio(
    stock_previo: Decimal, costo_previo: Decimal, cantidad: Decimal, costo_compra: Decimal
) -> Decimal:
    """
    Costo promedio ponderado tras una entrada (RF-012). Único lugar con la fórmula.
    Si no hay stock previo, el nuevo costo es el costo de compra.
    """
    if stock_previo <= Decimal("0"):
        return costo_compra.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    total_final = stock_previo * costo_previo + cantidad * costo_compra
    stock_final = stock_previo + cantidad
    return (total_final / stock_final).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class InventoryService:
    """Lógica de negocio para ajuste de inventario, cálculo de promedio ponderado y movimientos."""

    @classmethod
    def ajustar_inventario(
        cls,
        db: Session,
        article_id: int,
        ajuste_in: Union[InventoryAdjustmentRequest, Dict[str, Any]],
        user_id: int,
        reference: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Recalcula el costo promedio ponderado y stock de un artículo tras una compra/entrada.
        RF-012: POST /api/v1/articles/{id}/adjust-inventory.
        Usa bloqueo transaccional (with_for_update) sobre el artículo.
        """
        if isinstance(ajuste_in, dict):
            try:
                ajuste_in = InventoryAdjustmentRequest(**ajuste_in)
            except ValidationError as exc:
                # Contrato del servicio: validación fallida es error 422
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail=str(exc.errors()[0].get("msg", "datos de ajuste inválidos"))
                )

        # 1. Obtener artículo con bloqueo dentro de la transacción
        try:
            article = db.query(Article).filter(Article.id == article_id).with_for_update().first()
        except Exception:
            # Fallback si el backend SQLite no soporta SELECT FOR UPDATE
            article = db.query(Article).filter(Article.id == article_id).first()

        if not article:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Artículo con ID {article_id} no encontrado"
            )

        if not article.active:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="No se puede ajustar el inventario de un artículo inactivo"
            )

        purchase_cost = Decimal(str(ajuste_in.purchase_cost))
        quantity = Decimal(str(ajuste_in.quantity))

        if purchase_cost < 0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="costo_compra debe ser mayor o igual a 0"
            )

        if quantity <= 0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="cantidad debe ser mayor a 0"
            )

        if article.serial_tracked:
            if quantity != len(ajuste_in.serials):
                raise HTTPException(422, "Se requiere un número de serie por unidad recibida")
            try:
                dar_de_alta_seriales(db, article.id, ajuste_in.serials)
            except IntegrityError as exc:
                db.rollback()
                raise HTTPException(409, "Conflicto al registrar los números de serie") from exc
        elif ajuste_in.serials:
            raise HTTPException(422, "Este artículo no admite números de serie")

        previous_stock = Decimal(str(article.stock))
        previous_cost = Decimal(str(article.cost))

        # 2. Costo promedio ponderado (RF-012), fórmula compartida con el alta con compra
        nuevo_costo = calcular_costo_promedio(previous_stock, previous_cost, quantity, purchase_cost)

        new_stock = (previous_stock + quantity).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
        total_cost = (new_stock * nuevo_costo).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        # 3. Registrar el movimiento en movimientos_inventario (RF-014)
        movimiento = InventoryMovement(
            article_id=article.id,
            type="entrada",
            quantity=quantity,
            unit_cost=purchase_cost,
            previous_stock=previous_stock,
            new_stock=new_stock,
            user_id=user_id,
            date=datetime.now(timezone.utc),
            reference=reference
        )
        db.add(movimiento)

        # 4. Actualizar artículo
        article.cost = nuevo_costo
        article.stock = new_stock
        article.updated_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(article)

        return {
            "article_id": article.id,
            "previous_cost": f"{previous_cost:.2f}",
            "previous_stock": f"{previous_stock:.3f}",
            "new_cost": f"{nuevo_costo:.2f}",
            "new_stock": f"{new_stock:.3f}",
            "total_cost": f"{total_cost:.2f}"
        }

    @classmethod
    def registrar_salida(
        cls,
        db: Session,
        article_id: int,
        quantity: Decimal,
        user_id: int,
        reference: Optional[str] = None,
    ) -> InventoryMovement:
        """
        Descuenta stock por venta (Spec 007, RF-076, D-5).
        Usa UPDATE condicional `stock >= cantidad`: si dos ventas compiten por la
        última unidad, solo una actualiza la fila (SQLite serializa las escrituras).
        No hace commit: lo hace el llamador dentro de su transacción.

        Raises:
            HTTPException: 409 si no hay stock suficiente.
        """
        quantity = Decimal(str(quantity))
        article = db.query(Article).filter(Article.id == article_id).first()
        if article is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                                detail=f"Artículo con ID {article_id} no encontrado")

        previous_stock = Decimal(str(article.stock))
        resultado = db.execute(
            Article.__table__.update()
            .where(Article.__table__.c.id == article_id)
            .where(func.round(Article.__table__.c.stock, 3) >= quantity)
            .values(stock=func.round(Article.__table__.c.stock - quantity, 3))
        )
        if resultado.rowcount != 1:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                                detail=f"Stock insuficiente para '{article.name}'")

        new_stock = (previous_stock - quantity).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
        movimiento = InventoryMovement(
            article_id=article_id,
            type="salida",
            quantity=quantity,
            unit_cost=Decimal(str(article.cost)),
            previous_stock=previous_stock,
            new_stock=new_stock,
            user_id=user_id,
            date=datetime.now(timezone.utc),
            reference=reference,
        )
        db.add(movimiento)
        db.flush()
        db.refresh(article)
        return movimiento

    @staticmethod
    def listar_movimientos_articulo(
        db: Session,
        article_id: int,
        page: int = 1,
        per_page: int = 50
    ) -> Dict[str, Any]:
        """
        Lista el historial de movimientos de un artículo específico.
        RF-014: GET /api/v1/articles/{id}/movements.
        """
        article = db.query(Article).filter(Article.id == article_id).first()
        if not article:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Artículo con ID {article_id} no encontrado"
            )

        query = db.query(InventoryMovement).filter(
            InventoryMovement.article_id == article_id
        )

        total = query.count()
        page = max(1, page)
        per_page = min(100, max(1, per_page))
        offset = (page - 1) * per_page

        movements = query.order_by(
            InventoryMovement.date.desc(),
            InventoryMovement.id.desc()
        ).offset(offset).limit(per_page).all()

        total_pages = (total + per_page - 1) // per_page if total > 0 else 0

        return {
            "movements": movements,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": total_pages
        }

    @staticmethod
    def listar_movimientos(
        db: Session,
        article_id: Optional[int] = None,
        type: Optional[str] = None,
        user_id: Optional[int] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        page: int = 1,
        per_page: int = 50
    ) -> Dict[str, Any]:
        """
        Lista movimientos de inventario con filtros y paginación.
        RF-014: GET /api/v1/inventory-movements.
        """
        query = db.query(InventoryMovement)

        if article_id is not None:
            query = query.filter(InventoryMovement.article_id == article_id)

        if type is not None:
            query = query.filter(InventoryMovement.type == type)

        if user_id is not None:
            query = query.filter(InventoryMovement.user_id == user_id)

        if date_from is not None:
            query = query.filter(InventoryMovement.date >= date_from)

        if date_to is not None:
            query = query.filter(InventoryMovement.date <= date_to)

        total = query.count()
        page = max(1, page)
        per_page = min(100, max(1, per_page))
        offset = (page - 1) * per_page

        movements = query.order_by(
            InventoryMovement.date.desc(),
            InventoryMovement.id.desc()
        ).offset(offset).limit(per_page).all()

        total_pages = (total + per_page - 1) // per_page if total > 0 else 0

        return {
            "movements": movements,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": total_pages
        }
