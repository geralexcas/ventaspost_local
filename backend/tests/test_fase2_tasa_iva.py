"""
Tests de la Spec 007, Fase 2: configuración de IVA.
RF-070, RF-078. Constitución 11.
"""

from decimal import Decimal

import pytest

from backend.app.models import CompanySetting, Article, Cliente, SalesReceipt, SalesReceiptLine, User
from backend.app.services.tax import obtener_tasa_iva, cambiar_tasa_iva
from backend.tests.conftest import headers_admin, headers_vendedor


RUTA = "/api/v1/settings/tax-rate"


# --- T7: tasa por defecto, permisos y rango (servicio y API) ---

def test_tasa_por_defecto_es_0_19(test_db):
    assert obtener_tasa_iva(test_db) == Decimal("0.19")


def test_tasa_por_defecto_se_guarda_en_company_settings(test_db):
    obtener_tasa_iva(test_db)
    fila = test_db.query(CompanySetting).filter(CompanySetting.clave == "tasa_iva").first()
    assert fila is not None
    assert Decimal(fila.valor) == Decimal("0.19")


def test_cambiar_tasa_en_rango_se_persiste(test_db):
    cambiar_tasa_iva(test_db, Decimal("0.16"))
    assert obtener_tasa_iva(test_db) == Decimal("0.16")


def test_cambiar_tasa_acepta_limites_0_y_1(test_db):
    cambiar_tasa_iva(test_db, Decimal("0"))
    assert obtener_tasa_iva(test_db) == Decimal("0")
    cambiar_tasa_iva(test_db, Decimal("1"))
    assert obtener_tasa_iva(test_db) == Decimal("1")


@pytest.mark.parametrize("valor", [Decimal("-0.01"), Decimal("1.01"), Decimal("19")])
def test_cambiar_tasa_fuera_de_rango_devuelve_422(test_db, valor):
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as exc:
        cambiar_tasa_iva(test_db, valor)
    assert exc.value.status_code == 422
    assert obtener_tasa_iva(test_db) == Decimal("0.19")


def test_get_tasa_devuelve_valor_por_defecto(client, test_db, headers_admin):
    respuesta = client.get(RUTA, headers=headers_admin)
    assert respuesta.status_code == 200
    assert respuesta.json()["tasa_iva"] == "0.19"


def test_admin_puede_cambiar_tasa(client, test_db, headers_admin):
    respuesta = client.put(RUTA, json={"tasa_iva": "0.16"}, headers=headers_admin)
    assert respuesta.status_code == 200
    assert respuesta.json()["tasa_iva"] == "0.16"
    assert obtener_tasa_iva(test_db) == Decimal("0.16")


def test_vendedor_recibe_403_al_cambiar_tasa(client, test_db, headers_vendedor):
    respuesta = client.put(RUTA, json={"tasa_iva": "0.10"}, headers=headers_vendedor)
    assert respuesta.status_code == 403
    assert obtener_tasa_iva(test_db) == Decimal("0.19")


def test_vendedor_puede_leer_la_tasa(client, test_db, headers_vendedor):
    respuesta = client.get(RUTA, headers=headers_vendedor)
    assert respuesta.status_code == 200


def test_put_fuera_de_rango_devuelve_422_por_api(client, test_db, headers_admin):
    respuesta = client.put(RUTA, json={"tasa_iva": "1.5"}, headers=headers_admin)
    assert respuesta.status_code == 422


def test_sin_autenticacion_devuelve_401_o_403(client, test_db):
    respuesta = client.get(RUTA)
    assert respuesta.status_code in (401, 403)


# --- T10: cambiar la tasa no altera líneas ya emitidas ---

def _recibo_emitido_con_linea(test_db, tasa_linea: Decimal) -> SalesReceiptLine:
    rol_user = test_db.query(User).first()
    cliente = Cliente(nombre="Cliente Tasa", limite_credito=Decimal("0.00"))
    articulo = Article(
        code="TAS-1", name="Articulo tasa", active=True, taxable=True,
        cost=Decimal("10.00"), price=Decimal("20.00"),
        unit_of_measure="pza",
    )
    test_db.add_all([cliente, articulo])
    test_db.flush()
    recibo = SalesReceipt(
        numero="R-000001", customer_id=cliente.id, user_id=rol_user.id,
        status="emitido", subtotal_bruto=Decimal("20.00"), descuento=Decimal("0.00"),
        base_gravada=Decimal("20.00"), subtotal_exento=Decimal("0.00"),
        iva=Decimal("3.80"), total=Decimal("23.80"),
    )
    test_db.add(recibo)
    test_db.flush()
    linea = SalesReceiptLine(
        receipt_id=recibo.id, article_id=articulo.id, quantity=Decimal("1.000"),
        unit_price=Decimal("20.00"), taxable=True, tax_rate=tasa_linea,
        importe_bruto=Decimal("20.00"), parte_descuento=Decimal("0.00"),
        iva=Decimal("3.80"), line_total=Decimal("23.80"),
    )
    test_db.add(linea)
    test_db.commit()
    return linea


def test_cambiar_tasa_no_altera_lineas_emitidas(test_db, auth_tokens):
    linea = _recibo_emitido_con_linea(test_db, Decimal("0.19"))
    cambiar_tasa_iva(test_db, Decimal("0.16"))
    test_db.refresh(linea)
    assert Decimal(str(linea.tax_rate)) == Decimal("0.1900")
    assert Decimal(str(linea.iva)) == Decimal("3.80")
    assert Decimal(str(linea.line_total)) == Decimal("23.80")


def test_tasa_nueva_solo_aplica_a_partir_del_cambio(test_db, auth_tokens):
    _recibo_emitido_con_linea(test_db, Decimal("0.19"))
    cambiar_tasa_iva(test_db, Decimal("0.16"))
    assert obtener_tasa_iva(test_db) == Decimal("0.16")
    lineas = test_db.query(SalesReceiptLine).all()
    assert all(Decimal(str(l.tax_rate)) == Decimal("0.1900") for l in lineas)
