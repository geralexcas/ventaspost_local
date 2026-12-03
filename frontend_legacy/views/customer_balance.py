"""
Abonos y saldo por cliente para VentasPOS.
Spec 007, RF-075 y RF-079. Constitución 5: la UI muestra lo que devuelve el backend.
"""

import flet as ft
from frontend_legacy.services.api_client import ApiClient
from frontend_legacy.services.session import obtener_sesion


class CustomerBalanceView:
    """Consulta el saldo de un cliente y registra abonos."""

    def __init__(self, page: ft.Page):
        self.page = page
        self.api_cliente = ApiClient()

        sesion = obtener_sesion(self.page)
        self.token = sesion.get("token") or ""
        if not self.token:
            self.page.navigate("/login")
            return

        self.txt_cliente = ft.TextField(label="ID de cliente", width=180)
        self.txt_abono = ft.TextField(label="Importe del abono", width=180)
        self.forma_abono = ft.Dropdown(
            label="Forma",
            width=160,
            options=[ft.dropdown.Option("efectivo"), ft.dropdown.Option("plastico")],
            value="efectivo",
        )
        self.controles_saldo = ft.Column()
        self.controles_mensaje = ft.Column()

        self.page.title = "VentasPOS - Saldos"
        self.crear_ui()
        self.page.update()

    def crear_ui(self):
        self.page.add(
            ft.Text("Saldos de clientes", size=22, weight=ft.FontWeight.BOLD),
            ft.Row([self.txt_cliente, ft.FilledButton("Consultar", on_click=self.on_consultar_click)]),
            self.controles_saldo,
            ft.Row([self.txt_abono, self.forma_abono,
                    ft.FilledButton("Registrar abono", on_click=self.on_abonar_click)]),
            self.controles_mensaje,
            ft.TextButton("Volver al menú", on_click=lambda e: self.page.navigate("/menu")),
        )

    def _cliente(self):
        valor = (self.txt_cliente.value or "").strip()
        return int(valor) if valor.isdigit() else None

    def on_consultar_click(self, e):
        cliente_id = self._cliente()
        if cliente_id is None:
            self._mostrar_error("Indique un ID de cliente válido")
            return
        try:
            saldo = self.api_cliente.consultar_saldo(self.token, cliente_id)
        except Exception as exc:
            self._mostrar_error(str(exc))
            return
        self.controles_saldo.controls = [
            ft.Text(f"Saldo: {saldo.get('balance', '')}", size=18, weight=ft.FontWeight.BOLD),
        ]
        self.controles_mensaje.controls = []
        self.page.update()

    def on_abonar_click(self, e):
        cliente_id = self._cliente()
        if cliente_id is None:
            self._mostrar_error("Indique un ID de cliente válido")
            return
        try:
            self.api_cliente.registrar_abono(
                self.token, cliente_id,
                (self.txt_abono.value or "").strip(),
                self.forma_abono.value,
            )
        except Exception as exc:
            self._mostrar_error(str(exc))
            return
        self.on_consultar_click(None)

    def _mostrar_error(self, mensaje: str):
        self.controles_mensaje.controls = [ft.Text(mensaje, color=ft.Colors.RED)]
        self.page.update()
