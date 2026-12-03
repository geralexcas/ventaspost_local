"""
Listado de recibos para VentasPOS.
Spec 007, RF-079. Constitución 5: la UI muestra lo que devuelve el backend.
"""

import flet as ft
from frontend_legacy.services.api_client import ApiClient
from frontend_legacy.services.session import obtener_sesion


class ReceiptsView:
    """Listado de recibos con filtros por cliente y estado, y anulación."""

    def __init__(self, page: ft.Page):
        self.page = page
        self.api_cliente = ApiClient()

        sesion = obtener_sesion(self.page)
        self.token = sesion.get("token") or ""
        if not self.token:
            self.page.navigate("/login")
            return

        self.txt_cliente = ft.TextField(label="ID de cliente (opcional)", width=220)
        self.estado_filtro = ft.Dropdown(
            label="Estado",
            width=180,
            options=[ft.dropdown.Option(""), ft.dropdown.Option("emitido"), ft.dropdown.Option("anulado")],
            value="",
        )
        self.controles_tabla = ft.Column()
        self.controles_mensaje = ft.Column()

        self.page.title = "VentasPOS - Recibos"
        self.crear_ui()
        self.on_filtrar_click(None)
        self.page.update()

    def crear_ui(self):
        self.page.add(
            ft.Text("Recibos de venta", size=22, weight=ft.FontWeight.BOLD),
            ft.Row([self.txt_cliente, self.estado_filtro,
                    ft.FilledButton("Filtrar", on_click=self.on_filtrar_click)]),
            self.controles_tabla,
            self.controles_mensaje,
            ft.TextButton("Volver al menú", on_click=lambda e: self.page.navigate("/menu")),
        )

    def on_filtrar_click(self, e):
        filtros = {
            "customer_id": self._entero(self.txt_cliente.value),
            "status": self.estado_filtro.value or None,
        }
        try:
            respuesta = self.api_cliente.listar_ventas(self.token, **filtros)
        except Exception as exc:
            self._mostrar_error(str(exc))
            return
        self._pintar(respuesta.get("sales", []))

    def on_anular_confirmado(self, venta_id: int):
        try:
            self.api_cliente.cancelar_venta(self.token, venta_id)
        except Exception as exc:
            self._mostrar_error(str(exc))
            return
        self.on_filtrar_click(None)

    def _pintar(self, recibos: list):
        self.controles_tabla.controls = [self._fila(r) for r in recibos]
        self.controles_mensaje.controls = []
        self.page.update()

    def _fila(self, recibo: dict):
        """Una fila del listado. Solo los recibos emitidos ofrecen anulación (RF-077)."""
        texto = ft.Text(
            f"{recibo.get('number', '')} · {recibo.get('status', '')} · total {recibo.get('total', '')}",
        )
        if recibo.get("status") != "emitido":
            return texto
        boton = ft.TextButton(
            "Anular",
            on_click=lambda e, venta_id=recibo.get("id"): self.on_anular_confirmado(venta_id),
        )
        return ft.Row([texto, boton])

    def _mostrar_error(self, mensaje: str):
        self.controles_mensaje.controls = [ft.Text(mensaje, color=ft.Colors.RED)]
        self.page.update()

    @staticmethod
    def _entero(valor):
        try:
            return int(valor) if valor and str(valor).strip() else None
        except ValueError:
            return None
