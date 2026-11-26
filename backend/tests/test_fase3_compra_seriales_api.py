"""
Tests de la Spec 005, Fase 3: API de alta con compra y seriales.
Cubre T9 a T11:
- T9: POST /api/v1/articles acepta purchase_quantity, purchase_cost, supplier_id,
      serial_tracked y serial_numbers.
- T10: router de seriales (GET, POST, DELETE).
- T11: router registrado en la aplicación.
RF-020, RF-021
"""

from decimal import Decimal

import pytest

from backend.app.models import Article, InventoryMovement, Proveedor, SerialNumber


ARTICULO_BASE = {
    "name": "Auricular",
    "unit_of_measure": "unidad",
    "cost": "0",
    "price": "25.00",
    "active": True,
}


@pytest.fixture
def proveedor_api(test_db):
    prov = Proveedor(nombre="Proveedor API", activo=True)
    test_db.add(prov)
    test_db.commit()
    test_db.refresh(prov)
    return prov


def _crear(client, headers, **extra):
    return client.post("/api/v1/articles", json={**ARTICULO_BASE, **extra}, headers=headers)


# ---------- T9: POST /articles con campos nuevos ----------

class TestT9AltaConCompraApi:
    """T9 | RF-020 | Hecho cuando: POST acepta los campos de compra y devuelve 201."""

    def test_alta_sin_campos_nuevos_funciona_como_spec_002(self, client, headers_admin):
        r = _crear(client, headers_admin, code="API-1")
        assert r.status_code == 201
        assert r.json()["stock"] == "0.000"

    def test_alta_con_compra_genera_movimiento_entrada(self, client, headers_admin, test_db):
        r = _crear(client, headers_admin, code="API-2", purchase_quantity="3",
                   purchase_cost="12.50")
        assert r.status_code == 201
        datos = r.json()
        assert datos["stock"] == "3.000"
        assert datos["cost"] == "12.50"

        mov = test_db.query(InventoryMovement).filter(
            InventoryMovement.article_id == datos["id"]
        ).one()
        assert mov.type == "entrada"
        assert mov.reference == "Alta de artículo"

    def test_compra_sin_costo_es_422(self, client, headers_admin):
        r = _crear(client, headers_admin, code="API-3", purchase_quantity="2")
        assert r.status_code == 422

    def test_supplier_id_inexistente_es_422(self, client, headers_admin):
        r = _crear(client, headers_admin, code="API-4", supplier_id=9999)
        assert r.status_code == 422

    def test_supplier_id_valido_devuelve_201(self, client, headers_admin, proveedor_api):
        r = _crear(client, headers_admin, code="API-5", supplier_id=proveedor_api.id)
        assert r.status_code == 201

    def test_alta_rastreada_crea_seriales(self, client, headers_admin, test_db):
        r = _crear(client, headers_admin, code="API-6", serial_tracked=True,
                   purchase_quantity="2", purchase_cost="5",
                   serial_numbers=["SN-API-1", "SN-API-2"])
        assert r.status_code == 201
        art_id = r.json()["id"]
        assert test_db.query(SerialNumber).filter(SerialNumber.article_id == art_id).count() == 2

    def test_rastreada_sin_seriales_es_422(self, client, headers_admin):
        r = _crear(client, headers_admin, code="API-7", serial_tracked=True,
                   purchase_quantity="2", purchase_cost="5")
        assert r.status_code == 422

    def test_seriales_que_no_coinciden_con_cantidad_es_422(self, client, headers_admin):
        r = _crear(client, headers_admin, code="API-8", serial_tracked=True,
                   purchase_quantity="2", purchase_cost="5", serial_numbers=["SOLO-UNO"])
        assert r.status_code == 422

    def test_serial_duplicado_en_peticion_es_422(self, client, headers_admin):
        r = _crear(client, headers_admin, code="API-9", serial_tracked=True,
                   purchase_quantity="2", purchase_cost="5", serial_numbers=["DUP", "DUP"])
        assert r.status_code == 422

    def test_serial_ya_en_inventario_es_409_y_no_crea_articulo(self, client, headers_admin, test_db):
        primero = _crear(client, headers_admin, code="API-10", serial_tracked=True,
                         purchase_quantity="1", purchase_cost="5", serial_numbers=["YA-USADO"])
        assert primero.status_code == 201

        segundo = _crear(client, headers_admin, code="API-11", serial_tracked=True,
                         purchase_quantity="1", purchase_cost="5", serial_numbers=["YA-USADO"])
        assert segundo.status_code == 409
        assert test_db.query(Article).filter(Article.code == "API-11").count() == 0


# ---------- T10: endpoints de seriales ----------

class TestT10EndpointsSeriales:
    """T10 | RF-021 | Hecho cuando: GET, POST y DELETE de seriales respetan roles y reglas."""

    @pytest.fixture
    def articulo_rastreado(self, client, headers_admin):
        r = _crear(client, headers_admin, code="SER-API", serial_tracked=True,
                   purchase_quantity="2", purchase_cost="4", serial_numbers=["S-A", "S-B"])
        assert r.status_code == 201
        return r.json()["id"]

    def test_listar_seriales_como_admin(self, client, headers_admin, articulo_rastreado):
        r = client.get(f"/api/v1/articles/{articulo_rastreado}/serials", headers=headers_admin)
        assert r.status_code == 200
        seriales = r.json()["serials"]
        assert sorted(s["serial"] for s in seriales) == ["S-A", "S-B"]

    def test_listar_seriales_como_vendedor(self, client, headers_vendedor, articulo_rastreado):
        r = client.get(f"/api/v1/articles/{articulo_rastreado}/serials", headers=headers_vendedor)
        assert r.status_code == 200

    def test_listar_seriales_filtra_por_estado(self, client, headers_admin, articulo_rastreado):
        r = client.get(
            f"/api/v1/articles/{articulo_rastreado}/serials?status=sold", headers=headers_admin
        )
        assert r.status_code == 200
        assert r.json()["serials"] == []

    def test_listar_seriales_articulo_inexistente_es_404(self, client, headers_admin):
        r = client.get("/api/v1/articles/99999/serials", headers=headers_admin)
        assert r.status_code == 404

    def test_agregar_seriales_como_admin(self, client, headers_admin, test_db):
        r = _crear(client, headers_admin, code="SER-ADD", serial_tracked=True)
        art_id = r.json()["id"]

        r2 = client.post(f"/api/v1/articles/{art_id}/serials", headers=headers_admin,
                         json={"serial_numbers": ["NUEVO-1"]})
        assert r2.status_code == 201
        assert test_db.query(SerialNumber).filter(SerialNumber.serial == "NUEVO-1").count() == 1

    def test_agregar_seriales_como_vendedor_es_403(self, client, headers_admin, headers_vendedor, articulo_rastreado):
        r = client.post(f"/api/v1/articles/{articulo_rastreado}/serials", headers=headers_vendedor,
                        json={"serial_numbers": ["NO-PERMITIDO"]})
        assert r.status_code == 403

    def test_retirar_serial_in_stock_como_admin(self, client, headers_admin, articulo_rastreado, test_db):
        serial = test_db.query(SerialNumber).filter(
            SerialNumber.article_id == articulo_rastreado, SerialNumber.serial == "S-A"
        ).one()

        r = client.delete(f"/api/v1/serials/{serial.id}", headers=headers_admin)
        assert r.status_code == 200
        test_db.refresh(serial)
        assert serial.status == "removed"

    def test_retirar_serial_como_vendedor_es_403(self, client, headers_vendedor, articulo_rastreado, test_db):
        serial = test_db.query(SerialNumber).filter(SerialNumber.article_id == articulo_rastreado).first()
        r = client.delete(f"/api/v1/serials/{serial.id}", headers=headers_vendedor)
        assert r.status_code == 403

    def test_retirar_serial_inexistente_es_404(self, client, headers_admin):
        r = client.delete("/api/v1/serials/99999", headers=headers_admin)
        assert r.status_code == 404

    def test_retirar_serial_ya_retirado_es_409(self, client, headers_admin, articulo_rastreado, test_db):
        serial = test_db.query(SerialNumber).filter(SerialNumber.article_id == articulo_rastreado).first()
        assert client.delete(f"/api/v1/serials/{serial.id}", headers=headers_admin).status_code == 200
        assert client.delete(f"/api/v1/serials/{serial.id}", headers=headers_admin).status_code == 409


# ---------- T11: router registrado ----------

class TestT11RouterRegistrado:
    """T11 | RF-021 | Hecho cuando: el router de seriales está incluido en la aplicación."""

    def test_rutas_de_seriales_existen_en_la_app(self, client):
        esquema = client.get("/openapi.json").json()
        paths = esquema["paths"]
        assert "/api/v1/articles/{article_id}/serials" in paths
        assert "/api/v1/serials/{serial_id}" in paths
        assert {"get", "post"} <= set(paths["/api/v1/articles/{article_id}/serials"])
        assert "delete" in paths["/api/v1/serials/{serial_id}"]
