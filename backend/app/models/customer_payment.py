"""
Modelos SQLAlchemy de abonos de clientes y su reparto FIFO.
Spec 007, RF-075, D-4 y R-8.
"""

from sqlalchemy import Column, Integer, String, DateTime, Numeric, ForeignKey, CheckConstraint, func
from backend.app.db import Base


class CustomerPayment(Base):
    """
    Modelo SQLAlchemy para la tabla customer_payments (abonos al saldo global, D-4).
    No tiene receipt_id: el abono no se asigna a un recibo; el reparto se guarda en PaymentApplication.
    """
    __tablename__ = "customer_payments"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_customer_payments_amount_positivo"),
        CheckConstraint("forma IN ('efectivo', 'plastico')", name="ck_customer_payments_forma"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    customer_id = Column(Integer, ForeignKey("clientes.id"), nullable=False, index=True)
    amount = Column(Numeric(15, 2), nullable=False)
    forma = Column(String(20), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    fecha = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class PaymentApplication(Base):
    """
    Modelo SQLAlchemy para la tabla payment_applications.
    Cada fila es la parte de un abono aplicada a un recibo (reparto FIFO, R-8).
    """
    __tablename__ = "payment_applications"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_payment_applications_amount_positivo"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    payment_id = Column(Integer, ForeignKey("customer_payments.id"), nullable=False, index=True)
    receipt_id = Column(Integer, ForeignKey("sales_receipts.id"), nullable=False, index=True)
    amount = Column(Numeric(15, 2), nullable=False)
    fecha = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
