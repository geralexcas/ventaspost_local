"""
Servicio de autenticación para VentasPOS.
Implementa funciones de hashing, tokens y validación.
"""

import bcrypt
import uuid
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.orm import Session
from backend.app.models import User, SessionToken
import os


class AuthService:
    """Servicio para manejar autenticación de usuarios."""
    
    @staticmethod
    def hash_clave(clave: str) -> str:
        """
        Genera un hash bcrypt de la contraseña.
        RF-003: Hashing de contraseñas
        
        Args:
            clave: Contraseña en texto plano
            
        Returns:
            Hash bcrypt de la contraseña
        """
        # Obtener rounds desde entorno o usar default
        rounds = int(os.getenv("BCRYPT_ROUNDS", 12))
        salt = bcrypt.gensalt(rounds=rounds)
        hash_result = bcrypt.hashpw(clave.encode('utf-8'), salt)
        return hash_result.decode('utf-8')
    
    @staticmethod
    def verificar_clave(clave: str, hash_almacenado: str) -> bool:
        """
        Verifica si la contraseña coincide con el hash almacenado.
        RF-001, RF-003: Autenticación de usuarios
        
        Args:
            clave: Contraseña en texto plano a verificar
            hash_almacenado: Hash bcrypt almacenado en BD
            
        Returns:
            True si la contraseña es válida, False en caso contrario
        """
        return bcrypt.checkpw(
            clave.encode('utf-8'),
            hash_almacenado.encode('utf-8')
        )
    
    @staticmethod
    def generar_token(db: Session, usuario_id: int, ip: str = None, user_agent: str = None) -> str:
        """
        Genera un nuevo token de sesión y lo guarda en la BD.
        RF-004: Gestión de tokens de sesión
        
        Invalida todos los tokens anteriores del usuario.
        
        Args:
            db: Sesión de base de datos
            usuario_id: ID del usuario
            ip: IP del cliente (opcional)
            user_agent: User agent del cliente (opcional)
            
        Returns:
            Token generado (UUID)
        """
        # Invalidar todos los tokens anteriores del usuario
        db.query(SessionToken).filter(
            SessionToken.usuario_id == usuario_id,
            SessionToken.activo == True
        ).update({"activo": False})
        
        # Obtener horas de expiración desde entorno o usar default (24 horas)
        horas_expiracion = int(os.getenv("TOKEN_EXPIRACION_HORAS", 24))
        expira = datetime.now() + timedelta(hours=horas_expiracion)
        
        # Generar token UUID
        token_str = str(uuid.uuid4())
        
        # Crear nuevo token
        token_sesion = SessionToken(
            usuario_id=usuario_id,
            token=token_str,
            expira=expira,
            ip_cliente=ip,
            user_agent=user_agent,
            activo=True
        )
        
        db.add(token_sesion)
        db.commit()
        db.refresh(token_sesion)
        
        return token_str
    
    @staticmethod
    def validar_token(db: Session, token: str) -> Optional[User]:
        """
        Valida un token de sesión y devuelve el usuario asociado.
        RF-004, RF-008: Validación de tokens
        
        Args:
            db: Sesión de base de datos
            token: Token a validar
            
        Returns:
            Objeto Usuario si el token es válido y no ha expirado, None en caso contrario
        """
        token_sesion = db.query(SessionToken).filter(
            SessionToken.token == token,
            SessionToken.activo == True
        ).first()
        
        if token_sesion is None:
            return None
        
        # Verificar si el token ha expirado
        if token_sesion.expira < datetime.now():
            # Marcar como inactivo
            token_sesion.activo = False
            db.commit()
            return None
        
        # Devolver el usuario
        db.refresh(token_sesion)
        return token_sesion.usuario
    
    @staticmethod
    def invalidar_token(db: Session, token: str) -> bool:
        """
        Invalida un token de sesión.
        RF-004, RF-007: Cierre de sesión
        
        Args:
            db: Sesión de base de datos
            token: Token a invalidar
            
        Returns:
            True si el token fue invalidado, False si no se encontró
        """
        result = db.query(SessionToken).filter(
            SessionToken.token == token
        ).update({"activo": False})
        
        db.commit()
        return result > 0
    
    @staticmethod
    def limpiar_tokens_expirados(db: Session) -> int:
        """
        Elimina todos los tokens de sesión que han expirado.
        RF-004: Mantenimiento de tokens
        
        Args:
            db: Sesión de base de datos
            
        Returns:
            Número de tokens eliminados
        """
        result = db.query(SessionToken).filter(
            SessionToken.expira < datetime.now()
        ).delete()
        
        db.commit()
        return result
