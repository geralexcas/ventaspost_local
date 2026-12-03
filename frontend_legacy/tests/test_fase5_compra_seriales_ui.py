"""
Tests para Spec 005, Fase 5 (Frontend): alta de artículo con compra y seriales.
Cubre T20, T21, T22:
- T20: formulario de alta con cantidad, costo, dropdown de proveedor,
  checkbox de serie y campo multilínea de seriales.
- T21: métodos en ApiClient para los campos nuevos y endpoints de seriales.
- T22: pruebas de UI (con mocks de ApiClient y de la página Flet).
RF-020, RF-021
"""

import inspect
import os
import sys
from decimal import Decimal
from unittest.mock import Mock, patch

import flet as ft

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

TOKEN = "token-spec005"
USUARIO_ADMIN = {"id": 1, "correo": "admin@test.com", "rol": "admin", "activo": True}
USUARIO_VENDEDOR = {"id": 2, "correo": "vend@test.com", "rol": "vendedor", "activo": True}

PROVEEDORES = [
    {"id": 7, "nombre": "Distribuidora Norte", "activo": True},
    {"id": 9, "nombre": "Lácteos Sur", "activo": True},
]

SERIAL_EJEMPLO = {
    "id": 31, "article_id": 1, "serial": "SN-001", "status": "in_stock",
    "created_at": "2026-11-25T10:00:00Z",
}


def _page_mock(route="/articulos", rol="admin"):
    page = Mock(spec=ft.Page)
    page.route = route
    page.session = {"token": TOKEN, "usuario": {"rol": rol, "id": 1}}
    page.update = Mock()
    page.add = Mock()
    page.go = Mock()
    page.navigate = Mock()
    return page


def _api_mock(articulos=None, proveedores=None):
    api = Mock()
    api.get_me.return_value = USUARIO_ADMIN
    api.listar_articulos.return_value = {"articles": articulos or [], "total": 0}
    api.listar_proveedores.return_value = {
        "proveedores": proveedores if proveedores is not None else PROVEEDORES
    }
    api.crear_articulo.return_value = {"id": 1}
    api.listar_seriales.return_value = {"serials": []}
    api.agregar_seriales.return_value = {"serials": []}
    api.retirar_serial.return_value = {"id": 31, "status": "removed"}
    return api


def _vista(api, rol="admin"):
    from frontend_legacy.views.articles import ArticlesView

    page = _page_mock(rol=rol)
    usuario = USUARIO_ADMIN if rol == "admin" else USUARIO_VENDEDOR
    api.get_me.return_value = usuario
    with patch('frontend_legacy.views.articles.ApiClient', return_value=api):
        vista = ArticlesView(page)
    return vista, page


def _llenar_base(vista):
    vista.txt_nombre.value = "Leche entera 1L"
    vista.txt_unidad.value = "unidad"
    vista.txt_costo.value = "12.50"
    vista.txt_precio.value = "18.00"


class TestT21ApiClienteCompraSeriales:
    """T21 | RF-021 | Hecho cuando: ApiClient expone campos nuevos y endpoints de seriales."""

    def test_listar_seriales_existe_y_acepta_filtro_status(self):
        from frontend_legacy.services.api_client import ApiClient

        firma = inspect.signature(ApiClient.listar_seriales)
        assert "status" in firma.parameters

    def test_listar_seriales_llama_get_con_filtro(self):
        from frontend_legacy.services.api_client import ApiClient

        api = ApiClient(base_url="http://test")
        with patch.object(api.client, "get") as get:
            get.return_value = Mock(is_success=True, status_code=200)
            get.return_value.json.return_value = {"serials": []}
            api.listar_seriales(TOKEN, 1, status="in_stock")

        assert get.call_args.args[0] == "/api/v1/articles/1/serials"
        assert get.call_args.kwargs["params"] == {"status": "in_stock"}

    def test_agregar_seriales_envia_lista_en_el_cuerpo(self):
        from frontend_legacy.services.api_client import ApiClient

        api = ApiClient(base_url="http://test")
        with patch.object(api.client, "post") as post:
            post.return_value = Mock(is_success=True, status_code=201)
            post.return_value.json.return_value = {"serials": []}
            api.agregar_seriales(TOKEN, 1, ["SN-1", "SN-2"])

        assert post.call_args.args[0] == "/api/v1/articles/1/serials"
        assert post.call_args.kwargs["json"] == {"serial_numbers": ["SN-1", "SN-2"]}

    def test_retirar_serial_llama_delete(self):
        from frontend_legacy.services.api_client import ApiClient

        api = ApiClient(base_url="http://test")
        with patch.object(api.client, "delete") as delete:
            delete.return_value = Mock(is_success=True, status_code=200)
            delete.return_value.json.return_value = {"id": 31, "status": "removed"}
            api.retirar_serial(TOKEN, 31)

        assert delete.call_args.args[0] == "/api/v1/serials/31"

    def test_crear_articulo_envia_campos_de_compra(self):
        from frontend_legacy.services.api_client import ApiClient

        api = ApiClient(base_url="http://test")
        datos = {
            "name": "Leche", "unit_of_measure": "unidad", "cost": "12.50",
            "price": "18.00", "purchase_quantity": "3", "purchase_cost": "12.50",
            "supplier_id": 7, "serial_tracked": True,
            "serial_numbers": ["SN-1", "SN-2", "SN-3"],
        }
        with patch.object(api.client, "post") as post:
            post.return_value = Mock(is_success=True, status_code=201)
            post.return_value.json.return_value = {"id": 1}
            api.crear_articulo(TOKEN, datos)

        assert post.call_args.kwargs["json"] == datos


class TestT20FormularioAlta:
    """T20 | RF-020 | Hecho cuando: el formulario tiene los campos de compra y serie."""

    def test_formulario_tiene_cantidad_y_costo_de_compra(self):
        vista, _ = _vista(_api_mock())

        assert isinstance(vista.txt_compra_cantidad, ft.TextField)
        assert isinstance(vista.txt_compra_costo, ft.TextField)
        assert vista.txt_compra_cantidad.label == "Cantidad comprada"
        assert vista.txt_compra_costo.label == "Costo de compra"

    def test_formulario_tiene_dropdown_de_proveedor_con_opciones(self):
        vista, _ = _vista(_api_mock())

        assert isinstance(vista.dd_proveedor, ft.Dropdown)
        valores = [op.key for op in vista.dd_proveedor.options]
        assert "7" in valores
        assert "9" in valores

    def test_dropdown_de_proveedor_incluye_opcion_sin_proveedor(self):
        vista, _ = _vista(_api_mock())

        assert "" in [op.key for op in vista.dd_proveedor.options]

    def test_formulario_tiene_checkbox_de_serie(self):
        vista, _ = _vista(_api_mock())

        assert isinstance(vista.chk_serie, ft.Checkbox)
        assert vista.chk_serie.value is False

    def test_formulario_tiene_campo_multilinea_de_seriales(self):
        vista, _ = _vista(_api_mock())

        assert isinstance(vista.txt_seriales, ft.TextField)
        assert vista.txt_seriales.multiline is True

    def test_campo_seriales_se_oculta_si_no_hay_rastreo(self):
        vista, _ = _vista(_api_mock())

        assert vista.txt_seriales.visible is False

    def test_marcar_serie_muestra_campo_de_seriales(self):
        vista, _ = _vista(_api_mock())

        vista.chk_serie.value = True
        vista.on_serie_change(None)

        assert vista.txt_seriales.visible is True

    def test_vendedor_no_ve_formulario_de_alta(self):
        vista, _ = _vista(_api_mock(), rol="vendedor")

        assert vista.formulario_visible is False


class TestParseoDeSeriales:
    """Parseo de seriales: una línea o coma por serial, sin vacíos, recortados."""

    def test_separa_por_saltos_de_linea(self):
        from frontend_legacy.views.articles import parsear_seriales

        assert parsear_seriales("SN-1\nSN-2\nSN-3") == ["SN-1", "SN-2", "SN-3"]

    def test_separa_por_comas(self):
        from frontend_legacy.views.articles import parsear_seriales

        assert parsear_seriales("SN-1, SN-2,SN-3") == ["SN-1", "SN-2", "SN-3"]

    def test_recorta_espacios_y_descarta_vacios(self):
        from frontend_legacy.views.articles import parsear_seriales

        assert parsear_seriales("  SN-1 \n\n   \nSN-2  ") == ["SN-1", "SN-2"]

    def test_texto_vacio_devuelve_lista_vacia(self):
        from frontend_legacy.views.articles import parsear_seriales

        assert parsear_seriales("") == []
        assert parsear_seriales(None) == []


class TestT22EnvioYValidacionUI:
    """T22 | RF-020, RF-021 | Hecho cuando: la UI valida y envía la compra y los seriales."""

    def test_alta_con_compra_envia_campos_nuevos(self):
        api = _api_mock()
        vista, _ = _vista(api)
        _llenar_base(vista)
        vista.txt_compra_cantidad.value = "3"
        vista.txt_compra_costo.value = "12.50"
        vista.dd_proveedor.value = "7"

        vista.on_crear_click(None)

        datos = api.crear_articulo.call_args.args[1]
        assert datos["purchase_quantity"] == "3"
        assert datos["purchase_cost"] == "12.50"
        assert datos["supplier_id"] == 7
        assert datos["serial_tracked"] is False

    def test_alta_sin_proveedor_envia_supplier_id_none(self):
        api = _api_mock()
        vista, _ = _vista(api)
        _llenar_base(vista)

        vista.on_crear_click(None)

        datos = api.crear_articulo.call_args.args[1]
        assert datos["supplier_id"] is None

    def test_alta_con_serie_envia_lista_de_seriales(self):
        api = _api_mock()
        vista, _ = _vista(api)
        _llenar_base(vista)
        vista.txt_compra_cantidad.value = "2"
        vista.txt_compra_costo.value = "12.50"
        vista.chk_serie.value = True
        vista.txt_seriales.value = "SN-1\nSN-2"

        vista.on_crear_click(None)

        datos = api.crear_articulo.call_args.args[1]
        assert datos["serial_tracked"] is True
        assert datos["serial_numbers"] == ["SN-1", "SN-2"]

    def test_compra_sin_costo_no_se_envia(self):
        api = _api_mock()
        vista, _ = _vista(api)
        _llenar_base(vista)
        vista.txt_compra_cantidad.value = "3"
        vista.txt_compra_costo.value = ""

        vista.on_crear_click(None)

        api.crear_articulo.assert_not_called()
        assert "costo de compra" in vista.txt_error.value.lower()

    def test_serie_con_cantidad_no_entera_se_rechaza_en_ui(self):
        api = _api_mock()
        vista, _ = _vista(api)
        _llenar_base(vista)
        vista.txt_compra_cantidad.value = "2.5"
        vista.txt_compra_costo.value = "12.50"
        vista.chk_serie.value = True
        vista.txt_seriales.value = "SN-1\nSN-2"

        vista.on_crear_click(None)

        api.crear_articulo.assert_not_called()
        assert "entero" in vista.txt_error.value.lower()

    def test_error_de_backend_se_muestra(self):
        api = _api_mock()
        api.crear_articulo.side_effect = Exception("Error 409: serial SN-1 ya está en stock")
        vista, _ = _vista(api)
        _llenar_base(vista)

        vista.on_crear_click(None)

        assert "serial SN-1 ya está en stock" in vista.txt_error.value

    def test_seriales_no_coincidentes_se_muestran_desde_backend(self):
        api = _api_mock()
        api.crear_articulo.side_effect = Exception(
            "Error 422: se requiere un serial por unidad comprada")
        vista, _ = _vista(api)
        _llenar_base(vista)
        vista.txt_compra_cantidad.value = "3"
        vista.txt_compra_costo.value = "12.50"
        vista.chk_serie.value = True
        vista.txt_seriales.value = "SN-1"

        vista.on_crear_click(None)

        assert "un serial por unidad" in vista.txt_error.value
