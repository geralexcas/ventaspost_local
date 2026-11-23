"""
Modelo de Rol para la base de datos.
RF-002: Sistema de roles (admin, vendedor)
"""

from sqlalchemy import Column, Integer, String, Text
from sqlalchemy.orm import relationship
from backend.app.db import Base


class Role(Base):
    """
    Modelo SQLAlchemy para la tabla roles.
    
    Atributos:
        id: Identificador único (PK, autoincremental)
        nombre: Nombre del rol (único, ej: 'admin', 'vendedor')
        descripcion: Descripción del rol
    """
    __tablename__ = "roles"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    nombre = Column(String(50), unique=True, nullable=False, index=True)
    descripcion = Column(Text, nullable=True)
    
    # Relación: un rol puede tener muchos usuarios
    usuarios = relationship("User", back_populates="rol", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Rol(id={self.id}, nombre='{self.nombre}')>"
