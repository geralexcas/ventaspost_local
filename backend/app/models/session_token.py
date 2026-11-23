"""
Modelo de TokenSesion para la base de datos.
RF-004: Gestión de tokens de sesión
"""

from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from backend.app.db import Base


class SessionToken(Base):
    """
    Modelo SQLAlchemy para la tabla session_tokens.
    
    Atributos:
        id: Identificador único (PK, autoincremental)
        usuario_id: Relación con la tabla usuarios (FK)
        token: Token UUID único para la sesión
        expira: Fecha y hora de expiración del token
        ip_cliente: IP del cliente que inició la sesión
        user_agent: User agent del cliente
        activo: Indica si el token está activo
    """
    __tablename__ = "session_tokens"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    usuario_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token = Column(String(255), unique=True, nullable=False, index=True)
    expira = Column(DateTime(timezone=True), nullable=False)
    ip_cliente = Column(String(45), nullable=True)  # IPv6 max length
    user_agent = Column(String(500), nullable=True)
    activo = Column(Boolean, default=True, nullable=False)
    
    # Relación: un token pertenece a un usuario (eager loading para evitar DetachedInstanceError)
    usuario = relationship("User", back_populates="tokens_sesion", lazy="joined")
    
    def __repr__(self):
        return f"<TokenSesion(id={self.id}, usuario_id={self.usuario_id}, activo={self.activo})>"
