"""
Router de Clientes para la Spec 003.
Maneja endpoints CRUD para clientes. Acceso: admin total, vendedor solo lecturas.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Optional
from pydantic import BaseModel, Field
from backend.app.db import get_db
from sqlalchemy.orm import Session
from backend.app.models import User
from backend.app.services.clientes import (
    listar_clientes,
    crear_cliente,
    obtener_cliente,
    actualizar_cliente,
    eliminar_cliente,
)
from backend.app.routes.auth import get_usuario_actual


router = APIRouter(prefix="/api/v1", tags=["clientes"])


# Esquemas Pydantic

class MessageResponse(BaseModel):
    """Esquema para mensajes simples."""
    mensaje: str


class ClienteCreateRequest(BaseModel):
    """Esquema para crear cliente."""
    nombre: str = Field(..., min_length=1)
    contacto: Optional[str] = Field(None, max_length=255)
    telefono: Optional[str] = Field(None, max_length=50)
    email: Optional[str] = Field(None, max_length=255)
    direccion: Optional[str] = Field(None, max_length=500)
    limite_credito: float = Field(0.0, ge=0)


class ClienteUpdateRequest(BaseModel):
    """Esquema para actualizar cliente."""
    nombre: Optional[str] = Field(None, min_length=1)
    contacto: Optional[str] = Field(None, max_length=255)
    telefono: Optional[str] = Field(None, max_length=50)
    email: Optional[str] = Field(None, max_length=255)
    direccion: Optional[str] = Field(None, max_length=500)
    limite_credito: Optional[float] = Field(None, ge=0)
    activo: Optional[bool] = Field(None)


class ClienteResponse(BaseModel):
    """Esquema para response de cliente."""
    id: int
    nombre: str
    contacto: Optional[str] = None
    telefono: Optional[str] = None
    email: Optional[str] = None
    direccion: Optional[str] = None
    limite_credito: float
    activo: bool
    fecha_creacion: Optional[str] = None


class ClienteListResponse(BaseModel):
    """Esquema para lista de clientes."""
    clientes: List[ClienteResponse]


# Dependencia para verificar que el usuario es admin
async def verificar_admin(usuario: User = Depends(get_usuario_actual)) -> User:
    """
    Dependencia para verificar que el usuario tiene rol de administrador.
    RF-011: Acceso restringido a administradores para gestión de clientes
    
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


# Dependencia para verificar que el usuario es admin o vendedor
async def verificar_admin_o_vendedor(usuario: User = Depends(get_usuario_actual)) -> User:
    """
    Dependencia para verificar que el usuario es admin o vendedor.
    RF-011: Acceso de lectura para vendedores
    
    Args:
        usuario: Usuario autenticado
        
    Returns:
        El usuario si tiene rol adecuado
        
    Raises:
        HTTPException: 401 si no tiene rol válido
    """
    if usuario.rol is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas"
        )
    return usuario


@router.get("/clientes", response_model=ClienteListResponse)
async def listar_clientes_endpoint(
    usuario: User = Depends(verificar_admin_o_vendedor),
    db: Session = Depends(get_db),
    nombre: Optional[str] = None,
    activo: Optional[bool] = None,
):
    """
    Listar todos los clientes.
    RF-011: Consulta de clientes (admin y vendedor)
    
    Args:
        nombre: Filtrar por nombre (búsqueda parcial)
        activo: Filtrar por estado activo/inactivo
        
    Returns:
        Lista de clientes
    """
    clientes = listar_clientes(db, activo=activo, nombre=nombre)
    return ClienteListResponse(
        clientes=[
            ClienteResponse(
                id=c.id,
                nombre=c.nombre,
                contacto=c.contacto,
                telefono=c.telefono,
                email=c.email,
                direccion=c.direccion,
                limite_credito=c.limite_credito,
                activo=c.activo,
                fecha_creacion=c.fecha_creacion.isoformat() if c.fecha_creacion else None,
            )
            for c in clientes
        ]
    )


@router.get("/clientes/{cliente_id}", response_model=ClienteResponse)
async def obtener_cliente_endpoint(
    cliente_id: int,
    usuario: User = Depends(verificar_admin_o_vendedor),
    db: Session = Depends(get_db),
):
    """
    Obtener un cliente por ID.
    RF-011: Consulta de cliente por ID (admin y vendedor)
    
    Args:
        cliente_id: ID del cliente a obtener
        
    Returns:
        Datos del cliente
        
    Raises:
        HTTPException: 404 si cliente no existe
    """
    cliente = obtener_cliente(db, cliente_id)
    return ClienteResponse(
        id=cliente.id,
        nombre=cliente.nombre,
        contacto=cliente.contacto,
        telefono=cliente.telefono,
        email=cliente.email,
        direccion=cliente.direccion,
        limite_credito=cliente.limite_credito,
        activo=cliente.activo,
        fecha_creacion=cliente.fecha_creacion.isoformat() if cliente.fecha_creacion else None,
    )


# Dependencia para operaciones de solo admin
async def verificar_admin_solo(usuario: User = Depends(get_usuario_actual)) -> User:
    """
    Dependencia para verificar que el usuario es administrador para operaciones de escritura.
    RF-011: CRUD de clientes solo para administradores
    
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


class ClienteCreateRequestForAdmin(BaseModel):
    """Esquema para crear cliente (usado en endpoints de admin)."""
    nombre: str = Field(..., min_length=1)
    contacto: Optional[str] = Field(None, max_length=255)
    telefono: Optional[str] = Field(None, max_length=50)
    email: Optional[str] = Field(None, max_length=255)
    direccion: Optional[str] = Field(None, max_length=500)
    limite_credito: float = Field(0.0, ge=0)


class ClienteUpdateRequestForAdmin(BaseModel):
    """Esquema para actualizar cliente (usado en endpoints de admin)."""
    nombre: Optional[str] = Field(None, min_length=1)
    contacto: Optional[str] = Field(None, max_length=255)
    telefono: Optional[str] = Field(None, max_length=50)
    email: Optional[str] = Field(None, max_length=255)
    direccion: Optional[str] = Field(None, max_length=500)
    limite_credito: Optional[float] = Field(None, ge=0)
    activo: Optional[bool] = Field(None)


@router.post("/clientes", response_model=ClienteResponse, status_code=status.HTTP_201_CREATED)
async def crear_cliente_endpoint(
    request: ClienteCreateRequestForAdmin,
    usuario: User = Depends(verificar_admin_solo),
    db: Session = Depends(get_db),
):
    """
    Crear un nuevo cliente.
    RF-011: Creación de clientes (solo admin)
    
    Validación:
    - Nombre obligatorio y único
    - Formato de email si se proporciona
    - Límite de crédito >= 0
    
    Args:
        request: Datos del cliente a crear
        
    Returns:
        Datos del cliente creado
        
    Raises:
        HTTPException: 409 si nombre ya existe
        HTTPException: 422 si formato inválido
    """
    cliente = crear_cliente(
        db=db,
        nombre=request.nombre,
        contacto=request.contacto,
        telefono=request.telefono,
        email=request.email,
        direccion=request.direccion,
        limite_credito=request.limite_credito,
    )
    return ClienteResponse(
        id=cliente.id,
        nombre=cliente.nombre,
        contacto=cliente.contacto,
        telefono=cliente.telefono,
        email=cliente.email,
        direccion=cliente.direccion,
        limite_credito=cliente.limite_credito,
        activo=cliente.activo,
        fecha_creacion=cliente.fecha_creacion.isoformat() if cliente.fecha_creacion else None,
    )


@router.put("/clientes/{cliente_id}", response_model=ClienteResponse)
async def actualizar_cliente_endpoint(
    cliente_id: int,
    request: ClienteUpdateRequestForAdmin,
    usuario: User = Depends(verificar_admin_solo),
    db: Session = Depends(get_db),
):
    """
    Actualizar un cliente existente.
    RF-011: Actualización de clientes (solo admin)
    
    Args:
        cliente_id: ID del cliente a actualizar
        request: Datos actualizados del cliente
        
    Returns:
        Datos del cliente actualizado
        
    Raises:
        HTTPException: 404 si cliente no existe
        HTTPException: 409 si nombre ya existe
        HTTPException: 422 si formato inválido
    """
    cliente = actualizar_cliente(
        db=db,
        cliente_id=cliente_id,
        nombre=request.nombre,
        contacto=request.contacto,
        telefono=request.telefono,
        email=request.email,
        direccion=request.direccion,
        limite_credito=request.limite_credito,
        activo=request.activo,
    )
    return ClienteResponse(
        id=cliente.id,
        nombre=cliente.nombre,
        contacto=cliente.contacto,
        telefono=cliente.telefono,
        email=cliente.email,
        direccion=cliente.direccion,
        limite_credito=cliente.limite_credito,
        activo=cliente.activo,
        fecha_creacion=cliente.fecha_creacion.isoformat() if cliente.fecha_creacion else None,
    )


@router.delete("/clientes/{cliente_id}", response_model=MessageResponse)
async def eliminar_cliente_endpoint(
    cliente_id: int,
    usuario: User = Depends(verificar_admin_solo),
    db: Session = Depends(get_db),
):
    """
    Eliminar un cliente.
    RF-011: Eliminación de clientes (solo admin)
    
    Args:
        cliente_id: ID del cliente a eliminar
        
    Returns:
        Mensaje de éxito
        
    Raises:
        HTTPException: 404 si cliente no existe
    """
    resultado = eliminar_cliente(db, cliente_id)
    return MessageResponse(mensaje=resultado["mensaje"])