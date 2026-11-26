"""
 Servicio de Proveedores para la Spec 003 y la Spec 006.
 RF-010: Gestión de proveedores RF-012: Validaciones y búsquedas
 Spec 006, RF-061 y RF-062: NIT y cuenta bancaria.
 Constitución: Punto 5 - Lógica fuera de la interfaz.
"""
import re

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
from backend.app.models.proveedor import Proveedor

NIT_FORMATO = re.compile(r"^[0-9-]+$")
CUENTA_FORMATO = re.compile(r"^[A-Za-z0-9]+$")


def _normalizar_nit(nit):
    """Devuelve (nit_capturado, nit_normalizado). Cadena vacía o nula -> (None, None)."""
    if nit is None:
        return None, None
    recortado = nit.strip()
    if recortado == "":
        return None, None
    if not NIT_FORMATO.match(recortado):
        raise HTTPException(status_code=422, detail="El NIT solo puede contener dígitos y guiones")
    solo_digitos = recortado.replace("-", "")
    if not (5 <= len(solo_digitos) <= 20):
        raise HTTPException(status_code=422, detail="El NIT debe tener entre 5 y 20 dígitos")
    return recortado, solo_digitos


def _normalizar_cuenta(cuenta):
    """Quita espacios y guiones, valida alfanumérico 8 a 34 y guarda en mayúsculas."""
    if cuenta is None:
        return None
    limpia = re.sub(r"[\s-]", "", cuenta)
    if limpia == "":
        return None
    if not CUENTA_FORMATO.match(limpia):
        raise HTTPException(status_code=422, detail="La cuenta bancaria solo puede contener letras y dígitos")
    if not (8 <= len(limpia) <= 34):
        raise HTTPException(status_code=422, detail="La cuenta bancaria debe tener entre 8 y 34 caracteres")
    return limpia.upper()


def _buscar_nit_normalizado(db: Session, nit_normalizado: str, excluir_id: int = None):
    query = db.query(Proveedor).filter(Proveedor.nit_normalizado == nit_normalizado)
    if excluir_id is not None:
        query = query.filter(Proveedor.id != excluir_id)
    return query.first()


def _verificar_nit_disponible(db: Session, nit_normalizado: str, excluir_id: int = None):
    if nit_normalizado is None:
        return
    if _buscar_nit_normalizado(db, nit_normalizado, excluir_id) is not None:
        raise HTTPException(status_code=409, detail="Ya existe un proveedor con ese NIT")


def _guardar(db: Session):
    """Confirma; un IntegrityError de unicidad de NIT se devuelve como 409 (RF-064)."""
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Ya existe un proveedor con ese NIT")


def listar_proveedores(db: Session, activo: bool = None, nombre: str = None, nit: str = None):
    """Listar proveedores con filtros opcionales. nombre parcial; nit exacto (normalizado)."""
    query = db.query(Proveedor)
    if activo is not None:
        query = query.filter(Proveedor.activo == activo)
    if nombre:
        query = query.filter(Proveedor.nombre.ilike(f"%{nombre}%"))
    if nit:
        nit_norm = re.sub(r"-", "", nit.strip())
        if nit_norm == "":
            return []
        query = query.filter(Proveedor.nit_normalizado == nit_norm)
    return query.order_by(Proveedor.nombre.asc()).all()


def crear_proveedor(db: Session, nombre: str, contacto: str = None,
                    telefono: str = None, email: str = None,
                    direccion: str = None, condiciones_pago: str = None,
                    nit: str = None, cuenta_bancaria: str = None,
                    usuario_id: int = None):
    """Crear un nuevo proveedor. RF-010, RF-012, RF-061."""
    existente = db.query(Proveedor).filter(Proveedor.nombre == nombre).first()
    if existente:
        raise HTTPException(status_code=409, detail="Ya existe un proveedor con ese nombre")

    if email and "@" not in email:
        raise HTTPException(status_code=422, detail="Formato de email inválido")

    nit_capturado, nit_norm = _normalizar_nit(nit)
    cuenta = _normalizar_cuenta(cuenta_bancaria)
    _verificar_nit_disponible(db, nit_norm)

    proveedor = Proveedor(
        nombre=nombre,
        contacto=contacto,
        telefono=telefono,
        email=email,
        direccion=direccion,
        condiciones_pago=condiciones_pago,
        nit=nit_capturado,
        nit_normalizado=nit_norm,
        cuenta_bancaria=cuenta,
        activo=True,
    )
    db.add(proveedor)
    _guardar(db)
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
                         condiciones_pago: str = None, activo: bool = None,
                         nit: str = None, cuenta_bancaria: str = None):
    """Actualizar un proveedor. RF-010, RF-012, RF-061, RF-062.

    nit y cuenta_bancaria: cadena vacía borra el valor; None (omitido) lo conserva.
    """
    proveedor = obtener_proveedor(db, proveedor_id)

    if nombre and nombre != proveedor.nombre:
        existente = db.query(Proveedor).filter(Proveedor.nombre == nombre).first()
        if existente:
            raise HTTPException(status_code=409, detail="Ya existe un proveedor con ese nombre")
        proveedor.nombre = nombre

    if email is not None and "@" not in email:
        raise HTTPException(status_code=422, detail="Formato de email inválido")

    # Validar NIT y cuenta antes de modificar nada, para no dejar cambios parciales.
    nit_nuevo = None
    if nit is not None:
        nit_capturado, nit_norm = _normalizar_nit(nit)
        _verificar_nit_disponible(db, nit_norm, excluir_id=proveedor_id)
        nit_nuevo = (nit_capturado, nit_norm)

    cuenta_nueva = None
    if cuenta_bancaria is not None:
        cuenta_nueva = (_normalizar_cuenta(cuenta_bancaria),)

    if contacto is not None:
        proveedor.contacto = contacto
    if telefono is not None:
        proveedor.telefono = telefono
    if email is not None:
        proveedor.email = email
    if direccion is not None:
        proveedor.direccion = direccion
    if condiciones_pago is not None:
        proveedor.condiciones_pago = condiciones_pago
    if activo is not None:
        proveedor.activo = activo
    if nit_nuevo is not None:
        proveedor.nit, proveedor.nit_normalizado = nit_nuevo
    if cuenta_nueva is not None:
        proveedor.cuenta_bancaria = cuenta_nueva[0]

    _guardar(db)
    db.refresh(proveedor)
    return proveedor


def eliminar_proveedor(db: Session, proveedor_id: int, usuario_actual_id: int = None):
    """Eliminar un proveedor. RF-010.

    Restricción: No se puede eliminar un proveedor que tenga artículos asociados.
    """
    from backend.app.models.articles import Article
    proveedor = obtener_proveedor(db, proveedor_id)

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
