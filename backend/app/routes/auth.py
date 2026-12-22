"""
Router de autenticación para VentasPOS API.
Maneja endpoints de login, logout y perfil de usuario.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
from pydantic import BaseModel
from backend.app.db import get_db
from sqlalchemy.orm import Session
from backend.app.models import User, SessionToken
from backend.app.services.auth import AuthService
from backend.app.services.users import UserService
import re


router = APIRouter(prefix="/api/v1", tags=["auth"])

# Esquemas Pydantic para request/response

class LoginRequest(BaseModel):
    """Esquema para request de login."""
    correo: str
    clave: str


class LoginResponse(BaseModel):
    """Esquema para response de login."""
    token: str
    usuario: dict


class UserResponse(BaseModel):
    """Esquema para response de usuario."""
    id: int
    correo: str
    rol: str
    activo: bool
    fecha_creacion: Optional[str] = None


class MessageResponse(BaseModel):
    """Esquema para mensajes simples."""
    mensaje: str


# Dependencia para obtener usuario actual desde el token
async def get_usuario_actual(
    credentials: HTTPAuthorizationCredentials = Depends(HTTPBearer()),
    db: Session = Depends(get_db)
) -> User:
    """
    Dependencia para obtener el usuario autenticado desde el token.
    RF-004, RF-008: Validación de tokens
    
    Args:
        credentials: Credenciales HTTP Bearer con el token
        db: Sesión de base de datos
        
    Returns:
        Objeto Usuario si el token es válido
        
    Raises:
        HTTPException: 401 si el token es inválido o ha expirado
    """
    if credentials.credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de autenticación requerido"
        )
    
    usuario = AuthService.validar_token(db, credentials.credentials)
    
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado"
        )
    
    if usuario.activo == False:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuario inactivo"
        )
    
    return usuario


@router.post("/login", response_model=LoginResponse)
async def login(
    request: Request,
    login_data: LoginRequest,
    db: Session = Depends(get_db)
):
    """
    Endpoint para autenticar usuario y obtener token.
    RF-001: Autenticación de usuarios
    
    Validación:
    - Correo en formato válido
    - Clave que cumple la política de RF-012 (8 a 16 caracteres, mayúscula, número, especial, sin espacios)
    - Usuario activo
    
    Returns:
        Token de sesión y datos del usuario
        
    Raises:
        HTTPException: 422 si formato inválido
        HTTPException: 401 si credenciales incorrectas
        HTTPException: 403 si usuario inactivo
    """
    # Validar formato de correo
    email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(email_regex, login_data.correo):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Correo electrónico inválido"
        )
    
    # Validar política de clave (Spec 004, RF-012)
    errores_clave = UserService.validar_clave(login_data.clave)
    if errores_clave:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="La contraseña no cumple los requisitos: " + "; ".join(errores_clave)
        )
    
    # Obtener usuario
    usuario = db.query(User).filter(User.correo == login_data.correo).first()
    
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas"
        )
    
    # Verificar clave
    if not AuthService.verificar_clave(login_data.clave, usuario.hash_clave):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas"
        )
    
    # Verificar usuario activo
    if usuario.activo == False:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuario inactivo"
        )
    
    # Obtener IP y User-Agent del request
    ip_cliente = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent", None)
    
    # Generar token
    token = AuthService.generar_token(
        db=db,
        usuario_id=usuario.id,
        ip=ip_cliente,
        user_agent=user_agent
    )
    
    # Retornar respuesta
    return LoginResponse(
        token=token,
        usuario={
            "id": usuario.id,
            "correo": usuario.correo,
            "rol": usuario.rol.nombre if usuario.rol else None,
            "activo": usuario.activo,
            "fecha_creacion": usuario.fecha_creacion.isoformat() if usuario.fecha_creacion else None
        }
    )


@router.post("/logout", response_model=MessageResponse)
async def logout(
    usuario: User = Depends(get_usuario_actual),
    db: Session = Depends(get_db)
):
    """
    Endpoint para cerrar sesión (invalidar token actual).
    RF-004, RF-007: Cierre de sesión
    
    El token usado para autenticarse será invalidado.
    
    Returns:
        Mensaje de éxito
    """
    # Invalidar todos los tokens del usuario
    db.query(SessionToken).filter(
        SessionToken.usuario_id == usuario.id,
        SessionToken.activo == True
    ).update({"activo": False})
    db.commit()
    
    return MessageResponse(mensaje="Sesión cerrada correctamente")


@router.get("/me", response_model=UserResponse)
async def get_me(
    usuario: User = Depends(get_usuario_actual)
):
    """
    Endpoint para obtener datos del usuario autenticado.
    RF-008: Obtener información del usuario
    
    Returns:
        Datos del usuario autenticado
    """
    return UserResponse(
        id=usuario.id,
        correo=usuario.correo,
        rol=usuario.rol.nombre if usuario.rol else None,
        activo=usuario.activo,
        fecha_creacion=usuario.fecha_creacion.isoformat() if usuario.fecha_creacion else None
    )
