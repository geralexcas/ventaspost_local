"""
Tests para Fase 4: Alertas de Stock Mínimo (Spec 002: Gestión de Artículos e Inventario).
Cubre T12:
- T12: Servicio de alertas de stock mínimo (backend/app/services/alerts.py)
  - Consulta artículos con stock <= stock_minimo y activo=true
  - Caso stock=0 y stock_minimo=0 (0 <= 0 se cumple)
  - Artículos inactivos ignorados
  - Filtro por categoría
  - Paginación
  - Sin alertas retorna [] y total 0
"""

import pytest
from decimal import Decimal
from backend.app.models import Article

# Intentar importar servicio de alertas (fallará en TDD RED inicial)
try:
    from backend.app.services.alerts import AlertService
except ImportError:
    AlertService = None


class TestT12ServicioAlertasStock:
    """T12 — Servicio de alertas de stock mínimo (RF-013)"""

    def test_01_alertas_articulos_stock_menor_o_igual(self, test_db):
        """
        T12 | RF-013 | Hecho cuando:
        Se listan artículos con stock <= stock_minimo y activo=true.
        Artículos con stock > stock_minimo no deben incluirse.
        """
        assert AlertService is not None, "ServicioAlertas no está implementado"

        # Articulo 1: stock (5.000) < stock_minimo (10.000) -> ALERTA
        art1 = Article(
            code="ART-0001",
            name="Coca-Cola 600ml",
            cost=Decimal("12.50"),
            price=Decimal("18.00"),
            stock=Decimal("5.000"),
            minimum_stock=Decimal("10.000"),
            unit_of_measure="unidad",
            category="Bebidas",
            active=True
        )
        # Articulo 2: stock (10.000) == stock_minimo (10.000) -> ALERTA
        art2 = Article(
            code="ART-0002",
            name="Agua Mineral 1L",
            cost=Decimal("8.00"),
            price=Decimal("12.00"),
            stock=Decimal("10.000"),
            minimum_stock=Decimal("10.000"),
            unit_of_measure="unidad",
            category="Bebidas",
            active=True
        )
        # Articulo 3: stock (15.000) > stock_minimo (10.000) -> NO ALERTA
        art3 = Article(
            code="ART-0003",
            name="Jugo de Naranja 500ml",
            cost=Decimal("9.00"),
            price=Decimal("14.00"),
            stock=Decimal("15.000"),
            minimum_stock=Decimal("10.000"),
            unit_of_measure="unidad",
            category="Bebidas",
            active=True
        )

        test_db.add_all([art1, art2, art3])
        test_db.commit()

        resultado = AlertService.consultar_alertas_stock(test_db)

        assert resultado["total"] == 2
        codigos = [item["code"] for item in resultado["alerts"]]
        assert "ART-0001" in codigos
        assert "ART-0002" in codigos
        assert "ART-0003" not in codigos

    def test_02_caso_borde_stock_cero_y_stock_minimo_cero(self, test_db):
        """
        T12 | RF-013 | Hecho cuando:
        Si stock = 0 y stock_minimo = 0, la condición 0 <= 0 se cumple y aparece en alertas.
        """
        assert AlertService is not None, "ServicioAlertas no está implementado"

        art = Article(
            code="ART-0004",
            name="Producto Agotado Sin Mínimo",
            cost=Decimal("5.00"),
            price=Decimal("10.00"),
            stock=Decimal("0.000"),
            minimum_stock=Decimal("0.000"),
            unit_of_measure="pieza",
            active=True
        )
        test_db.add(art)
        test_db.commit()

        resultado = AlertService.consultar_alertas_stock(test_db)

        assert resultado["total"] == 1
        assert resultado["alerts"][0]["code"] == "ART-0004"
        assert resultado["alerts"][0]["stock"] == "0.000"
        assert resultado["alerts"][0]["minimum_stock"] == "0.000"

    def test_03_articulos_inactivos_no_generan_alerta(self, test_db):
        """
        T12 | RF-013 | Hecho cuando:
        Artículos con stock <= stock_minimo pero activo=false NO aparecen en alertas.
        """
        assert AlertService is not None, "ServicioAlertas no está implementado"

        art_inactivo = Article(
            code="ART-0005",
            name="Producto Descontinuado",
            cost=Decimal("20.00"),
            price=Decimal("30.00"),
            stock=Decimal("1.000"),
            minimum_stock=Decimal("10.000"),
            unit_of_measure="unidad",
            active=False
        )
        test_db.add(art_inactivo)
        test_db.commit()

        resultado = AlertService.consultar_alertas_stock(test_db)

        assert resultado["total"] == 0
        assert resultado["alerts"] == []

    def test_04_filtro_por_categoria(self, test_db):
        """
        T12 | RF-013 | Hecho cuando:
        Se soporta filtro por categoría devolviendo solo las alertas correspondientes.
        """
        assert AlertService is not None, "ServicioAlertas no está implementado"

        art_bebida = Article(
            code="ART-BEB",
            name="Refresco Cola",
            cost=Decimal("10.00"),
            price=Decimal("15.00"),
            stock=Decimal("2.000"),
            minimum_stock=Decimal("10.000"),
            unit_of_measure="unidad",
            category="Bebidas",
            active=True
        )
        art_snack = Article(
            code="ART-SNK",
            name="Papas Fritas",
            cost=Decimal("12.00"),
            price=Decimal("18.00"),
            stock=Decimal("3.000"),
            minimum_stock=Decimal("15.000"),
            unit_of_measure="paquete",
            category="Snacks",
            active=True
        )
        test_db.add_all([art_bebida, art_snack])
        test_db.commit()

        # Filtrar por "Bebidas"
        res_bebidas = AlertService.consultar_alertas_stock(test_db, category="Bebidas")
        assert res_bebidas["total"] == 1
        assert res_bebidas["alerts"][0]["code"] == "ART-BEB"

        # Filtrar por "Snacks"
        res_snacks = AlertService.consultar_alertas_stock(test_db, category="Snacks")
        assert res_snacks["total"] == 1
        assert res_snacks["alerts"][0]["code"] == "ART-SNK"

        # Filtrar por categoría inexistente
        res_vacio = AlertService.consultar_alertas_stock(test_db, category="Limpieza")
        assert res_vacio["total"] == 0
        assert res_vacio["alerts"] == []

    def test_05_paginacion_alertas(self, test_db):
        """
        T12 | RF-013 | Hecho cuando:
        Se soporta paginación con pagina y por_pagina.
        """
        assert AlertService is not None, "ServicioAlertas no está implementado"

        # Crear 5 artículos en alerta
        for i in range(5):
            art = Article(
                code=f"ART-PAG-{i+1}",
                name=f"Producto Alerta {i+1}",
                cost=Decimal("10.00"),
                price=Decimal("15.00"),
                stock=Decimal("1.000"),
                minimum_stock=Decimal("5.000"),
                unit_of_measure="unidad",
                active=True
            )
            test_db.add(art)
        test_db.commit()

        # Página 1, 2 por página
        res_p1 = AlertService.consultar_alertas_stock(test_db, page=1, per_page=2)
        assert res_p1["total"] == 5
        assert len(res_p1["alerts"]) == 2
        assert res_p1["alerts"][0]["code"] == "ART-PAG-1"
        assert res_p1["alerts"][1]["code"] == "ART-PAG-2"

        # Página 2, 2 por página
        res_p2 = AlertService.consultar_alertas_stock(test_db, page=2, per_page=2)
        assert res_p2["total"] == 5
        assert len(res_p2["alerts"]) == 2
        assert res_p2["alerts"][0]["code"] == "ART-PAG-3"
        assert res_p2["alerts"][1]["code"] == "ART-PAG-4"

        # Página 3, 2 por página (última con 1 elemento)
        res_p3 = AlertService.consultar_alertas_stock(test_db, page=3, per_page=2)
        assert res_p3["total"] == 5
        assert len(res_p3["alerts"]) == 1
        assert res_p3["alerts"][0]["code"] == "ART-PAG-5"

    def test_06_sin_alertas_devuelve_lista_vacia_y_cero(self, test_db):
        """
        T12 | RF-013 | Hecho cuando:
        Si no hay alertas, devuelve 'alertas': [] y 'total': 0.
        """
        assert AlertService is not None, "ServicioAlertas no está implementado"

        resultado = AlertService.consultar_alertas_stock(test_db)
        assert resultado["alerts"] == []
        assert resultado["total"] == 0

    def test_07_formato_campos_alerta_spec(self, test_db):
        """
        T12 | RF-013 | Hecho cuando:
        Cada alerta contiene id, codigo, nombre, stock (3 decimales string),
        stock_minimo (3 decimales string) y unidad_medida.
        """
        assert AlertService is not None, "ServicioAlertas no está implementado"

        art = Article(
            code="ART-SPEC-01",
            name="Coca-Cola 600ml",
            cost=Decimal("12.50"),
            price=Decimal("18.00"),
            stock=Decimal("5.000"),
            minimum_stock=Decimal("10.000"),
            unit_of_measure="unidad",
            category="Bebidas",
            active=True
        )
        test_db.add(art)
        test_db.commit()

        resultado = AlertService.consultar_alertas_stock(test_db)
        assert resultado["total"] == 1
        alerta = resultado["alerts"][0]

        assert alerta["id"] == art.id
        assert alerta["code"] == "ART-SPEC-01"
        assert alerta["name"] == "Coca-Cola 600ml"
        assert alerta["stock"] == "5.000"
        assert alerta["minimum_stock"] == "10.000"
        assert alerta["unit_of_measure"] == "unidad"


@pytest.fixture
def auth_tokens_fase4(test_db):
    """Crea roles, usuario admin y usuario vendedor, y genera tokens de sesión."""
    from backend.app.models import User, Role
    from backend.app.services.auth import AuthService

    rol_admin = Role(nombre="admin", descripcion="Administrador")
    rol_vendedor = Role(nombre="vendedor", descripcion="Vendedor")
    test_db.add_all([rol_admin, rol_vendedor])
    test_db.flush()

    admin = User(
        correo="admin_alertas@test.com",
        hash_clave=AuthService.hash_clave("admin123"),
        rol_id=rol_admin.id,
        activo=True
    )
    vendedor = User(
        correo="vendedor_alertas@test.com",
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


class TestT13EndpointAlertasStock:
    """T13 — Endpoint GET /api/v1/articles/stock-alerts (RF-013)"""

    def _crear_articulos_alerta(self, test_db):
        """Crea 2 artículos en alerta y 1 con stock suficiente."""
        art1 = Article(
            code="ART-EP-0001",
            name="Coca-Cola 600ml",
            cost=Decimal("12.50"),
            price=Decimal("18.00"),
            stock=Decimal("5.000"),
            minimum_stock=Decimal("10.000"),
            unit_of_measure="unidad",
            category="Bebidas",
            active=True
        )
        art2 = Article(
            code="ART-EP-0002",
            name="Papas Fritas",
            cost=Decimal("12.00"),
            price=Decimal("18.00"),
            stock=Decimal("0.000"),
            minimum_stock=Decimal("5.000"),
            unit_of_measure="paquete",
            category="Snacks",
            active=True
        )
        art3 = Article(
            code="ART-EP-0003",
            name="Jugo de Naranja",
            cost=Decimal("9.00"),
            price=Decimal("14.00"),
            stock=Decimal("50.000"),
            minimum_stock=Decimal("10.000"),
            unit_of_measure="unidad",
            active=True
        )
        test_db.add_all([art1, art2, art3])
        test_db.commit()
        return art1, art2, art3

    def test_01_endpoint_devuelve_alertas_con_total(self, test_db, client, auth_tokens_fase4):
        """
        T13 | RF-013 | Hecho cuando:
        GET /api/v1/articles/stock-alerts devuelve la lista de alertas con total.
        """
        art1, art2, _ = self._crear_articulos_alerta(test_db)
        headers = {"Authorization": f"Bearer {auth_tokens_fase4['admin_token']}"}

        res = client.get("/api/v1/articles/stock-alerts", headers=headers)

        assert res.status_code == 200
        data = res.json()
        assert data["total"] == 2
        assert len(data["alerts"]) == 2
        codigos = [a["code"] for a in data["alerts"]]
        assert "ART-EP-0001" in codigos
        assert "ART-EP-0002" in codigos
        assert "ART-EP-0003" not in codigos

    def test_02_endpoint_formato_campos_spec(self, test_db, client, auth_tokens_fase4):
        """
        T13 | RF-013 | Hecho cuando:
        Cada alerta del endpoint contiene id, codigo, nombre, stock (3 decimales
        string), stock_minimo (3 decimales string) y unidad_medida.
        """
        art1, _, _ = self._crear_articulos_alerta(test_db)
        headers = {"Authorization": f"Bearer {auth_tokens_fase4['admin_token']}"}

        res = client.get("/api/v1/articles/stock-alerts", headers=headers)

        assert res.status_code == 200
        alerta = res.json()["alerts"][0]
        assert alerta["id"] == art1.id
        assert alerta["code"] == "ART-EP-0001"
        assert alerta["name"] == "Coca-Cola 600ml"
        assert alerta["stock"] == "5.000"
        assert alerta["minimum_stock"] == "10.000"
        assert alerta["unit_of_measure"] == "unidad"

    def test_03_endpoint_filtro_por_categoria(self, test_db, client, auth_tokens_fase4):
        """
        T13 | RF-013 | Hecho cuando:
        El endpoint soporta filtro opcional por categoria.
        """
        self._crear_articulos_alerta(test_db)
        headers = {"Authorization": f"Bearer {auth_tokens_fase4['admin_token']}"}

        res = client.get(
            "/api/v1/articles/stock-alerts",
            params={"category": "Snacks"},
            headers=headers
        )

        assert res.status_code == 200
        data = res.json()
        assert data["total"] == 1
        assert data["alerts"][0]["code"] == "ART-EP-0002"

    def test_04_endpoint_paginacion(self, test_db, client, auth_tokens_fase4):
        """
        T13 | RF-013 | Hecho cuando:
        El endpoint soporta paginacion con pagina y por_pagina.
        """
        self._crear_articulos_alerta(test_db)
        headers = {"Authorization": f"Bearer {auth_tokens_fase4['admin_token']}"}

        res = client.get(
            "/api/v1/articles/stock-alerts",
            params={"page": 1, "per_page": 1},
            headers=headers
        )

        assert res.status_code == 200
        data = res.json()
        assert data["total"] == 2
        assert len(data["alerts"]) == 1

    def test_05_endpoint_sin_alertas_devuelve_vacio_y_cero(self, test_db, client, auth_tokens_fase4):
        """
        T13 | RF-013 | Hecho cuando:
        Si no hay alertas, devuelve "alertas": [] y "total": 0.
        """
        headers = {"Authorization": f"Bearer {auth_tokens_fase4['admin_token']}"}

        res = client.get("/api/v1/articles/stock-alerts", headers=headers)

        assert res.status_code == 200
        data = res.json()
        assert data["alerts"] == []
        assert data["total"] == 0

    def test_06_endpoint_accesible_por_vendedor(self, test_db, client, auth_tokens_fase4):
        """
        T13 | RF-013 | Hecho cuando:
        El endpoint es accesible por admin y vendedor (200 para ambos).
        """
        self._crear_articulos_alerta(test_db)
        headers_vendedor = {"Authorization": f"Bearer {auth_tokens_fase4['vendedor_token']}"}
        headers_admin = {"Authorization": f"Bearer {auth_tokens_fase4['admin_token']}"}

        res_vend = client.get("/api/v1/articles/stock-alerts", headers=headers_vendedor)
        res_adm = client.get("/api/v1/articles/stock-alerts", headers=headers_admin)

        assert res_vend.status_code == 200
        assert res_adm.status_code == 200
        assert res_vend.json()["total"] == 2

    def test_07_endpoint_sin_token_devuelve_401(self, test_db, client, auth_tokens_fase4):
        """
        T13 | RF-013 | Hecho cuando:
        Sin token de autenticación el endpoint devuelve 401.
        """
        self._crear_articulos_alerta(test_db)

        res = client.get("/api/v1/articles/stock-alerts")

        assert res.status_code == 401
