"""
Modelo SQLAlchemy de la tabla cash_movements.
Spec 007, D-14: registro mínimo de caja (entrada y salida). Sin cierre ni arqueo.
"""

from sqlalchemy import Column, Integer, String, DateTime, Numeric, ForeignKey, CheckConstraint, func
from backend.app.db import Base


class CashMovement(Base):
    """
    Modelo SQLAlchemy para la tabla cash_movements.

    Atributos:
        id: Primary key autoincremental
        tipo: entrada o salida
        amount: Importe (> 0)
        origen: abono o devolucion
        referencia_id: Id del abono o de la devolución que origina el movimiento
        user_id: Usuario que registra el movimiento
        fecha: Fecha del movimiento
    """
    __tablename__ = "cash_movements"
    __table_args__ = (
        CheckConstraint("tipo IN ('entrada', 'salida')", name="ck_cash_movements_tipo"),
        CheckConstraint("amount > 0", name="ck_cash_movements_amount_positivo"),
        CheckConstraint("origen IN ('abono', 'devolucion')", name="ck_cash_movements_origen"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    tipo = Column(String(20), nullable=False)
    amount = Column(Numeric(15, 2), nullable=False)
    origen = Column(String(20), nullable=False)
    referencia_id = Column(Integer, nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    fecha = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
