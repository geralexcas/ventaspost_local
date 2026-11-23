"""
 Servicio de Proveedores para la Spec 003.
 RF-010: Gestión de proveedores RF-012: Validaciones y búsquedas
 Constitución: Punto 5 - Lógica fuera de la interfaz.
"""
from sqlalchemy.orm import Session
from fastapi import HTTPException
from sqlalchemy import or_
from backend.app.models.proveedor import Proveedor
from backend.app.models import Role


def listar_proveedores(db: Session, activo: bool = None, nombre: str = None):
    """Listar proveedores con filtros opcionales."""
    query = db.query(Proveedor)
    if activo is not None:
        query = query.filter(Proveedor.activo == activo)
    if nombre:
        query = query.filter(Proveedor.nombre.ilike(f"%{nombre}%"))
    return query.order_by(Proveedor.nombre.asc()).all()


def crear_proveedor(db: Session, nombre: str, contacto: str = None,
                    telefono: str = None, email: str = None,
                    direccion: str = None, condiciones_pago: str = None,
                    usuario_id: int = None):
    """Crear un nuevo proveedor. RF-010, RF-012."""
    # Validar que el nombre es único
    existente = db.query(Proveedor).filter(Proveedor.nombre == nombre).first()
    if existente:
        raise HTTPException(status_code=409, detail="Ya existe un proveedor con ese nombre")
    
    # Validar formato de email si se proporciona
    if email and "@" not in email:
        raise HTTPException(status_code=422, detail="Formato de email inválido")
    
    proveedor = Proveedor(
        nombre=nombre,
        contacto=contacto,
        telefono=telefono,
        email=email,
        direccion=direccion,
        condiciones_pago=condiciones_pago,
        activo=True
    )
    db.add(proveedor)
    db.commit()
    db.refresh(proveedor)
    return proveedor


def obtener_proveedor(db: Session, proveedor_id: int):
    """Obtener un proveedor por ID. RF-010."""
    proveedor = db.query(Proveedor).filter(Proveedor.id == proveedor_id).first()
    if not proveedor:
        raise HTTPException(status_code=404, detail="Proveedor no encontrado")
    return proveedor


def actualizar_proveedor(db: Session, proveedor_id: int, nombre: str = None,
                         contacto: str = None, telefono: str = None,
                         email: str = None, direccion: str = None,
                         condiciones_pago: str = None, activo: bool = None):
    """Actualizar un proveedor. RF-010, RF-012."""
    proveedor = obtener_proveedor(db, proveedor_id)
    
    # Validar nombre único si se está cambiando
    if nombre and nombre != proveedor.nombre:
        existente = db.query(Proveedor).filter(Proveedor.nombre == nombre).first()
        if existente:
            raise HTTPException(status_code=409, detail="Ya existe un proveedor con ese nombre")
        proveedor.nombre = nombre
    
    if contacto is not None:
        proveedor.contacto = contacto
    if telefono is not None:
        proveedor.telefono = telefono
    if email is not None:
        # Validar formato de email si se proporciona
        if "@" not in email:
            raise HTTPException(status_code=422, detail="Formato de email inválido")
        proveedor.email = email
    if direccion is not None:
        proveedor.direccion = direccion
    if condiciones_pago is not None:
        proveedor.condiciones_pago = condiciones_pago
    if activo is not None:
        proveedor.activo = activo
    
    db.commit()
    db.refresh(proveedor)
    return proveedor


def eliminar_proveedor(db: Session, proveedor_id: int, usuario_actual_id: int = None):
    """Eliminar un proveedor. RF-010.
    
    Restricción: No se puede eliminar un proveedor que tenga artículos asociados.
    """
    from backend.app.models.articles import Article
    proveedor = obtener_proveedor(db, proveedor_id)

    # Verificar si tiene artículos asociados (solo si el modelo lo soporta)
    proveedor_id_col = getattr(Article, "proveedor_id", None)
    articulos_count = 0
    if proveedor_id_col is not None:
        articulos_count = db.query(Article).filter(proveedor_id_col == proveedor_id).count()
    if articulos_count > 0:
        raise HTTPException(
            status_code=400, 
            detail=f"No se puede eliminar el proveedor '{proveedor.nombre}' porque tiene {articulos_count} artículo(s) asociado(s)"
        )
    
    db.delete(proveedor)
    db.commit()
    return {"mensaje": f"Proveedor '{proveedor.nombre}' eliminado correctamente"}