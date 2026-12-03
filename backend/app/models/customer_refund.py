"""
Modelo SQLAlchemy de la tabla customer_refunds.
Spec 007, RF-077, D-12 y D-13: devolución en efectivo de lo abonado a un recibo anulado.
"""

from sqlalchemy import Column, Integer, String, DateTime, Numeric, ForeignKey, CheckConstraint, func
from backend.app.db import Base


class CustomerRefund(Base):
    """
    Modelo SQLAlchemy para la tabla customer_refunds.

    Atributos:
        id: Primary key autoincremental
        customer_id: Cliente que recibe la devolución
        receipt_id: Recibo anulado al que corresponde
        amount: Importe devuelto en efectivo (> 0)
        user_id: Usuario que anuló el recibo
        fecha: Fecha de la devolución
        motivo: Motivo opcional
    """
    __tablename__ = "customer_refunds"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_customer_refunds_amount_positivo"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    customer_id = Column(Integer, ForeignKey("clientes.id"), nullable=False, index=True)
    receipt_id = Column(Integer, ForeignKey("sales_receipts.id"), nullable=False, index=True)
    amount = Column(Numeric(15, 2), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    fecha = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    motivo = Column(String(500), nullable=True)
