"""
Tests para Fase 9: UI Flet — Artículos, Ajuste de Inventario y Alertas (Spec 002).
Cubre T22, T23:
- T22: Pantallas Flet de artículos, ajuste de inventario y alertas
- T23: Pruebas de integración de UI
"""

import pytest
import flet as ft
from unittest.mock import Mock, patch
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

TOKEN = "token-fase9"
USUARIO_ADMIN = {"id": 1, "correo": "admin@test.com", "rol": "admin", "active": True}


def _page_mock(route="/menu", rol="admin"):
    """Page mock con sesión en dict (compatible con Page de Flet vía helper)."""
    page = Mock(spec=ft.Page)
    page.route = route
    page.session = {"token": TOKEN, "usuario": {"rol": rol, "id": 1}}
    page.update = Mock()
    page.add = Mock()
    page.go = Mock()
    page.navigate = Mock()
    return page


ARTICULO_EJEMPLO = {
    "id": 1, "code": "ART-0001", "barcode": None,
    "name": "Coca-Cola 600ml", "description": None,
    "cost": "12.50", "price": "18.00", "stock": "5.000",
    "minimum_stock": "10.000", "unit_of_measure": "unidad",
    "category": "Bebidas", "active": True
}


class TestAPIClienteArticulos:
    """T22 | RF-010..RF-017 | Hecho cuando: APICliente expone los métodos de la Spec 002."""

    def test_api_cliente_metodos_articulos(self):
        from frontend_legacy.services.api_client import ApiClient

        for metodo in (
            "listar_articulos", "crear_articulo", "obtener_articulo",
            "actualizar_articulo", "eliminar_articulo", "ajustar_inventario",
            "movimientos_articulo", "listar_movimientos", "alertas_stock",
            "estadisticas", "buscar_por_barras", "generar_codigo_barras"
        ):
            assert hasattr(ApiClient, metodo), f"APICliente debe tener {metodo}"


class TestVistaArticulos:
    """T22 | RF-010, RF-011 | Hecho cuando: la pantalla de artículos lista y crea."""

    @patch('frontend_legacy.views.articles.ApiClient')
    def test_instanciable_y_lista_articulos(self, mock_api):
        from frontend_legacy.views.articles import ArticlesView

        page = _page_mock()
        mock_api.return_value.listar_articulos.return_value = {
            "articles": [ARTICULO_EJEMPLO], "total": 1,
            "page": 1, "per_page": 50, "total_pages": 1
        }

        vista = ArticlesView(page)

        assert vista is not None
        mock_api.return_value.listar_articulos.assert_called_once()
        # El artículo del mock aparece en la tabla
        assert vista.tabla.rows, "La tabla debe mostrar los artículos"

    @patch('frontend_legacy.views.articles.ApiClient')
    def test_accion_ajustar_navega_al_articulo_desde_celda(self, mock_api):
        from frontend_legacy.views.articles import ArticlesView

        page = _page_mock()
        mock_api.return_value.listar_articulos.return_value = {
            "articles": [ARTICULO_EJEMPLO], "total": 1,
            "page": 1, "per_page": 50, "total_pages": 1
        }

        vista = ArticlesView(page)
        celda_ajustar = vista.tabla.rows[0].cells[-1]
        area_ajustar = celda_ajustar.content

        assert isinstance(area_ajustar, ft.FilledButton)
        area_ajustar.on_click(None)

        page.navigate.assert_called_once_with("/inventario/1")

    @patch('frontend_legacy.views.articles.ApiClient')
    def test_sin_token_redirige_login(self, mock_api):
        from frontend_legacy.views.articles import ArticlesView

        page = _page_mock()
        page.session = {"usuario": {}}

        vista = ArticlesView(page)

        page.navigate.assert_called_with("/login")
        mock_api.return_value.listar_articulos.assert_not_called()

    @patch('frontend_legacy.views.articles.ApiClient')
    def test_crear_articulo_llama_api(self, mock_api):
        from frontend_legacy.views.articles import ArticlesView

        page = _page_mock()
        mock_api.return_value.listar_articulos.return_value = {
            "articles": [], "total": 0, "page": 1,
            "per_page": 50, "total_pages": 0
        }

        vista = ArticlesView(page)
        vista.txt_nombre.value = "Producto Nuevo"
        vista.txt_unidad.value = "unidad"
        vista.txt_costo.value = "10.00"
        vista.txt_precio.value = "15.00"
        vista.txt_stock_minimo.value = "2.000"
        vista.txt_categoria.value = "General"

        vista.on_crear_click(None)

        mock_api.return_value.crear_articulo.assert_called_once()
        datos = mock_api.return_value.crear_articulo.call_args[0][1]
        assert datos["name"] == "Producto Nuevo"
        assert datos["cost"] == "10.00"


class TestVistaAjusteInventario:
    """T22 | RF-012, RF-014 | Hecho cuando: la pantalla de ajuste funciona."""

    @patch('frontend_legacy.views.inventory.ApiClient')
    def test_instanciable_y_carga_articulo(self, mock_api):
        from frontend_legacy.views.inventory import InventoryAdjustmentView

        page = _page_mock()
        mock_api.return_value.obtener_articulo.return_value = ARTICULO_EJEMPLO
        mock_api.return_value.movimientos_articulo.return_value = {
            "movements": [], "total": 0, "page": 1,
            "per_page": 50, "total_pages": 0
        }

        vista = InventoryAdjustmentView(page, article_id=1)

        assert vista is not None
        mock_api.return_value.obtener_articulo.assert_called_once_with(TOKEN, 1)
        assert vista.txt_articulo.value == "ART-0001 - Coca-Cola 600ml"

    @patch('frontend_legacy.views.inventory.ApiClient')
    def test_ajustar_llama_api_y_muestra_resultado(self, mock_api):
        from frontend_legacy.views.inventory import InventoryAdjustmentView

        page = _page_mock()
        mock_api.return_value.obtener_articulo.return_value = ARTICULO_EJEMPLO
        mock_api.return_value.movimientos_articulo.return_value = {
            "movements": [], "total": 0, "page": 1,
            "per_page": 50, "total_pages": 0
        }
        mock_api.return_value.ajustar_inventario.return_value = {
            "article_id": 1, "previous_cost": "12.50",
            "previous_stock": "5.000", "new_cost": "13.00",
            "new_stock": "25.000", "total_cost": "325.00"
        }

        vista = InventoryAdjustmentView(page, article_id=1)
        vista.txt_costo_compra.value = "13.00"
        vista.txt_cantidad.value = "20.000"

        vista.on_ajustar_click(None)

        mock_api.return_value.ajustar_inventario.assert_called_once_with(
            TOKEN, 1, "13.00", "20.000"
        )
        assert "13.00" in vista.txt_resultado.value
        assert "25.000" in vista.txt_resultado.value

    @patch('frontend_legacy.views.inventory.ApiClient')
    def test_ajustar_vacio_muestra_error(self, mock_api):
        from frontend_legacy.views.inventory import InventoryAdjustmentView

        page = _page_mock()
        mock_api.return_value.obtener_articulo.return_value = ARTICULO_EJEMPLO
        mock_api.return_value.movimientos_articulo.return_value = {
            "movements": [], "total": 0, "page": 1,
            "per_page": 50, "total_pages": 0
        }

        vista = InventoryAdjustmentView(page, article_id=1)
        vista.txt_costo_compra.value = ""
        vista.txt_cantidad.value = ""

        vista.on_ajustar_click(None)

        mock_api.return_value.ajustar_inventario.assert_not_called()
        assert vista.txt_error.value != ""


class TestVistaAlertas:
    """T22 | RF-013 | Hecho cuando: el panel de alertas muestra artículos por agotarse."""

    @patch('frontend_legacy.views.alerts.ApiClient')
    def test_instanciable_y_muestra_alertas(self, mock_api):
        from frontend_legacy.views.alerts import AlertsView

        page = _page_mock()
        mock_api.return_value.alertas_stock.return_value = {
            "alerts": [
                {"id": 1, "code": "ART-0001", "name": "Coca-Cola 600ml",
                 "stock": "5.000", "minimum_stock": "10.000", "unit_of_measure": "unidad"}
            ],
            "total": 1
        }

        vista = AlertsView(page)

        assert vista is not None
        mock_api.return_value.alertas_stock.assert_called_once()
        assert vista.txt_total.value.startswith("1")
        assert vista.tabla.rows, "La tabla debe mostrar las alertas"

    @patch('frontend_legacy.views.alerts.ApiClient')
    def test_sin_alertas_mensaje(self, mock_api):
        from frontend_legacy.views.alerts import AlertsView

        page = _page_mock()
        mock_api.return_value.alertas_stock.return_value = {"alerts": [], "total": 0}

        vista = AlertsView(page)

        assert vista.txt_total.value != ""


class TestNavegacionFase9:
    """T22, T23 | RF-008 | Hecho cuando: el menú enlaza y las rutas existen."""

    @patch('frontend_legacy.views.menu.ApiClient')
    def test_menu_muestra_botones_articulos_y_alertas(self, mock_api):
        from frontend_legacy.views.menu import MenuView

        page = _page_mock(rol="admin")
        mock_api.return_value.get_me.return_value = USUARIO_ADMIN

        vista = MenuView(page)

        assert vista.btn_articulos is not None, "El menú debe enlazar a Artículos"
        assert vista.btn_alertas is not None, "El menú debe enlazar a Alertas"

    @patch('frontend_legacy.views.menu.ApiClient')
    def test_menu_admin_tiene_ajuste_inventario(self, mock_api):
        from frontend_legacy.views.menu import MenuView

        page = _page_mock(rol="admin")
        mock_api.return_value.get_me.return_value = USUARIO_ADMIN

        vista = MenuView(page)

        assert vista.btn_inventario is not None, "Admin debe poder ir al ajuste"

    @patch('frontend_legacy.views.menu.ApiClient')
    def test_menu_vendedor_no_tiene_ajuste_inventario(self, mock_api):
        from frontend_legacy.views.menu import MenuView

        page = _page_mock(rol="vendedor")
        page.session = {"token": TOKEN, "usuario": {"rol": "vendedor", "id": 2}}
        mock_api.return_value.get_me.return_value = {
            "id": 2, "correo": "v@test.com", "rol": "vendedor", "active": True
        }

        vista = MenuView(page)

        assert vista.btn_inventario is None, "Vendedor no debe ajustar inventario"
        # Pero sí puede ver artículos y alertas (lectura)
        assert vista.btn_articulos is not None
        assert vista.btn_alertas is not None

    def test_main_registra_rutas_nuevas(self):
        """Las rutas /articulos, /inventario/{id} y /alertas están en main.py."""
        with open(os.path.join(os.path.dirname(__file__), '..', 'main.py')) as f:
            code = f.read()

        for ruta in ("/articulos", "/inventario", "/alertas"):
            assert ruta in code, f"main.py debe manejar la ruta {ruta}"

    @patch('frontend_legacy.main.InventoryAdjustmentView')
    def test_ruta_inventario_abre_vista_con_id(self, mock_view):
        from frontend_legacy.main import VentasPOSApp

        page = _page_mock()
        app = VentasPOSApp.__new__(VentasPOSApp)
        app.page = page

        app.on_route_change("/inventario/42")

        mock_view.assert_called_once_with(page, article_id=42)


class TestHelperSesion:
    """Helper de sesión compatible con dict y con Session de Flet."""

    def test_obtener_sesion_con_dict(self):
        from frontend_legacy.services.session import obtener_sesion

        page = Mock()
        page.session = {"token": "abc"}

        assert obtener_sesion(page)["token"] == "abc"

    def test_obtener_sesion_con_store(self):
        from frontend_legacy.services.session import obtener_sesion

        page = Mock()
        page.session = Mock()
        page.session.store = {"token": "xyz"}

        assert obtener_sesion(page)["token"] == "xyz"

    def test_guardar_y_limpiar(self):
        from frontend_legacy.services.session import guardar_en_sesion, limpiar_sesion, obtener_sesion

        page = Mock()
        page.session = {}

        guardar_en_sesion(page, "token", "t1")
        assert page.session["token"] == "t1"

        limpiar_sesion(page)
        assert obtener_sesion(page) == {}

    def test_sesion_none_no_crashea(self):
        from frontend_legacy.services.session import obtener_sesion

        page = Mock()
        page.session = None

        assert obtener_sesion(page) == {}
