"""
Router de ventas: recibos, anulación, abonos y saldo de clientes.
Spec 007, RF-072, RF-075, RF-077, RF-078, RF-079.
Permisos: admin y vendedor pueden vender, anular, abonar y consultar.
"""
from decimal import Decimal, InvalidOperation
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from backend.app.db import get_db
from backend.app.models import Article, Cliente, SalesReceipt, SalesReceiptLine, SalesReceiptPayment, User
from backend.app.routes.auth import get_usuario_actual
from backend.app.schemas.sales import (
    BalanceOut, BalanceReceiptOut, PaymentOutResponse, PaymentRequest,
    SaleCreate, SaleListOut, SaleOut, SaleLineOut, PaymentOut,
)
from backend.app.services.customer_balance import registrar_abono, saldo_cliente
from backend.app.services.sales import anular_recibo, crear_recibo


router = APIRouter(prefix="/api/v1", tags=["sales"])


def _texto_decimal(valor) -> str:
    if valor is None:
        return "0.00"
    return f"{Decimal(str(valor)):.2f}"


def _recibo_a_salida(db: Session, recibo: SalesReceipt) -> SaleOut:
    lineas = db.query(SalesReceiptLine).filter(SalesReceiptLine.receipt_id == recibo.id).order_by(
        SalesReceiptLine.id).all()
    cobros = db.query(SalesReceiptPayment).filter(SalesReceiptPayment.receipt_id == recibo.id).order_by(
        SalesReceiptPayment.id).all()
    return SaleOut(
        id=recibo.id,
        number=recibo.numero,
        status=recibo.status,
        customer_id=recibo.customer_id,
        user_id=recibo.user_id,
        date=recibo.fecha.isoformat() if recibo.fecha else None,
        subtotal_gross=_texto_decimal(recibo.subtotal_bruto),
        discount=_texto_decimal(recibo.descuento),
        taxable_base=_texto_decimal(recibo.base_gravada),
        exempt_subtotal=_texto_decimal(recibo.subtotal_exento),
        tax=_texto_decimal(recibo.iva),
        total=_texto_decimal(recibo.total),
        lines=[
            SaleLineOut(
                article_id=l.article_id,
                quantity=str(Decimal(str(l.quantity))),
                unit_price=_texto_decimal(l.unit_price),
                taxable=bool(l.taxable),
                tax_rate=str(Decimal(str(l.tax_rate))),
                gross_amount=_texto_decimal(l.importe_bruto),
                discount_share=_texto_decimal(l.parte_descuento),
                tax=_texto_decimal(l.iva),
                line_total=_texto_decimal(l.line_total),
            )
            for l in lineas
        ],
        payments=[PaymentOut(type=c.tipo, amount=_texto_decimal(c.amount)) for c in cobros],
    )


def _decimal_o_422(valor: str, campo: str) -> Decimal:
    try:
        return Decimal(valor)
    except (InvalidOperation, TypeError):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail=f"{campo} debe ser un número válido")


@router.post("/sales", response_model=SaleOut, status_code=status.HTTP_201_CREATED)
def crear_venta(
    datos: SaleCreate,
    usuario: User = Depends(get_usuario_actual),
    db: Session = Depends(get_db),
):
    """Emite un recibo de venta (RF-072). Admin y vendedor."""
    lineas = [
        {"article_id": l.article_id, "quantity": l.quantity, "serials": l.serials}
        for l in datos.lines
    ]
    pagos = [{"tipo": p.type, "amount": p.amount} for p in datos.payments]
    recibo = crear_recibo(
        db,
        customer_id=datos.customer_id,
        user_id=usuario.id,
        lineas=lineas,
        descuento=datos.discount,
        pagos=pagos,
    )
    return _recibo_a_salida(db, recibo)


@router.get("/sales", response_model=SaleListOut)
def listar_ventas(
    date_from: Optional[str] = Query(None, description="Fecha inicial YYYY-MM-DD"),
    date_to: Optional[str] = Query(None, description="Fecha final YYYY-MM-DD"),
    customer_id: Optional[int] = Query(None),
    status_filtro: Optional[str] = Query(None, alias="status"),
    usuario: User = Depends(get_usuario_actual),
    db: Session = Depends(get_db),
):
    """Lista recibos con filtros por fecha, cliente y estado (RF-079)."""
    if status_filtro is not None and status_filtro not in ("emitido", "anulado"):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="El estado debe ser emitido o anulado")
    consulta = db.query(SalesReceipt)
    if customer_id is not None:
        consulta = consulta.filter(SalesReceipt.customer_id == customer_id)
    if status_filtro is not None:
        consulta = consulta.filter(SalesReceipt.status == status_filtro)
    if date_from is not None:
        consulta = consulta.filter(SalesReceipt.fecha >= date_from)
    if date_to is not None:
        consulta = consulta.filter(SalesReceipt.fecha <= date_to + " 23:59:59")
    recibos = consulta.order_by(SalesReceipt.id.asc()).all()
    return SaleListOut(sales=[_recibo_a_salida(db, r) for r in recibos])


@router.get("/sales/{sale_id}", response_model=SaleOut)
def obtener_venta(
    sale_id: int,
    usuario: User = Depends(get_usuario_actual),
    db: Session = Depends(get_db),
):
    """Devuelve un recibo con sus líneas y cobros (RF-079)."""
    recibo = db.query(SalesReceipt).filter(SalesReceipt.id == sale_id).first()
    if recibo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recibo no encontrado")
    return _recibo_a_salida(db, recibo)


@router.post("/sales/{sale_id}/cancel", response_model=SaleOut)
def cancelar_venta(
    sale_id: int,
    usuario: User = Depends(get_usuario_actual),
    db: Session = Depends(get_db),
):
    """Anula un recibo con reversión completa (RF-077). Admin y vendedor (D-7)."""
    recibo = anular_recibo(db, sale_id, usuario.id)
    return _recibo_a_salida(db, recibo)


@router.post("/clientes/{customer_id}/abonos", response_model=PaymentOutResponse,
             status_code=status.HTTP_201_CREATED)
def registrar_abono_cliente(
    customer_id: int,
    datos: PaymentRequest,
    usuario: User = Depends(get_usuario_actual),
    db: Session = Depends(get_db),
):
    """Registra un abono al saldo global del cliente (RF-075). Admin y vendedor."""
    importe = _decimal_o_422(datos.amount, "El abono")
    abono = registrar_abono(db, customer_id, importe, datos.method, usuario.id)
    return PaymentOutResponse(
        id=abono.id,
        customer_id=abono.customer_id,
        amount=_texto_decimal(abono.amount),
        method=abono.forma,
        date=abono.fecha.isoformat() if abono.fecha else None,
    )


@router.get("/clientes/{customer_id}/saldo", response_model=BalanceOut)
def consultar_saldo_cliente(
    customer_id: int,
    usuario: User = Depends(get_usuario_actual),
    db: Session = Depends(get_db),
):
    """Saldo pendiente del cliente y recibos con crédito pendiente (RF-075)."""
    resumen = saldo_cliente(db, customer_id)
    return BalanceOut(
        customer_id=resumen["customer_id"],
        balance=_texto_decimal(resumen["saldo_pendiente"]),
        receipts=[
            BalanceReceiptOut(
                receipt_id=r["receipt_id"],
                number=r["numero"],
                credit=_texto_decimal(r["credito"]),
                pending=_texto_decimal(r["pendiente"]),
            )
            for r in resumen["recibos"]
        ],
    )
