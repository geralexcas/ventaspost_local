"""
Modelo de Usuario para la base de datos.
RF-001: Autenticación de usuarios
RF-002: Sistema de roles
RF-003: Hashing de contraseñas
RF-009: Validación de datos
"""

from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from backend.app.db import Base


class User(Base):
    """
    Modelo SQLAlchemy para la tabla usuarios.
    
    Atributos:
        id: Identificador único (PK, autoincremental)
        correo: Correo electrónico único
        hash_clave: Hash bcrypt de la contraseña
        rol_id: Relación con la tabla roles (FK)
        activo: Indica si el usuario está activo
        fecha_creacion: Fecha de creación del usuario
        fecha_actualiza: Fecha de última actualización
    """
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    correo = Column(String(255), unique=True, nullable=False, index=True)
    hash_clave = Column(String(255), nullable=False)
    rol_id = Column(Integer, ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False)
    activo = Column(Boolean, default=True, nullable=False)
    fecha_creacion = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    fecha_actualiza = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relación: un usuario pertenece a un rol (eager loading para evitar DetachedInstanceError)
    rol = relationship("Role", back_populates="usuarios", lazy="joined")
    
    # Relación: un usuario puede tener muchos tokens de sesión
    tokens_sesion = relationship("SessionToken", back_populates="usuario", cascade="all, delete-orphan")
    
    # Relación: un usuario puede registrar muchos movimientos de inventario
    movimientos_inventario = relationship("InventoryMovement", back_populates="usuario")
    
    def __repr__(self):
        return f"<Usuario(id={self.id}, correo='{self.correo}', rol_id={self.rol_id})>"
