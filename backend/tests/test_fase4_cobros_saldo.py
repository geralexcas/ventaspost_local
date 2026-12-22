"""
Tests de la Spec 007, Fase 4: cobros, límite de crédito, abonos y reparto FIFO.
RF-074, RF-075, D-4, D-11, R-5, R-8.
"""

from decimal import Decimal

import pytest
from backend.app.services.cash_shifts import start
from fastapi import HTTPException

from backend.app.models import (
    Article, Cliente, CustomerPayment, PaymentApplication, SalesReceipt,
    SalesReceiptPayment, User,
)
from backend.app.services.sales import crear_recibo
from backend.app.services.customer_balance import registrar_abono, saldo_cliente


def _articulo(db, codigo, precio):
    art = Article(
        code=codigo, name=f"Art {codigo}", active=True, taxable=True,
        cost=Decimal("1.00"), price=Decimal(precio), stock=Decimal("1000.000"),
        minimum_stock=Decimal("0.000"), unit_of_measure="pza",
    )
    db.add(art)
    db.flush()
    return art


def _cliente(db, nombre, limite="0.00"):
    cli = Cliente(nombre=nombre, limite_credito=Decimal(limite), saldo_pendiente=Decimal("0.00"))
    db.add(cli)
    db.flush()
    return cli


def _linea(art, cantidad="1"):
    return {"article_id": art.id, "quantity": cantidad, "unit_price": None}


@pytest.fixture
def vendedor(test_db, auth_tokens):
    start(test_db, auth_tokens["vendedor_id"], "0")
    test_db.commit()
    return test_db.query(User).filter(User.id == auth_tokens["vendedor_id"]).first()


def _recibo(db, cli, user, art, cantidad="1", pagos=None):
    return crear_recibo(db, customer_id=cli.id, user_id=user.id,
                        lineas=[_linea(art, cantidad)], descuento="0.00", pagos=pagos)


def _saldo(db, cli):
    db.refresh(cli)
    return Decimal(str(cli.saldo_pendiente))


# --- T20: cobros ---

def test_cobro_de_cero_devuelve_422(test_db, vendedor):
    cli = _cliente(test_db, "C-cero", limite="500.00")
    art = _articulo(test_db, "P-1", "100.00")
    test_db.commit()
    with pytest.raises(HTTPException) as exc:
        _recibo(test_db, cli, vendedor, art, pagos=[{"tipo": "efectivo", "amount": "0"}])
    assert exc.value.status_code == 422


def test_efectivo_mas_plastico_no_puede_superar_el_total(test_db, vendedor):
    cli = _cliente(test_db, "C-exceso", limite="500.00")
    art = _articulo(test_db, "P-2", "100.00")  # total 119.00 con IVA 19 %
    test_db.commit()
    with pytest.raises(HTTPException) as exc:
        _recibo(test_db, cli, vendedor, art, pagos=[
            {"tipo": "efectivo", "amount": "100.00"},
            {"tipo": "plastico", "amount": "30.00"},
        ])
    assert exc.value.status_code == 422


def test_credito_es_el_resto_del_total(test_db, vendedor):
    cli = _cliente(test_db, "C-resto", limite="500.00")
    art = _articulo(test_db, "P-3", "100.00")  # total 119.00
    test_db.commit()
    recibo = _recibo(test_db, cli, vendedor, art, pagos=[
        {"tipo": "efectivo", "amount": "50.00"},
        {"tipo": "plastico", "amount": "19.00"},
    ])
    credito = test_db.query(SalesReceiptPayment).filter(
        SalesReceiptPayment.receipt_id == recibo.id,
        SalesReceiptPayment.tipo == "credito",
    ).one()
    assert Decimal(str(credito.amount)) == Decimal("50.00")
    assert _saldo(test_db, cli) == Decimal("50.00")


def test_cobro_inmediato_no_genera_saldo(test_db, vendedor):
    cli = _cliente(test_db, "C-contado", limite="500.00")
    art = _articulo(test_db, "P-4", "100.00")
    test_db.commit()
    _recibo(test_db, cli, vendedor, art, pagos=[{"tipo": "efectivo", "amount": "119.00"}])
    assert _saldo(test_db, cli) == Decimal("0.00")


def test_recibo_sin_cobros_queda_100_por_ciento_a_credito(test_db, vendedor):
    cli = _cliente(test_db, "C-todo-credito", limite="500.00")
    art = _articulo(test_db, "P-5", "100.00")
    test_db.commit()
    recibo = _recibo(test_db, cli, vendedor, art, pagos=None)
    credito = test_db.query(SalesReceiptPayment).filter(
        SalesReceiptPayment.receipt_id == recibo.id,
        SalesReceiptPayment.tipo == "credito",
    ).one()
    assert Decimal(str(credito.amount)) == Decimal("119.00")
    assert _saldo(test_db, cli) == Decimal("119.00")


# --- T22: límite de crédito ---

def test_credito_con_limite_cero_devuelve_422(test_db, vendedor):
    cli = _cliente(test_db, "C-sin-credito", limite="0.00")
    art = _articulo(test_db, "P-6", "100.00")
    test_db.commit()
    with pytest.raises(HTTPException) as exc:
        _recibo(test_db, cli, vendedor, art, pagos=None)
    assert exc.value.status_code == 422
    assert "no tiene límite de crédito" in exc.value.detail
    assert _saldo(test_db, cli) == Decimal("0.00")


def test_credito_que_supera_saldo_disponible_devuelve_422(test_db, vendedor):
    cli = _cliente(test_db, "C-tope", limite="150.00")
    art = _articulo(test_db, "P-7", "100.00")  # total 119.00
    test_db.commit()
    _recibo(test_db, cli, vendedor, art, pagos=None)  # saldo 119.00, disponible 31.00
    with pytest.raises(HTTPException) as exc:
        _recibo(test_db, cli, vendedor, art, pagos=None)
    assert exc.value.status_code == 422
    assert _saldo(test_db, cli) == Decimal("119.00")


def test_credito_dentro_del_disponible_se_acepta(test_db, vendedor):
    cli = _cliente(test_db, "C-ok-tope", limite="250.00")
    art = _articulo(test_db, "P-8", "100.00")
    test_db.commit()
    _recibo(test_db, cli, vendedor, art, pagos=None)
    _recibo(test_db, cli, vendedor, art, pagos=None)  # 238.00 <= 250.00
    assert _saldo(test_db, cli) == Decimal("238.00")


# --- T24: abonos ---

def test_abono_reduce_saldo_global(test_db, vendedor):
    cli = _cliente(test_db, "A-1", limite="500.00")
    art = _articulo(test_db, "Q-1", "100.00")
    test_db.commit()
    _recibo(test_db, cli, vendedor, art, pagos=None)  # saldo 119.00
    registrar_abono(test_db, cli.id, Decimal("40.00"), "efectivo", vendedor.id)
    assert _saldo(test_db, cli) == Decimal("79.00")


def test_abono_cero_devuelve_422(test_db, vendedor):
    cli = _cliente(test_db, "A-cero", limite="500.00")
    test_db.commit()
    with pytest.raises(HTTPException) as exc:
        registrar_abono(test_db, cli.id, Decimal("0"), "efectivo", vendedor.id)
    assert exc.value.status_code == 422


def test_abono_mayor_al_saldo_devuelve_422(test_db, vendedor):
    cli = _cliente(test_db, "A-exceso", limite="500.00")
    art = _articulo(test_db, "Q-2", "100.00")
    test_db.commit()
    _recibo(test_db, cli, vendedor, art, pagos=None)  # saldo 119.00
    with pytest.raises(HTTPException) as exc:
        registrar_abono(test_db, cli.id, Decimal("119.01"), "efectivo", vendedor.id)
    assert exc.value.status_code == 422
    assert _saldo(test_db, cli) == Decimal("119.00")


def test_abono_no_modifica_recibos_emitidos(test_db, vendedor):
    cli = _cliente(test_db, "A-recibo", limite="500.00")
    art = _articulo(test_db, "Q-3", "100.00")
    test_db.commit()
    recibo = _recibo(test_db, cli, vendedor, art, pagos=None)
    total_antes = Decimal(str(recibo.total))
    registrar_abono(test_db, cli.id, Decimal("10.00"), "plastico", vendedor.id)
    test_db.refresh(recibo)
    assert recibo.status == "emitido"
    assert Decimal(str(recibo.total)) == total_antes


def test_abono_no_modifica_inventario(test_db, vendedor):
    from backend.app.models import InventoryMovement
    cli = _cliente(test_db, "A-inv", limite="500.00")
    art = _articulo(test_db, "Q-4", "100.00")
    test_db.commit()
    _recibo(test_db, cli, vendedor, art, pagos=None)
    movimientos_antes = test_db.query(InventoryMovement).count()
    stock_antes = Decimal(str(art.stock))
    registrar_abono(test_db, cli.id, Decimal("20.00"), "efectivo", vendedor.id)
    test_db.refresh(art)
    assert test_db.query(InventoryMovement).count() == movimientos_antes
    assert Decimal(str(art.stock)) == stock_antes


def test_abono_queda_registrado_con_forma_y_usuario(test_db, vendedor):
    cli = _cliente(test_db, "A-reg", limite="500.00")
    art = _articulo(test_db, "Q-5", "100.00")
    test_db.commit()
    _recibo(test_db, cli, vendedor, art, pagos=None)
    abono = registrar_abono(test_db, cli.id, Decimal("15.00"), "plastico", vendedor.id)
    assert abono.forma == "plastico"
    assert abono.user_id == vendedor.id
    assert Decimal(str(abono.amount)) == Decimal("15.00")


def test_consulta_saldo_lista_recibos_con_credito(test_db, vendedor):
    cli = _cliente(test_db, "A-consulta", limite="500.00")
    art = _articulo(test_db, "Q-6", "100.00")
    test_db.commit()
    _recibo(test_db, cli, vendedor, art, pagos=None)
    resumen = saldo_cliente(test_db, cli.id)
    assert Decimal(str(resumen["saldo_pendiente"])) == Decimal("119.00")
    assert len(resumen["recibos"]) == 1
    assert Decimal(str(resumen["recibos"][0]["credito"])) == Decimal("119.00")


# --- T24b: FIFO ---

def test_abono_se_reparte_fifo_entre_recibos(test_db, vendedor):
    cli = _cliente(test_db, "F-1", limite="1000.00")
    art = _articulo(test_db, "F-A", "100.00")  # cada recibo: 119.00 a crédito
    test_db.commit()
    r1 = _recibo(test_db, cli, vendedor, art, pagos=None)
    r2 = _recibo(test_db, cli, vendedor, art, pagos=None)
    # abono de 150.00: 119.00 a r1 (completo) y 31.00 a r2
    registrar_abono(test_db, cli.id, Decimal("150.00"), "efectivo", vendedor.id)
    aplicaciones = test_db.query(PaymentApplication).order_by(PaymentApplication.id).all()
    por_recibo = {a.receipt_id: Decimal(str(a.amount)) for a in aplicaciones}
    assert por_recibo == {r1.id: Decimal("119.00"), r2.id: Decimal("31.00")}


def test_ningun_recibo_recibe_mas_que_su_pendiente(test_db, vendedor):
    cli = _cliente(test_db, "F-2", limite="1000.00")
    art = _articulo(test_db, "F-B", "100.00")
    test_db.commit()
    r1 = _recibo(test_db, cli, vendedor, art, pagos=None)
    r2 = _recibo(test_db, cli, vendedor, art, pagos=None)
    registrar_abono(test_db, cli.id, Decimal("50.00"), "efectivo", vendedor.id)
    registrar_abono(test_db, cli.id, Decimal("100.00"), "efectivo", vendedor.id)
    # total abonado 150.00: r1 recibe 119.00 (completo), r2 recibe 31.00
    sumas = {}
    for a in test_db.query(PaymentApplication).all():
        sumas[a.receipt_id] = sumas.get(a.receipt_id, Decimal("0")) + Decimal(str(a.amount))
    assert sumas[r1.id] == Decimal("119.00")
    assert sumas[r2.id] == Decimal("31.00")


def test_cada_reparto_queda_en_payment_applications(test_db, vendedor):
    cli = _cliente(test_db, "F-3", limite="1000.00")
    art = _articulo(test_db, "F-C", "100.00")
    test_db.commit()
    r1 = _recibo(test_db, cli, vendedor, art, pagos=None)
    abono = registrar_abono(test_db, cli.id, Decimal("50.00"), "efectivo", vendedor.id)
    filas = test_db.query(PaymentApplication).filter(PaymentApplication.payment_id == abono.id).all()
    assert len(filas) == 1
    assert filas[0].receipt_id == r1.id
    assert Decimal(str(filas[0].amount)) == Decimal("50.00")


def test_abono_no_se_reparte_entre_recibos_ya_saldados(test_db, vendedor):
    cli = _cliente(test_db, "F-4", limite="1000.00")
    art = _articulo(test_db, "F-D", "100.00")
    test_db.commit()
    r1 = _recibo(test_db, cli, vendedor, art, pagos=None)
    r2 = _recibo(test_db, cli, vendedor, art, pagos=None)
    registrar_abono(test_db, cli.id, Decimal("119.00"), "efectivo", vendedor.id)  # salda r1
    registrar_abono(test_db, cli.id, Decimal("10.00"), "efectivo", vendedor.id)
    filas = test_db.query(PaymentApplication).all()
    r1_total = sum(Decimal(str(f.amount)) for f in filas if f.receipt_id == r1.id)
    r2_total = sum(Decimal(str(f.amount)) for f in filas if f.receipt_id == r2.id)
    assert r1_total == Decimal("119.00")
    assert r2_total == Decimal("10.00")
