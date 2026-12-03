"""
Modelos SQLAlchemy de recibos de venta: cabecera, líneas y cobros.
Spec 007, RF-072 y RF-074.
"""

from decimal import Decimal
from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, Numeric, ForeignKey, CheckConstraint, func,
)
from sqlalchemy.orm import relationship
from backend.app.db import Base


class SalesReceipt(Base):
    """
    Modelo SQLAlchemy para la tabla sales_receipts.

    Atributos:
        id: Primary key autoincremental
        numero: Número correlativo único (R-000001), no reutilizable (D-9)
        customer_id: Cliente del recibo (obligatorio, D-3)
        user_id: Usuario que emite el recibo
        status: emitido o anulado
        subtotal_bruto, descuento, base_gravada, subtotal_exento, iva, total: importes en Decimal
        fecha: Fecha de emisión
    """
    __tablename__ = "sales_receipts"
    __table_args__ = (
        CheckConstraint("status IN ('emitido', 'anulado')", name="ck_sales_receipts_status"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    numero = Column(String(20), unique=True, nullable=False)
    customer_id = Column(Integer, ForeignKey("clientes.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(String(20), nullable=False, default="emitido", server_default="emitido", index=True)
    subtotal_bruto = Column(Numeric(15, 2), nullable=False, default=Decimal("0.00"), server_default="0")
    descuento = Column(Numeric(15, 2), nullable=False, default=Decimal("0.00"), server_default="0")
    base_gravada = Column(Numeric(15, 2), nullable=False, default=Decimal("0.00"), server_default="0")
    subtotal_exento = Column(Numeric(15, 2), nullable=False, default=Decimal("0.00"), server_default="0")
    iva = Column(Numeric(15, 2), nullable=False, default=Decimal("0.00"), server_default="0")
    total = Column(Numeric(15, 2), nullable=False, default=Decimal("0.00"), server_default="0")
    fecha = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    lines = relationship("SalesReceiptLine", back_populates="receipt", cascade="all, delete-orphan")
    payments = relationship("SalesReceiptPayment", back_populates="receipt", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<SalesReceipt(id={self.id}, numero='{self.numero}', status='{self.status}')>"


class SalesReceiptLine(Base):
    """
    Modelo SQLAlchemy para la tabla sales_receipt_lines.
    Cada línea guarda la tasa de IVA y el indicador taxable vigentes en la venta (RF-071).
    """
    __tablename__ = "sales_receipt_lines"

    id = Column(Integer, primary_key=True, autoincrement=True)
    receipt_id = Column(Integer, ForeignKey("sales_receipts.id"), nullable=False, index=True)
    article_id = Column(Integer, ForeignKey("articles.id"), nullable=False, index=True)
    quantity = Column(Numeric(15, 3), nullable=False)
    unit_price = Column(Numeric(15, 2), nullable=False)
    taxable = Column(Boolean, nullable=False)
    tax_rate = Column(Numeric(5, 4), nullable=False)
    importe_bruto = Column(Numeric(15, 2), nullable=False)
    parte_descuento = Column(Numeric(15, 2), nullable=False, default=Decimal("0.00"), server_default="0")
    iva = Column(Numeric(15, 2), nullable=False, default=Decimal("0.00"), server_default="0")
    line_total = Column(Numeric(15, 2), nullable=False)

    receipt = relationship("SalesReceipt", back_populates="lines")


class SalesReceiptPayment(Base):
    """
    Modelo SQLAlchemy para la tabla sales_receipt_payments.
    Cobros de un recibo: efectivo, plástico o crédito (RF-074).
    """
    __tablename__ = "sales_receipt_payments"
    __table_args__ = (
        CheckConstraint("tipo IN ('efectivo', 'plastico', 'credito')", name="ck_sales_receipt_payments_tipo"),
        CheckConstraint("amount > 0", name="ck_sales_receipt_payments_amount_positivo"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    receipt_id = Column(Integer, ForeignKey("sales_receipts.id"), nullable=False, index=True)
    tipo = Column(String(20), nullable=False)
    amount = Column(Numeric(15, 2), nullable=False)
    fecha = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    receipt = relationship("SalesReceipt", back_populates="payments")
