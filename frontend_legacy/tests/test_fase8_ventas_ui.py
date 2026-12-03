"""
Tests de la Spec 007, Fase 8: interfaz de ventas, recibos y saldos.
Cubre T45, T49. RF-079.
- T45: la pantalla de venta envía datos y muestra el total que devuelve el backend,
  sin calcular importes; incluye el campo de descuento del recibo.
- T49: métodos en ApiClient, botones en el menú y rutas en main.
Constitución 5: la UI es una capa delgada; no calcula importes.
"""

import inspect
import os
import re
import sys
from decimal import Decimal
from unittest.mock import Mock, patch

import flet as ft
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

TOKEN = "token-spec007"
USUARIO_VENDEDOR = {"id": 2, "correo": "vend@test.com", "rol": "vendedor", "activo": True}

RECIBO_BACKEND = {
    "id": 11,
    "number": "R-000001",
    "status": "emitido",
    "customer_id": 3,
    "subtotal_gross": "100.00",
    "discount": "0.00",
    "taxable_base": "100.00",
    "exempt_subtotal": "0.00",
    "tax": "19.00",
    "total": "119.00",
    "lines": [],
    "payments": [{"type": "efectivo", "amount": "119.00"}],
}


def _page_mock(route="/ventas"):
    page = Mock(spec=ft.Page)
    page.route = route
    page.session = {"token": TOKEN, "usuario": USUARIO_VENDEDOR}
    page.update = Mock()
    page.add = Mock()
    page.go = Mock()
    page.navigate = Mock()
    page.open = Mock()
    page.close = Mock()
    return page


def _api_mock():
    api = Mock()
    api.get_me.return_value = USUARIO_VENDEDOR
    api.listar_clientes_venta.return_value = {"clientes": [{"id": 3, "nombre": "Cliente A", "activo": True}]}
    api.buscar_articulo_venta.return_value = {"id": 1, "code": "ART-1", "name": "Pantalla",
                                              "price": "100.00", "taxable": True, "serial_tracked": False}
    api.crear_venta.return_value = RECIBO_BACKEND
    api.listar_ventas.return_value = {"sales": [RECIBO_BACKEND]}
    api.cancelar_venta.return_value = {**RECIBO_BACKEND, "status": "anulado"}
    api.registrar_abono.return_value = {"id": 5, "customer_id": 3, "amount": "50.00", "method": "efectivo"}
    api.consultar_saldo.return_value = {"customer_id": 3, "balance": "69.00", "receipts": []}
    return api


def _vista_venta(api):
    from frontend_legacy.views.sales import SalesView
    page = _page_mock("/ventas")
    with patch("frontend_legacy.views.sales.ApiClient", return_value=api):
        vista = SalesView(page)
    return vista, page


def _texto_de_controles(controles):
    """Recorre el árbol de controles y devuelve todos los textos visibles."""
    textos = []
    pila = list(controles) if isinstance(controles, (list, tuple)) else [controles]
    while pila:
        c = pila.pop()
        if isinstance(c, ft.Text) and isinstance(c.value, str):
            textos.append(c.value)
        for atributo in ("content", "controls", "actions"):
            hijo = getattr(c, atributo, None)
            if isinstance(hijo, list):
                pila.extend(hijo)
            elif hijo is not None and not isinstance(hijo, str):
                pila.append(hijo)
    return textos


# --- T45: la pantalla envía datos y muestra el total del backend ---

class TestT45PantallaVenta:
    """T45 | RF-079 | Hecho cuando: la venta envía datos y muestra el total del backend."""

    def test_la_vista_tiene_campo_de_descuento(self):
        vista, _ = _vista_venta(_api_mock())
        assert hasattr(vista, "txt_descuento")
        assert isinstance(vista.txt_descuento, ft.TextField)

    def test_confirmar_envia_cliente_lineas_descuento_y_cobros(self):
        api = _api_mock()
        vista, _ = _vista_venta(api)
        vista.selector_cliente.value = "3"
        vista.on_cliente_cambiado(None)
        vista.lineas = [{"article_id": 1, "quantity": "1", "serials": None}]
        vista.txt_descuento.value = "5.00"
        vista.txt_cobro.value = "119.00"
        vista.on_confirmar_click(None)
        api.crear_venta.assert_called_once()
        enviado = api.crear_venta.call_args
        datos = enviado.args[1] if len(enviado.args) > 1 else enviado.kwargs["datos"]
        assert datos["customer_id"] == 3
        assert datos["lines"] == [{"article_id": 1, "quantity": "1", "serials": None}]
        assert datos["discount"] == "5.00"
        assert datos["payments"] == [{"type": "efectivo", "amount": "119.00"}]

    def test_muestra_el_total_que_devuelve_el_backend(self):
        api = _api_mock()
        api.crear_venta.return_value = {**RECIBO_BACKEND, "total": "777.77"}
        vista, _ = _vista_venta(api)
        vista.cliente_id = 3
        vista.lineas = [{"article_id": 1, "quantity": "1", "serials": None}]
        vista.cobros = [{"type": "efectivo", "amount": "777.77"}]
        vista.on_confirmar_click(None)
        assert "Total: 777.77" in _texto_de_controles(vista.controles_totales)

    def test_no_calcula_importes_en_la_ui(self):
        """El total mostrado sale del backend; la vista no multiplica precio por cantidad."""
        api = _api_mock()
        api.crear_venta.return_value = {**RECIBO_BACKEND, "total": "1.00"}
        vista, _ = _vista_venta(api)
        vista.cliente_id = 3
        vista.lineas = [{"article_id": 1, "quantity": "10", "serials": None}]
        vista.cobros = [{"type": "efectivo", "amount": "1.00"}]
        vista.on_confirmar_click(None)
        textos = _texto_de_controles(vista.controles_totales)
        assert "Total: 1.00" in textos
        assert not any("1000" in t for t in textos)

    def test_sin_cliente_no_envia_la_venta(self):
        api = _api_mock()
        vista, _ = _vista_venta(api)
        vista.cliente_id = None
        vista.lineas = [{"article_id": 1, "quantity": "1", "serials": None}]
        vista.on_confirmar_click(None)
        api.crear_venta.assert_not_called()

    def test_error_del_backend_se_muestra_sin_romper(self):
        api = _api_mock()
        api.crear_venta.side_effect = Exception("Error 409: Stock insuficiente")
        vista, _ = _vista_venta(api)
        vista.cliente_id = 3
        vista.lineas = [{"article_id": 1, "quantity": "1", "serials": None}]
        vista.cobros = [{"type": "efectivo", "amount": "119.00"}]
        vista.on_confirmar_click(None)
        assert "Stock insuficiente" in " ".join(_texto_de_controles(vista.controles_mensaje))


# --- T49: ApiClient, menú y rutas ---

class TestT49ApiClienteVentas:
    """T49 | RF-079 | Hecho cuando: ApiClient expone los métodos de ventas."""

    def test_metodos_de_ventas_existen_en_api_client(self):
        from frontend_legacy.services.api_client import ApiClient
        for nombre in ("crear_venta", "listar_ventas", "obtener_venta", "cancelar_venta",
                       "registrar_abono", "consultar_saldo", "buscar_articulo_venta",
                       "cambiar_taxable", "obtener_tasa_iva"):
            assert hasattr(ApiClient, nombre), nombre

    def test_crear_venta_envia_post_al_endpoint(self):
        from frontend_legacy.services.api_client import ApiClient
        cliente = ApiClient("http://x")
        respuesta = Mock(is_success=True, status_code=201)
        respuesta.json.return_value = RECIBO_BACKEND
        with patch.object(cliente.client, "post", return_value=respuesta) as post:
            cliente.crear_venta(TOKEN, {"customer_id": 3, "lines": [], "discount": "0.00", "payments": []})
        assert post.call_args.args[0].endswith("/api/v1/sales")

    def test_consultar_saldo_usa_el_endpoint_de_saldo(self):
        from frontend_legacy.services.api_client import ApiClient
        cliente = ApiClient("http://x")
        respuesta = Mock(is_success=True, status_code=200)
        respuesta.json.return_value = {"customer_id": 3, "balance": "0.00", "receipts": []}
        with patch.object(cliente.client, "get", return_value=respuesta) as get:
            cliente.consultar_saldo(TOKEN, 3)
        assert get.call_args.args[0].endswith("/api/v1/clientes/3/saldo")


class TestT49MenuYRutas:
    """T49 | RF-079 | Hecho cuando: el menú y main enlazan las nuevas pantallas."""

    def test_menu_tiene_botones_de_ventas_recibos_y_saldos(self):
        from frontend_legacy.views import menu
        codigo = inspect.getsource(menu)
        assert "/ventas" in codigo
        assert "/recibos" in codigo
        assert "/saldos" in codigo

    def test_main_enruta_ventas_recibos_y_saldos(self):
        from frontend_legacy import main as main_mod
        codigo = inspect.getsource(main_mod)
        for ruta in ("/ventas", "/recibos", "/saldos"):
            assert f'route == "{ruta}"' in codigo, ruta


# --- T47: listado de recibos con filtros y anulación ---

class TestT47RecibosUI:
    """T47 | RF-079 | Listado con filtros y anulación; la UI no calcula."""

    def _vista(self, api):
        from frontend_legacy.views.receipts import ReceiptsView
        page = _page_mock("/recibos")
        with patch("frontend_legacy.views.receipts.ApiClient", return_value=api):
            vista = ReceiptsView(page)
        return vista

    def test_listado_envia_filtros_al_backend(self):
        api = _api_mock()
        vista = self._vista(api)
        vista.txt_cliente.value = "3"
        vista.estado_filtro.value = "emitido"
        vista.on_filtrar_click(None)
        filtros = api.listar_ventas.call_args.kwargs
        assert filtros["customer_id"] == 3
        assert filtros["status"] == "emitido"

    def test_muestra_los_totales_que_devuelve_el_backend(self):
        api = _api_mock()
        api.listar_ventas.return_value = {"sales": [{**RECIBO_BACKEND, "total": "555.55"}]}
        vista = self._vista(api)
        vista.on_filtrar_click(None)
        assert any("555.55" in t for t in _texto_de_controles(vista.controles_tabla))

    def test_anular_llama_al_endpoint_de_cancelacion(self):
        api = _api_mock()
        vista = self._vista(api)
        vista.on_anular_confirmado(11)
        api.cancelar_venta.assert_called_once_with(TOKEN, 11)


# --- T48: abonos y saldo por cliente ---

class TestT48SaldosUI:
    """T48 | RF-079 | Abonos y saldo; la UI muestra lo que devuelve el backend."""

    def _vista(self, api):
        from frontend_legacy.views.customer_balance import CustomerBalanceView
        page = _page_mock("/saldos")
        with patch("frontend_legacy.views.customer_balance.ApiClient", return_value=api):
            vista = CustomerBalanceView(page)
        return vista

    def test_consultar_muestra_el_saldo_del_backend(self):
        api = _api_mock()
        api.consultar_saldo.return_value = {"customer_id": 3, "balance": "69.00", "receipts": []}
        vista = self._vista(api)
        vista.txt_cliente.value = "3"
        vista.on_consultar_click(None)
        assert "Saldo: 69.00" in _texto_de_controles(vista.controles_saldo)

    def test_abono_envia_importe_y_forma(self):
        api = _api_mock()
        vista = self._vista(api)
        vista.txt_cliente.value = "3"
        vista.txt_abono.value = "50.00"
        vista.forma_abono.value = "efectivo"
        vista.on_abonar_click(None)
        api.registrar_abono.assert_called_once_with(TOKEN, 3, "50.00", "efectivo")

    def test_abono_con_error_del_backend_se_muestra(self):
        api = _api_mock()
        api.registrar_abono.side_effect = Exception("Error 422: El abono supera el saldo")
        vista = self._vista(api)
        vista.txt_cliente.value = "3"
        vista.txt_abono.value = "9999.00"
        vista.forma_abono.value = "efectivo"
        vista.on_abonar_click(None)
        assert "supera el saldo" in " ".join(_texto_de_controles(vista.controles_mensaje))


class TestT46FlujoDeUsuario:
    """
    T46 | RF-079 | Hecho cuando: el usuario puede elegir cliente y cobrar desde la pantalla.
    Estos tests usan los controles de la vista (no el estado interno), como lo haría el usuario.
    """

    def test_selector_de_cliente_se_rellena_desde_el_backend(self):
        api = _api_mock()
        vista, _ = _vista_venta(api)
        api.listar_clientes_venta.assert_called_once()
        # AutoComplete usa suggestions, no options dropdown
        keys = [s.key for s in vista.selector_cliente.suggestions] if vista.selector_cliente.suggestions else []
        assert "3" in keys

    def test_elegir_cliente_en_el_selector_fija_el_cliente(self):
        api = _api_mock()
        vista, _ = _vista_venta(api)
        vista.selector_cliente.value = "3"
        vista.on_cliente_cambiado(None)
        assert vista.cliente_id == 3

    def test_cobro_en_efectivo_del_campo_se_envia_como_pago(self):
        api = _api_mock()
        vista, _ = _vista_venta(api)
        vista.selector_cliente.value = "3"
        vista.on_cliente_cambiado(None)
        vista.lineas = [{"article_id": 1, "quantity": "1", "serials": None}]
        vista.txt_cobro.value = "119.00"
        vista.on_confirmar_click(None)
        datos = api.crear_venta.call_args.args[1]
        assert datos["payments"] == [{"type": "efectivo", "amount": "119.00"}]

    def test_cobro_cero_no_se_envia_como_pago(self):
        api = _api_mock()
        vista, _ = _vista_venta(api)
        vista.selector_cliente.value = "3"
        vista.on_cliente_cambiado(None)
        vista.lineas = [{"article_id": 1, "quantity": "1", "serials": None}]
        vista.txt_cobro.value = "0.00"
        vista.on_confirmar_click(None)
        datos = api.crear_venta.call_args.args[1]
        assert datos["payments"] == []

    def test_añadir_articulo_desde_la_busqueda_crea_linea(self):
        api = _api_mock()
        vista, _ = _vista_venta(api)
        vista.txt_busqueda.value = "Pantalla"
        vista.txt_cantidad.value = "2"
        vista.on_añadir_click(None)
        assert vista.lineas == [{"article_id": 1, "quantity": "2", "serials": None}]


class TestT47AnulacionDesdePantalla:
    """T47 | RF-077, RF-079 | El usuario puede anular un recibo desde el listado."""

    def _vista(self, api):
        from frontend_legacy.views.receipts import ReceiptsView
        page = _page_mock("/recibos")
        with patch("frontend_legacy.views.receipts.ApiClient", return_value=api):
            return ReceiptsView(page)

    def test_cada_recibo_del_listado_tiene_boton_anular(self):
        api = _api_mock()
        vista = self._vista(api)
        assert len(vista.controles_tabla.controls) == 1
        fila = vista.controles_tabla.controls[0]
        botones = [c for c in _controles_planos(fila) if isinstance(c, ft.TextButton)]
        assert any(_etiqueta(b) == "Anular" for b in botones)

    def test_pulsar_anular_envia_la_cancelacion_del_recibo(self):
        api = _api_mock()
        vista = self._vista(api)
        fila = vista.controles_tabla.controls[0]
        boton = next(c for c in _controles_planos(fila) if isinstance(c, ft.TextButton) and _etiqueta(c) == "Anular")
        boton.on_click(None)
        api.cancelar_venta.assert_called_once_with(TOKEN, 11)

    def test_recibo_anulado_no_ofrece_anular(self):
        api = _api_mock()
        api.listar_ventas.return_value = {"sales": [{**RECIBO_BACKEND, "status": "anulado"}]}
        vista = self._vista(api)
        fila = vista.controles_tabla.controls[0]
        botones = [c for c in _controles_planos(fila) if isinstance(c, ft.TextButton)]
        assert not any(_etiqueta(b) == "Anular" for b in botones)


def _etiqueta(boton):
    """Texto visible de un botón de Flet 1.1.2 (guardado en `content`)."""
    return boton.content if isinstance(boton.content, str) else getattr(boton.content, "value", None)


def _controles_planos(control):
    """Devuelve el control y todos sus descendientes."""
    salida, pila = [], [control]
    while pila:
        c = pila.pop()
        salida.append(c)
        for atributo in ("content", "controls"):
            hijo = getattr(c, atributo, None)
            if isinstance(hijo, list):
                pila.extend(hijo)
            elif hijo is not None and not isinstance(hijo, str):
                pila.append(hijo)
    return salida


# --- Spec 008: AutoComplete y creación rápida (RF-081, RF-082, RF-083) ---

class TestT1AutoCompleteCliente:
    """T1 | RF-081 | Hecho cuando: selector de cliente es ft.AutoComplete con sugerencias."""

    def test_selector_cliente_es_autocomplete(self):
        api = _api_mock()
        vista, _ = _vista_venta(api)
        assert isinstance(vista.selector_cliente, ft.AutoComplete)

    def test_sugerencia_crear_nuevo_cliente_al_final(self):
        api = _api_mock()
        vista, _ = _vista_venta(api)
        sugerencias = vista.selector_cliente.suggestions or []
        valores = [s.value for s in sugerencias]
        assert any("➕ Crear nuevo cliente" in v for v in valores)

    def test_sugerencias_llaman_a_api_con_busqueda(self):
        api = _api_mock()
        vista, _ = _vista_venta(api)
        # Al inicializar se llama una vez con termino vacío
        api.listar_clientes_venta.assert_called_once_with(TOKEN)

    def test_seleccionar_cliente_existente_asigna_id(self):
        api = _api_mock()
        vista, _ = _vista_venta(api)
        vista.selector_cliente.value = "3"
        vista.on_cliente_cambiado(None)
        assert vista.cliente_id == 3

    def test_seleccionar_crear_nuevo_navega_a_clientes_nuevo(self):
        api = _api_mock()
        vista, _ = _vista_venta(api)
        vista.selector_cliente.value = "nuevo"
        vista.on_cliente_cambiado(None)
        vista.page.go.assert_called_once_with("/clientes/nuevo")

    def test_sin_coincidencias_no_lanza_error(self):
        api = _api_mock()
        api.listar_clientes_venta.return_value = {"clientes": []}
        vista, _ = _vista_venta(api)
        sugerencias = vista._sugerencias_clientes()
        assert len(sugerencias) >= 1
        assert sugerencias[-1].key == "nuevo"


class TestT2AutoCompleteArticulo:
    """T2 | RF-082 | Hecho cuando: campo búsqueda de artículo es ft.AutoComplete con sugerencias."""

    def test_txt_busqueda_es_autocomplete(self):
        api = _api_mock()
        vista, _ = _vista_venta(api)
        assert isinstance(vista.txt_busqueda, ft.AutoComplete)

    def test_sugerencia_crear_nuevo_articulo_al_final(self):
        api = _api_mock()
        vista, _ = _vista_venta(api)
        sugerencias = vista._sugerencias_articulos()
        valores = [s.value for s in sugerencias]
        assert any("➕ Crear nuevo artículo" in v for v in valores)

    def test_sugerencias_articulos_llaman_a_api(self):
        api = _api_mock()
        api.buscar_articulo_venta.return_value = {
            "articles": [{"id": 1, "code": "ART-1", "name": "Pantalla"}]
        }
        vista, _ = _vista_venta(api)
        sugerencias = vista._sugerencias_articulos()
        api.buscar_articulo_venta.assert_called_once()
        assert len(sugerencias) >= 2  # 1 artículo + 1 crear nuevo

    def test_sugerencia_incluye_codigo_y_nombre(self):
        api = _api_mock()
        api.buscar_articulo_venta.return_value = {
            "articles": [{"id": 1, "code": "ART-1", "name": "Pantalla LED"}]
        }
        vista, _ = _vista_venta(api)
        sugerencias = vista._sugerencias_articulos()
        valor_sugerido = next(
            (s.value for s in sugerencias if s.key != "nuevo"), None
        )
        assert "ART-1 - Pantalla LED" in valor_sugerido

    def test_seleccionar_crear_nuevo_articulo_navega_a_articulos(self):
        api = _api_mock()
        vista, _ = _vista_venta(api)
        vista.txt_busqueda.value = "nuevo"
        vista.on_busqueda_seleccion(None)
        vista.page.go.assert_called_once_with("/articulos/nuevo")


class TestT3FlujoCreacionRapida:
    """T3 | RF-083 | Hecho cuando: usuario puede navegar desde selección 'crear nuevo'."""

    def test_navegacion_crear_cliente_desde_selector(self):
        api = _api_mock()
        vista, _ = _vista_venta(api)
        vista.selector_cliente.value = "nuevo"
        vista.on_cliente_cambiado(None)
        assert vista.page.go.call_args[0][0] == "/clientes/nuevo"

    def test_navegacion_crear_articulo_desde_busqueda(self):
        api = _api_mock()
        vista, _ = _vista_venta(api)
        vista.txt_busqueda.value = "nuevo"
        vista.on_busqueda_seleccion(None)
        assert vista.page.go.call_args[0][0] == "/articulos/nuevo"


class TestT4MetodosHelper:
    """T4 | RF-081, RF-082 | Hecho cuando: métodos helper para sugerencias funcionan correctamente."""

    def test_sugerencias_clientes_filtra_por_termeno(self):
        api = _api_mock()
        api.listar_clientes_venta.return_value = {
            "clientes": [
                {"id": 3, "nombre": "Carlos García"},
                {"id": 4, "nombre": "Ana López"},
            ]
        }
        vista, _ = _vista_venta(api)
        sugerencias = vista._sugerencias_clientes("ana")
        valores = [s.value for s in sugerencias if s.key != "nuevo"]
        assert any("Ana" in v for v in valores)
        assert not any("Carlos" in v for v in valores)

    def test_sugerencias_articulos_muestra_vacias_si_no_hay_coincidencias(self):
        api = _api_mock()
        api.buscar_articulo_venta.return_value = {"articles": []}
        vista, _ = _vista_venta(api)
        sugerencias = vista._sugerencias_articulos("producto_inexistente_xyz")
        assert len(sugerencias) == 1  # solo opción crear nuevo
        assert sugerencias[0].key == "nuevo"

    def test_on_busqueda_seleccion_con_articulo_existente_anade_linea(self):
        api = _api_mock()
        vista, _ = _vista_venta(api)
        vista.txt_cantidad.value = "2"
        # Simular que el usuario seleccionó un artículo existente por key
        vista.txt_busqueda.value = "1"
        # Necesitamos que buscar_articulo_venta devuelva datos
        api.buscar_articulo_venta.return_value = {
            "articles": [{"id": 1, "code": "ART-1", "name": "Pantalla", "price": "100.00"}]
        }
        # Llamar el handler simulando evento con control
        class MockEvent:
            control = type('obj', (object,), {'value': "1"})()
        vista.on_busqueda_seleccion(MockEvent())
        assert vista.lineas == [{"article_id": 1, "quantity": "2", "serials": None}]
