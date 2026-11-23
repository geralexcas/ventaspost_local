"""
 modelo Proveedor para la base de datos.
 RF-010: Sistema de proveedores
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, func
from sqlalchemy.orm import relationship
from backend.app.db import Base


class Proveedor(Base):
    """
    Modelo SQLAlchemy para la tabla proveedores.
    
    Atributos:
        id: Identificador único (PK, autoincremental)
        nombre: Nombre del proveedor (único)
        contacto: Persona de contacto
        telefono: Teléfono del proveedor
        email: Correo electrónico del proveedor
        direccion: Dirección del proveedor
        condiciones_pago: Condiciones de pago (ej: "30 dias")
        activo: Indica si el proveedor está activo
        fecha_creacion: Fecha de creación del proveedor
    """
    __tablename__ = "proveedores"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    nombre = Column(String(255), unique=True, nullable=False, index=True)
    contacto = Column(String(255), nullable=True)
    telefono = Column(String(50), nullable=True)
    email = Column(String(255), nullable=True)
    direccion = Column(String(500), nullable=True)
    condiciones_pago = Column(String(100), nullable=True)
    activo = Column(Boolean, default=True, nullable=False)
    fecha_creacion = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Usamos lazy="joined" para evitar DetachedInstanceError en accesos simples
    
    def __repr__(self):
        return f"<Proveedor(id={self.id}, nombre='{self.nombre}')>"