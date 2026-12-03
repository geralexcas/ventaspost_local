"""
Tests para Spec 006, Fase 5 (Frontend): datos fiscales y bancarios del proveedor.
Cubre T27, T28, T29:
- T27: campos `nit` y `cuenta_bancaria` en formulario y tabla de proveedores.
- T28: APICliente acepta `nit` y `cuenta_bancaria` (crear, actualizar) y filtro `nit`.
- T29: envío y visualización de los campos nuevos.
RF-063
"""

import inspect
import os
import sys
from unittest.mock import Mock, patch

import flet as ft
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

TOKEN = "token-spec006"
USUARIO_ADMIN = {"id": 1, "correo": "admin@test.com", "rol": "admin", "activo": True}

PROVEEDOR_EJEMPLO = {
    "id": 7,
    "nombre": "Distribuidora Norte",
    "contacto": "Ana",
    "telefono": "555-1234",
    "email": "ana@norte.test",
    "direccion": "Calle 1",
    "condiciones_pago": "30 días",
    "activo": True,
    "nit": "12-345-678",
    "cuenta_bancaria": "ES9121000418450200051332",
}


def _page_mock(route="/proveedores"):
    page = Mock(spec=ft.Page)
    page.route = route
    page.session = {"token": TOKEN, "usuario": {"rol": "admin", "id": 1}}
    page.update = Mock()
    page.add = Mock()
    page.go = Mock()
    page.navigate = Mock()
    return page


def _api_mock(proveedores=None):
    api = Mock()
    api.get_me.return_value = USUARIO_ADMIN
    api.listar_proveedores.return_value = {"proveedores": proveedores or []}
    api.crear_proveedor.return_value = {"id": 8}
    api.actualizar_proveedor.return_value = {"id": 7}
    return api


def _vista(api, proveedores=None):
    from frontend_legacy.views.proveedores import ProveedoresView

    page = _page_mock()
    with patch('frontend_legacy.views.proveedores.ApiClient', return_value=api):
        vista = ProveedoresView(page)
    return vista, page


def _textos_de_fila(fila: ft.DataRow):
    return [c.content.value for c in fila.cells if isinstance(c.content, ft.Text)]


class TestT28ApiClienteNitCuenta:
    """T28 | RF-063 | Hecho cuando: APICliente envía nit y cuenta_bancaria."""

    def test_crear_proveedor_acepta_nit_y_cuenta(self):
        from frontend_legacy.services.api_client import ApiClient

        firma = inspect.signature(ApiClient.crear_proveedor)
        assert "nit" in firma.parameters
        assert "cuenta_bancaria" in firma.parameters

    def test_actualizar_proveedor_acepta_nit_y_cuenta(self):
        from frontend_legacy.services.api_client import ApiClient

        firma = inspect.signature(ApiClient.actualizar_proveedor)
        assert "nit" in firma.parameters
        assert "cuenta_bancaria" in firma.parameters

    def test_listar_proveedores_acepta_filtro_nit(self):
        from frontend_legacy.services.api_client import ApiClient

        firma = inspect.signature(ApiClient.listar_proveedores)
        assert "nit" in firma.parameters

    def test_crear_envia_nit_y_cuenta_en_el_cuerpo(self):
        from frontend_legacy.services.api_client import ApiClient

        api = ApiClient(base_url="http://test")
        with patch.object(api.client, "post") as post:
            post.return_value = Mock(is_success=True, status_code=201)
            post.return_value.json.return_value = {"id": 1}
            api.crear_proveedor(TOKEN, "Norte", nit="12-345-678",
                                cuenta_bancaria="ES9121000418450200051332")

        cuerpo = post.call_args.kwargs["json"]
        assert cuerpo["nit"] == "12-345-678"
        assert cuerpo["cuenta_bancaria"] == "ES9121000418450200051332"

    def test_actualizar_envia_cadena_vacia_para_borrar(self):
        from frontend_legacy.services.api_client import ApiClient

        api = ApiClient(base_url="http://test")
        with patch.object(api.client, "put") as put:
            put.return_value = Mock(is_success=True, status_code=200)
            put.return_value.json.return_value = {"id": 1}
            api.actualizar_proveedor(TOKEN, 1, nit="", cuenta_bancaria="")

        cuerpo = put.call_args.kwargs["json"]
        assert cuerpo["nit"] == ""
        assert cuerpo["cuenta_bancaria"] == ""

    def test_actualizar_omite_campos_no_enviados(self):
        from frontend_legacy.services.api_client import ApiClient

        api = ApiClient(base_url="http://test")
        with patch.object(api.client, "put") as put:
            put.return_value = Mock(is_success=True, status_code=200)
            put.return_value.json.return_value = {"id": 1}
            api.actualizar_proveedor(TOKEN, 1, nombre="X")

        cuerpo = put.call_args.kwargs["json"]
        assert "nit" not in cuerpo
        assert "cuenta_bancaria" not in cuerpo

    def test_listar_envia_filtro_nit_como_parametro(self):
        from frontend_legacy.services.api_client import ApiClient

        api = ApiClient(base_url="http://test")
        with patch.object(api.client, "get") as get:
            get.return_value = Mock(is_success=True, status_code=200)
            get.return_value.json.return_value = []
            api.listar_proveedores(TOKEN, nit="12345678")

        assert get.call_args.kwargs["params"]["nit"] == "12345678"


class TestT27CamposEnFormulario:
    """T27 | RF-063 | Hecho cuando: el formulario tiene nit y cuenta_bancaria opcionales."""

    def test_formulario_tiene_campos_nit_y_cuenta(self):
        vista, _ = _vista(_api_mock())

        assert isinstance(vista.txt_nit, ft.TextField)
        assert isinstance(vista.txt_cuenta_bancaria, ft.TextField)
        assert vista.txt_nit.label == "NIT"
        assert vista.txt_cuenta_bancaria.label == "Cuenta bancaria"

    def test_tabla_tiene_columnas_nit_y_cuenta(self):
        vista, _ = _vista(_api_mock())

        titulos = [c.label.value for c in vista.tabla_proveedores.columns]
        assert "NIT" in titulos
        assert "Cuenta bancaria" in titulos


class TestT29VisualizacionYEnvio:
    """T29 | RF-063 | Hecho cuando: la UI muestra y envía nit y cuenta_bancaria."""

    def test_tabla_muestra_nit_y_cuenta_del_proveedor(self):
        api = _api_mock(proveedores=[PROVEEDOR_EJEMPLO])
        vista, _ = _vista(api)

        vista.cargar_proveedores()

        assert len(vista.tabla_proveedores.rows) == 1
        textos = _textos_de_fila(vista.tabla_proveedores.rows[0])
        assert "12-345-678" in textos
        assert "ES9121000418450200051332" in textos

    def test_cargar_lee_lista_desde_clave_proveedores(self):
        api = _api_mock(proveedores=[PROVEEDOR_EJEMPLO])
        vista, _ = _vista(api)

        vista.cargar_proveedores()

        assert vista.proveedores == [PROVEEDOR_EJEMPLO]

    def test_tabla_muestra_guion_si_no_hay_nit_ni_cuenta(self):
        proveedor = dict(PROVEEDOR_EJEMPLO, nit=None, cuenta_bancaria=None)
        api = _api_mock(proveedores=[proveedor])
        vista, _ = _vista(api)

        vista.cargar_proveedores()

        textos = _textos_de_fila(vista.tabla_proveedores.rows[0])
        assert textos.count("-") >= 2

    def test_guardar_envia_nit_y_cuenta_al_crear(self):
        api = _api_mock()
        vista, _ = _vista(api)
        vista.txt_nombre.value = "Nuevo"
        vista.txt_nit.value = "12-345-678"
        vista.txt_cuenta_bancaria.value = "ES9121000418450200051332"

        vista.on_guardar_click(None)

        kwargs = api.crear_proveedor.call_args.kwargs
        assert kwargs["nit"] == "12-345-678"
        assert kwargs["cuenta_bancaria"] == "ES9121000418450200051332"

    def test_guardar_envia_none_si_campos_vacios(self):
        api = _api_mock()
        vista, _ = _vista(api)
        vista.txt_nombre.value = "Nuevo"
        vista.txt_nit.value = ""
        vista.txt_cuenta_bancaria.value = ""

        vista.on_guardar_click(None)

        kwargs = api.crear_proveedor.call_args.kwargs
        assert kwargs["nit"] is None
        assert kwargs["cuenta_bancaria"] is None

    def test_editar_precarga_nit_y_cuenta(self):
        api = _api_mock(proveedores=[PROVEEDOR_EJEMPLO])
        vista, _ = _vista(api)
        vista.cargar_proveedores()

        vista.on_editar_click(7)

        assert vista.txt_nit.value == "12-345-678"
        assert vista.txt_cuenta_bancaria.value == "ES9121000418450200051332"

    def test_error_de_backend_se_muestra_sin_validar_en_ui(self):
        api = _api_mock()
        api.crear_proveedor.side_effect = Exception("Error 422: NIT con formato inválido")
        vista, _ = _vista(api)
        vista.txt_nombre.value = "Nuevo"
        vista.txt_nit.value = "abc"

        vista.on_guardar_click(None)

        assert "NIT con formato inválido" in vista.txt_error.value
