"""
Modelo SQLAlchemy para la tabla articulos.
RF-010: CRUD de Artículos
"""

from decimal import Decimal
from sqlalchemy import Column, Integer, String, Text, Numeric, Boolean, DateTime, Index, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from backend.app.db import Base


class Article(Base):
    """
    Modelo SQLAlchemy para la tabla articulos.

    Atributos:
        id: Primary key autoincremental
        codigo: Código interno único (ej: ART-0001)
        codigo_barras: Código de barras EAN-13 (13 dígitos string, único, opcional)
        nombre: Nombre del artículo (máx 200 caracteres, indexado)
        descripcion: Descripción opcional (máx 500 caracteres)
        costo: Costo de compra (DECIMAL 15,2, >= 0)
        precio: Precio de venta (DECIMAL 15,2, >= 0)
        stock: Stock actual (DECIMAL 15,3, >= 0, default 0.000)
        stock_minimo: Stock mínimo para alertas (DECIMAL 15,3, >= 0, default 0.000)
        unidad_medida: Unidad de medida (máx 20 caracteres)
        categoria: Categoría del artículo (indexado, opcional)
        activo: Indica si el artículo está activo (default True, indexado)
        fecha_creacion: Fecha de creación (UTC, default CURRENT_TIMESTAMP)
        fecha_actualiza: Fecha de última actualización (UTC)
    """
    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, autoincrement=True, index=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    barcode = Column(String(13), unique=True, nullable=True, index=True)
    name = Column(String(200), nullable=False, index=True)
    description = Column(String(500), nullable=True)
    cost = Column(Numeric(15, 2), nullable=False)
    price = Column(Numeric(15, 2), nullable=False)
    stock = Column(Numeric(15, 3), nullable=False, default=Decimal("0.000"), server_default="0.000")
    minimum_stock = Column(Numeric(15, 3), nullable=False, default=Decimal("0.000"), server_default="0.000")
    unit_of_measure = Column(String(20), nullable=False)
    category = Column(String(100), nullable=True, index=True)
    active = Column(Boolean, nullable=False, default=True, server_default="1", index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=True)
    serial_tracked = Column(Boolean, nullable=False, default=False, server_default="0")
    taxable = Column(Boolean, nullable=False, default=True, server_default="1")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=True, onupdate=func.now())

    # Relación 1:N con movimientos_inventario
    movements = relationship(
        "InventoryMovement",
        back_populates="article",
        cascade="all, delete-orphan",
        lazy="select"
    )

    # Proveedor opcional (Spec 005, RF-020)
    proveedor = relationship("Proveedor", lazy="select")

    # Números de serie por unidad (Spec 005, RF-021)
    serials = relationship(
        "SerialNumber",
        back_populates="articulo",
        cascade="all, delete-orphan",
        lazy="select"
    )

    def __repr__(self):
        return f"<Articulo(id={self.id}, codigo='{self.code}', nombre='{self.name}', stock={self.stock})>"
