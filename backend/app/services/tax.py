"""
Servicio de tasa de IVA configurable por empresa.
Spec 007, RF-070 y RF-078. Constitución 11.
"""

from decimal import Decimal, InvalidOperation
from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.models import CompanySetting


CLAVE_TASA_IVA = "tasa_iva"
TASA_IVA_POR_DEFECTO = Decimal("0.19")


def obtener_tasa_iva(db: Session) -> Decimal:
    """
    Devuelve la tasa de IVA vigente. Si no existe, la crea con el valor por defecto (0.19).

    Args:
        db: Sesión de base de datos.

    Returns:
        Tasa como Decimal (p. ej. Decimal('0.19')).
    """
    db.execute(
        text("INSERT OR IGNORE INTO company_settings (clave, valor) VALUES (:clave, :valor)"),
        {"clave": CLAVE_TASA_IVA, "valor": str(TASA_IVA_POR_DEFECTO)},
    )
    fila = db.query(CompanySetting).filter(CompanySetting.clave == CLAVE_TASA_IVA).one()
    return Decimal(fila.valor)


def cambiar_tasa_iva(db: Session, nueva_tasa) -> Decimal:
    """
    Cambia la tasa de IVA. Solo valores entre 0 y 1 inclusive (RF-070).
    No altera las líneas de recibos ya emitidos: cada línea guarda su propia tasa.

    Args:
        db: Sesión de base de datos.
        nueva_tasa: Valor nuevo (Decimal, str o número).

    Returns:
        La tasa guardada.

    Raises:
        HTTPException: 422 si el valor no es numérico o está fuera de rango.
    """
    try:
        tasa = Decimal(str(nueva_tasa))
    except (InvalidOperation, ValueError):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="La tasa de IVA debe ser un número")

    if tasa < Decimal("0") or tasa > Decimal("1"):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="La tasa de IVA debe estar entre 0 y 1")

    fila = db.query(CompanySetting).filter(CompanySetting.clave == CLAVE_TASA_IVA).first()
    if fila is None:
        db.add(CompanySetting(clave=CLAVE_TASA_IVA, valor=str(tasa)))
    else:
        fila.valor = str(tasa)
    db.commit()
    return tasa
