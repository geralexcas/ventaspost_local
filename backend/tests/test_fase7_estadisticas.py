"""
Tests para Fase 7: Estadísticas de Inventario (Spec 002: Gestión de Artículos e Inventario).
Cubre T18 y T19:
- T18: Servicio de estadísticas de inventario
- T19: Endpoint GET /articulos/statistics
"""

import pytest
from decimal import Decimal

from backend.app.models import Article

# Intentar importar servicio de estadísticas (fallará en TDD RED inicial)
try:
    from backend.app.services.statistics import StatisticsService
except ImportError:
    StatisticsService = None


def _articulo(**kwargs) -> Article:
    base = dict(
        name="Producto",
        cost=Decimal("10.00"),
        price=Decimal("15.00"),
        stock=Decimal("10.000"),
        minimum_stock=Decimal("5.000"),
        unit_of_measure="unidad",
        active=True
    )
    base.update(kwargs)
    if "code" not in base:
        base["code"] = f"ART-{_articulo.n:04d}"
        _articulo.n += 1
    return Article(**base)

_articulo.n = 1


class TestT18ServicioEstadisticas:
    """T18 — Servicio de estadísticas de inventario (RF-017)"""

    def test_01_valor_inventario_suma_stock_por_costo(self, test_db):
        """
        T18 | RF-017 | Hecho cuando:
        valor_inventario = suma de stock * costo sobre artículos activos,
        monto en 2 decimales como string.
        """
        assert StatisticsService is not None, "ServicioEstadisticas no está implementado"

        # 10 * 10.00 = 100.00 ; 20 * 12.50 = 250.00 ; total 350.00
        test_db.add_all([
            _articulo(code="A1", stock=Decimal("10.000"), cost=Decimal("10.00")),
            _articulo(code="A2", stock=Decimal("20.000"), cost=Decimal("12.50")),
        ])
        test_db.commit()

        res = StatisticsService.calcular_estadisticas(test_db)

        assert res["inventory_value"] == "350.00"

    def test_02_valor_inventario_solo_activos(self, test_db):
        """
        T18 | RF-017 | Hecho cuando:
        Los artículos inactivos NO aportan al valor_inventario.
        """
        assert StatisticsService is not None, "ServicioEstadisticas no está implementado"

        test_db.add_all([
            _articulo(code="A1", stock=Decimal("10.000"), cost=Decimal("10.00")),
            _articulo(code="A2", stock=Decimal("100.000"), cost=Decimal("50.00"),
                      active=False),
        ])
        test_db.commit()

        res = StatisticsService.calcular_estadisticas(test_db)

        assert res["inventory_value"] == "100.00"

    def test_03_conteos_totales_activos_inactivos(self, test_db):
        """
        T18 | RF-017 | Hecho cuando:
        total_articulos cuenta todos, total_activos y total_inactivos según activo.
        """
        assert StatisticsService is not None, "ServicioEstadisticas no está implementado"

        test_db.add_all([
            _articulo(code="A1"),
            _articulo(code="A2"),
            _articulo(code="A3", active=False),
        ])
        test_db.commit()

        res = StatisticsService.calcular_estadisticas(test_db)

        assert res["total_articles"] == 3
        assert res["total_active"] == 2
        assert res["total_inactive"] == 1

    def test_04_articulos_agotados(self, test_db):
        """
        T18 | RF-017 | Hecho cuando:
        articulos_agotados cuenta artículos activos con stock = 0.
        Agotados inactivos no cuentan.
        """
        assert StatisticsService is not None, "ServicioEstadisticas no está implementado"

        test_db.add_all([
            _articulo(code="A1", stock=Decimal("0.000")),
            _articulo(code="A2", stock=Decimal("0.000")),
            _articulo(code="A3", stock=Decimal("0.000"), active=False),
            _articulo(code="A4", stock=Decimal("5.000")),
        ])
        test_db.commit()

        res = StatisticsService.calcular_estadisticas(test_db)

        assert res["out_of_stock_articles"] == 2

    def test_05_articulos_bajo_stock(self, test_db):
        """
        T18 | RF-017 | Hecho cuando:
        articulos_bajo_stock cuenta artículos activos con 0 < stock <= stock_minimo.
        """
        assert StatisticsService is not None, "ServicioEstadisticas no está implementado"

        test_db.add_all([
            # bajo stock: 0 < 3 <= 5
            _articulo(code="A1", stock=Decimal("3.000"), minimum_stock=Decimal("5.000")),
            # borde: stock == stock_minimo
            _articulo(code="A2", stock=Decimal("5.000"), minimum_stock=Decimal("5.000")),
            # stock mayor: no cuenta
            _articulo(code="A3", stock=Decimal("10.000"), minimum_stock=Decimal("5.000")),
            # inactivo: no cuenta
            _articulo(code="A4", stock=Decimal("1.000"), minimum_stock=Decimal("5.000"),
                      active=False),
        ])
        test_db.commit()

        res = StatisticsService.calcular_estadisticas(test_db)

        assert res["low_stock_articles"] == 2

    def test_06_bajo_stock_y_agotados_son_disjuntos(self, test_db):
        """
        T18 | RF-017 | Hecho cuando:
        Un artículo con stock = 0 y stock_minimo > 0 cuenta como agotado,
        NO como bajo_stock (que exige 0 < stock).
        """
        assert StatisticsService is not None, "ServicioEstadisticas no está implementado"

        test_db.add(_articulo(code="A1", stock=Decimal("0.000"),
                              minimum_stock=Decimal("5.000")))
        test_db.commit()

        res = StatisticsService.calcular_estadisticas(test_db)

        assert res["out_of_stock_articles"] == 1
        assert res["low_stock_articles"] == 0

    def test_07_categoria_con_mas_articulos(self, test_db):
        """
        T18 | RF-017 | Hecho cuando:
        categoria_con_mas_articulos devuelve la categoría con más artículos
        activos (categoría y cantidad).
        """
        assert StatisticsService is not None, "ServicioEstadisticas no está implementado"

        test_db.add_all([
            _articulo(code="A1", category="Bebidas"),
            _articulo(code="A2", category="Bebidas"),
            _articulo(code="A3", category="Snacks"),
        ])
        test_db.commit()

        res = StatisticsService.calcular_estadisticas(test_db)

        assert res["top_category"] == {
            "category": "Bebidas", "quantity": 2
        }

    def test_08_empate_resuelve_alfabeticamente(self, test_db):
        """
        T18 | RF-017 | Hecho cuando:
        Ante empate, se devuelve la primera categoría alfabéticamente.
        Los inactivos no cuentan para el conteo.
        """
        assert StatisticsService is not None, "ServicioEstadisticas no está implementado"

        test_db.add_all([
            _articulo(code="A1", category="Bebidas"),
            _articulo(code="A2", category="Limpieza"),
            _articulo(code="A3", category="Limpieza", active=False),  # no cuenta
            _articulo(code="A4", category="Snacks"),
        ])
        test_db.commit()

        res = StatisticsService.calcular_estadisticas(test_db)

        assert res["top_category"] == {
            "category": "Bebidas", "quantity": 1
        }

    def test_09_sin_articulos_activos_categoria_null(self, test_db):
        """
        T18 | RF-017 | Hecho cuando:
        Sin artículos activos (o sin categorías), categoria_con_mas_articulos
        es {"categoria": null, "cantidad": 0}.
        """
        assert StatisticsService is not None, "ServicioEstadisticas no está implementado"

        test_db.add_all([
            _articulo(code="A1", active=False),
            _articulo(code="A2", category="Bebidas", active=False),
        ])
        test_db.commit()

        res = StatisticsService.calcular_estadisticas(test_db)

        assert res["top_category"] == {"category": None, "quantity": 0}

    def test_10_catalogo_vacio(self, test_db):
        """
        T18 | RF-017 | Hecho cuando:
        Con catálogo vacío, totales en 0, valor_inventario "0.00" y categoría null.
        """
        assert StatisticsService is not None, "ServicioEstadisticas no está implementado"

        res = StatisticsService.calcular_estadisticas(test_db)

        assert res["total_articles"] == 0
        assert res["total_active"] == 0
        assert res["total_inactive"] == 0
        assert res["inventory_value"] == "0.00"
        assert res["out_of_stock_articles"] == 0
        assert res["low_stock_articles"] == 0
        assert res["top_category"] == {"category": None, "quantity": 0}

    def test_11_sin_categorias_definidas_categoria_null(self, test_db):
        """
        T18 | RF-017 | Hecho cuando:
        Con artículos activos pero sin categoría, categoria_con_mas_articulos
        es {"categoria": null, "cantidad": 0}.
        """
        assert StatisticsService is not None, "ServicioEstadisticas no está implementado"

        test_db.add_all([
            _articulo(code="A1", category=None),
            _articulo(code="A2", category=None),
        ])
        test_db.commit()

        res = StatisticsService.calcular_estadisticas(test_db)

        assert res["top_category"] == {"category": None, "quantity": 0}


@pytest.fixture
def auth_tokens_fase7(test_db):
    """Crea roles, usuario admin y usuario vendedor, y genera tokens de sesión."""
    from backend.app.models import User, Role
    from backend.app.services.auth import AuthService

    rol_admin = Role(nombre="admin", descripcion="Administrador")
    rol_vendedor = Role(nombre="vendedor", descripcion="Vendedor")
    test_db.add_all([rol_admin, rol_vendedor])
    test_db.flush()

    admin = User(
        correo="admin_est@test.com",
        hash_clave=AuthService.hash_clave("admin123"),
        rol_id=rol_admin.id,
        activo=True
    )
    vendedor = User(
        correo="vendedor_est@test.com",
        hash_clave=AuthService.hash_clave("vendedor123"),
        rol_id=rol_vendedor.id,
        activo=True
    )
    test_db.add_all([admin, vendedor])
    test_db.commit()

    token_admin = AuthService.generar_token(test_db, admin.id)
    token_vendedor = AuthService.generar_token(test_db, vendedor.id)

    return {
        "admin_token": token_admin,
        "vendedor_token": token_vendedor,
        "admin_id": admin.id,
        "vendedor_id": vendedor.id
    }


class TestT19EndpointEstadisticas:
    """T19 — Endpoint GET /api/v1/articles/statistics (RF-017)"""

    def _poblar(self, test_db):
        test_db.add_all([
            _articulo(code="A1", category="Bebidas",
                      stock=Decimal("10.000"), cost=Decimal("10.00")),
            _articulo(code="A2", category="Bebidas",
                      stock=Decimal("0.000"), cost=Decimal("8.00"),
                      minimum_stock=Decimal("5.000")),
            _articulo(code="A3", category="Snacks",
                      stock=Decimal("2.000"), cost=Decimal("12.00"),
                      minimum_stock=Decimal("5.000")),
            _articulo(code="A4", active=False,
                      stock=Decimal("50.000"), cost=Decimal("100.00")),
        ])
        test_db.commit()

    def test_01_endpoint_estadisticas_admin(self, test_db, client, auth_tokens_fase7):
        """
        T19 | RF-017 | Hecho cuando:
        GET /api/v1/articles/statistics con admin devuelve el contrato del
        spec con montos en string.
        """
        self._poblar(test_db)
        headers = {"Authorization": f"Bearer {auth_tokens_fase7['admin_token']}"}

        res = client.get("/api/v1/articles/statistics", headers=headers)

        assert res.status_code == 200
        data = res.json()
        assert data["total_articles"] == 4
        assert data["total_active"] == 3
        assert data["total_inactive"] == 1
        # activos: 10*10.00 + 0*8.00 + 2*12.00 = 124.00
        assert data["inventory_value"] == "124.00"
        assert data["out_of_stock_articles"] == 1
        assert data["low_stock_articles"] == 1
        assert data["top_category"] == {
            "category": "Bebidas", "quantity": 2
        }

    def test_02_endpoint_estadisticas_vendedor(self, test_db, client, auth_tokens_fase7):
        """
        T19 | RF-017 | Hecho cuando:
        GET /api/v1/articles/statistics es accesible por vendedor (200).
        """
        self._poblar(test_db)
        headers = {"Authorization": f"Bearer {auth_tokens_fase7['vendedor_token']}"}

        res = client.get("/api/v1/articles/statistics", headers=headers)

        assert res.status_code == 200
        assert res.json()["total_articles"] == 4

    def test_03_endpoint_estadisticas_sin_token_401(self, test_db, client, auth_tokens_fase7):
        """
        T19 | RF-017 | Hecho cuando:
        GET /api/v1/articles/statistics sin token retorna 401.
        """
        res = client.get("/api/v1/articles/statistics")

        assert res.status_code == 401
