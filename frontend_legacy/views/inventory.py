"""
Vista de Ajuste de Inventario para VentasPOS.
RF-012 (promedio ponderado), RF-014 (movimientos).
Spec 002 - Fase 9 / T22.
"""

import flet as ft
from frontend_legacy.services.api_client import ApiClient
from frontend_legacy.services.session import obtener_sesion


class InventoryAdjustmentView:
    """
    Pantalla de ajuste de inventario de un artículo:
    - Muestra datos actuales del artículo.
    - Formulario de entrada (costo de compra, cantidad).
    - Resultado del ajuste (promedio ponderado).
    - Historial de movimientos del artículo.
    """

    def __init__(self, page: ft.Page, article_id: int):
        self.page = page
        self.api_cliente = ApiClient()
        self.article_id = article_id

        self.page.title = "VentasPOS - Ajuste de Inventario"
        self.page.vertical_alignment = ft.MainAxisAlignment.START
        self.page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

        sesion = obtener_sesion(page)
        self.token = sesion.get("token") or ""

        if not self.token:
            self.page.navigate("/login")
            return

        # Datos del artículo
        self.txt_articulo = ft.TextField(label="Artículo", width=400, read_only=True)
        self.txt_stock_actual = ft.TextField(label="Stock actual", width=150, read_only=True)
        self.txt_costo_actual = ft.TextField(label="Costo actual", width=150, read_only=True)

        # Formulario de ajuste
        self.txt_costo_compra = ft.TextField(label="Costo de compra", width=160)
        self.txt_cantidad = ft.TextField(label="Cantidad", width=160)
        self.btn_ajustar = ft.FilledButton("Ajustar Inventario",
                                           on_click=self.on_ajustar_click)

        self.txt_resultado = ft.Text("", color=ft.Colors.GREEN, size=14)
        self.txt_error = ft.Text("", color=ft.Colors.RED, size=14)

        self.tabla_movimientos = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Tipo")),
                ft.DataColumn(ft.Text("Cantidad")),
                ft.DataColumn(ft.Text("Costo unit.")),
                ft.DataColumn(ft.Text("Stock ant.")),
                ft.DataColumn(ft.Text("Stock nuevo")),
            ],
            rows=[],
            width=700
        )

        self.cargar_articulo()

        self.contenido = ft.Column([
            ft.Text("Ajuste de Inventario", size=24, weight=ft.FontWeight.BOLD),
            ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
            self.txt_articulo,
            ft.Row([self.txt_stock_actual, self.txt_costo_actual]),
            ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
            ft.Text("Nueva entrada (compra)", size=16, weight=ft.FontWeight.BOLD),
            ft.Row([self.txt_costo_compra, self.txt_cantidad]),
            self.btn_ajustar,
            self.txt_resultado,
            self.txt_error,
            ft.Divider(height=20, color=ft.Colors.TRANSPARENT),
            ft.Text("Movimientos", size=16, weight=ft.FontWeight.BOLD),
            self.tabla_movimientos,
            ft.FilledButton("Volver a Artículos",
                            on_click=lambda e: self.page.navigate("/articulos"),
                            width=220),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO)

        self.page.add(self.contenido)
        self.page.update()

    def cargar_articulo(self):
        """Carga los datos del artículo y sus movimientos."""
        try:
            art = self.api_cliente.obtener_articulo(self.token, self.article_id)
            self.txt_articulo.value = f"{art.get('code', '')} - {art.get('name', '')}"
            self.txt_stock_actual.value = art.get("stock", "0.000")
            self.txt_costo_actual.value = art.get("cost", "0.00")
            self.cargar_movimientos()
        except Exception as ex:
            self.txt_error.value = f"Error al cargar artículo: {ex}"
        self.page.update()

    def cargar_movimientos(self):
        """Carga el historial de movimientos del artículo."""
        self.tabla_movimientos.rows = []
        try:
            data = self.api_cliente.movimientos_articulo(self.token, self.article_id)
            for mov in data.get("movements", []):
                self.tabla_movimientos.rows.append(ft.DataRow(cells=[
                    ft.DataCell(ft.Text(mov.get("type", ""))),
                    ft.DataCell(ft.Text(str(mov.get("quantity", "")))),
                    ft.DataCell(ft.Text(str(mov.get("unit_cost", "")))),
                    ft.DataCell(ft.Text(str(mov.get("previous_stock", "")))),
                    ft.DataCell(ft.Text(str(mov.get("new_stock", "")))),
                ]))
        except Exception as ex:
            self.txt_error.value = f"Error al cargar movimientos: {ex}"

    def on_ajustar_click(self, e: ft.ControlEvent):
        """Ajusta el inventario con costo de compra y cantidad."""
        cost = (self.txt_costo_compra.value or "").strip()
        quantity = (self.txt_cantidad.value or "").strip()

        if not cost or not quantity:
            self.txt_error.value = "Complete costo de compra y cantidad"
            self.txt_resultado.value = ""
            self.page.update()
            return

        try:
            resultado = self.api_cliente.ajustar_inventario(
                self.token, self.article_id, cost, quantity
            )
            self.txt_resultado.value = (
                f"Costo nuevo: {resultado.get('new_cost', '')} | "
                f"Stock nuevo: {resultado.get('new_stock', '')} | "
                f"Costo total: {resultado.get('total_cost', '')}"
            )
            self.txt_error.value = ""
            self.cargar_articulo()
        except Exception as ex:
            self.txt_error.value = f"Error al ajustar inventario: {ex}"
            self.txt_resultado.value = ""
        self.page.update()


# Exportar para importación
VistaAjusteInventarioClass = InventoryAdjustmentView
