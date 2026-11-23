"""
T21 — Test de integración: flujo completo de API (Spec 002).
backend/tests/integration/test_flujo_completo_api.py

Recorre el ciclo de vida completo:
crear artículo -> ajustar inventario -> alertas -> estadísticas ->
buscar por barras -> movimientos -> exportar CSV -> importar CSV -> eliminar.
"""

import io
import csv
import pytest
from decimal import Decimal

from backend.app.models import Article
from backend.tests.conftest import headers_admin, headers_vendedor

EAN = "4006381333931"


class TestFlujoCompletoApi:
    """Flujo completo de gestión de artículos e inventario por la API."""

    def test_ciclo_de_vida_completo(self, test_db, client, auth_tokens):
        """El flujo completo funciona de punta a punta con datos coherentes."""
        h = headers_admin(auth_tokens)

        # 1. Crear artículo
        res_crear = client.post("/api/v1/articles", json={
            "name": "Coca-Cola 600ml",
            "unit_of_measure": "unidad",
            "cost": "12.50",
            "price": "18.00",
            "stock": "0.000",
            "minimum_stock": "10.000",
            "category": "Bebidas",
            "code": "ART-FLUJO"
        }, headers=h)
        assert res_crear.status_code == 201, res_crear.text
        article_id = res_crear.json()["id"]

        # 2. Ajustar inventario (entrada de compra)
        res_ajuste = client.post(f"/api/v1/articles/{article_id}/adjust-inventory",
                                 json={"purchase_cost": "13.00", "quantity": "5.000"},
                                 headers=h)
        assert res_ajuste.status_code == 200, res_ajuste.text
        datos_ajuste = res_ajuste.json()
        assert datos_ajuste["new_cost"] == "13.00"
        assert datos_ajuste["new_stock"] == "5.000"

        # 3. Alertas: stock 5.000 <= mínimo 10.000 -> en alerta
        res_alertas = client.get("/api/v1/articles/stock-alerts", headers=h)
        assert res_alertas.status_code == 200
        codigos = [a["code"] for a in res_alertas.json()["alerts"]]
        assert "ART-FLUJO" in codigos

        # 4. Estadísticas reflejan el estado
        res_est = client.get("/api/v1/articles/statistics", headers=h)
        assert res_est.status_code == 200
        estadisticas = res_est.json()
        assert estadisticas["total_articles"] == 1
        assert estadisticas["inventory_value"] == "65.00"  # 5.000 * 13.00

        # 5. Buscar por código de barras (asignado vía BD para el flujo)
        art = test_db.query(Article).filter_by(id=article_id).one()
        art.barcode = EAN
        test_db.commit()
        res_barras = client.get(f"/api/v1/articles/search-by-barcode/{EAN}", headers=h)
        assert res_barras.status_code == 200
        assert res_barras.json()["id"] == article_id

        # 6. Movimientos del artículo
        res_movs = client.get(f"/api/v1/articles/{article_id}/movements", headers=h)
        assert res_movs.status_code == 200
        assert res_movs.json()["total"] == 1

        # 7. Listado general de movimientos (admin)
        res_movs_all = client.get("/api/v1/inventory-movements", headers=h)
        assert res_movs_all.status_code == 200
        assert res_movs_all.json()["total"] == 1

        # 8. Exportar CSV y reimportar lo exportado (crea un segundo artículo)
        res_export = client.get("/api/v1/articles/export-csv", headers=h)
        assert res_export.status_code == 200
        contenido = res_export.content.decode("utf-8")
        filas = list(csv.reader(io.StringIO(contenido), delimiter=";"))
        assert filas[0][0] == "id"

        # Modificar el CSV para importar como artículo nuevo
        row = filas[1][:]
        row[1] = "ART-IMPORTADO"
        row[0] = ""
        row[2] = ""  # sin codigo_barras: el original ya está asignado al artículo fuente
        lineas = [";".join(filas[0]), ";".join(row)]
        csv_importar = ("\n".join(lineas) + "\n").encode("utf-8")

        res_import = client.post("/api/v1/articles/import-csv",
                                 files={"archivo": ("articulos.csv", csv_importar, "text/csv")},
                                 headers=h)
        assert res_import.status_code == 200, res_import.text
        resumen = res_import.json()
        assert resumen["created"] == 1
        assert test_db.query(Article).filter_by(code="ART-IMPORTADO").count() == 1

        # 9. Eliminar el artículo original (soft-delete: tiene movimientos)
        res_eliminar = client.delete(f"/api/v1/articles/{article_id}", headers=h)
        assert res_eliminar.status_code == 200
        art_db = test_db.query(Article).filter_by(id=article_id).one()
        assert art_db.active is False
