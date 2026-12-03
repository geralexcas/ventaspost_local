"""
 modelo Cliente para la base de datos.
 RF-011: Sistema de clientes
"""
from decimal import Decimal
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Numeric, CheckConstraint, func
from sqlalchemy.orm import relationship
from backend.app.db import Base


class Cliente(Base):
    """
    Modelo SQLAlchemy para la tabla clientes.
    
    Atributos:
        id: Identificador único (PK, autoincremental)
        nombre: Nombre del cliente
        contacto: Persona de contacto
        telefono: Teléfono del cliente
        email: Correo electrónico del cliente
        direccion: Dirección del cliente
        limite_credito: Límite de crédito del cliente
        activo: Indica si el cliente está activo
        fecha_creacion: Fecha de creación del cliente
    """
    __tablename__ = "clientes"
    __table_args__ = (
        CheckConstraint("saldo_pendiente >= 0", name="ck_clientes_saldo_pendiente_no_negativo"),
    )
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    nombre = Column(String(255), unique=True, nullable=False, index=True)
    contacto = Column(String(255), nullable=True)
    telefono = Column(String(50), nullable=True)
    email = Column(String(255), nullable=True)
    direccion = Column(String(500), nullable=True)
    limite_credito = Column(Numeric(15, 2), default=Decimal("0.00"), nullable=False)
    saldo_pendiente = Column(Numeric(15, 2), default=Decimal("0.00"), server_default="0.00", nullable=False)
    activo = Column(Boolean, default=True, nullable=False)
    fecha_creacion = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    
    def __repr__(self):
        return f"<Cliente(id={self.id}, nombre='{self.nombre}')>"