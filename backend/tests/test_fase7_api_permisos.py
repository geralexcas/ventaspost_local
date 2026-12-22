"""
Tests de la Spec 007, Fase 7: API de ventas, permisos y orden de errores.
RF-071, RF-072, RF-075, RF-077, RF-078, RF-079.
"""

from decimal import Decimal

import pytest
from backend.app.services.cash_shifts import start

from backend.app.models import Article, Cliente, Role, SalesReceipt, User
from backend.app.services.auth import AuthService
from backend.app.services.sales import crear_recibo


def _rol(db, nombre):
    rol = db.query(Role).filter(Role.nombre == nombre).first()
    if rol is None:
        rol = Role(nombre=nombre, descripcion=nombre)
        db.add(rol)
        db.flush()
    return rol


def _usuario_con_token(db, correo, rol_nombre):
    u = User(correo=correo, hash_clave=AuthService.hash_clave("clave12345"),
             rol_id=_rol(db, rol_nombre).id, activo=True)
    db.add(u)
    db.flush()
    token = AuthService.generar_token(db, u.id)
    return u, {"Authorization": f"Bearer {token}"}


def _articulo(db, codigo, precio="100.00", stock="50.000", taxable=True, activo=True):
    art = Article(code=codigo, name=f"Art {codigo}", active=activo, taxable=taxable,
                  cost=Decimal("1.00"), price=Decimal(precio), stock=Decimal(stock),
                  minimum_stock=Decimal("0.000"), unit_of_measure="pza")
    db.add(art)
    db.flush()
    return art


def _cliente(db, nombre, limite="100000.00"):
    cli = Cliente(nombre=nombre, limite_credito=Decimal(limite), saldo_pendiente=Decimal("0.00"))
    db.add(cli)
    db.flush()
    return cli


@pytest.fixture
def escenario(test_db):
    """Admin, vendedor, artículo y cliente listos para la API."""
    admin, h_admin = _usuario_con_token(test_db, "admin7@test.com", "admin")
    vendedor, h_vend = _usuario_con_token(test_db, "vend7@test.com", "vendedor")
    start(test_db, vendedor.id, "0")
    start(test_db, admin.id, "0")
    art = _articulo(test_db, "API-1")
    cli = _cliente(test_db, "Cliente API")
    test_db.commit()
    return {
        "db": test_db, "admin": admin, "vendedor": vendedor,
        "h_admin": h_admin, "h_vend": h_vend,
        "articulo": art, "cliente": cli,
    }


def _cuerpo_venta(e, cantidad="1", pagos=None, descuento="0.00"):
    return {
        "customer_id": e["cliente"].id,
        "lines": [{"article_id": e["articulo"].id, "quantity": cantidad}],
        "discount": descuento,
        "payments": pagos or [],
    }


# --- T41: esquemas, importes como cadenas decimales ---

def test_respuesta_de_venta_devuelve_importes_como_cadena(client, escenario):
    r = client.post("/api/v1/sales", json=_cuerpo_venta(escenario, pagos=[
        {"type": "efectivo", "amount": "119.00"}]), headers=escenario["h_vend"])
    assert r.status_code == 201
    cuerpo = r.json()
    for campo in ("subtotal_gross", "discount", "taxable_base", "exempt_subtotal", "tax", "total"):
        assert isinstance(cuerpo[campo], str), campo
    assert cuerpo["total"] == "119.00"
    assert cuerpo["tax"] == "19.00"


def test_peticion_sin_cliente_devuelve_422(client, escenario):
    cuerpo = _cuerpo_venta(escenario)
    del cuerpo["customer_id"]
    r = client.post("/api/v1/sales", json=cuerpo, headers=escenario["h_vend"])
    assert r.status_code == 422


def test_importe_no_decimal_devuelve_422(client, escenario):
    cuerpo = _cuerpo_venta(escenario, descuento="abc")
    r = client.post("/api/v1/sales", json=cuerpo, headers=escenario["h_vend"])
    assert r.status_code == 422


def test_lectura_de_recibo_devuelve_lineas_y_cobros(client, escenario):
    recibo = crear_recibo(escenario["db"], customer_id=escenario["cliente"].id,
                          user_id=escenario["vendedor"].id,
                          lineas=[{"article_id": escenario["articulo"].id, "quantity": "1"}],
                          descuento="0.00", pagos=[{"tipo": "efectivo", "amount": "119.00"}])
    r = client.get(f"/api/v1/sales/{recibo.id}", headers=escenario["h_vend"])
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["number"] == recibo.numero
    assert len(cuerpo["lines"]) == 1
    assert cuerpo["payments"][0]["type"] == "efectivo"


# --- T42: rutas de venta, listado con filtros, anulación, abonos y saldo ---

def test_listado_de_ventas_filtra_por_cliente(client, escenario):
    db = escenario["db"]
    otro = _cliente(db, "Otro")
    db.commit()
    crear_recibo(db, customer_id=escenario["cliente"].id, user_id=escenario["vendedor"].id,
                 lineas=[{"article_id": escenario["articulo"].id, "quantity": "1"}],
                 descuento="0.00", pagos=[{"tipo": "efectivo", "amount": "119.00"}])
    crear_recibo(db, customer_id=otro.id, user_id=escenario["vendedor"].id,
                 lineas=[{"article_id": escenario["articulo"].id, "quantity": "1"}],
                 descuento="0.00", pagos=[{"tipo": "efectivo", "amount": "119.00"}])
    r = client.get(f"/api/v1/sales?customer_id={escenario['cliente'].id}", headers=escenario["h_vend"])
    assert r.status_code == 200
    assert len(r.json()["sales"]) == 1


def test_listado_filtra_por_estado(client, escenario):
    db = escenario["db"]
    r1 = crear_recibo(db, customer_id=escenario["cliente"].id, user_id=escenario["vendedor"].id,
                      lineas=[{"article_id": escenario["articulo"].id, "quantity": "1"}],
                      descuento="0.00", pagos=[{"tipo": "efectivo", "amount": "119.00"}])
    from backend.app.services.sales import anular_recibo
    anular_recibo(db, r1.id, escenario["vendedor"].id)
    r = client.get("/api/v1/sales?status=anulado", headers=escenario["h_vend"])
    assert r.status_code == 200
    assert [s["status"] for s in r.json()["sales"]] == ["anulado"]


def test_cancelar_venta_por_vendedor_devuelve_200(client, escenario):
    recibo = crear_recibo(escenario["db"], customer_id=escenario["cliente"].id,
                          user_id=escenario["vendedor"].id,
                          lineas=[{"article_id": escenario["articulo"].id, "quantity": "1"}],
                          descuento="0.00", pagos=[{"tipo": "efectivo", "amount": "119.00"}])
    r = client.post(f"/api/v1/sales/{recibo.id}/cancel", headers=escenario["h_vend"])
    assert r.status_code == 200
    assert r.json()["status"] == "anulado"


def test_cancelar_dos_veces_devuelve_409(client, escenario):
    recibo = crear_recibo(escenario["db"], customer_id=escenario["cliente"].id,
                          user_id=escenario["vendedor"].id,
                          lineas=[{"article_id": escenario["articulo"].id, "quantity": "1"}],
                          descuento="0.00", pagos=[{"tipo": "efectivo", "amount": "119.00"}])
    client.post(f"/api/v1/sales/{recibo.id}/cancel", headers=escenario["h_vend"])
    r = client.post(f"/api/v1/sales/{recibo.id}/cancel", headers=escenario["h_vend"])
    assert r.status_code == 409


def test_abono_por_api_reduce_saldo(client, escenario):
    crear_recibo(escenario["db"], customer_id=escenario["cliente"].id,
                 user_id=escenario["vendedor"].id,
                 lineas=[{"article_id": escenario["articulo"].id, "quantity": "1"}],
                 descuento="0.00", pagos=None)
    cid = escenario["cliente"].id
    r = client.post(f"/api/v1/clientes/{cid}/abonos",
                    json={"amount": "50.00", "method": "efectivo"}, headers=escenario["h_vend"])
    assert r.status_code == 201
    s = client.get(f"/api/v1/clientes/{cid}/saldo", headers=escenario["h_vend"])
    assert s.status_code == 200
    assert s.json()["balance"] == "69.00"


def test_abono_cero_por_api_devuelve_422(client, escenario):
    cid = escenario["cliente"].id
    r = client.post(f"/api/v1/clientes/{cid}/abonos",
                    json={"amount": "0", "method": "efectivo"}, headers=escenario["h_vend"])
    assert r.status_code == 422


def test_saldo_de_cliente_inexistente_devuelve_404(client, escenario):
    r = client.get("/api/v1/clientes/9999/saldo", headers=escenario["h_vend"])
    assert r.status_code == 404


# --- T43: orden de errores 422, 403, 404, 409 y permisos por rol ---

def test_sin_autenticacion_devuelve_401_o_403(client, escenario):
    r = client.post("/api/v1/sales", json=_cuerpo_venta(escenario))
    assert r.status_code in (401, 403)


def test_token_invalido_devuelve_401(client, escenario):
    r = client.get("/api/v1/sales", headers={"Authorization": "Bearer no-valido"})
    assert r.status_code == 401


def test_orden_422_antes_que_404_en_venta(client, escenario):
    """Un cuerpo inválido responde 422 aunque el cliente no exista."""
    cuerpo = _cuerpo_venta(escenario)
    cuerpo["customer_id"] = 99999
    cuerpo["lines"] = []
    r = client.post("/api/v1/sales", json=cuerpo, headers=escenario["h_vend"])
    assert r.status_code == 422


def test_recibo_inexistente_devuelve_404(client, escenario):
    r = client.get("/api/v1/sales/99999", headers=escenario["h_vend"])
    assert r.status_code == 404


def test_cancelar_inexistente_devuelve_404(client, escenario):
    r = client.post("/api/v1/sales/99999/cancel", headers=escenario["h_vend"])
    assert r.status_code == 404


def test_stock_insuficiente_por_api_devuelve_409(client, escenario):
    escenario["articulo"].stock = Decimal("0.000")
    escenario["db"].commit()
    r = client.post("/api/v1/sales", json=_cuerpo_venta(escenario, pagos=[
        {"type": "efectivo", "amount": "119.00"}]), headers=escenario["h_vend"])
    assert r.status_code == 409


def test_vendedor_puede_crear_recibo(client, escenario):
    r = client.post("/api/v1/sales", json=_cuerpo_venta(escenario, pagos=[
        {"type": "efectivo", "amount": "119.00"}]), headers=escenario["h_vend"])
    assert r.status_code == 201


def test_admin_puede_crear_recibo(client, escenario):
    r = client.post("/api/v1/sales", json=_cuerpo_venta(escenario, pagos=[
        {"type": "efectivo", "amount": "119.00"}]), headers=escenario["h_admin"])
    assert r.status_code == 201


def test_vendedor_no_puede_cambiar_tasa_de_iva(client, escenario):
    r = client.put("/api/v1/settings/tax-rate", json={"tasa_iva": "0.10"}, headers=escenario["h_vend"])
    assert r.status_code == 403


def test_vendedor_no_puede_dar_de_alta_articulos(client, escenario):
    r = client.post("/api/v1/articles", json={
        "name": "Nuevo", "cost": "1.00", "price": "2.00", "unit_of_measure": "pza",
    }, headers=escenario["h_vend"])
    assert r.status_code == 403


def test_vendedor_no_puede_gestionar_proveedores(client, escenario):
    r = client.post("/api/v1/proveedores", json={"nombre": "Prov X"}, headers=escenario["h_vend"])
    assert r.status_code == 403


# --- T44: taxable para admin y vendedor ---

def test_vendedor_puede_cambiar_taxable(client, escenario):
    art_id = escenario["articulo"].id
    r = client.put(f"/api/v1/articles/{art_id}/taxable", json={"taxable": False},
                   headers=escenario["h_vend"])
    assert r.status_code == 200
    escenario["db"].refresh(escenario["articulo"])
    assert escenario["articulo"].taxable is False


def test_admin_puede_cambiar_taxable(client, escenario):
    art_id = escenario["articulo"].id
    r = client.put(f"/api/v1/articles/{art_id}/taxable", json={"taxable": False},
                   headers=escenario["h_admin"])
    assert r.status_code == 200


def test_taxable_de_articulo_inexistente_devuelve_404(client, escenario):
    r = client.put("/api/v1/articles/99999/taxable", json={"taxable": False},
                   headers=escenario["h_vend"])
    assert r.status_code == 404


def test_vendedor_sigue_sin_poder_editar_el_articulo_completo(client, escenario):
    art_id = escenario["articulo"].id
    r = client.put(f"/api/v1/articles/{art_id}", json={"name": "Cambio"},
                   headers=escenario["h_vend"])
    assert r.status_code == 403
