"""
Vista de Artículos para VentasPOS.
RF-010 (CRUD), RF-011 (listado/búsqueda), RF-012 (acceso a ajuste).
Spec 002 - Fase 9 / T22.
"""

import re

import flet as ft
from frontend_legacy.services.api_client import ApiClient
from frontend_legacy.services.session import obtener_sesion, guardar_en_sesion


def parsear_seriales(texto):
    """
    Convierte el texto del campo de seriales en una lista.
    RF-021: un serial por línea o separado por comas; se recortan espacios
    y se descartan líneas vacías. Compatible con lectores de código (teclado).
    """
    if not texto:
        return []
    partes = re.split(r"[\n,]", texto)
    return [p.strip() for p in partes if p.strip()]


class ArticlesView:
    """
    Pantalla de gestión de artículos:
    - Tabla de artículos con paginación simple.
    - Formulario de creación (solo admin).
    - Acceso a la pantalla de ajuste de inventario por artículo.
    """

    def __init__(self, page: ft.Page):
        self.page = page
        self.api_cliente = ApiClient()

        self.page.title = "VentasPOS - Artículos"
        self.page.vertical_alignment = ft.MainAxisAlignment.START
        self.page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

        sesion = obtener_sesion(page)
        self.token = sesion.get("token") or ""
        self.usuario = sesion.get("usuario", {}) or {}

        if not self.token:
            self.page.navigate("/login")
            return

        # Formulario de creación (admin)
        self.txt_nombre = ft.TextField(label="Nombre", width=200)
        self.txt_unidad = ft.TextField(label="Unidad de medida", width=160)
        self.txt_costo = ft.TextField(label="Costo", width=120)
        self.txt_precio = ft.TextField(label="Precio", width=120)
        self.txt_stock_minimo = ft.TextField(label="Stock mínimo", width=120)
        self.txt_categoria = ft.TextField(label="Categoría", width=160)
        self.txt_compra_cantidad = ft.TextField(label="Cantidad comprada", width=160)
        self.txt_compra_costo = ft.TextField(label="Costo de compra", width=160)
        self.dd_proveedor = ft.Dropdown(
            label="Proveedor",
            width=260,
            options=[ft.dropdown.Option(key="", text="(Sin proveedor)")],
            value="",
        )
        self.chk_serie = ft.Checkbox(label="Rastrear por número de serie",
                                     value=False, on_change=self.on_serie_change)
        self.txt_seriales = ft.TextField(
            label="Números de serie (uno por línea o separados por comas)",
            multiline=True, min_lines=3, max_lines=8, width=520,
            visible=False,
        )
        self.btn_crear = ft.FilledButton("Crear Artículo", on_click=self.on_crear_click)

        self.txt_error = ft.Text("", color=ft.Colors.RED, size=14)
        self.txt_info = ft.Text("", color=ft.Colors.GREEN, size=14)

        self.tabla = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Código")),
                ft.DataColumn(ft.Text("Nombre")),
                ft.DataColumn(ft.Text("Categoría")),
                ft.DataColumn(ft.Text("Costo")),
                ft.DataColumn(ft.Text("Precio")),
                ft.DataColumn(ft.Text("Stock")),
                ft.DataColumn(ft.Text("Mínimo")),
                ft.DataColumn(ft.Text("Acciones")),
            ],
            rows=[],
            width=900
        )

        self.cargar_articulos()
        self.cargar_proveedores()

        es_admin = self.usuario.get("rol") == "admin"
        self.formulario_visible = es_admin
        formulario = ft.Column([
            ft.Text("Crear Nuevo Artículo", size=16, weight=ft.FontWeight.BOLD),
            ft.Row([self.txt_nombre, self.txt_unidad, self.txt_categoria],
                   wrap=True),
            ft.Row([self.txt_costo, self.txt_precio, self.txt_stock_minimo],
                   wrap=True),
            ft.Text("Compra inicial (opcional)", size=14, weight=ft.FontWeight.BOLD),
            ft.Row([self.txt_compra_cantidad, self.txt_compra_costo, self.dd_proveedor],
                   wrap=True),
            self.chk_serie,
            self.txt_seriales,
            self.btn_crear if es_admin else ft.Container(),
            self.txt_error,
            self.txt_info,
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER) if es_admin else ft.Container()

        self.contenido = ft.Column([
            ft.Text("Gestión de Artículos", size=24, weight=ft.FontWeight.BOLD),
            ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
            formulario,
            self.tabla,
            ft.FilledButton("Volver al Menú",
                            on_click=lambda e: self.page.navigate("/menu"),
                            width=200),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO)

        self.page.add(self.contenido)
        self.page.update()

    def cargar_articulos(self):
        """Carga el listado de artículos en la tabla."""
        self.tabla.rows = []
        try:
            data = self.api_cliente.listar_articulos(self.token)
            for art in data.get("articles", []):
                es_admin = self.usuario.get("rol") == "admin"
                celda_ajuste = ft.DataCell(
                    ft.FilledButton(
                        "Ajustar",
                        style=ft.ButtonStyle(
                            color=ft.Colors.BLUE,
                            elevation=0,
                            padding=0,
                            bgcolor=ft.Colors.TRANSPARENT,
                            overlay_color=ft.Colors.BLUE_50,
                        ),
                        expand=True,
                        on_click=self._crear_ir_ajuste(art["id"]),
                    )
                ) if es_admin else ft.DataCell(ft.Text(""))
                self.tabla.rows.append(ft.DataRow(cells=[
                    ft.DataCell(ft.Text(art.get("code", ""))),
                    ft.DataCell(ft.Text(art.get("name", ""))),
                    ft.DataCell(ft.Text(art.get("category") or "")),
                    ft.DataCell(ft.Text(art.get("cost", ""))),
                    ft.DataCell(ft.Text(art.get("price", ""))),
                    ft.DataCell(ft.Text(art.get("stock", ""))),
                    ft.DataCell(ft.Text(art.get("minimum_stock", ""))),
                    celda_ajuste,
                ]))
        except Exception as ex:
            self.txt_error.value = f"Error al cargar artículos: {ex}"
        self.page.update()

    def _crear_ir_ajuste(self, article_id):
        """Create a handler that opens the selected inventory adjustment."""
        def ir_ajuste(e):
            self.page.navigate(f"/inventario/{article_id}")
        return ir_ajuste

    def cargar_proveedores(self):
        """Rellena el dropdown de proveedores (RF-020). Opcional: sin proveedor."""
        opciones = [ft.dropdown.Option(key="", text="(Sin proveedor)")]
        if self.usuario.get("rol") != "admin":
            self.dd_proveedor.options = opciones
            self.dd_proveedor.value = ""
            return
        try:
            data = self.api_cliente.listar_proveedores(self.token, activo=True)
            for prov in data.get("proveedores", []):
                opciones.append(ft.dropdown.Option(
                    key=str(prov["id"]), text=prov.get("nombre", "")))
        except Exception as ex:
            self.txt_error.value = f"Error al cargar proveedores: {ex}"
        self.dd_proveedor.options = opciones
        self.dd_proveedor.value = ""

    def on_serie_change(self, e: ft.ControlEvent):
        """Muestra u oculta el campo de seriales según el rastreo (RF-021)."""
        self.txt_seriales.visible = bool(self.chk_serie.value)
        self.page.update()

    def on_crear_click(self, e: ft.ControlEvent):
        """Crea un artículo con los datos del formulario (solo admin)."""
        name = (self.txt_nombre.value or "").strip()
        unidad = (self.txt_unidad.value or "").strip()
        cost = (self.txt_costo.value or "").strip()
        price = (self.txt_precio.value or "").strip()
        minimum_stock = (self.txt_stock_minimo.value or "0.000").strip()
        category = (self.txt_categoria.value or "").strip() or None

        if not name or not unidad or not cost or not price:
            self.txt_error.value = "Nombre, unidad, costo y precio son obligatorios"
            self.txt_info.value = ""
            self.page.update()
            return

        cantidad = (self.txt_compra_cantidad.value or "").strip()
        costo_compra = (self.txt_compra_costo.value or "").strip()
        rastrear = bool(self.chk_serie.value)
        seriales = parsear_seriales(self.txt_seriales.value) if rastrear else []

        if cantidad and not costo_compra:
            self.txt_error.value = "Indique el costo de compra para la cantidad comprada"
            self.txt_info.value = ""
            self.page.update()
            return

        if rastrear and cantidad:
            if not re.fullmatch(r"\d+", cantidad) or int(cantidad) <= 0:
                self.txt_error.value = "La cantidad comprada debe ser un número entero positivo para artículos con serie"
                self.txt_info.value = ""
                self.page.update()
                return
            if len(seriales) != int(cantidad):
                self.txt_error.value = (
                    f"Se requiere un serial por unidad: {cantidad} unidades "
                    f"y {len(seriales)} seriales")
                self.txt_info.value = ""
                self.page.update()
                return

        datos = {
            "name": name,
            "unit_of_measure": unidad,
            "cost": cost,
            "price": price,
            "minimum_stock": minimum_stock,
            "category": category,
            "serial_tracked": rastrear,
            "supplier_id": int(self.dd_proveedor.value) if self.dd_proveedor.value else None,
        }
        if cantidad:
            datos["purchase_quantity"] = cantidad
            datos["purchase_cost"] = costo_compra
        if rastrear:
            datos["serial_numbers"] = seriales

        try:
            self.api_cliente.crear_articulo(self.token, datos)
            self.txt_info.value = "Artículo creado correctamente"
            self.txt_error.value = ""
            for campo in (self.txt_nombre, self.txt_unidad, self.txt_costo,
                          self.txt_precio, self.txt_categoria,
                          self.txt_compra_cantidad, self.txt_compra_costo,
                          self.txt_seriales):
                campo.value = ""
            self.chk_serie.value = False
            self.txt_seriales.visible = False
            self.dd_proveedor.value = ""
            self.cargar_articulos()
        except Exception as ex:
            self.txt_error.value = f"Error al crear artículo: {ex}"
            self.txt_info.value = ""
        self.page.update()


# Exportar para importación
VistaArticulosClass = ArticlesView
