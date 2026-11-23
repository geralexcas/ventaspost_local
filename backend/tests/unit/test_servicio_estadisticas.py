"""
T20 — Tests unitarios del servicio de estadísticas (RF-017).
backend/tests/unit/test_servicio_estadisticas.py
"""

import pytest
from decimal import Decimal

from backend.app.models import Article
from backend.app.services.statistics import StatisticsService


class TestServicioEstadisticas:
    """ServicioEstadisticas: valor, agotados, bajo stock y categoría."""

    def test_estadisticas_completas(self, test_db):
        """Contrato completo del RF-017 con datos mixtos."""
        test_db.add_all([
            Article(code="E1", name="Stock sano", active=True,
                     category="Bebidas",
                     cost=Decimal("10.00"), price=Decimal("15.00"),
                     stock=Decimal("10.000"), minimum_stock=Decimal("5.000"),
                     unit_of_measure="unidad"),
            Article(code="E2", name="Bajo stock", active=True,
                     category="Snacks",
                     cost=Decimal("12.00"), price=Decimal("18.00"),
                     stock=Decimal("2.000"), minimum_stock=Decimal("5.000"),
                     unit_of_measure="paquete"),
            Article(code="E3", name="Agotado", active=True,
                     category="Bebidas",
                     cost=Decimal("8.00"), price=Decimal("12.00"),
                     stock=Decimal("0.000"), minimum_stock=Decimal("5.000"),
                     unit_of_measure="unidad"),
            Article(code="E4", name="Inactivo", active=False,
                     category="Bebidas",
                     cost=Decimal("100.00"), price=Decimal("150.00"),
                     stock=Decimal("50.000"), minimum_stock=Decimal("5.000"),
                     unit_of_measure="unidad"),
        ])
        test_db.commit()

        res = StatisticsService.calcular_estadisticas(test_db)

        assert res["total_articles"] == 4
        assert res["total_active"] == 3
        assert res["total_inactive"] == 1
        # 10*10.00 + 2*12.00 + 0*8.00 = 124.00
        assert res["inventory_value"] == "124.00"
        assert res["out_of_stock_articles"] == 1
        assert res["low_stock_articles"] == 1
        assert res["top_category"] == {
            "category": "Bebidas", "quantity": 2
        }

    def test_empate_categorias_alfabetico(self, test_db):
        """Ante empate de categorías gana la primera alfabéticamente."""
        test_db.add_all([
            Article(code="Z1", name="Papelería", active=True, category="Papelería",
                     cost=Decimal("1.00"), price=Decimal("2.00"),
                     stock=Decimal("1.000"), minimum_stock=Decimal("0.000"),
                     unit_of_measure="unidad"),
            Article(code="Z2", name="Bebida", active=True, category="Bebidas",
                     cost=Decimal("1.00"), price=Decimal("2.00"),
                     stock=Decimal("1.000"), minimum_stock=Decimal("0.000"),
                     unit_of_measure="unidad"),
        ])
        test_db.commit()

        res = StatisticsService.calcular_estadisticas(test_db)

        assert res["top_category"] == {
            "category": "Bebidas", "quantity": 1
        }

    def test_catalogo_vacio(self, test_db):
        """Catálogo vacío: todo en 0/None."""
        res = StatisticsService.calcular_estadisticas(test_db)

        assert res["total_articles"] == 0
        assert res["total_active"] == 0
        assert res["total_inactive"] == 0
        assert res["inventory_value"] == "0.00"
        assert res["out_of_stock_articles"] == 0
        assert res["low_stock_articles"] == 0
        assert res["top_category"] == {"category": None, "quantity": 0}

    def test_activos_sin_categoria(self, test_db):
        """Activos sin categoria no generan categoría ganadora."""
        test_db.add(Article(code="E5", name="Sin categoria", active=True,
                             cost=Decimal("1.00"), price=Decimal("2.00"),
                             stock=Decimal("1.000"), minimum_stock=Decimal("0.000"),
                             unit_of_measure="unidad"))
        test_db.commit()

        res = StatisticsService.calcular_estadisticas(test_db)

        assert res["top_category"] == {"category": None, "quantity": 0}
