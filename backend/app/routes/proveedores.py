"""
Router de Proveedores para la Spec 003.
Maneja endpoints CRUD para proveedores (solo accesibles por administradores).
"""
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Optional
from pydantic import BaseModel, Field
from backend.app.db import get_db
from sqlalchemy.orm import Session
from backend.app.models import User
from backend.app.services.proveedores import (
    listar_proveedores,
    crear_proveedor,
    obtener_proveedor,
    actualizar_proveedor,
    eliminar_proveedor,
)
from backend.app.routes.auth import get_usuario_actual


router = APIRouter(prefix="/api/v1", tags=["proveedores"])


# Esquemas Pydantic

class ProveedorCreateRequest(BaseModel):
    """Esquema para crear proveedor."""
    nombre: str = Field(..., min_length=1)
    contacto: Optional[str] = Field(None, max_length=255)
    telefono: Optional[str] = Field(None, max_length=50)
    email: Optional[str] = Field(None, max_length=255)
    direccion: Optional[str] = Field(None, max_length=500)
    condiciones_pago: Optional[str] = Field(None, max_length=100)


class ProveedorUpdateRequest(BaseModel):
    """Esquema para actualizar proveedor."""
    nombre: Optional[str] = Field(None, min_length=1)
    contacto: Optional[str] = Field(None, max_length=255)
    telefono: Optional[str] = Field(None, max_length=50)
    email: Optional[str] = Field(None, max_length=255)
    direccion: Optional[str] = Field(None, max_length=500)
    condiciones_pago: Optional[str] = Field(None, max_length=100)
    activo: Optional[bool] = Field(None)


class ProveedorResponse(BaseModel):
    """Esquema para response de proveedor."""
    id: int
    nombre: str
    contacto: Optional[str] = None
    telefono: Optional[str] = None
    email: Optional[str] = None
    direccion: Optional[str] = None
    condiciones_pago: Optional[str] = None
    activo: bool
    fecha_creacion: Optional[str] = None


class ProveedorListResponse(BaseModel):
    """Esquema para lista de proveedores."""
    proveedores: List[ProveedorResponse]


class MessageResponse(BaseModel):
    """Esquema para mensajes simples."""
    mensaje: str


# Dependencia para verificar que el usuario es admin
async def verificar_admin(usuario: User = Depends(get_usuario_actual)) -> User:
    """
    Dependencia para verificar que el usuario tiene rol de administrador.
    RF-010: Acceso restringido a administradores para gestión de proveedores
    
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


@router.get("/proveedores", response_model=ProveedorListResponse)
async def listar_proveedores_endpoint(
    usuario: User = Depends(verificar_admin),
    db: Session = Depends(get_db),
    nombre: Optional[str] = None,
    activo: Optional[bool] = None,
):
    """
    Listar todos los proveedores.
    RF-010: Gestión de proveedores (solo admin)
    
    Args:
        nombre: Filtrar por nombre (búsqueda parcial)
        activo: Filtrar por estado activo/inactivo
        
    Returns:
        Lista de proveedores
    """
    proveedores = listar_proveedores(db, activo=activo, nombre=nombre)
    return ProveedorListResponse(
        proveedores=[
            ProveedorResponse(
                id=p.id,
                nombre=p.nombre,
                contacto=p.contacto,
                telefono=p.telefono,
                email=p.email,
                direccion=p.direccion,
                condiciones_pago=p.condiciones_pago,
                activo=p.activo,
                fecha_creacion=p.fecha_creacion.isoformat() if p.fecha_creacion else None,
            )
            for p in proveedores
        ]
    )


@router.get("/proveedores/{proveedor_id}", response_model=ProveedorResponse)
async def obtener_proveedor_endpoint(
    proveedor_id: int,
    usuario: User = Depends(verificar_admin),
    db: Session = Depends(get_db),
):
    """
    Obtener un proveedor por ID.
    RF-010: Consulta de proveedores (solo admin)
    
    Args:
        proveedor_id: ID del proveedor a obtener
        
    Returns:
        Datos del proveedor
        
    Raises:
        HTTPException: 404 si proveedor no existe
    """
    proveedor = obtener_proveedor(db, proveedor_id)
    return ProveedorResponse(
        id=proveedor.id,
        nombre=proveedor.nombre,
        contacto=proveedor.contacto,
        telefono=proveedor.telefono,
        email=proveedor.email,
        direccion=proveedor.direccion,
        condiciones_pago=proveedor.condiciones_pago,
        activo=proveedor.activo,
        fecha_creacion=proveedor.fecha_creacion.isoformat() if proveedor.fecha_creacion else None,
    )


@router.post("/proveedores", response_model=ProveedorResponse, status_code=status.HTTP_201_CREATED)
async def crear_proveedor_endpoint(
    request: ProveedorCreateRequest,
    usuario: User = Depends(verificar_admin),
    db: Session = Depends(get_db),
):
    """
    Crear un nuevo proveedor.
    RF-010: Creación de proveedores (solo admin)
    
    Validación:
    - Nombre obligatorio y único
    - Formato de email si se proporciona
    
    Args:
        request: Datos del proveedor a crear
        
    Returns:
        Datos del proveedor creado
        
    Raises:
        HTTPException: 409 si nombre ya existe
        HTTPException: 422 si formato inválido
    """
    proveedor = crear_proveedor(
        db=db,
        nombre=request.nombre,
        contacto=request.contacto,
        telefono=request.telefono,
        email=request.email,
        direccion=request.direccion,
        condiciones_pago=request.condiciones_pago,
    )
    return ProveedorResponse(
        id=proveedor.id,
        nombre=proveedor.nombre,
        contacto=proveedor.contacto,
        telefono=proveedor.telefono,
        email=proveedor.email,
        direccion=proveedor.direccion,
        condiciones_pago=proveedor.condiciones_pago,
        activo=proveedor.activo,
        fecha_creacion=proveedor.fecha_creacion.isoformat() if proveedor.fecha_creacion else None,
    )


@router.put("/proveedores/{proveedor_id}", response_model=ProveedorResponse)
async def actualizar_proveedor_endpoint(
    proveedor_id: int,
    request: ProveedorUpdateRequest,
    usuario: User = Depends(verificar_admin),
    db: Session = Depends(get_db),
):
    """
    Actualizar un proveedor existente.
    RF-010: Actualización de proveedores (solo admin)
    
    Args:
        proveedor_id: ID del proveedor a actualizar
        request: Datos actualizados del proveedor
        
    Returns:
        Datos del proveedor actualizado
        
    Raises:
        HTTPException: 404 si proveedor no existe
        HTTPException: 409 si nombre ya existe
        HTTPException: 422 si formato inválido
    """
    proveedor = actualizar_proveedor(
        db=db,
        proveedor_id=proveedor_id,
        nombre=request.nombre,
        contacto=request.contacto,
        telefono=request.telefono,
        email=request.email,
        direccion=request.direccion,
        condiciones_pago=request.condiciones_pago,
        activo=request.activo,
    )
    return ProveedorResponse(
        id=proveedor.id,
        nombre=proveedor.nombre,
        contacto=proveedor.contacto,
        telefono=proveedor.telefono,
        email=proveedor.email,
        direccion=proveedor.direccion,
        condiciones_pago=proveedor.condiciones_pago,
        activo=proveedor.activo,
        fecha_creacion=proveedor.fecha_creacion.isoformat() if proveedor.fecha_creacion else None,
    )


@router.delete("/proveedores/{proveedor_id}", response_model=MessageResponse)
async def eliminar_proveedor_endpoint(
    proveedor_id: int,
    usuario: User = Depends(verificar_admin),
    db: Session = Depends(get_db),
):
    """
    Eliminar un proveedor.
    RF-010: Eliminación de proveedores (solo admin)
    
    Restricción: No se puede eliminar un proveedor que tenga artículos asociados.
    
    Args:
        proveedor_id: ID del proveedor a eliminar
        
    Returns:
        Mensaje de éxito
        
    Raises:
        HTTPException: 400 si tiene artículos asociados
        HTTPException: 404 si proveedor no existe
    """
    resultado = eliminar_proveedor(db, proveedor_id)
    return MessageResponse(mensaje=resultado["mensaje"])