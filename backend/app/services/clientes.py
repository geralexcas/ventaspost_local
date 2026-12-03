"""
 Servicio de Clientes para la Spec 003.
 RF-011: Gestión de clientes RF-012: Validaciones y búsquedas
 Constitución: Punto 5 - Lógica fuera de la interfaz.
"""
from sqlalchemy.orm import Session
from fastapi import HTTPException
from backend.app.models.cliente import Cliente
from backend.app.models.sales_receipt import SalesReceipt


def listar_clientes(db: Session, activo: bool = None, nombre: str = None):
    """Listar clientes con filtros opcionales."""
    query = db.query(Cliente)
    if activo is not None:
        query = query.filter(Cliente.activo == activo)
    if nombre:
        query = query.filter(Cliente.nombre.ilike(f"%{nombre}%"))
    return query.order_by(Cliente.nombre.asc()).all()


def crear_cliente(db: Session, nombre: str, contacto: str = None,
                  telefono: str = None, email: str = None,
                  direccion: str = None, limite_credito: float = 0.0,
                  usuario_id: int = None):
    """Crear un nuevo cliente. RF-011, RF-012."""
    # Validar que el nombre es único
    existente = db.query(Cliente).filter(Cliente.nombre == nombre).first()
    if existente:
        raise HTTPException(status_code=409, detail="Ya existe un cliente con ese nombre")
    
    # Validar formato de email si se proporciona
    if email and "@" not in email:
        raise HTTPException(status_code=422, detail="Formato de email inválido")
    
    # Validar límite de crédito
    if limite_credito < 0:
        raise HTTPException(status_code=422, detail="El límite de crédito no puede ser negativo")
    
    cliente = Cliente(
        nombre=nombre,
        contacto=contacto,
        telefono=telefono,
        email=email,
        direccion=direccion,
        limite_credito=limite_credito,
        activo=True
    )
    db.add(cliente)
    db.commit()
    db.refresh(cliente)
    return cliente


def obtener_cliente(db: Session, cliente_id: int):
    """Obtener un cliente por ID. RF-011."""
    cliente = db.query(Cliente).filter(Cliente.id == cliente_id).first()
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return cliente


def actualizar_cliente(db: Session, cliente_id: int, nombre: str = None,
                       contacto: str = None, telefono: str = None,
                       email: str = None, direccion: str = None,
                       limite_credito: float = None, activo: bool = None):
    """Actualizar un cliente. RF-011, RF-012."""
    cliente = obtener_cliente(db, cliente_id)
    
    # Validar nombre único si se está cambiando
    if nombre and nombre != cliente.nombre:
        existente = db.query(Cliente).filter(Cliente.nombre == nombre).first()
        if existente:
            raise HTTPException(status_code=409, detail="Ya existe un cliente con ese nombre")
        cliente.nombre = nombre
    
    if contacto is not None:
        cliente.contacto = contacto
    if telefono is not None:
        cliente.telefono = telefono
    if email is not None:
        # Validar formato de email si se proporciona
        if "@" not in email:
            raise HTTPException(status_code=422, detail="Formato de email inválido")
        cliente.email = email
    if direccion is not None:
        cliente.direccion = direccion
    if limite_credito is not None:
        if limite_credito < 0:
            raise HTTPException(status_code=422, detail="El límite de crédito no puede ser negativo")
        cliente.limite_credito = limite_credito
    if activo is not None:
        cliente.activo = activo
    
    db.commit()
    db.refresh(cliente)
    return cliente


def eliminar_cliente(db: Session, cliente_id: int, usuario_actual_id: int = None):
    """
    Eliminar un cliente. RF-011.
    Spec 007, RF-073 (v1.2): un cliente con recibos emitidos o saldo pendiente no puede
    eliminarse (409); solo puede inactivarse.
    """
    cliente = obtener_cliente(db, cliente_id)
    tiene_recibos = db.query(SalesReceipt).filter(
        SalesReceipt.customer_id == cliente_id,
        SalesReceipt.status == "emitido",
    ).first() is not None
    tiene_saldo = (cliente.saldo_pendiente or 0) > 0
    if tiene_recibos or tiene_saldo:
        raise HTTPException(
            status_code=409,
            detail="El cliente tiene recibos o saldo pendiente; solo puede inactivarse",
        )
    db.delete(cliente)
    db.commit()
    return {"mensaje": f"Cliente '{cliente.nombre}' eliminado correctamente"}