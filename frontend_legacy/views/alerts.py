"""
Vista de Alertas de Stock Mínimo para VentasPOS.
RF-013 (alertas de artículos por agotarse).
Spec 002 - Fase 9 / T22.
"""

import flet as ft
from frontend_legacy.services.api_client import ApiClient
from frontend_legacy.services.session import obtener_sesion


class AlertsView:
    """
    Panel de alertas de stock mínimo:
    - Lista artículos activos con stock <= stock_minimo.
    - Permite al admin ir directo al ajuste de inventario.
    """

    def __init__(self, page: ft.Page):
        self.page = page
        self.api_cliente = ApiClient()

        self.page.title = "VentasPOS - Alertas de Stock"
        self.page.vertical_alignment = ft.MainAxisAlignment.START
        self.page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

        sesion = obtener_sesion(page)
        self.token = sesion.get("token") or ""
        self.usuario = sesion.get("usuario", {}) or {}

        if not self.token:
            self.page.navigate("/login")
            return

        self.txt_total = ft.Text("", size=16, weight=ft.FontWeight.BOLD)

        self.tabla = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Código")),
                ft.DataColumn(ft.Text("Nombre")),
                ft.DataColumn(ft.Text("Stock")),
                ft.DataColumn(ft.Text("Mínimo")),
                ft.DataColumn(ft.Text("Unidad")),
                ft.DataColumn(ft.Text("Acciones")),
            ],
            rows=[],
            width=800
        )

        self.cargar_alertas()

        self.contenido = ft.Column([
            ft.Text("Alertas de Stock Mínimo", size=24, weight=ft.FontWeight.BOLD),
            ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
            self.txt_total,
            self.tabla,
            ft.FilledButton("Volver al Menú",
                            on_click=lambda e: self.page.navigate("/menu"),
                            width=200),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO)

        self.page.add(self.contenido)
        self.page.update()

    def cargar_alertas(self):
        """Carga las alertas de stock mínimo en la tabla."""
        self.tabla.rows = []
        try:
            data = self.api_cliente.alertas_stock(self.token)
            total = data.get("total", 0)
            self.txt_total.value = f"{total} artículo(s) por agotarse"

            es_admin = self.usuario.get("rol") == "admin"
            for alerta in data.get("alerts", []):
                acciones = ft.DataCell(
                    ft.Text("Ajustar", color=ft.Colors.BLUE,
                            weight=ft.FontWeight.BOLD),
                    on_tap=lambda e, aid=alerta["id"]: self.page.navigate(f"/inventario/{aid}")
                ) if es_admin else ft.DataCell(ft.Text(""))

                self.tabla.rows.append(ft.DataRow(cells=[
                    ft.DataCell(ft.Text(alerta.get("code", ""))),
                    ft.DataCell(ft.Text(alerta.get("name", ""))),
                    ft.DataCell(ft.Text(alerta.get("stock", ""))),
                    ft.DataCell(ft.Text(alerta.get("minimum_stock", ""))),
                    ft.DataCell(ft.Text(alerta.get("unit_of_measure", ""))),
                    acciones,
                ]))
        except Exception as ex:
            self.txt_total.value = f"Error al cargar alertas: {ex}"
        self.page.update()


# Exportar para importación
VistaAlertasClass = AlertsView
