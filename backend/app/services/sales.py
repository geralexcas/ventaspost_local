"""
Servicio de recibos de venta.
Spec 007, RF-072, RF-073, D-8, D-9, D-10. Constitución 5 y 8.

Fase 3: cálculo de totales, validación, numeración y búsqueda de artículos.
Stock, cobros y seriales se añaden en fases posteriores.
"""

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import func, or_, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.models import (
    Article, Cliente, CompanySetting, InventoryMovement, SalesReceipt, SalesReceiptLine,
    SalesReceiptPayment, SerialNumber, User,
)
from backend.app.services.barcodes import BarcodeService
from backend.app.services.inventory import InventoryService
from backend.app.services import cash_shifts
from backend.app.services.customer_balance import registrar_devolucion, sumar_saldo, validar_credito
from backend.app.services.tax import obtener_tasa_iva


CENT = Decimal("0.01")
CLAVE_ULTIMO_NUMERO = "ultimo_numero_recibo"


def _redondear(valor: Decimal) -> Decimal:
    return valor.quantize(CENT, rounding=ROUND_HALF_UP)


def calcular_totales(lineas: list, descuento: Decimal, tasa: Decimal) -> dict:
    """
    Calcula los totales de un recibo (RF-072, D-8, D-10). Todo en Decimal.

    Cada línea debe traer `importe_bruto` (Decimal) y `taxable` (bool).
    El descuento se reparte proporcionalmente al importe bruto de cada línea;
    los céntimos sobrantes van a la última línea. El IVA se calcula una sola vez
    sobre la base gravada ya descontada.

    Args:
        lineas: Lista de dicts con importe_bruto y taxable.
        descuento: Descuento del recibo, >= 0 y <= subtotal bruto.
        tasa: Tasa de IVA vigente.

    Returns:
        Dict con subtotal_bruto, descuento, base_gravada, subtotal_exento, iva, total
        y lineas (cada una con parte_descuento).

    Raises:
        HTTPException: 422 si el descuento es negativo o mayor que el subtotal.
    """
    subtotal_bruto = sum((Decimal(l["importe_bruto"]) for l in lineas), Decimal("0.00"))
    descuento = Decimal(descuento)

    if not descuento.is_finite() or descuento != _redondear(descuento):
        raise HTTPException(422, "El descuento admite hasta dos decimales")
    if descuento < 0 or descuento > subtotal_bruto:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="El descuento debe estar entre 0 y el subtotal bruto")

    partes = []
    acumulado = Decimal("0.00")
    for i, linea in enumerate(lineas):
        bruto = Decimal(linea["importe_bruto"])
        if i == len(lineas) - 1:
            parte = descuento - acumulado
        elif subtotal_bruto == 0:
            parte = Decimal("0.00")
        else:
            parte = _redondear(descuento * bruto / subtotal_bruto)
        acumulado += parte
        partes.append(parte)

    # Keep the last-line residual whenever it fits within that line.
    carry = Decimal("0.00")
    for index in reversed(range(len(partes))):
        proposed = partes[index] + carry
        gross = Decimal(lineas[index]["importe_bruto"])
        partes[index] = min(gross, max(Decimal("0.00"), proposed))
        carry = proposed - partes[index]
        if not carry:
            break

    base_gravada = Decimal("0.00")
    subtotal_exento = Decimal("0.00")
    lineas_salida = []
    for linea, parte in zip(lineas, partes):
        neto = Decimal(linea["importe_bruto"]) - parte
        if linea["taxable"]:
            base_gravada += neto
        else:
            subtotal_exento += neto
        lineas_salida.append({**linea, "parte_descuento": parte, "importe_neto": neto})

    iva = _redondear(base_gravada * Decimal(tasa))
    total = base_gravada + subtotal_exento + iva

    return {
        "subtotal_bruto": subtotal_bruto,
        "descuento": descuento,
        "base_gravada": base_gravada,
        "subtotal_exento": subtotal_exento,
        "iva": iva,
        "total": total,
        "lineas": lineas_salida,
    }


def siguiente_numero_recibo(db: Session) -> str:
    """
    Devuelve el número del próximo recibo sin consumirlo (formato R-000001).
    Llamar dentro de la transacción de creación (R-3).
    """
    fila = db.query(CompanySetting).filter(CompanySetting.clave == CLAVE_ULTIMO_NUMERO).first()
    ultimo = int(fila.valor) if fila else 0
    return f"R-{ultimo + 1:06d}"


def _asegurar_contador_recibo(db: Session) -> None:
    """
    Crea el contador de recibos si no existe. INSERT OR IGNORE hace que dos ventas
    concurrentes que lo crean a la vez no fallen por la clave duplicada (R-3).
    """
    db.execute(
        text("INSERT OR IGNORE INTO company_settings (clave, valor) VALUES (:clave, '0')"),
        {"clave": CLAVE_ULTIMO_NUMERO},
    )


def _consumir_numero_recibo(db: Session) -> str:
    """
    Asigna el número y avanza el contador dentro de la transacción (R-3, D-9).
    El avance es un UPDATE atómico: SQLite serializa las escrituras, así que dos ventas
    no pueden obtener el mismo número. Un fallo posterior hace rollback del contador.
    """
    _asegurar_contador_recibo(db)
    db.execute(
        text(
            "UPDATE company_settings "
            "SET valor = CAST(CAST(valor AS INTEGER) + 1 AS TEXT) "
            "WHERE clave = :clave"
        ),
        {"clave": CLAVE_ULTIMO_NUMERO},
    )
    fila = db.query(CompanySetting).filter(CompanySetting.clave == CLAVE_ULTIMO_NUMERO).one()
    db.refresh(fila)
    ultimo = int(fila.valor)
    return f"R-{ultimo:06d}"


def _parsear_decimal(valor, campo: str) -> Decimal:
    try:
        value = Decimal(str(valor))
        if not value.is_finite():
            raise ValueError
        return value
    except (InvalidOperation, ValueError, TypeError):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail=f"{campo} debe ser un número válido")


def _validar_linea(db: Session, linea: dict) -> tuple:
    """Valida una línea y devuelve (articulo, cantidad)."""
    articulo = db.query(Article).filter(Article.id == linea.get("article_id")).first()
    if articulo is None:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="El artículo de la línea no existe")
    if not articulo.active:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="El artículo está inactivo y no puede venderse")

    cantidad = _parsear_decimal(linea.get("quantity"), "La cantidad")
    if cantidad != cantidad.quantize(Decimal("0.001")):
        raise HTTPException(422, "La cantidad admite hasta tres decimales")
    if cantidad <= 0:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="La cantidad debe ser mayor que cero")

    if articulo.serial_tracked and cantidad != cantidad.to_integral_value():
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="Un artículo rastreable exige cantidad entera")

    return articulo, cantidad


def _validar_seriales(db: Session, articulo: Article, cantidad: Decimal, seriales) -> list:
    """
    Valida los seriales de una línea rastreable (RF-076, D-6).
    La cantidad debe coincidir con el número de seriales (422) y cada serial debe
    existir para ese artículo y estar `in_stock` (409).
    Devuelve las filas SerialNumber a marcar como sold. No modifica nada.
    """
    if not articulo.serial_tracked:
        if seriales:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                                detail="El artículo no es rastreable por serial")
        return []

    seriales = list(seriales or [])
    if len(seriales) != len(set(seriales)):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="Hay seriales repetidos en la línea")
    if len(seriales) != int(cantidad):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="El número de seriales debe coincidir con la cantidad")

    filas = []
    for valor in seriales:
        fila = db.query(SerialNumber).filter(
            SerialNumber.article_id == articulo.id,
            SerialNumber.serial == valor,
            SerialNumber.status == "in_stock",
        ).first()
        if fila is None or fila.status != "in_stock":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                                detail=f"El serial {valor} no está disponible para la venta")
        filas.append(fila)
    return filas


def _descontar_stock(db: Session, articulo: Article, cantidad: Decimal, recibo: SalesReceipt,
                     user_id: int, filas_serial: list) -> None:
    """
    Descuenta stock vía InventoryService (D-5, R-2) y marca los seriales como sold (D-6),
    guardando el recibo que los vendió. Se ejecuta dentro de la transacción del recibo.
    """
    InventoryService.registrar_salida(
        db, articulo.id, cantidad, user_id=user_id, reference=f"Recibo {recibo.numero}",
    )
    for fila in filas_serial:
        updated = db.query(SerialNumber).filter(
            SerialNumber.id == fila.id, SerialNumber.status == "in_stock"
        ).update({"status": "sold", "sold_receipt_id": recibo.id})
        if updated != 1:
            raise HTTPException(409, "El serial ya no está disponible")


def _validar_pagos(pagos: Optional[list], total: Decimal) -> list:
    """
    Valida los cobros inmediatos (efectivo y plástico) y calcula el crédito (RF-074).
    Devuelve la lista de cobros a persistir: los inmediatos y el crédito como resto.
    """
    inmediatos = []
    for pago in pagos or []:
        tipo = pago.get("tipo")
        if tipo not in ("efectivo", "plastico"):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                                detail="El cobro debe ser efectivo o plastico")
        importe = _parsear_decimal(pago.get("amount"), "El cobro")
        if importe <= 0:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                                detail="Los cobros deben ser mayores que cero")
        inmediatos.append({"tipo": tipo, "amount": importe})

    suma_inmediata = sum((p["amount"] for p in inmediatos), Decimal("0.00"))
    if suma_inmediata > total:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="Efectivo y plástico no pueden superar el total del recibo")

    credito = total - suma_inmediata
    cobros = list(inmediatos)
    if credito > 0:
        cobros.append({"tipo": "credito", "amount": credito})
    return cobros


def crear_recibo(db: Session, customer_id: Optional[int], user_id: int,
                 lineas: list, descuento="0.00", pagos: Optional[list] = None) -> SalesReceipt:
    """
    Crea un recibo emitido con sus líneas y totales (RF-072).
    Valida cabecera y líneas, calcula totales con la tasa vigente y asigna el número
    dentro de la misma transacción. Un fallo deja la base sin cambios (sin número consumido).

    Args:
        db: Sesión de base de datos.
        customer_id: Cliente del recibo (obligatorio, D-3).
        user_id: Usuario vendedor que emite el recibo.
        lineas: Lista de dicts con article_id, quantity y unit_price (opcional, se ignora).
        descuento: Descuento del recibo como cadena o Decimal.

    Returns:
        El recibo creado.

    Raises:
        HTTPException: 422 ante cualquier error de validación.
    """
    cash_shifts.require_open(db, user_id)
    if customer_id is None:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="El recibo requiere un cliente")
    cliente = db.query(Cliente).filter(Cliente.id == customer_id).first()
    if cliente is None:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="El cliente no existe")

    if not lineas:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="El recibo debe tener al menos una línea")

    descuento_dec = _parsear_decimal(descuento, "El descuento")
    if descuento_dec < 0:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="El descuento no puede ser negativo")

    seen_serial_ids = set()
    preparadas = []
    for linea in lineas:
        articulo, cantidad = _validar_linea(db, linea)
        precio = Decimal(articulo.price)
        bruto = _redondear(cantidad * precio)
        filas_serial = _validar_seriales(db, articulo, cantidad, linea.get("serials"))
        for row in filas_serial:
            if row.id in seen_serial_ids:
                raise HTTPException(422, "Hay seriales repetidos entre líneas del recibo")
            seen_serial_ids.add(row.id)
        preparadas.append({
            "articulo": articulo,
            "cantidad": cantidad,
            "precio": precio,
            "importe_bruto": bruto,
            "taxable": bool(articulo.taxable),
            "filas_serial": filas_serial,
        })

    tasa = obtener_tasa_iva(db)
    totales = calcular_totales(preparadas, descuento_dec, tasa)

    cobros = _validar_pagos(pagos, totales["total"])
    importe_credito = sum((c["amount"] for c in cobros if c["tipo"] == "credito"), Decimal("0.00"))
    validar_credito(cliente, importe_credito)

    try:
        numero = _consumir_numero_recibo(db)
        if not cobros:
            cash_shifts.lock(db, user_id)
        recibo = SalesReceipt(
            numero=numero,
            customer_id=customer_id,
            user_id=user_id,
            status="emitido",
            subtotal_bruto=totales["subtotal_bruto"],
            descuento=totales["descuento"],
            base_gravada=totales["base_gravada"],
            subtotal_exento=totales["subtotal_exento"],
            iva=totales["iva"],
            total=totales["total"],
        )
        db.add(recibo)
        db.flush()

        for cobro in cobros:
            cash_shifts.post(db, user_id, "sale", cobro["tipo"],
                             cash_shifts.cents(cobro["amount"]), recibo.id)
            db.add(SalesReceiptPayment(
                receipt_id=recibo.id,
                tipo=cobro["tipo"],
                amount=cobro["amount"],
            ))
        if importe_credito > 0:
            sumar_saldo(db, cliente, importe_credito)

        for linea_calc, linea_tot in zip(preparadas, totales["lineas"]):
            neto = linea_tot["importe_neto"]
            iva_linea = _redondear(neto * tasa) if linea_calc["taxable"] else Decimal("0.00")
            db.add(SalesReceiptLine(
                receipt_id=recibo.id,
                article_id=linea_calc["articulo"].id,
                quantity=linea_calc["cantidad"],
                unit_price=linea_calc["precio"],
                taxable=linea_calc["taxable"],
                tax_rate=tasa,
                importe_bruto=linea_calc["importe_bruto"],
                parte_descuento=linea_tot["parte_descuento"],
                iva=iva_linea,
                line_total=neto + iva_linea,
            ))
            _descontar_stock(db, linea_calc["articulo"], linea_calc["cantidad"], recibo,
                             user_id, linea_calc["filas_serial"])

        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                            detail="La venta entró en conflicto con otra operación; intente de nuevo")
    except Exception:
        db.rollback()
        raise

    db.refresh(recibo)
    return recibo


def buscar_articulo_para_venta(db: Session, termino: str) -> Article:
    """
    Busca un artículo para añadirlo a un recibo (RF-073).
    EAN-13 válido reutiliza BarcodeService; si no, busca por código o nombre.

    Raises:
        HTTPException: 404 si no existe.
    """
    termino = (termino or "").strip()
    if len(termino) == 13 and termino.isdigit():
        return BarcodeService.buscar_por_barras(db, termino)

    articulo = db.query(Article).filter(
        or_(Article.code == termino, Article.name.ilike(f"%{termino}%"))
    ).order_by(Article.id).first()
    if articulo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail=f"No existe un artículo con código o nombre '{termino}'")
    return articulo


def _registrar_devolucion(db: Session, recibo: SalesReceipt, user_id: int) -> None:
    """Devolución en efectivo de lo abonado y reducción de saldo (RF-077). Sin commit."""
    refund = registrar_devolucion(db, recibo, user_id)
    cash_shifts.reverse_sale(db, recibo.id, user_id, refund)


def _reponer_stock(db: Session, recibo: SalesReceipt, user_id: int) -> None:
    """
    Repone el stock de cada línea con movimiento `entrada` (RF-077) y devuelve los
    seriales vendidos a in_stock. No usa las validaciones de venta: se puede anular
    aunque el artículo esté inactivo. Sin commit.
    """
    lineas = db.query(SalesReceiptLine).filter(SalesReceiptLine.receipt_id == recibo.id).all()
    for linea in lineas:
        articulo = db.query(Article).filter(Article.id == linea.article_id).one()
        cantidad = Decimal(str(linea.quantity))
        anterior = Decimal(str(articulo.stock))
        db.execute(
            Article.__table__.update()
            .where(Article.__table__.c.id == articulo.id)
            .values(stock=func.round(Article.__table__.c.stock + cantidad, 3))
        )
        db.add(InventoryMovement(
            article_id=articulo.id,
            type="entrada",
            quantity=cantidad,
            unit_cost=Decimal(str(articulo.cost)),
            previous_stock=anterior,
            new_stock=anterior + cantidad,
            user_id=user_id,
            date=datetime.now(timezone.utc),
            reference=f"Anulación recibo {recibo.numero}",
        ))
        db.flush()
        db.refresh(articulo)

    seriales = db.query(SerialNumber).filter(SerialNumber.sold_receipt_id == recibo.id).all()
    for serial in seriales:
        serial.status = "in_stock"
        serial.sold_receipt_id = None


def anular_recibo(db: Session, recibo_id: int, user_id: int) -> SalesReceipt:
    """
    Anula un recibo emitido en una sola transacción (RF-077, D-7, D-9, D-12):
    repone stock, devuelve seriales, devuelve lo abonado en efectivo y reduce el saldo.
    Admin y vendedor pueden anular (el control de rol va en la ruta).

    Raises:
        HTTPException: 404 si el recibo no existe; 409 si ya estaba anulado.
    """
    recibo = db.query(SalesReceipt).filter(SalesReceipt.id == recibo_id).first()
    if recibo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recibo no encontrado")
    if recibo.status != "emitido":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="El recibo ya está anulado")

    try:
        cash_shifts.lock(db, user_id)
        changed = db.query(SalesReceipt).filter_by(id=recibo_id, status="emitido").update(
            {"status": "anulado"}
        )
        if not changed:
            raise HTTPException(409, "El recibo ya está anulado")
        _reponer_stock(db, recibo, user_id)
        _registrar_devolucion(db, recibo, user_id)
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(recibo)
    return recibo
