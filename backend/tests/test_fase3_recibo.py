"""
Tests de la Spec 007, Fase 3: recibo de venta (cálculo, validación, numeración, búsqueda).
RF-072, RF-073, D-8, D-9, D-10.
"""

from decimal import Decimal

import pytest
from backend.app.services.cash_shifts import start
from fastapi import HTTPException

from backend.app.models import Article, Cliente, SalesReceipt, SalesReceiptLine, User, CompanySetting
from backend.app.services.sales import (
    calcular_totales,
    crear_recibo,
    siguiente_numero_recibo,
    buscar_articulo_para_venta,
)


TASA = Decimal("0.19")


def _articulo(db, codigo, precio, taxable=True, activo=True, rastreable=False, barcode=None):
    art = Article(
        code=codigo, name=f"Art {codigo}", active=activo, taxable=taxable,
        cost=Decimal("1.00"), price=Decimal(precio), stock=Decimal("1000.000"),
        minimum_stock=Decimal("0.000"), unit_of_measure="pza",
        serial_tracked=rastreable, barcode=barcode,
    )
    db.add(art)
    db.flush()
    return art


def _cliente(db, nombre="Cliente Venta"):
    cli = Cliente(nombre=nombre, limite_credito=Decimal("100000.00"))
    db.add(cli)
    db.flush()
    return cli


def _usuario(db):
    return db.query(User).first()


def _linea(articulo, cantidad, precio=None):
    return {
        "article_id": articulo.id,
        "quantity": str(cantidad),
        "unit_price": str(precio) if precio is not None else None,
    }


@pytest.fixture
def usuario_venta(test_db, auth_tokens):
    start(test_db, auth_tokens["vendedor_id"], "0")
    test_db.commit()
    return test_db.query(User).filter(User.id == auth_tokens["vendedor_id"]).first()


# --- T11: cálculo de IVA sobre el subtotal gravado, un único redondeo, Decimal ---

def test_iva_sobre_subtotal_gravado_con_un_solo_redondeo():
    lineas = [
        {"importe_bruto": Decimal("10.01"), "taxable": True},
        {"importe_bruto": Decimal("10.01"), "taxable": True},
        {"importe_bruto": Decimal("10.01"), "taxable": True},
    ]
    t = calcular_totales(lineas, descuento=Decimal("0.00"), tasa=TASA)
    # base 30.03 * 0.19 = 5.7057 -> 5.71 (un único redondeo sobre el subtotal)
    assert t["base_gravada"] == Decimal("30.03")
    assert t["iva"] == Decimal("5.71")
    assert t["total"] == Decimal("35.74")


def test_articulo_exento_no_genera_iva():
    lineas = [
        {"importe_bruto": Decimal("100.00"), "taxable": False},
    ]
    t = calcular_totales(lineas, descuento=Decimal("0.00"), tasa=TASA)
    assert t["subtotal_exento"] == Decimal("100.00")
    assert t["base_gravada"] == Decimal("0.00")
    assert t["iva"] == Decimal("0.00")
    assert t["total"] == Decimal("100.00")


def test_mezcla_gravada_y_exenta_suma_correctamente():
    lineas = [
        {"importe_bruto": Decimal("50.00"), "taxable": True},
        {"importe_bruto": Decimal("50.00"), "taxable": False},
    ]
    t = calcular_totales(lineas, descuento=Decimal("0.00"), tasa=TASA)
    assert t["subtotal_bruto"] == Decimal("100.00")
    assert t["iva"] == Decimal("9.50")
    assert t["total"] == Decimal("109.50")


def test_totales_son_decimal_no_float():
    lineas = [{"importe_bruto": Decimal("1.10"), "taxable": True}]
    t = calcular_totales(lineas, descuento=Decimal("0.00"), tasa=TASA)
    for clave in ("subtotal_bruto", "descuento", "base_gravada", "subtotal_exento", "iva", "total"):
        assert isinstance(t[clave], Decimal), clave


def test_tasa_cero_no_genera_iva():
    lineas = [{"importe_bruto": Decimal("40.00"), "taxable": True}]
    t = calcular_totales(lineas, descuento=Decimal("0.00"), tasa=Decimal("0"))
    assert t["iva"] == Decimal("0.00")
    assert t["total"] == Decimal("40.00")


# --- T12: descuento proporcional, suma exacta, descuento > subtotal -> 422 ---

def test_descuento_se_reparte_proporcionalmente_entre_gravadas_y_exentas():
    lineas = [
        {"importe_bruto": Decimal("60.00"), "taxable": True},
        {"importe_bruto": Decimal("40.00"), "taxable": False},
    ]
    t = calcular_totales(lineas, descuento=Decimal("10.00"), tasa=TASA)
    partes = [l["parte_descuento"] for l in t["lineas"]]
    assert partes == [Decimal("6.00"), Decimal("4.00")]
    assert t["base_gravada"] == Decimal("54.00")
    assert t["subtotal_exento"] == Decimal("36.00")


def test_suma_de_partes_es_exactamente_el_descuento_con_centimos():
    lineas = [
        {"importe_bruto": Decimal("10.00"), "taxable": True},
        {"importe_bruto": Decimal("10.00"), "taxable": True},
        {"importe_bruto": Decimal("10.00"), "taxable": False},
    ]
    t = calcular_totales(lineas, descuento=Decimal("1.00"), tasa=TASA)
    suma = sum(l["parte_descuento"] for l in t["lineas"])
    assert suma == Decimal("1.00")


def test_centimos_sobrantes_van_a_la_ultima_linea():
    lineas = [
        {"importe_bruto": Decimal("1.00"), "taxable": True},
        {"importe_bruto": Decimal("1.00"), "taxable": True},
        {"importe_bruto": Decimal("1.00"), "taxable": True},
    ]
    t = calcular_totales(lineas, descuento=Decimal("1.00"), tasa=TASA)
    partes = [l["parte_descuento"] for l in t["lineas"]]
    assert partes[0] == Decimal("0.33")
    assert partes[1] == Decimal("0.33")
    assert partes[2] == Decimal("0.34")
    assert sum(partes) == Decimal("1.00")


def test_descuento_mayor_que_subtotal_devuelve_422():
    lineas = [{"importe_bruto": Decimal("10.00"), "taxable": True}]
    with pytest.raises(HTTPException) as exc:
        calcular_totales(lineas, descuento=Decimal("10.01"), tasa=TASA)
    assert exc.value.status_code == 422


def test_descuento_negativo_devuelve_422():
    lineas = [{"importe_bruto": Decimal("10.00"), "taxable": True}]
    with pytest.raises(HTTPException) as exc:
        calcular_totales(lineas, descuento=Decimal("-1.00"), tasa=TASA)
    assert exc.value.status_code == 422


def test_descuento_igual_al_subtotal_es_valido():
    lineas = [{"importe_bruto": Decimal("10.00"), "taxable": True}]
    t = calcular_totales(lineas, descuento=Decimal("10.00"), tasa=TASA)
    assert t["total"] == Decimal("0.00")
    assert t["iva"] == Decimal("0.00")


def test_iva_se_calcula_sobre_base_ya_descontada():
    lineas = [{"importe_bruto": Decimal("100.00"), "taxable": True}]
    t = calcular_totales(lineas, descuento=Decimal("50.00"), tasa=TASA)
    assert t["base_gravada"] == Decimal("50.00")
    assert t["iva"] == Decimal("9.50")
    assert t["total"] == Decimal("59.50")


# --- T13: totales completos en services/sales.py (verificado vía T11/T12) ---

def test_calcular_totales_devuelve_todas_las_claves(test_db):
    lineas = [{"importe_bruto": Decimal("10.00"), "taxable": True}]
    t = calcular_totales(lineas, descuento=Decimal("0.00"), tasa=TASA)
    assert {"subtotal_bruto", "descuento", "base_gravada", "subtotal_exento", "iva", "total", "lineas"} <= set(t)


# --- T14 / T15: validaciones de cabecera y líneas ---

def test_recibo_sin_cliente_devuelve_422(test_db, usuario_venta, auth_tokens):
    art = _articulo(test_db, "V-1", "10.00")
    test_db.commit()
    with pytest.raises(HTTPException) as exc:
        crear_recibo(test_db, customer_id=None, user_id=usuario_venta.id,
                     lineas=[_linea(art, 1)], descuento="0.00")
    assert exc.value.status_code == 422


def test_cliente_inexistente_devuelve_422(test_db, usuario_venta):
    art = _articulo(test_db, "V-2", "10.00")
    test_db.commit()
    with pytest.raises(HTTPException) as exc:
        crear_recibo(test_db, customer_id=9999, user_id=usuario_venta.id,
                     lineas=[_linea(art, 1)], descuento="0.00")
    assert exc.value.status_code == 422


def test_recibo_sin_lineas_devuelve_422(test_db, usuario_venta):
    cli = _cliente(test_db)
    test_db.commit()
    with pytest.raises(HTTPException) as exc:
        crear_recibo(test_db, customer_id=cli.id, user_id=usuario_venta.id,
                     lineas=[], descuento="0.00")
    assert exc.value.status_code == 422


@pytest.mark.parametrize("cantidad", ["0", "-1", "-0.5"])
def test_cantidad_cero_o_negativa_devuelve_422(test_db, usuario_venta, cantidad):
    cli = _cliente(test_db, nombre=f"C{cantidad}")
    art = _articulo(test_db, f"V-Q{cantidad}", "10.00")
    test_db.commit()
    with pytest.raises(HTTPException) as exc:
        crear_recibo(test_db, customer_id=cli.id, user_id=usuario_venta.id,
                     lineas=[{"article_id": art.id, "quantity": cantidad, "unit_price": None}],
                     descuento="0.00")
    assert exc.value.status_code == 422


def test_fracciones_permitidas_en_no_rastreable(test_db, usuario_venta):
    cli = _cliente(test_db)
    art = _articulo(test_db, "V-FRAC", "10.00", rastreable=False)
    test_db.commit()
    recibo = crear_recibo(test_db, customer_id=cli.id, user_id=usuario_venta.id,
                          lineas=[{"article_id": art.id, "quantity": "1.250", "unit_price": None}],
                          descuento="0.00")
    assert recibo.subtotal_bruto == Decimal("12.50")


def test_cantidad_no_entera_en_rastreable_devuelve_422(test_db, usuario_venta):
    cli = _cliente(test_db)
    art = _articulo(test_db, "V-SER", "10.00", rastreable=True)
    test_db.commit()
    with pytest.raises(HTTPException) as exc:
        crear_recibo(test_db, customer_id=cli.id, user_id=usuario_venta.id,
                     lineas=[{"article_id": art.id, "quantity": "1.5", "unit_price": None}],
                     descuento="0.00")
    assert exc.value.status_code == 422


def test_precio_unitario_se_toma_del_articulo(test_db, usuario_venta):
    cli = _cliente(test_db)
    art = _articulo(test_db, "V-PRE", "25.00")
    test_db.commit()
    recibo = crear_recibo(test_db, customer_id=cli.id, user_id=usuario_venta.id,
                          lineas=[_linea(art, 2)], descuento="0.00")
    linea = test_db.query(SalesReceiptLine).filter(SalesReceiptLine.receipt_id == recibo.id).one()
    assert linea.unit_price == Decimal("25.00")
    assert linea.importe_bruto == Decimal("50.00")


def test_linea_guarda_taxable_y_tasa_del_momento(test_db, usuario_venta):
    cli = _cliente(test_db)
    art = _articulo(test_db, "V-TAX", "10.00", taxable=False)
    test_db.commit()
    recibo = crear_recibo(test_db, customer_id=cli.id, user_id=usuario_venta.id,
                          lineas=[_linea(art, 1)], descuento="0.00")
    linea = test_db.query(SalesReceiptLine).filter(SalesReceiptLine.receipt_id == recibo.id).one()
    assert linea.taxable is False
    assert Decimal(str(linea.tax_rate)) == TASA


def test_recibo_valido_persiste_totales(test_db, usuario_venta):
    cli = _cliente(test_db)
    art = _articulo(test_db, "V-OK", "100.00")
    test_db.commit()
    recibo = crear_recibo(test_db, customer_id=cli.id, user_id=usuario_venta.id,
                          lineas=[_linea(art, 1)], descuento="0.00")
    assert recibo.status == "emitido"
    assert recibo.total == Decimal("119.00")
    assert recibo.iva == Decimal("19.00")


# --- T16 / T17: numeración correlativa, sin huecos, no reutilizable ---

def test_numeros_son_correlativos_sin_huecos(test_db, usuario_venta):
    cli = _cliente(test_db)
    art = _articulo(test_db, "V-N1", "10.00")
    test_db.commit()
    r1 = crear_recibo(test_db, customer_id=cli.id, user_id=usuario_venta.id, lineas=[_linea(art, 1)], descuento="0.00")
    r2 = crear_recibo(test_db, customer_id=cli.id, user_id=usuario_venta.id, lineas=[_linea(art, 1)], descuento="0.00")
    r3 = crear_recibo(test_db, customer_id=cli.id, user_id=usuario_venta.id, lineas=[_linea(art, 1)], descuento="0.00")
    assert [r1.numero, r2.numero, r3.numero] == ["R-000001", "R-000002", "R-000003"]


def test_recibo_anulado_conserva_su_numero(test_db, usuario_venta):
    cli = _cliente(test_db)
    art = _articulo(test_db, "V-N2", "10.00")
    test_db.commit()
    r1 = crear_recibo(test_db, customer_id=cli.id, user_id=usuario_venta.id, lineas=[_linea(art, 1)], descuento="0.00")
    r1.status = "anulado"
    test_db.commit()
    r2 = crear_recibo(test_db, customer_id=cli.id, user_id=usuario_venta.id, lineas=[_linea(art, 1)], descuento="0.00")
    assert r1.numero == "R-000001"
    assert r2.numero == "R-000002"


def test_fallo_no_consume_numero(test_db, usuario_venta):
    cli = _cliente(test_db)
    art = _articulo(test_db, "V-N3", "10.00")
    test_db.commit()
    with pytest.raises(HTTPException):
        crear_recibo(test_db, customer_id=cli.id, user_id=usuario_venta.id,
                     lineas=[{"article_id": art.id, "quantity": "0", "unit_price": None}],
                     descuento="0.00")
    r = crear_recibo(test_db, customer_id=cli.id, user_id=usuario_venta.id, lineas=[_linea(art, 1)], descuento="0.00")
    assert r.numero == "R-000001"


def test_contador_vive_en_company_settings(test_db, usuario_venta):
    cli = _cliente(test_db)
    art = _articulo(test_db, "V-N4", "10.00")
    test_db.commit()
    crear_recibo(test_db, customer_id=cli.id, user_id=usuario_venta.id, lineas=[_linea(art, 1)], descuento="0.00")
    fila = test_db.query(CompanySetting).filter(CompanySetting.clave == "ultimo_numero_recibo").first()
    assert fila is not None
    assert int(fila.valor) == 1


def test_siguiente_numero_formatea_seis_digitos(test_db):
    assert siguiente_numero_recibo(test_db) == "R-000001"


# --- T18 / T19: búsqueda por EAN-13 y código/nombre; inactivo rechazado ---

def test_buscar_por_ean13_devuelve_articulo(test_db):
    from backend.app.services.barcodes import BarcodeService
    codigo = "4006381333931"
    assert BarcodeService.validar_ean13(codigo)
    art = _articulo(test_db, "B-1", "5.00", barcode=codigo)
    test_db.commit()
    encontrado = buscar_articulo_para_venta(test_db, codigo)
    assert encontrado.id == art.id


def test_buscar_por_codigo(test_db):
    art = _articulo(test_db, "CODIGO-X", "5.00")
    test_db.commit()
    assert buscar_articulo_para_venta(test_db, "CODIGO-X").id == art.id


def test_buscar_por_nombre(test_db):
    art = _articulo(test_db, "NOMBRE-Y", "5.00")
    art.name = "Galleta Especial"
    test_db.commit()
    assert buscar_articulo_para_venta(test_db, "Galleta").id == art.id


def test_buscar_inexistente_devuelve_404(test_db):
    with pytest.raises(HTTPException) as exc:
        buscar_articulo_para_venta(test_db, "NO-EXISTE")
    assert exc.value.status_code == 404


def test_articulo_inactivo_no_se_anade_a_recibo_nuevo(test_db, usuario_venta):
    cli = _cliente(test_db)
    art = _articulo(test_db, "V-INA", "10.00", activo=False)
    test_db.commit()
    with pytest.raises(HTTPException) as exc:
        crear_recibo(test_db, customer_id=cli.id, user_id=usuario_venta.id,
                     lineas=[_linea(art, 1)], descuento="0.00")
    assert exc.value.status_code == 422
