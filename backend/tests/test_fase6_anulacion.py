"""
Tests de la Spec 007, Fase 6: anulación de recibos, devoluciones y caja mínima.
RF-071, RF-073, RF-077, RF-078. D-7, D-9, D-12, D-13, D-14, R-5, R-7.
"""

from decimal import Decimal

import pytest
from backend.app.services.cash_shifts import start
from fastapi import HTTPException

from backend.app.models import (
    Article, CashMovement, Cliente, CustomerPayment, CustomerRefund, InventoryMovement,
    PaymentApplication, Role, SalesReceipt, SalesReceiptLine, SalesReceiptPayment,
    SerialNumber, User,
)
from backend.app.services.sales import crear_recibo, anular_recibo
from backend.app.services.customer_balance import registrar_abono


def _articulo(db, codigo, precio="100.00", stock="50.000", rastreable=False, taxable=True, activo=True):
    art = Article(
        code=codigo, name=f"Art {codigo}", active=activo, taxable=taxable,
        cost=Decimal("1.00"), price=Decimal(precio), stock=Decimal(stock),
        minimum_stock=Decimal("0.000"), unit_of_measure="pza", serial_tracked=rastreable,
    )
    db.add(art)
    db.flush()
    return art


def _cliente(db, nombre, limite="100000.00"):
    cli = Cliente(nombre=nombre, limite_credito=Decimal(limite), saldo_pendiente=Decimal("0.00"))
    db.add(cli)
    db.flush()
    return cli


def _usuario(db, correo, rol_nombre):
    rol = db.query(Role).filter(Role.nombre == rol_nombre).first()
    if rol is None:
        rol = Role(nombre=rol_nombre, descripcion=rol_nombre)
        db.add(rol)
        db.flush()
    u = User(correo=correo, hash_clave="x", rol_id=rol.id, activo=True)
    db.add(u)
    db.flush()
    return u


def _linea(art, cantidad="1", seriales=None):
    linea = {"article_id": art.id, "quantity": cantidad, "unit_price": None}
    if seriales is not None:
        linea["serials"] = seriales
    return linea


def _saldo(db, cli):
    db.refresh(cli)
    return Decimal(str(cli.saldo_pendiente))


def _stock(db, art):
    db.refresh(art)
    return Decimal(str(art.stock))


@pytest.fixture
def base(sesion_aislada):
    """Base aislada con un vendedor, un admin y un cliente con crédito."""
    db = sesion_aislada
    vendedor = _usuario(db, "v@test.com", "vendedor")
    admin = _usuario(db, "a@test.com", "admin")
    start(db, vendedor.id, "0")
    start(db, admin.id, "0")
    cli = _cliente(db, "Cliente Anula")
    db.commit()
    return {"db": db, "vendedor": vendedor, "admin": admin, "cliente": cli}


@pytest.fixture
def sesion_aislada(tmp_path):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from backend.app.db import Base

    motor = create_engine(f"sqlite:///{tmp_path / 'anulacion.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=motor)
    db = sessionmaker(bind=motor)()
    yield db
    db.close()
    motor.dispose()


def _emitir_a_credito(base, art, cantidad="1"):
    return crear_recibo(base["db"], customer_id=base["cliente"].id, user_id=base["vendedor"].id,
                        lineas=[_linea(art, cantidad)], descuento="0.00", pagos=None)


# --- T32: anular repone stock, seriales a in_stock, reduce saldo, no dos veces ---

def test_anular_repone_stock_con_movimiento_entrada(base):
    db = base["db"]
    art = _articulo(db, "AN-1", stock="50.000")
    db.commit()
    recibo = _emitir_a_credito(base, art, cantidad="3")
    assert _stock(db, art) == Decimal("47.000")

    anular_recibo(db, recibo.id, base["vendedor"].id)

    assert _stock(db, art) == Decimal("50.000")
    entrada = db.query(InventoryMovement).filter(
        InventoryMovement.article_id == art.id, InventoryMovement.type == "entrada"
    ).one()
    assert Decimal(str(entrada.quantity)) == Decimal("3.000")


def test_anular_repone_la_cantidad_de_cada_linea(base):
    db = base["db"]
    a1 = _articulo(db, "AN-2", stock="20.000")
    a2 = _articulo(db, "AN-3", stock="20.000")
    db.commit()
    recibo = crear_recibo(db, customer_id=base["cliente"].id, user_id=base["vendedor"].id,
                          lineas=[_linea(a1, "2"), _linea(a2, "5")], descuento="0.00", pagos=None)
    anular_recibo(db, recibo.id, base["vendedor"].id)
    assert _stock(db, a1) == Decimal("20.000")
    assert _stock(db, a2) == Decimal("20.000")


def test_anular_devuelve_seriales_a_in_stock(base):
    db = base["db"]
    art = _articulo(db, "AN-4", stock="2.000", rastreable=True)
    db.add_all([SerialNumber(article_id=art.id, serial="SN-A1", status="in_stock"),
                SerialNumber(article_id=art.id, serial="SN-A2", status="in_stock")])
    db.commit()
    recibo = crear_recibo(db, customer_id=base["cliente"].id, user_id=base["vendedor"].id,
                          lineas=[_linea(art, "2", seriales=["SN-A1", "SN-A2"])],
                          descuento="0.00", pagos=None)
    assert db.query(SerialNumber).filter(SerialNumber.status == "sold").count() == 2

    anular_recibo(db, recibo.id, base["vendedor"].id)

    estados = {s.serial: s.status for s in db.query(SerialNumber).all()}
    assert estados == {"SN-A1": "in_stock", "SN-A2": "in_stock"}


def test_anular_reduce_el_saldo_del_credito(base):
    db = base["db"]
    art = _articulo(db, "AN-5", precio="100.00")
    db.commit()
    recibo = _emitir_a_credito(base, art)  # crédito 119.00
    assert _saldo(db, base["cliente"]) == Decimal("119.00")

    anular_recibo(db, recibo.id, base["vendedor"].id)

    assert _saldo(db, base["cliente"]) == Decimal("0.00")


def test_anular_marca_el_recibo_y_conserva_el_numero(base):
    db = base["db"]
    art = _articulo(db, "AN-6")
    db.commit()
    recibo = _emitir_a_credito(base, art)
    numero = recibo.numero
    anular_recibo(db, recibo.id, base["vendedor"].id)
    db.refresh(recibo)
    assert recibo.status == "anulado"
    assert recibo.numero == numero


def test_no_se_puede_anular_dos_veces(base):
    db = base["db"]
    art = _articulo(db, "AN-7", stock="50.000")
    db.commit()
    recibo = _emitir_a_credito(base, art)
    anular_recibo(db, recibo.id, base["vendedor"].id)
    with pytest.raises(HTTPException) as exc:
        anular_recibo(db, recibo.id, base["vendedor"].id)
    assert exc.value.status_code == 409
    assert _stock(db, art) == Decimal("50.000")


def test_anular_recibo_inexistente_devuelve_404(base):
    with pytest.raises(HTTPException) as exc:
        anular_recibo(base["db"], 9999, base["vendedor"].id)
    assert exc.value.status_code == 404


# --- T33: devolución en efectivo de lo abonado ---

def test_abonado_al_recibo_se_devuelve_en_efectivo(base):
    db = base["db"]
    art = _articulo(db, "DV-1", precio="100.00")
    db.commit()
    recibo = _emitir_a_credito(base, art)               # crédito 119.00
    registrar_abono(db, base["cliente"].id, Decimal("40.00"), "efectivo", base["vendedor"].id)

    anular_recibo(db, recibo.id, base["vendedor"].id)

    devoluciones = db.query(CustomerRefund).filter(CustomerRefund.receipt_id == recibo.id).all()
    assert len(devoluciones) == 1
    assert Decimal(str(devoluciones[0].amount)) == Decimal("40.00")
    assert devoluciones[0].customer_id == base["cliente"].id


def test_devolucion_genera_movimiento_de_caja_salida(base):
    db = base["db"]
    art = _articulo(db, "DV-2", precio="100.00")
    db.commit()
    recibo = _emitir_a_credito(base, art)
    registrar_abono(db, base["cliente"].id, Decimal("40.00"), "efectivo", base["vendedor"].id)

    anular_recibo(db, recibo.id, base["vendedor"].id)

    caja = db.query(CashMovement).filter(CashMovement.origen == "devolucion").one()
    assert caja.tipo == "salida"
    assert Decimal(str(caja.amount)) == Decimal("40.00")


def test_saldo_baja_solo_en_lo_pendiente_del_recibo(base):
    db = base["db"]
    art = _articulo(db, "DV-3", precio="100.00")  # crédito 119.00
    db.commit()
    recibo = _emitir_a_credito(base, art)
    registrar_abono(db, base["cliente"].id, Decimal("40.00"), "efectivo", base["vendedor"].id)
    assert _saldo(db, base["cliente"]) == Decimal("79.00")

    anular_recibo(db, recibo.id, base["vendedor"].id)

    # pendiente del recibo = 119.00 - 40.00 = 79.00 -> saldo 0
    assert _saldo(db, base["cliente"]) == Decimal("0.00")


def test_sin_abonos_no_hay_devolucion(base):
    db = base["db"]
    art = _articulo(db, "DV-4")
    db.commit()
    recibo = _emitir_a_credito(base, art)
    anular_recibo(db, recibo.id, base["vendedor"].id)
    assert db.query(CustomerRefund).count() == 0
    assert db.query(CashMovement).count() == 0


def test_saldo_nunca_queda_negativo_tras_anular(base):
    """Crédito 119.00, abono 100.00: saldo 19.00 antes. Anular devuelve 100.00 y deja saldo 0.00."""
    db = base["db"]
    art = _articulo(db, "DV-5", precio="100.00")
    db.commit()
    recibo = _emitir_a_credito(base, art)
    registrar_abono(db, base["cliente"].id, Decimal("100.00"), "efectivo", base["vendedor"].id)
    assert _saldo(db, base["cliente"]) == Decimal("19.00")

    anular_recibo(db, recibo.id, base["vendedor"].id)

    assert _saldo(db, base["cliente"]) == Decimal("0.00")
    devuelto = db.query(CustomerRefund).filter(CustomerRefund.receipt_id == recibo.id).one()
    assert Decimal(str(devuelto.amount)) == Decimal("100.00")


def test_devolucion_y_saldo_van_en_la_misma_transaccion(base, monkeypatch):
    """Si falla la devolución, no se repone stock ni se toca el saldo."""
    db = base["db"]
    art = _articulo(db, "DV-6", precio="100.00", stock="10.000")
    db.commit()
    recibo = _emitir_a_credito(base, art)
    registrar_abono(db, base["cliente"].id, Decimal("40.00"), "efectivo", base["vendedor"].id)
    saldo_antes = _saldo(db, base["cliente"])
    stock_antes = _stock(db, art)

    from backend.app.services import sales as sales_mod

    def fallo(*args, **kwargs):
        raise RuntimeError("fallo simulado en la devolución")

    monkeypatch.setattr(sales_mod, "_registrar_devolucion", fallo)
    with pytest.raises(RuntimeError):
        anular_recibo(db, recibo.id, base["vendedor"].id)
    db.rollback()

    db.refresh(recibo)
    assert recibo.status == "emitido"
    assert _saldo(db, base["cliente"]) == saldo_antes
    assert _stock(db, art) == stock_antes
    assert db.query(CustomerRefund).count() == 0


# --- T34: invariantes ---

def test_suma_de_aplicaciones_nunca_supera_el_credito(base):
    db = base["db"]
    art = _articulo(db, "IN-1", precio="100.00")
    db.commit()
    recibo = _emitir_a_credito(base, art)  # crédito 119.00
    registrar_abono(db, base["cliente"].id, Decimal("80.00"), "efectivo", base["vendedor"].id)
    registrar_abono(db, base["cliente"].id, Decimal("39.00"), "efectivo", base["vendedor"].id)
    aplicado = sum(
        (Decimal(str(a.amount)) for a in db.query(PaymentApplication).filter(
            PaymentApplication.receipt_id == recibo.id).all()),
        Decimal("0"),
    )
    credito = Decimal(str(db.query(SalesReceiptPayment).filter(
        SalesReceiptPayment.receipt_id == recibo.id,
        SalesReceiptPayment.tipo == "credito").one().amount))
    assert aplicado <= credito


# --- T35: admin y vendedor pueden anular ---

def test_vendedor_puede_anular(base):
    db = base["db"]
    art = _articulo(db, "PM-1")
    db.commit()
    recibo = _emitir_a_credito(base, art)
    anular_recibo(db, recibo.id, base["vendedor"].id)
    db.refresh(recibo)
    assert recibo.status == "anulado"


def test_admin_puede_anular(base):
    db = base["db"]
    art = _articulo(db, "PM-2")
    db.commit()
    recibo = _emitir_a_credito(base, art)
    anular_recibo(db, recibo.id, base["admin"].id)
    db.refresh(recibo)
    assert recibo.status == "anulado"


# --- T40: taxable no altera recibos emitidos ni sus anulaciones ---

def test_cambiar_taxable_no_altera_recibo_emitido(base):
    db = base["db"]
    art = _articulo(db, "TX-1", precio="100.00", taxable=True)
    db.commit()
    recibo = _emitir_a_credito(base, art)
    total = Decimal(str(recibo.total))
    art.taxable = False
    db.commit()
    db.refresh(recibo)
    linea = db.query(SalesReceiptLine).filter(SalesReceiptLine.receipt_id == recibo.id).one()
    assert linea.taxable is True
    assert Decimal(str(recibo.total)) == total


def test_cambiar_taxable_no_altera_la_anulacion(base):
    db = base["db"]
    art = _articulo(db, "TX-2", precio="100.00", taxable=True)
    db.commit()
    recibo = _emitir_a_credito(base, art)
    art.taxable = False
    db.commit()
    anular_recibo(db, recibo.id, base["vendedor"].id)
    assert _saldo(db, base["cliente"]) == Decimal("0.00")
    linea = db.query(SalesReceiptLine).filter(SalesReceiptLine.receipt_id == recibo.id).one()
    assert linea.taxable is True


# --- T38: conciliación de saldo ---

def test_conciliacion_saldo_igual_a_creditos_menos_abonos(base):
    db = base["db"]
    art = _articulo(db, "CN-1", precio="100.00")
    db.commit()
    _emitir_a_credito(base, art)  # 119.00
    _emitir_a_credito(base, art)  # 119.00
    registrar_abono(db, base["cliente"].id, Decimal("50.00"), "efectivo", base["vendedor"].id)
    creditos = sum(
        (Decimal(str(p.amount)) for p in db.query(SalesReceiptPayment).filter(
            SalesReceiptPayment.tipo == "credito").all()),
        Decimal("0"),
    )
    abonos = sum(
        (Decimal(str(p.amount)) for p in db.query(CustomerPayment).all()),
        Decimal("0"),
    )
    assert _saldo(db, base["cliente"]) == creditos - abonos


def test_conciliacion_tras_anular_acotada_a_cero(base):
    db = base["db"]
    art = _articulo(db, "CN-2", precio="100.00")
    db.commit()
    r1 = _emitir_a_credito(base, art)
    registrar_abono(db, base["cliente"].id, Decimal("30.00"), "efectivo", base["vendedor"].id)
    anular_recibo(db, r1.id, base["vendedor"].id)
    assert _saldo(db, base["cliente"]) >= Decimal("0.00")
    assert _saldo(db, base["cliente"]) == Decimal("0.00")


# --- T39: artículos y clientes con ventas ---

def test_articulo_con_ventas_no_se_puede_eliminar(base):
    from backend.app.services.articles import ArticleService
    db = base["db"]
    art = _articulo(db, "EL-1")
    db.commit()
    _emitir_a_credito(base, art)
    with pytest.raises(HTTPException) as exc:
        ArticleService.eliminar_articulo(db, art.id)
    assert exc.value.status_code == 409


def test_articulo_con_ventas_no_se_puede_inactivar(base):
    from backend.app.services.articles import ArticleService
    db = base["db"]
    art = _articulo(db, "EL-2")
    db.commit()
    _emitir_a_credito(base, art)
    with pytest.raises(HTTPException) as exc:
        ArticleService.actualizar_articulo(db, art.id, {"active": False})
    assert exc.value.status_code == 409
    db.refresh(art)
    assert art.active is True


def test_articulo_con_ventas_si_se_puede_editar(base):
    from backend.app.services.articles import ArticleService
    db = base["db"]
    art = _articulo(db, "EL-3")
    db.commit()
    _emitir_a_credito(base, art)
    actualizado = ArticleService.actualizar_articulo(db, art.id, {"name": "Nombre nuevo"})
    assert actualizado.name == "Nombre nuevo"


def test_cliente_con_recibos_no_se_puede_eliminar(base):
    from backend.app.services.clientes import eliminar_cliente
    db = base["db"]
    art = _articulo(db, "EL-4")
    db.commit()
    _emitir_a_credito(base, art)
    with pytest.raises(HTTPException) as exc:
        eliminar_cliente(db, base["cliente"].id)
    assert exc.value.status_code == 409


def test_cliente_con_saldo_no_se_puede_eliminar(base):
    from backend.app.services.clientes import eliminar_cliente
    db = base["db"]
    cli = _cliente(db, "Cliente con saldo")
    db.flush()
    cli.saldo_pendiente = Decimal("10.00")
    db.commit()
    with pytest.raises(HTTPException) as exc:
        eliminar_cliente(db, cli.id)
    assert exc.value.status_code == 409


def test_cliente_sin_ventas_ni_saldo_si_se_puede_eliminar(base):
    from backend.app.services.clientes import eliminar_cliente
    db = base["db"]
    cli = _cliente(db, "Cliente limpio")
    db.commit()
    eliminar_cliente(db, cli.id)
    assert db.query(Cliente).filter(Cliente.id == cli.id).first() is None


# --- Vínculo serial -> recibo (necesario para devolver seriales al anular) ---

def test_serial_vendido_queda_vinculado_al_recibo(base):
    db = base["db"]
    art = _articulo(db, "LK-1", stock="2.000", rastreable=True)
    db.add(SerialNumber(article_id=art.id, serial="SN-LK1", status="in_stock"))
    db.commit()
    recibo = crear_recibo(db, customer_id=base["cliente"].id, user_id=base["vendedor"].id,
                          lineas=[_linea(art, "1", seriales=["SN-LK1"])],
                          descuento="0.00", pagos=None)
    serial = db.query(SerialNumber).filter(SerialNumber.serial == "SN-LK1").one()
    assert serial.status == "sold"
    assert serial.sold_receipt_id == recibo.id


def test_anular_no_devuelve_seriales_de_otro_recibo(base):
    db = base["db"]
    art = _articulo(db, "LK-2", stock="5.000", rastreable=True)
    db.add_all([SerialNumber(article_id=art.id, serial="SN-LK2", status="in_stock"),
                SerialNumber(article_id=art.id, serial="SN-LK3", status="in_stock")])
    db.commit()
    r1 = crear_recibo(db, customer_id=base["cliente"].id, user_id=base["vendedor"].id,
                      lineas=[_linea(art, "1", seriales=["SN-LK2"])], descuento="0.00", pagos=None)
    crear_recibo(db, customer_id=base["cliente"].id, user_id=base["vendedor"].id,
                 lineas=[_linea(art, "1", seriales=["SN-LK3"])], descuento="0.00", pagos=None)
    anular_recibo(db, r1.id, base["vendedor"].id)
    estados = {s.serial: s.status for s in db.query(SerialNumber).all()}
    assert estados == {"SN-LK2": "in_stock", "SN-LK3": "sold"}

