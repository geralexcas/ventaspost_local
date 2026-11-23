"""
T21 — Tests de integración: roles y permisos en la API (Spec 002).
backend/tests/integration/test_roles_permisos_api.py

Verifica la matriz de roles del spec:
- admin: todo.
- vendedor: lectura (listar, obtener, alertas, estadísticas, buscar-por-barras,
  movimientos de artículo); NO puede crear/actualizar/eliminar/ajustar/importar/
  exportar/generar código de barras ni listar movimientos generales.
- sin token: 401 en todo.
"""

import pytest
from fastapi import HTTPException  # noqa: F401 (documentación del módulo)

from backend.tests.conftest import headers_admin, headers_vendedor


class TestRolesPermisosApi:
    """Matriz de roles admin/vendedor sobre los endpoints de artículos."""

    # ---------- Operaciones de escritura: vendedor NO puede ----------

    def test_vendedor_no_puede_crear_articulo(self, test_db, client, auth_tokens):
        res = client.post("/api/v1/articles", json={
            "name": "X", "unit_of_measure": "unidad",
            "cost": "1.00", "price": "2.00"
        }, headers=headers_vendedor(auth_tokens))
        assert res.status_code == 403

    def test_vendedor_no_puede_actualizar_articulo(self, test_db, client, auth_tokens):
        # Crear como admin para tener un artículo
        client.post("/api/v1/articles", json={
            "name": "X", "unit_of_measure": "unidad",
            "cost": "1.00", "price": "2.00"
        }, headers=headers_admin(auth_tokens))

        res = client.put("/api/v1/articles/1", json={"name": "Y"},
                         headers=headers_vendedor(auth_tokens))
        assert res.status_code == 403

    def test_vendedor_no_puede_eliminar_articulo(self, test_db, client, auth_tokens):
        client.post("/api/v1/articles", json={
            "name": "X", "unit_of_measure": "unidad",
            "cost": "1.00", "price": "2.00"
        }, headers=headers_admin(auth_tokens))

        res = client.delete("/api/v1/articles/1", headers=headers_vendedor(auth_tokens))
        assert res.status_code == 403

    def test_vendedor_no_puede_ajustar_inventario(self, test_db, client, auth_tokens):
        client.post("/api/v1/articles", json={
            "name": "X", "unit_of_measure": "unidad",
            "cost": "1.00", "price": "2.00"
        }, headers=headers_admin(auth_tokens))

        res = client.post("/api/v1/articles/1/adjust-inventory",
                          json={"purchase_cost": "1.00", "quantity": "1.000"},
                          headers=headers_vendedor(auth_tokens))
        assert res.status_code == 403

    def test_vendedor_no_puede_importar_ni_exportar_csv(self, test_db, client, auth_tokens):
        res_export = client.get("/api/v1/articles/export-csv",
                                headers=headers_vendedor(auth_tokens))
        assert res_export.status_code == 403

        csv_bytes = b"id;codigo;nombre\n"
        res_import = client.post("/api/v1/articles/import-csv",
                                 files={"archivo": ("a.csv", csv_bytes, "text/csv")},
                                 headers=headers_vendedor(auth_tokens))
        assert res_import.status_code == 403

    def test_vendedor_no_puede_generar_codigo_barras(self, test_db, client, auth_tokens):
        res = client.post("/api/v1/articles/generate-barcode",
                          headers=headers_vendedor(auth_tokens))
        assert res.status_code == 403

    def test_vendedor_no_puede_listar_movimientos_generales(self, test_db, client, auth_tokens):
        res = client.get("/api/v1/inventory-movements",
                         headers=headers_vendedor(auth_tokens))
        assert res.status_code == 403

    # ---------- Operaciones de lectura: vendedor SÍ puede ----------

    def test_vendedor_puede_leer_articulos_alertas_y_estadisticas(
        self, test_db, client, auth_tokens
    ):
        h_admin = headers_admin(auth_tokens)
        h_vend = headers_vendedor(auth_tokens)

        client.post("/api/v1/articles", json={
            "name": "Coca-Cola", "unit_of_measure": "unidad",
            "cost": "1.00", "price": "2.00",
            "stock": "1.000", "minimum_stock": "5.000"
        }, headers=h_admin)

        for url in (
            "/api/v1/articles",
            "/api/v1/articles/1",
            "/api/v1/articles/stock-alerts",
            "/api/v1/articles/statistics",
            "/api/v1/articles/1/movements",
        ):
            res = client.get(url, headers=h_vend)
            assert res.status_code == 200, f"{url} -> {res.status_code}"

    def test_vendedor_puede_buscar_por_barras(self, test_db, client, auth_tokens):
        from backend.app.models import Article
        from decimal import Decimal

        test_db.add(Article(code="RB-1", name="Producto", active=True,
                             barcode="4006381333931",
                             cost=Decimal("1.00"), price=Decimal("2.00"),
                             stock=Decimal("1.000"), minimum_stock=Decimal("0.000"),
                             unit_of_measure="unidad"))
        test_db.commit()

        res = client.get("/api/v1/articles/search-by-barcode/4006381333931",
                         headers=headers_vendedor(auth_tokens))
        assert res.status_code == 200
        assert res.json()["code"] == "RB-1"

    # ---------- Admin puede todo ----------

    def test_admin_puede_crear_ajustar_y_eliminar(self, test_db, client, auth_tokens):
        h = headers_admin(auth_tokens)

        res_crear = client.post("/api/v1/articles", json={
            "name": "Producto Admin", "unit_of_measure": "unidad",
            "cost": "1.00", "price": "2.00",
            "stock": "0.000", "minimum_stock": "0.000"
        }, headers=h)
        assert res_crear.status_code == 201
        art_id = res_crear.json()["id"]

        res_ajuste = client.post(f"/api/v1/articles/{art_id}/adjust-inventory",
                                 json={"purchase_cost": "2.00", "quantity": "3.000"},
                                 headers=h)
        assert res_ajuste.status_code == 200

        res_eliminar = client.delete(f"/api/v1/articles/{art_id}", headers=h)
        assert res_eliminar.status_code == 200

    # ---------- Sin token: 401 ----------

    def test_sin_token_401_en_endpoints_protegidos(self, test_db, client, auth_tokens):
        for metodo, url, kwargs in (
            ("get", "/api/v1/articles", {}),
            ("get", "/api/v1/articles/stock-alerts", {}),
            ("get", "/api/v1/articles/statistics", {}),
            ("get", "/api/v1/inventory-movements", {}),
            ("get", "/api/v1/articles/export-csv", {}),
            ("post", "/api/v1/articles", {
                "json": {"name": "X", "unit_of_measure": "u",
                         "cost": "1.00", "price": "2.00"}}),
            ("post", "/api/v1/articles/generate-barcode", {}),
        ):
            res = getattr(client, metodo)(url, **kwargs)
            assert res.status_code == 401, f"{metodo.upper()} {url} -> {res.status_code}"
