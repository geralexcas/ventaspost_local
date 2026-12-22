"""
Tests de la Spec 007, Fase 5: descuento de inventario y seriales en la venta.
RF-072, RF-076. D-5, D-6, R-1, R-2.
"""

import threading
from decimal import Decimal

import pytest
from backend.app.services.cash_shifts import start
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.db import Base
from backend.app.models import (
    Article, Cliente, InventoryMovement, SalesReceipt, SalesReceiptLine,
    SalesReceiptPayment, SerialNumber, User, CompanySetting,
)
from backend.app.services.sales import crear_recibo


def _articulo(db, codigo, precio="10.00", stock="10.000", rastreable=False):
    art = Article(
        code=codigo, name=f"Art {codigo}", active=True, taxable=True,
        cost=Decimal("1.00"), price=Decimal(precio), stock=Decimal(stock),
        minimum_stock=Decimal("0.000"), unit_of_measure="pza",
        serial_tracked=rastreable,
    )
    db.add(art)
    db.flush()
    return art


def _seriales(db, articulo, valores, estado="in_stock"):
    filas = []
    for v in valores:
        s = SerialNumber(article_id=articulo.id, serial=v, status=estado)
        db.add(s)
        filas.append(s)
    db.flush()
    return filas


def _cliente(db, nombre):
    cli = Cliente(nombre=nombre, limite_credito=Decimal("100000.00"))
    db.add(cli)
    db.flush()
    return cli


def _linea(art, cantidad="1", seriales=None):
    linea = {"article_id": art.id, "quantity": cantidad, "unit_price": None}
    if seriales is not None:
        linea["serials"] = seriales
    return linea


def _emitir(db, cli, user, lineas, pagos=None):
    return crear_recibo(db, customer_id=cli.id, user_id=user.id,
                        lineas=lineas, descuento="0.00", pagos=pagos)


def _stock(db, art):
    db.refresh(art)
    return Decimal(str(art.stock))


@pytest.fixture
def vendedor(test_db, auth_tokens):
    start(test_db, auth_tokens["vendedor_id"], "0")
    test_db.commit()
    return test_db.query(User).filter(User.id == auth_tokens["vendedor_id"]).first()


@pytest.fixture
def sesion_aislada(tmp_path):
    """
    Sesión con base propia (no comparte conexión con test_db). Un rollback del servicio
    no debe borrar los datos de preparación del test (ver conftest.test_db).
    """
    url = f"sqlite:///{tmp_path / 'aislada.db'}"
    motor = create_engine(url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=motor)
    db = sessionmaker(bind=motor)()
    yield db
    db.close()
    motor.dispose()


def _preparar_usuario(db):
    from backend.app.models import Role
    rol = Role(nombre="vendedor", descripcion="v")
    db.add(rol)
    db.flush()
    usuario = User(correo="aislado@test.com", hash_clave="x", rol_id=rol.id, activo=True)
    db.add(usuario)
    db.flush()
    start(db, usuario.id, "0")
    db.commit()
    return usuario


# --- T26: movimientos salida y seriales a sold ---

def test_emitir_recibo_genera_movimiento_salida(test_db, vendedor):
    cli = _cliente(test_db, "S-1")
    art = _articulo(test_db, "S-A", stock="10.000")
    test_db.commit()
    _emitir(test_db, cli, vendedor, [_linea(art, "3")], pagos=[{"tipo": "efectivo", "amount": "35.70"}])
    mov = test_db.query(InventoryMovement).filter(
        InventoryMovement.article_id == art.id, InventoryMovement.type == "salida"
    ).one()
    assert Decimal(str(mov.quantity)) == Decimal("3.000")
    assert Decimal(str(mov.previous_stock)) == Decimal("10.000")
    assert Decimal(str(mov.new_stock)) == Decimal("7.000")
    assert _stock(test_db, art) == Decimal("7.000")


def test_salida_queda_referenciada_al_recibo(test_db, vendedor):
    cli = _cliente(test_db, "S-2")
    art = _articulo(test_db, "S-B", stock="5.000")
    test_db.commit()
    recibo = _emitir(test_db, cli, vendedor, [_linea(art, "1")], pagos=[{"tipo": "efectivo", "amount": "11.90"}])
    mov = test_db.query(InventoryMovement).filter(InventoryMovement.type == "salida").one()
    assert recibo.numero in (mov.reference or "")


def test_seriales_rastreables_pasan_a_sold(test_db, vendedor):
    cli = _cliente(test_db, "S-3")
    art = _articulo(test_db, "S-C", stock="2.000", rastreable=True)
    filas = _seriales(test_db, art, ["SN-001", "SN-002"])
    test_db.commit()
    _emitir(test_db, cli, vendedor,
            [_linea(art, "2", seriales=["SN-001", "SN-002"])],
            pagos=[{"tipo": "efectivo", "amount": "23.80"}])
    for f in filas:
        test_db.refresh(f)
        assert f.status == "sold"


def test_no_rastreable_no_toca_seriales(test_db, vendedor):
    cli = _cliente(test_db, "S-4")
    art = _articulo(test_db, "S-D", stock="5.000", rastreable=False)
    test_db.commit()
    _emitir(test_db, cli, vendedor, [_linea(art, "1")], pagos=[{"tipo": "efectivo", "amount": "11.90"}])
    assert test_db.query(SerialNumber).count() == 0


# --- T27: validación de seriales ---

def test_seriales_distintos_de_la_cantidad_devuelven_422(test_db, vendedor):
    cli = _cliente(test_db, "S-5")
    art = _articulo(test_db, "S-E", stock="3.000", rastreable=True)
    _seriales(test_db, art, ["SN-010", "SN-011", "SN-012"])
    test_db.commit()
    with pytest.raises(HTTPException) as exc:
        _emitir(test_db, cli, vendedor, [_linea(art, "2", seriales=["SN-010"])])
    assert exc.value.status_code == 422


def test_serial_no_in_stock_devuelve_409(test_db, vendedor):
    cli = _cliente(test_db, "S-6")
    art = _articulo(test_db, "S-F", stock="1.000", rastreable=True)
    _seriales(test_db, art, ["SN-020"], estado="sold")
    test_db.commit()
    with pytest.raises(HTTPException) as exc:
        _emitir(test_db, cli, vendedor, [_linea(art, "1", seriales=["SN-020"])])
    assert exc.value.status_code == 409


def test_serial_inexistente_devuelve_409(test_db, vendedor):
    cli = _cliente(test_db, "S-7")
    art = _articulo(test_db, "S-G", stock="1.000", rastreable=True)
    test_db.commit()
    with pytest.raises(HTTPException) as exc:
        _emitir(test_db, cli, vendedor, [_linea(art, "1", seriales=["NO-EXISTE"])])
    assert exc.value.status_code == 409


def test_rastreable_sin_seriales_devuelve_422(test_db, vendedor):
    cli = _cliente(test_db, "S-8")
    art = _articulo(test_db, "S-H", stock="1.000", rastreable=True)
    test_db.commit()
    with pytest.raises(HTTPException) as exc:
        _emitir(test_db, cli, vendedor, [_linea(art, "1")])
    assert exc.value.status_code == 422


# --- T28: stock insuficiente, nada a medias ---

def test_stock_insuficiente_devuelve_409(test_db, vendedor):
    cli = _cliente(test_db, "S-9")
    art = _articulo(test_db, "S-I", stock="2.000")
    test_db.commit()
    with pytest.raises(HTTPException) as exc:
        _emitir(test_db, cli, vendedor, [_linea(art, "5")], pagos=[{"tipo": "efectivo", "amount": "59.50"}])
    assert exc.value.status_code == 409


def test_stock_insuficiente_no_deja_recibo_ni_movimientos(test_db, vendedor):
    cli = _cliente(test_db, "S-10")
    art = _articulo(test_db, "S-J", stock="2.000")
    test_db.commit()
    with pytest.raises(HTTPException):
        _emitir(test_db, cli, vendedor, [_linea(art, "5")], pagos=[{"tipo": "efectivo", "amount": "59.50"}])
    assert test_db.query(SalesReceipt).count() == 0
    assert test_db.query(SalesReceiptLine).count() == 0
    assert test_db.query(SalesReceiptPayment).count() == 0
    assert test_db.query(InventoryMovement).filter(InventoryMovement.type == "salida").count() == 0


def test_stock_insuficiente_no_modifica_seriales(sesion_aislada):
    db = sesion_aislada
    usuario = _preparar_usuario(db)
    cli = _cliente(db, "S-11")
    art = _articulo(db, "S-K", stock="1.000", rastreable=True)
    filas = _seriales(db, art, ["SN-030"])
    otra = _articulo(db, "S-K2", stock="0.000")
    db.commit()
    serial_id = filas[0].id
    with pytest.raises(HTTPException):
        _emitir(db, cli, usuario, [
            _linea(art, "1", seriales=["SN-030"]),
            _linea(otra, "1"),
        ], pagos=[{"tipo": "efectivo", "amount": "23.80"}])
    serial = db.query(SerialNumber).filter(SerialNumber.id == serial_id).one()
    assert serial.status == "in_stock"
    stock = db.query(Article).filter(Article.code == "S-K").one().stock
    assert Decimal(str(stock)) == Decimal("1.000")


# --- T29: concurrencia, última unidad ---

def test_dos_ventas_por_la_ultima_unidad_solo_una_confirma(tmp_path, monkeypatch):
    """Dos sesiones distintas compiten por la última unidad: una confirma, la otra recibe 409."""
    url = f"sqlite:///{tmp_path / 'concurrencia.db'}"
    motor = create_engine(url, connect_args={"check_same_thread": False, "timeout": 30})
    Base.metadata.create_all(bind=motor)
    Sesion = sessionmaker(bind=motor)

    setup = Sesion()
    rol_user = User  # usuario y cliente mínimos
    from backend.app.models import Role
    rol = Role(nombre="vendedor", descripcion="v")
    setup.add(rol)
    setup.flush()
    u = User(correo="c1@test.com", hash_clave="x", rol_id=rol.id, activo=True)
    setup.add(u)
    setup.flush()
    cli = Cliente(nombre="Concurrente", limite_credito=Decimal("100000.00"))
    setup.add(cli)
    start(setup, u.id, "0")
    art = _articulo(setup, "CONC-1", stock="1.000")
    setup.commit()
    cli_id, art_id, user_id = cli.id, art.id, u.id
    setup.close()

    resultados = []
    errores = []
    barrera = threading.Barrier(2)

    def venta():
        db = Sesion()
        try:
            barrera.wait()
            a = db.get(Article, art_id)
            c = db.get(Cliente, cli_id)
            usr = db.get(User, user_id)
            crear_recibo(db, customer_id=c.id, user_id=usr.id,
                         lineas=[{"article_id": a.id, "quantity": "1", "unit_price": None}],
                         descuento="0.00", pagos=[{"tipo": "efectivo", "amount": "11.90"}])
            resultados.append(200)
        except HTTPException as exc:
            resultados.append(exc.status_code)
        except Exception as exc:
            resultados.append(type(exc).__name__)
            errores.append(str(exc))
        finally:
            db.close()

    hilos = [threading.Thread(target=venta) for _ in range(2)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()

    assert sorted(map(str, resultados)) == ["200", "409"], (resultados, errores)

    verificacion = Sesion()
    assert Decimal(str(verificacion.get(Article, art_id).stock)) == Decimal("0.000")
    assert verificacion.query(SalesReceipt).count() == 1
    verificacion.close()
    motor.dispose()


# --- T31: rollback completo ante fallo a mitad de emisión ---

def test_fallo_a_mitad_no_deja_nada(sesion_aislada, monkeypatch):
    db = sesion_aislada
    usuario = _preparar_usuario(db)
    cli = _cliente(db, "S-12")
    art = _articulo(db, "S-L", stock="5.000")
    db.commit()
    art_id = art.id

    from backend.app.services import sales as sales_mod

    def fallo(*args, **kwargs):
        raise RuntimeError("fallo simulado al descontar stock")

    monkeypatch.setattr(sales_mod, "_descontar_stock", fallo)

    with pytest.raises(RuntimeError):
        _emitir(db, cli, usuario, [_linea(art, "1")], pagos=[{"tipo": "efectivo", "amount": "11.90"}])

    assert db.query(SalesReceipt).count() == 0
    assert db.query(SalesReceiptPayment).count() == 0
    assert db.query(InventoryMovement).filter(InventoryMovement.type == "salida").count() == 0
    stock = db.query(Article).filter(Article.id == art_id).one().stock
    assert Decimal(str(stock)) == Decimal("5.000")
    contador = db.query(CompanySetting).filter(CompanySetting.clave == "ultimo_numero_recibo").first()
    assert contador is None or int(contador.valor) == 0


def test_fallo_a_mitad_no_consume_numero(sesion_aislada, monkeypatch):
    db = sesion_aislada
    usuario = _preparar_usuario(db)
    cli = _cliente(db, "S-13")
    art = _articulo(db, "S-M", stock="5.000")
    db.commit()

    from backend.app.services import sales as sales_mod
    original = sales_mod._descontar_stock

    def fallo(*args, **kwargs):
        raise RuntimeError("fallo simulado")

    monkeypatch.setattr(sales_mod, "_descontar_stock", fallo)
    with pytest.raises(RuntimeError):
        _emitir(db, cli, usuario, [_linea(art, "1")], pagos=[{"tipo": "efectivo", "amount": "11.90"}])

    monkeypatch.setattr(sales_mod, "_descontar_stock", original)
    recibo = _emitir(db, cli, usuario, [_linea(art, "1")], pagos=[{"tipo": "efectivo", "amount": "11.90"}])
    assert recibo.numero == "R-000001"
