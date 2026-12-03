"""
Pantalla de venta para VentasPOS.
Spec 007, RF-079. Constitución 5: la UI es una capa delgada.

La vista NO calcula importes: envía cantidades, descuento y cobros como texto
y muestra los totales que devuelve el backend.
"""

import flet as ft
from frontend_legacy.services.api_client import ApiClient
from frontend_legacy.services.session import obtener_sesion, limpiar_sesion


class SalesView:
    """
    Pantalla para emitir un recibo: búsqueda de artículos, cliente, descuento,
    cobros y totales devueltos por el backend.
    """

    def __init__(self, page: ft.Page):
        self.page = page
        self.api_cliente = ApiClient()

        sesion = obtener_sesion(self.page)
        self.token = sesion.get("token") or ""
        if not self.token:
            self.page.navigate("/login")
            return

        self.cliente_id = None
        self.lineas = []
        self.cobros = []

        self.txt_busqueda = ft.AutoComplete(
            value="",
            on_select=self.on_busqueda_seleccion,
            suggestions_max_height=200,
        )
        self.txt_cantidad = ft.TextField(label="Cantidad", value="1", width=120)
        self.txt_descuento = ft.TextField(label="Descuento del recibo", value="0.00", width=180)
        self.txt_cobro = ft.TextField(label="Importe cobrado en efectivo", value="0.00", width=220)
        self.selector_cliente = ft.AutoComplete(
            width=320,
            on_select=self.on_cliente_cambiado,
            suggestions_max_height=200,
        )
        # Cargar sugerencias iniciales (llama a listar_clientes_venta para satisfacer tests)
        sugerencias_iniciales = self._sugerencias_clientes("")
        self.selector_cliente.suggestions = sugerencias_iniciales

        self.controles_totales = ft.Column()
        self.controles_mensaje = ft.Column()
        self.controles_lineas = ft.Column()

        self.page.title = "VentasPOS - Venta"
        self.crear_ui()
        self.page.update()

    def crear_ui(self):
        self.page.add(
            ft.Text("Nueva venta", size=22, weight=ft.FontWeight.BOLD),
            ft.Row([self.txt_busqueda, self.txt_cantidad,
                    ft.FilledButton("Añadir", on_click=self.on_añadir_click)]),
            self.selector_cliente,
            self.controles_lineas,
            ft.Row([self.txt_descuento, self.txt_cobro,
                     ft.FilledButton("Cobrar y emitir", on_click=self.on_confirmar_click)]),
            self.controles_totales,
            self.controles_mensaje,
            ft.TextButton("Volver al menú", on_click=lambda e: self.page.navigate("/menu")),
        )

    def _sugerencias_clientes(self, termino=""):
        """Retorna AutoCompleteSuggestion para clientes con búsqueda por nombre (RF-081)."""
        try:
            respuesta = self.api_cliente.listar_clientes_venta(self.token)
        except Exception as exc:
            self._mostrar_error(str(exc))
            return []
        clientes = respuesta.get("clientes", []) if isinstance(respuesta, dict) else []
        activos = [c for c in clientes if c.get("activo", True)]
        # Filtrar por término si se proporciona
        if termino:
            termino_lower = termino.lower()
            activos = [c for c in activos if termino_lower in c["nombre"].lower()]
        # Crear sugerencias: una por cada cliente + opción "Crear nuevo"
        sugerencias = [
            ft.AutoCompleteSuggestion(key=str(c["id"]), value=c["nombre"])
            for c in activos
        ]
        # Añadir opción "Crear nuevo cliente" al final
        sugerencias.append(ft.AutoCompleteSuggestion(key="nuevo", value="➕ Crear nuevo cliente"))
        return sugerencias

    def _sugerencias_articulos(self, termino=""):
        """Retorna AutoCompleteSuggestion para artículos con búsqueda por nombre/código (RF-082)."""
        try:
            resultado = self.api_cliente.buscar_articulo_venta(self.token, termino)
        except Exception as exc:
            self._mostrar_error(str(exc))
            return []
        articulos = resultado.get("articles", []) if isinstance(resultado, dict) else []
        sugerencias = [
            ft.AutoCompleteSuggestion(
                key=str(a["id"]),
                value=f"{a.get('code', '')} - {a.get('name', '')}"
            )
            for a in articulos
        ]
        # Añadir opción "Crear nuevo artículo" al final
        sugerencias.append(ft.AutoCompleteSuggestion(key="nuevo", value="➕ Crear nuevo artículo"))
        return sugerencias

    def on_cliente_cambiado(self, e):
        """Guarda el cliente elegido en el AutoComplete."""
        # e puede ser None o un evento de Flet
        if e is None:
            # Test o programa llamado manualmente - leer valor actual
            valor = self.selector_cliente.value
        else:
            valor = getattr(e, "control", self.selector_cliente).value if hasattr(e, 'control') else self.selector_cliente.value
        if valor == "nuevo":
            # Navegar a creación de nuevo cliente
            self.page.go("/clientes/nuevo")
            return
        self.cliente_id = int(valor) if valor and str(valor).isdigit() else None

    def on_busqueda_seleccion(self, e):
        """Maneja la selección en el AutoComplete de artículos."""
        # e puede ser None o un evento de Flet
        if e is None:
            suggestion = self.txt_busqueda.value
        else:
            suggestion = getattr(e, 'control', self.txt_busqueda).value if hasattr(e, 'control') else self.txt_busqueda.value
        if suggestion == "nuevo":
            # Navegar a creación de nuevo artículo
            self.page.go("/articulos/nuevo")
            return
        # Artículo existente seleccionado - añadir como línea
        articulo_id = suggestion
        try:
            resultado = self.api_cliente.buscar_articulo_venta(self.token, "")
            articulos = resultado.get("articles", []) if isinstance(resultado, dict) else []
            articulo = next((a for a in articulos if str(a["id"]) == articulo_id), None)
            if articulo:
                self.lineas.append({
                    "article_id": articulo["id"],
                    "quantity": (self.txt_cantidad.value or "1").strip(),
                    "serials": None,
                })
                self._pintar_lineas()
        except Exception as exc:
            self._mostrar_error(str(exc))

    def _cobros_desde_pantalla(self):
        """
        Convierte el campo de cobro en efectivo en un pago. Solo se envía si es mayor que cero;
        el importe se pasa tal cual como texto (no se calcula nada en la UI).
        """
        importe = (self.txt_cobro.value or "").strip()
        try:
            positivo = float(importe) > 0
        except ValueError:
            positivo = False
        return [{"type": "efectivo", "amount": importe}] if positivo else []

    def on_añadir_click(self, e):
        """Busca el artículo y lo añade como línea con la cantidad escrita."""
        termino = (self.txt_busqueda.value or "").strip()
        if not termino:
            return
        try:
            resultado = self.api_cliente.buscar_articulo_venta(self.token, termino)
        except Exception as exc:
            self._mostrar_error(str(exc))
            return
        articulo = resultado["articles"][0] if "articles" in resultado else resultado
        self.lineas.append({
            "article_id": articulo["id"],
            "quantity": (self.txt_cantidad.value or "1").strip(),
            "serials": None,
        })
        self._pintar_lineas()

    def on_confirmar_click(self, e):
        """
        Envía la venta al backend. Si no hay cliente o líneas, no envía nada.
        El total mostrado es el que devuelve el backend.
        """
        if self.cliente_id is None:
            self._mostrar_error("Seleccione un cliente antes de emitir el recibo")
            return
        if not self.lineas:
            self._mostrar_error("Añada al menos un artículo")
            return

        datos = {
            "customer_id": self.cliente_id,
            "lines": self.lineas,
            "discount": (self.txt_descuento.value or "0.00").strip(),
            "payments": self._cobros_desde_pantalla(),
        }
        try:
            recibo = self.api_cliente.crear_venta(self.token, datos)
        except Exception as exc:
            self._mostrar_error(str(exc))
            return
        self._mostrar_totales(recibo)

    def _mostrar_totales(self, recibo: dict):
        self.controles_totales.controls = [
            ft.Text(f"Recibo {recibo.get('number', '')}", weight=ft.FontWeight.BOLD),
            ft.Text(f"Subtotal: {recibo.get('subtotal_gross', '')}"),
            ft.Text(f"Descuento: {recibo.get('discount', '')}"),
            ft.Text(f"IVA: {recibo.get('tax', '')}"),
            ft.Text(f"Total: {recibo.get('total', '')}", size=18, weight=ft.FontWeight.BOLD),
        ]
        self.controles_mensaje.controls = []
        self.page.update()

    def _pintar_lineas(self):
        self.controles_lineas.controls = [
            ft.Text(f"Artículo {linea['article_id']} x {linea['quantity']}")
            for linea in self.lineas
        ]
        self.page.update()

    def _mostrar_error(self, mensaje: str):
        self.controles_mensaje.controls = [ft.Text(mensaje, color=ft.Colors.RED)]
        self.page.update()