"""
Modelo SQLAlchemy para la tabla movimientos_inventario.
RF-014: Registro de Movimientos de Inventario
"""

from sqlalchemy import Column, Integer, String, Text, Numeric, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from backend.app.db import Base


class InventoryMovement(Base):
    """
    Modelo SQLAlchemy para la tabla movimientos_inventario.

    Atributos:
        id: Primary key autoincremental
        articulo_id: FK hacia articulos.id (indexado)
        tipo: Tipo de movimiento ('entrada', 'salida', 'ajuste', indexado)
        cantidad: Cantidad movida (DECIMAL 15,3, siempre positivo)
        costo_unitario: Costo por unidad en el momento (DECIMAL 15,2)
        stock_anterior: Stock antes del movimiento (DECIMAL 15,3)
        stock_nuevo: Stock después del movimiento (DECIMAL 15,3)
        usuario_id: FK hacia users.id (quién registró el movimiento, indexado)
        fecha: Fecha del movimiento (UTC, default CURRENT_TIMESTAMP, indexado)
        referencia: Referencia opcional (ej: 'Compra #001', 'Ajuste inicial')
    """
    __tablename__ = "inventory_movements"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    article_id = Column(Integer, ForeignKey("articles.id", ondelete="RESTRICT"), nullable=False, index=True)
    type = Column(String(20), nullable=False, index=True)
    quantity = Column(Numeric(15, 3), nullable=False)
    unit_cost = Column(Numeric(15, 2), nullable=False)
    previous_stock = Column(Numeric(15, 3), nullable=False)
    new_stock = Column(Numeric(15, 3), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    date = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), index=True)
    reference = Column(String(255), nullable=True)

    # Relaciones ORM
    article = relationship("Article", back_populates="movements")
    usuario = relationship("User", back_populates="movimientos_inventario", lazy="joined")

    def __repr__(self):
        return (
            f"<MovimientoInventario(id={self.id}, articulo_id={self.article_id}, "
            f"tipo='{self.type}', cantidad={self.quantity}, fecha={self.date})>"
        )
