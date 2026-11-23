"""
T20 — Tests unitarios del servicio de alertas de stock mínimo (RF-013).
backend/tests/unit/test_servicio_alertas.py
"""

import pytest
from decimal import Decimal

from backend.app.models import Article
from backend.app.services.alerts import AlertService


class TestServicioAlertas:
    """ServicioAlertas: consulta de artículos con stock bajo."""

    def test_solo_activos_con_stock_menor_o_igual_minimo(self, test_db):
        """Regla principal: activos con stock <= stock_minimo; otros fuera."""
        test_db.add_all([
            Article(code="AL1", name="Bajo", active=True,
                     cost=Decimal("1.00"), price=Decimal("2.00"),
                     stock=Decimal("2.000"), minimum_stock=Decimal("5.000"),
                     unit_of_measure="unidad"),
            Article(code="AL2", name="Borde", active=True,
                     cost=Decimal("1.00"), price=Decimal("2.00"),
                     stock=Decimal("5.000"), minimum_stock=Decimal("5.000"),
                     unit_of_measure="unidad"),
            Article(code="AL3", name="Suficiente", active=True,
                     cost=Decimal("1.00"), price=Decimal("2.00"),
                     stock=Decimal("6.000"), minimum_stock=Decimal("5.000"),
                     unit_of_measure="unidad"),
            Article(code="AL4", name="Inactivo", active=False,
                     cost=Decimal("1.00"), price=Decimal("2.00"),
                     stock=Decimal("1.000"), minimum_stock=Decimal("5.000"),
                     unit_of_measure="unidad"),
        ])
        test_db.commit()

        res = AlertService.consultar_alertas_stock(test_db)

        assert res["total"] == 2
        assert {a["code"] for a in res["alerts"]} == {"AL1", "AL2"}

    def test_caso_borde_stock_cero_minimo_cero(self, test_db):
        """stock=0 con stock_minimo=0 cumple 0 <= 0 y aparece en alertas."""
        test_db.add(Article(
            code="AL0", name="Agotado sin mínimo", active=True,
            cost=Decimal("1.00"), price=Decimal("2.00"),
            stock=Decimal("0.000"), minimum_stock=Decimal("0.000"),
            unit_of_measure="unidad"
        ))
        test_db.commit()

        res = AlertService.consultar_alertas_stock(test_db)

        assert res["total"] == 1
        assert res["alerts"][0]["stock"] == "0.000"
        assert res["alerts"][0]["minimum_stock"] == "0.000"

    def test_filtro_categoria(self, test_db):
        """El filtro por categoría restringe las alertas."""
        test_db.add_all([
            Article(code="ALB", name="Refresco", active=True,
                     cost=Decimal("1.00"), price=Decimal("2.00"),
                     stock=Decimal("1.000"), minimum_stock=Decimal("5.000"),
                     unit_of_measure="unidad", category="Bebidas"),
            Article(code="ALS", name="Papas", active=True,
                     cost=Decimal("1.00"), price=Decimal("2.00"),
                     stock=Decimal("1.000"), minimum_stock=Decimal("5.000"),
                     unit_of_measure="paquete", category="Snacks"),
        ])
        test_db.commit()

        res_bebidas = AlertService.consultar_alertas_stock(test_db, category="Bebidas")
        assert res_bebidas["total"] == 1
        assert res_bebidas["alerts"][0]["code"] == "ALB"

        res_otra = AlertService.consultar_alertas_stock(test_db, category="Limpieza")
        assert res_otra == {"alerts": [], "total": 0}

    def test_paginacion(self, test_db):
        """Paginación: total estable y ventana de resultados correcta."""
        for i in range(4):
            test_db.add(Article(
                code=f"ALP{i}", name=f"Producto {i}", active=True,
                cost=Decimal("1.00"), price=Decimal("2.00"),
                stock=Decimal("1.000"), minimum_stock=Decimal("5.000"),
                unit_of_measure="unidad"
            ))
        test_db.commit()

        res = AlertService.consultar_alertas_stock(test_db, page=2, per_page=3)

        assert res["total"] == 4
        assert len(res["alerts"]) == 1
        assert res["alerts"][0]["code"] == "ALP3"

    def test_formato_campos_alerta(self, test_db):
        """Cada alerta tiene id, codigo, nombre, stock/stock_minimo string y unidad."""
        art = Article(code="ALF", name="Formateado", active=True,
                       cost=Decimal("1.00"), price=Decimal("2.00"),
                       stock=Decimal("1.500"), minimum_stock=Decimal("2.000"),
                       unit_of_measure="kg")
        test_db.add(art)
        test_db.commit()

        res = AlertService.consultar_alertas_stock(test_db)

        alerta = res["alerts"][0]
        assert alerta["id"] == art.id
        assert alerta["code"] == "ALF"
        assert alerta["name"] == "Formateado"
        assert alerta["stock"] == "1.500"
        assert alerta["minimum_stock"] == "2.000"
        assert alerta["unit_of_measure"] == "kg"
