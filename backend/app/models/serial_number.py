"""
Modelo SQLAlchemy para la tabla serial_numbers.
Spec 005, RF-021: números de serie por unidad de artículos rastreables.
"""

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Index, func
from sqlalchemy.orm import relationship
from backend.app.db import Base


class SerialNumber(Base):
    """
    Modelo SQLAlchemy para la tabla serial_numbers.

    Atributos:
        id: Primary key autoincremental
        article_id: Artículo al que pertenece el serial (FK articles.id)
        serial: Número de serie (1 a 100 caracteres)
        status: Estado del serial: in_stock, sold o removed
        created_at: Fecha de registro
    """
    __tablename__ = "serial_numbers"
    __table_args__ = (
        Index(
            "idx_serial_numbers_serial_in_stock",
            "serial",
            unique=True,
            sqlite_where=Column("status") == "in_stock",
        ),
    )

    ESTADOS = ("in_stock", "sold", "removed")

    id = Column(Integer, primary_key=True, autoincrement=True)
    article_id = Column(Integer, ForeignKey("articles.id"), nullable=False, index=True)
    serial = Column(String(100), nullable=False)
    status = Column(String(20), nullable=False, default="in_stock", server_default="in_stock", index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    sold_receipt_id = Column(Integer, ForeignKey("sales_receipts.id"), nullable=True, index=True)

    articulo = relationship("Article", back_populates="serials")

    def __repr__(self):
        return f"<SerialNumber(id={self.id}, serial='{self.serial}', status='{self.status}')>"
