"""
Servicio de saldo de clientes: límite de crédito, abonos y reparto FIFO.
Spec 007, RF-074, RF-075, D-4, D-11, R-5, R-8. Constitución 5 y 8.
"""

from decimal import Decimal
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.services import cash_shifts
from backend.app.models import (
    Cliente, CustomerPayment, CustomerRefund, PaymentApplication, SalesReceipt, SalesReceiptPayment,
)


CERO = Decimal("0.00")
CENT = Decimal("0.01")


def _dec(valor) -> Decimal:
    return Decimal(str(valor)) if valor is not None else CERO


def validar_credito(cliente: Cliente, importe_credito: Decimal) -> None:
    """
    Valida que el cliente puede comprar a crédito por `importe_credito` (RF-074, D-11).

    Raises:
        HTTPException: 422 si limite_credito = 0 o si el crédito supera el disponible.
    """
    if importe_credito <= 0:
        return
    limite = _dec(cliente.limite_credito)
    if limite <= 0:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="El cliente no tiene límite de crédito")
    disponible = limite - _dec(cliente.saldo_pendiente)
    if importe_credito > disponible:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="El crédito supera el saldo disponible del cliente")


def sumar_saldo(db: Session, cliente: Cliente, importe: Decimal) -> None:
    """Suma un crédito al saldo pendiente del cliente (sin commit; lo hace el llamador)."""
    nuevo = _dec(cliente.saldo_pendiente) + importe
    if nuevo < 0:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="El saldo pendiente no puede ser negativo")
    cliente.saldo_pendiente = nuevo


def registrar_abono(db: Session, customer_id: int, importe, forma: str, user_id: int) -> CustomerPayment:
    """
    Registra un abono al saldo global del cliente y lo reparte FIFO entre sus recibos
    emitidos con crédito pendiente (RF-075, R-8). Todo en una transacción.

    Args:
        db: Sesión de base de datos.
        customer_id: Cliente que abona.
        importe: Importe del abono (> 0, no mayor que el saldo pendiente).
        forma: efectivo o plastico.
        user_id: Usuario que registra el abono.

    Returns:
        El abono creado.

    Raises:
        HTTPException: 404 si el cliente no existe; 422 si el importe es cero o negativo,
        si supera el saldo pendiente o si la forma no es válida.
    """
    cliente = db.query(Cliente).filter(Cliente.id == customer_id).first()
    if cliente is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cliente no encontrado")

    importe = _dec(importe)
    if importe <= 0:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="El abono debe ser mayor que cero")
    if forma not in ("efectivo", "plastico"):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="La forma de pago del abono debe ser efectivo o plastico")
    if importe > _dec(cliente.saldo_pendiente):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="El abono supera el saldo pendiente del cliente")

    payment_cents = cash_shifts.cents(importe)
    cash_shifts.lock(db, user_id)
    abono = CustomerPayment(customer_id=customer_id, amount=importe, forma=forma, user_id=user_id)
    db.add(abono)
    db.flush()

    cash_shifts.post(db, user_id, "payment", forma, payment_cents, abono.id)
    restante = importe
    recibos = (
        db.query(SalesReceipt)
        .filter(SalesReceipt.customer_id == customer_id, SalesReceipt.status == "emitido")
        .order_by(SalesReceipt.id.asc())
        .all()
    )
    for recibo in recibos:
        if restante <= 0:
            break
        pendiente = _pendiente_de_recibo(db, recibo)
        if pendiente <= 0:
            continue
        aplicar = min(pendiente, restante)
        db.add(PaymentApplication(payment_id=abono.id, receipt_id=recibo.id, amount=aplicar))
        restante -= aplicar

    cliente.saldo_pendiente = _dec(cliente.saldo_pendiente) - importe
    db.commit()
    db.refresh(abono)
    return abono


def _pendiente_de_recibo(db: Session, recibo: SalesReceipt) -> Decimal:
    """Crédito del recibo menos lo ya aplicado por abonos."""
    credito = db.query(SalesReceiptPayment).filter(
        SalesReceiptPayment.receipt_id == recibo.id,
        SalesReceiptPayment.tipo == "credito",
    ).first()
    credito_importe = _dec(credito.amount) if credito else CERO
    aplicado = sum(
        (_dec(a.amount) for a in db.query(PaymentApplication).filter(
            PaymentApplication.receipt_id == recibo.id).all()),
        CERO,
    )
    return credito_importe - aplicado


def saldo_cliente(db: Session, customer_id: int) -> dict:
    """
    Saldo pendiente del cliente y recibos emitidos con crédito y pendiente (RF-075).

    Raises:
        HTTPException: 404 si el cliente no existe.
    """
    cliente = db.query(Cliente).filter(Cliente.id == customer_id).first()
    if cliente is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cliente no encontrado")

    recibos = (
        db.query(SalesReceipt)
        .filter(SalesReceipt.customer_id == customer_id, SalesReceipt.status == "emitido")
        .order_by(SalesReceipt.id.asc())
        .all()
    )
    detalle = []
    for recibo in recibos:
        credito = db.query(SalesReceiptPayment).filter(
            SalesReceiptPayment.receipt_id == recibo.id,
            SalesReceiptPayment.tipo == "credito",
        ).first()
        if credito is None:
            continue
        pendiente = _pendiente_de_recibo(db, recibo)
        if pendiente > 0:
            detalle.append({
                "receipt_id": recibo.id,
                "numero": recibo.numero,
                "credito": _dec(credito.amount),
                "pendiente": pendiente,
            })

    return {
        "customer_id": customer_id,
        "saldo_pendiente": _dec(cliente.saldo_pendiente),
        "recibos": detalle,
    }


def abonado_al_recibo(db: Session, receipt_id: int) -> Decimal:
    """Suma de lo ya aplicado por abonos al recibo (payment_applications, RF-077)."""
    return sum(
        (_dec(a.amount) for a in db.query(PaymentApplication).filter(
            PaymentApplication.receipt_id == receipt_id).all()),
        CERO,
    )


def credito_del_recibo(db: Session, receipt_id: int) -> Decimal:
    """Importe a crédito del recibo (cobro tipo credito)."""
    credito = db.query(SalesReceiptPayment).filter(
        SalesReceiptPayment.receipt_id == receipt_id,
        SalesReceiptPayment.tipo == "credito",
    ).first()
    return _dec(credito.amount) if credito else CERO


def registrar_devolucion(db: Session, recibo: SalesReceipt, user_id: int, motivo: Optional[str] = None) -> Decimal:
    """
    Al anular un recibo (RF-077, D-12, D-13, D-14), devuelve en efectivo lo abonado
    al recibo y reduce el saldo solo en lo que seguía pendiente del recibo.
    Todo sin commit: lo confirma la transacción de anulación.

    Returns:
        Importe devuelto en efectivo (0 si no hubo abonos).
    """
    from backend.app.services.cash import registrar_movimiento_caja

    abonado = abonado_al_recibo(db, recibo.id)
    credito = credito_del_recibo(db, recibo.id)
    pendiente = max(credito - abonado, CERO)

    cliente = db.query(Cliente).filter(Cliente.id == recibo.customer_id).one()

    if abonado > 0:
        devolucion = CustomerRefund(
            customer_id=recibo.customer_id,
            receipt_id=recibo.id,
            amount=abonado,
            user_id=user_id,
            motivo=motivo,
        )
        db.add(devolucion)
        db.flush()
        registrar_movimiento_caja(db, "salida", abonado, "devolucion", devolucion.id, user_id)

    if pendiente > 0:
        nuevo = _dec(cliente.saldo_pendiente) - pendiente
        cliente.saldo_pendiente = nuevo if nuevo > 0 else CERO

    return abonado
