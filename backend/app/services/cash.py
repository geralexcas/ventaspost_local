"""
Registro mínimo de caja (Spec 007, D-14).
Solo registra movimientos de entrada y salida. Sin cierre ni arqueo (pendiente).
"""

from decimal import Decimal

from sqlalchemy.orm import Session

from backend.app.models import CashMovement


TIPOS_VALIDOS = ("entrada", "salida")
ORIGENES_VALIDOS = ("abono", "devolucion")


def registrar_movimiento_caja(db: Session, tipo: str, importe, origen: str,
                              referencia_id: int, user_id: int) -> CashMovement:
    """
    Añade un movimiento de caja a la transacción actual (sin commit).

    Args:
        db: Sesión de base de datos.
        tipo: entrada o salida.
        importe: Importe mayor que cero.
        origen: abono o devolucion.
        referencia_id: Id del abono o de la devolución que lo origina.
        user_id: Usuario que registra el movimiento.

    Returns:
        El movimiento creado (pendiente de commit por el llamador).
    """
    if tipo not in TIPOS_VALIDOS:
        raise ValueError(f"Tipo de movimiento de caja no válido: {tipo}")
    if origen not in ORIGENES_VALIDOS:
        raise ValueError(f"Origen de movimiento de caja no válido: {origen}")
    movimiento = CashMovement(
        tipo=tipo,
        amount=Decimal(str(importe)),
        origen=origen,
        referencia_id=referencia_id,
        user_id=user_id,
    )
    db.add(movimiento)
    db.flush()
    return movimiento
