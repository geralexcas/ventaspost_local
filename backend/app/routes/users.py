"""
Router de gestión de usuarios para VentasPOS API.
Maneja endpoints CRUD para usuarios (solo accesibles por administradores).
"""

from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Optional
from pydantic import BaseModel, Field
from backend.app.db import get_db
from sqlalchemy.orm import Session
from backend.app.models import User
from backend.app.services.users import UserService
from backend.app.services.auth import AuthService
from backend.app.routes.auth import get_usuario_actual
import re


router = APIRouter(prefix="/api/v1", tags=["users"])


# Esquemas Pydantic

class UserCreateRequest(BaseModel):
    """Esquema para crear usuario."""
    correo: str = Field(..., min_length=1)
    clave: str = Field(..., min_length=8)
    rol_nombre: str = Field(..., min_length=1)


class UserUpdateRequest(BaseModel):
    """Esquema para actualizar usuario."""
    correo: str = Field(..., min_length=1)
    rol: str = Field(..., min_length=1)
    activo: bool


class UserResponse(BaseModel):
    """Esquema para response de usuario."""
    id: int
    correo: str
    rol: str
    rol_id: int
    activo: bool
    fecha_creacion: Optional[str] = None
    fecha_actualiza: Optional[str] = None


class UserListResponse(BaseModel):
    """Esquema para lista de usuarios."""
    usuarios: List[UserResponse]


class MessageResponse(BaseModel):
    """Esquema para mensajes simples."""
    mensaje: str


# Dependencia para verificar que el usuario es admin
async def verificar_admin(usuario: User = Depends(get_usuario_actual)) -> User:
    """
    Dependencia para verificar que el usuario tiene rol de administrador.
    RF-002, RF-006: Acceso restringido a administradores
    
    Args:
        usuario: Usuario autenticado
        
    Returns:
        El mismo usuario si es admin
        
    Raises:
        HTTPException: 403 si no es admin
    """
    if usuario.rol is None or usuario.rol.nombre != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se requiere rol de administrador para esta operación"
        )
    return usuario


@router.get("/users", response_model=List[UserResponse])
async def listar_usuarios(
    usuario: User = Depends(verificar_admin),
    db: Session = Depends(get_db)
):
    """
    Listar todos los usuarios.
    RF-002, RF-006: Gestión de usuarios (solo admin)
    
    Returns:
        Lista de todos los usuarios
    """
    usuarios = UserService.listar_usuarios(db)
    return [
        UserResponse(
            id=u["id"],
            correo=u["correo"],
            rol=u["rol"],
            rol_id=u["rol_id"],
            activo=u["activo"],
            fecha_creacion=u["fecha_creacion"],
            fecha_actualiza=u["fecha_actualiza"]
        )
        for u in usuarios
    ]


@router.get("/users/{usuario_id}", response_model=UserResponse)
async def obtener_usuario(
    usuario_id: int,
    usuario: User = Depends(verificar_admin),
    db: Session = Depends(get_db)
):
    """
    Obtener un usuario por ID.
    RF-006: Consulta de usuarios (solo admin)
    
    Args:
        usuario_id: ID del usuario a obtener
        
    Returns:
        Datos del usuario
        
    Raises:
        HTTPException: 404 si usuario no existe
    """
    usuario_data = UserService.obtener_usuario(db, usuario_id)
    
    if usuario_data is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Usuario con ID {usuario_id} no encontrado"
        )
    
    return UserResponse(
        id=usuario_data["id"],
        correo=usuario_data["correo"],
        rol=usuario_data["rol"],
        rol_id=usuario_data["rol_id"],
        activo=usuario_data["activo"],
        fecha_creacion=usuario_data["fecha_creacion"],
        fecha_actualiza=usuario_data["fecha_actualiza"]
    )


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def crear_usuario(
    request: UserCreateRequest,
    usuario: User = Depends(verificar_admin),
    db: Session = Depends(get_db)
):
    """
    Crear un nuevo usuario.
    RF-002, RF-006, RF-009: Creación de usuarios (solo admin)
    
    Validación:
    - Correo en formato válido
    - Clave que cumple la política de RF-012 (8 a 16 caracteres, mayúscula, número, especial, sin espacios)
    - Rol válido
    - Correo único
    
    Args:
        request: Datos del usuario a crear
        
    Returns:
        Datos del usuario creado
        
    Raises:
        HTTPException: 400 si datos inválidos
        HTTPException: 409 si correo ya existe
        HTTPException: 422 si formato inválido
    """
    try:
        usuario_data = UserService.crear_usuario(
            db=db,
            correo=request.correo,
            clave=request.clave,
            rol_nombre=request.rol_nombre
        )
        
        return UserResponse(
            id=usuario_data["id"],
            correo=usuario_data["correo"],
            rol=usuario_data["rol"],
            rol_id=usuario_data.get("rol_id", usuario_data["id"]),  # rol_id puede no estar en respuesta
            activo=usuario_data["activo"],
            fecha_creacion=usuario_data["fecha_creacion"]
        )
    except ValueError as e:
        if "Correo electrónico inválido" in str(e):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Correo electrónico inválido"
            )
        elif "La contraseña no cumple los requisitos" in str(e):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=str(e)
            )
        elif "El correo ya está en uso" in str(e):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El correo ya está en uso"
            )
        elif "Rol" in str(e) and "no existe" in str(e):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=str(e)
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )


@router.put("/users/{usuario_id}", response_model=UserResponse)
async def actualizar_usuario(
    usuario_id: int,
    request: UserUpdateRequest,
    usuario: User = Depends(verificar_admin),
    db: Session = Depends(get_db)
):
    """
    Actualizar un usuario existente.
    RF-006, RF-009: Actualización de usuarios (solo admin)
    
    Args:
        usuario_id: ID del usuario a actualizar
        request: Datos actualizados del usuario
        
    Returns:
        Datos del usuario actualizado
        
    Raises:
        HTTPException: 400 si datos inválidos
        HTTPException: 404 si usuario no existe
        HTTPException: 409 si correo ya existe
        HTTPException: 422 si formato inválido
    """
    try:
        usuario_data = UserService.actualizar_usuario(
            db=db,
            usuario_id=usuario_id,
            correo=request.correo,
            rol=request.rol,
            activo=request.activo,
            usuario_actual_id=usuario.id
        )
        
        if usuario_data is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Usuario con ID {usuario_id} no encontrado"
            )
        
        return UserResponse(
            id=usuario_data["id"],
            correo=usuario_data["correo"],
            rol=usuario_data["rol"],
            rol_id=usuario_data.get("rol_id", usuario_data["id"]),
            activo=usuario_data["activo"],
            fecha_creacion=usuario_data["fecha_creacion"],
            fecha_actualiza=usuario_data["fecha_actualiza"]
        )
    except ValueError as e:
        if "Correo electrónico inválido" in str(e):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Correo electrónico inválido"
            )
        elif "El correo ya está en uso" in str(e):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El correo ya está en uso"
            )
        elif "Rol" in str(e) and "no existe" in str(e):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=str(e)
            )
        elif "No se puede quitar el rol admin" in str(e):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )


@router.delete("/users/{usuario_id}", response_model=MessageResponse)
async def eliminar_usuario(
    usuario_id: int,
    usuario: User = Depends(verificar_admin),
    db: Session = Depends(get_db)
):
    """
    Eliminar un usuario.
    RF-006: Eliminación de usuarios (solo admin)
    
    Args:
        usuario_id: ID del usuario a eliminar
        
    Returns:
        Mensaje de éxito
        
    Raises:
        HTTPException: 400 si no se puede eliminar
        HTTPException: 404 si usuario no existe
    """
    try:
        resultado = UserService.eliminar_usuario(
            db=db,
            usuario_id=usuario_id,
            usuario_actual_id=usuario.id
        )
        
        if resultado:
            return MessageResponse(mensaje=f"Usuario con ID {usuario_id} eliminado correctamente")
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Usuario con ID {usuario_id} no encontrado"
            )
    except ValueError as e:
        if "No se puede eliminar a sí mismo" in str(e):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede eliminar a sí mismo"
            )
        elif "No se puede eliminar el último administrador" in str(e):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede eliminar el último administrador"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
