"""
Vista de Gestión de Clientes para VentasPOS.
RF-011: Gestión de clientes. Acceso: admin total, vendedor solo lecturas.
"""
import flet as ft
from frontend_legacy.services.api_client import ApiClient
from frontend_legacy.services.session import (
    obtener_sesion, guardar_en_sesion, limpiar_sesion
)


class ClientesView:
    """
    Vista para gestión de clientes.
    Acceso: admin total, vendedor solo lecturas.
    
    Contiene:
    - Tabla de clientes
    - Formulario para crear/actualizar cliente
    - Botones para editar/eliminar cliente
    """
    
    def __init__(self, page: ft.Page, es_admin: bool = True):
        """
        Inicializa la vista de gestión de clientes.
        
        Args:
            page: Objeto Page de Flet
            es_admin: True si el usuario es administrador, False si es vendedor
        """
        self.page = page
        self.api_cliente = ApiClient()
        self.es_admin = es_admin
        
        # Configurar página
        titulo = "VentasPOS - Gestionar Clientes (Admin)" if es_admin else "VentasPOS - Ver Clientes (Vendedor)"
        self.page.title = titulo
        self.page.vertical_alignment = ft.MainAxisAlignment.START
        self.page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
        
        # Verificar autenticación y rol
        self.verificar_acceso()
        
        # Estado
        self.clientes = []
        self.txt_nombre = ft.TextField(label="Nombre", width=250)
        self.txt_contacto = ft.TextField(label="Contacto", width=250)
        self.txt_telefono = ft.TextField(label="Teléfono", width=250)
        self.txt_email = ft.TextField(label="Email", width=250)
        self.txt_direccion = ft.TextField(label="Dirección", width=250, multiline=True, min_lines=2, max_lines=3)
        self.txt_limite_credito = ft.TextField(label="Límite Crédito", width=250, value="0.0")
        self.txt_error = ft.Text("", color=ft.Colors.RED, size=14)
        
        # Tabla de clientes
        self.tabla_clientes = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("ID")),
                ft.DataColumn(ft.Text("Nombre")),
                ft.DataColumn(ft.Text("Contacto")),
                ft.DataColumn(ft.Text("Teléfono")),
                ft.DataColumn(ft.Text("Email")),
                ft.DataColumn(ft.Text("Dirección")),
                ft.DataColumn(ft.Text("Límite Crédito")),
                ft.DataColumn(ft.Text("Activo")),
                ft.DataColumn(ft.Text("Acciones")),
            ],
            rows=[],
            width=1000
        )
        
        # Crear UI
        self.crear_ui()
     
    def verificar_acceso(self):
        """
        Verifica que el usuario tiene el rol adecuado.
        RF-011: Acceso de admin total o vendedor solo lectura.
        """
        sesion = obtener_sesion(self.page)
        token = sesion.get("token") or ""
        usuario = sesion.get("usuario", {}) or {}
        
        if not token:
            self.page.navigate("/login")
            return
        
        # Validar token con backend
        usuario_validado = self.api_cliente.get_me(token)
        if not usuario_validado:
            limpiar_sesion(self.page)
            self.page.navigate("/login")
            return
        
        # Si es vendedor, solo puede ver (lectura)
        if not self.es_admin and usuario_validado.get("rol") != "vendedor":
            self.page.navigate("/menu")
            return
    
    def crear_ui(self):
        """Crea la interfaz de usuario."""
        # Cargar clientes
        self.cargar_clientes()
        
        # Botón para refrescar
        btn_refrescar = ft.FilledButton(
            "Refrescar",
            on_click=lambda e: self.cargar_clientes(),
            width=150
        )
        
        # Campos solo lectureables para vendedor, editables para admin
        if self.es_admin:
            self.txt_nombre.disabled = False
            self.txt_limite_credito.disabled = False
            # Botón de crear/actualizar
            btn_texto = "Guardar Cliente"
        else:
            # Vendedor solo puede ver, los campos están deshabilitados
            self.txt_nombre.disabled = True
            self.txt_limite_credito.disabled = True
            # Para vendedor, solo mostramos un botón de "Volver"
            btn_texto = "Cerrar"
        
        # Formulario de creación/actualización
        formulario = ft.Column(
            [
                ft.Text("Cliente", size=16, weight=ft.FontWeight.BOLD),
                ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                ft.Row([self.txt_nombre], alignment=ft.MainAxisAlignment.CENTER),
                ft.Row([self.txt_contacto], alignment=ft.MainAxisAlignment.CENTER),
                ft.Row([self.txt_telefono], alignment=ft.MainAxisAlignment.CENTER),
                ft.Row([self.txt_email], alignment=ft.MainAxisAlignment.CENTER),
                ft.Row([self.txt_direccion], alignment=ft.MainAxisAlignment.CENTER),
                ft.Row([self.txt_limite_credito], alignment=ft.MainAxisAlignment.CENTER),
                self.txt_error,
                ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                ft.FilledButton(
                    btn_texto,
                    on_click=self.on_guardar_click,
                    width=150
                )
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER
        )
        
        # Layout principal
        buttons_row = ft.Row(
            [
                ft.FilledButton(
                    "Volver al Menú",
                    on_click=lambda e: self.page.navigate("/menu"),
                    width=150
                )
            ],
            alignment=ft.MainAxisAlignment.END
        ) if not self.es_admin else ft.Row(
            [
                ft.FilledButton(
                    "Volver al Menú",
                    on_click=lambda e: self.page.navigate("/menu"),
                    width=150
                )
            ],
            alignment=ft.MainAxisAlignment.END
        )
        
        self.page.add(
            ft.Column(
                [
                    ft.Text(titulo, size=20, weight=ft.FontWeight.BOLD),
                    ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                    ft.Row([btn_refrescar], alignment=ft.MainAxisAlignment.CENTER),
                    ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                    self.tabla_clientes,
                    ft.Divider(height=20, color=ft.Colors.TRANSPARENT),
                    formulario,
                    ft.Divider(height=20, color=ft.Colors.TRANSPARENT),
                    buttons_row,
                ],
                alignment=ft.MainAxisAlignment.START,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER
            )
        )
        self.page.update()
    
    def cargar_clientes(self):
        """Carga y muestra la lista de clientes."""
        token = obtener_sesion(self.page).get("token") or ""
        
        try:
            self.clientes = self.api_cliente.listar_clientes(token)
            self.actualizar_tabla()
            self.page.update()
        except Exception as ex:
            self.txt_error.value = f"Error al cargar clientes: {str(ex)}"
            self.page.update()
    
    def actualizar_tabla(self):
        """Actualiza la tabla con los datos de clientes."""
        rows = []
        for cli in self.clientes:
            cli_id = cli.get("id", 0)
            nombre = cli.get("nombre", "")
            contacto = cli.get("contacto") or "-"
            telefono = cli.get("telefono") or "-"
            email = cli.get("email") or "-"
            direccion = cli.get("direccion") or "-"
            limite_credito = cli.get("limite_credito", 0.0) or 0.0
            activo = "Sí" if cli.get("activo", False) else "No"
            
            # Botones según rol
            if self.es_admin:
                btn_eliminar = ft.IconButton(
                    icon=ft.Icons.DELETE,
                    tooltip="Eliminar cliente",
                    on_click=lambda e, cid=cli_id: self.on_eliminar_click(cid),
                    icon_color=ft.Colors.RED
                )
                btn_editar = ft.IconButton(
                    icon=ft.EDIT,
                    tooltip="Editar cliente",
                    on_click=lambda e, cid=cli_id: self.on_editar_click(cid),
                    icon_color=ft.Colors.BLUE
                )
            else:
                btn_editar = ft.IconButton(
                    icon=ft.INFO,
                    tooltip="Detalles",
                    on_click=lambda e, cid=cli_id: self.on_ver_click(cid),
                    icon_color=ft.Colors.GREEN
                )
                btn_eliminar = ft.Text("-", color=ft.Colors.GREY)
            
            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(str(cli_id))),
                        ft.DataCell(ft.Text(nombre)),
                        ft.DataCell(ft.Text(contacto)),
                        ft.DataCell(ft.Text(telefono)),
                        ft.DataCell(ft.Text(email)),
                        ft.DataCell(ft.Text(direccion)),
                        ft.DataCell(ft.Text(f"{limite_credito:.2f}")),
                        ft.DataCell(ft.Text(activo)),
                        ft.DataCell(ft.Row([btn_editar, btn_eliminar], alignment=ft.MainAxisAlignment.END) if self.es_admin else ft.Text("-")),
                    ]
                )
            )
        
        self.tabla_clientes.rows = rows
        self.page.update()
    
    def on_guardar_click(self, e: ft.ControlEvent):
        """Maneja el click en el botón guardar cliente."""
        nombre = self.txt_nombre.value
        contacto = self.txt_contacto.value or None
        telefono = self.txt_telefono.value or None
        email = self.txt_email.value or None
        direccion = self.txt_direccion.value or None
        limite_credito = self.txt_limite_credito.value or "0.0"
        
        # Validar campos obligatorios
        if not nombre:
            self.txt_error.value = "Por favor, ingrese el nombre del cliente"
            self.page.update()
            return
        
        try:
            limite_credito_float = float(limite_credito)
        except ValueError:
            self.txt_error.value = "Límite de crédito debe ser un número"
            self.page.update()
            return
        
        token = obtener_sesion(self.page).get("token") or ""
        
        try:
            respuesta = self.api_cliente.crear_cliente(token, nombre, contacto, telefono, email, direccion, limite_credito_float)
            
            # Limpiar formulario
            self.txt_nombre.value = ""
            self.txt_contacto.value = ""
            self.txt_telefono.value = ""
            self.txt_email.value = ""
            self.txt_direccion.value = ""
            self.txt_limite_credito.value = "0.0"
            self.txt_error.value = ""
            
            # Recargar lista de clientes
            self.cargar_clientes()
            
            self.page.update()
            
        except Exception as ex:
            mensaje = str(ex)
            if "409" in mensaje:
                self.txt_error.value = "Ya existe un cliente con ese nombre"
            else:
                self.txt_error.value = f"Error al guardar cliente: {mensaje}"
            self.page.update()
    
    def on_editar_click(self, cliente_id: int):
        """Maneja el click en editar cliente - precargar datos en el formulario."""
        cli = next((c for c in self.clientes if c.get("id") == cliente_id), None)
        if cli:
            self.txt_nombre.value = cli.get("nombre", "")
            self.txt_contacto.value = cli.get("contacto") or ""
            self.txt_telefono.value = cli.get("telefono") or ""
            self.txt_email.value = cli.get("email") or ""
            self.txt_direccion.value = cli.get("direccion") or ""
            self.txt_limite_credito.value = str(cli.get("limite_credito", 0.0) or 0.0)
            self.txt_error.value = ""
            self.page.update()
    
    def on_ver_click(self, cliente_id: int):
        """Maneja el click en ver detalles de cliente (solo vendedor)."""
        cli = next((c for c in self.clientes if c.get("id") == cliente_id), None)
        if cli:
            # Mostrar un diálogo con los detalles
            dlg = ft.AlertDialog(
                title=ft.Text(f"Cliente ID {cliente_id}"),
                content=ft.Column([
                    ft.Text(f"Nombre: {cli.get('nombre', '')}"),
                    ft.Text(f"Contacto: {cli.get('contacto', '') or 'N/A'}"),
                    ft.Text(f"Teléfono: {cli.get('telefono', '') or 'N/A'}"),
                    ft.Text(f"Email: {cli.get('email', '') or 'N/A'}"),
                    ft.Text(f"Dirección: {cli.get('direccion', '') or 'N/A'}"),
                    ft.Text(f"Límite Crédito: {cli.get('limite_credito', 0.0) or 0.0:.2f}"),
                    ft.Text(f"Activo: {'Sí' if cli.get('activo', False) else 'No'}"),
                ], 
                tight=True
                ),
                on_dismiss=lambda e: setattr(self.page.dialog, "open", False)
            )
            self.page.dialog = dlg
            dlg.open = True
            self.page.update()
    
    def on_eliminar_click(self, cliente_id: int):
        """Maneja el click en eliminar cliente."""
        token = obtener_sesion(self.page).get("token") or ""
        
        def on_confirm(e):
            try:
                self.api_cliente.eliminar_cliente(token, cliente_id)
                self.cargar_clientes()
                self.page.update()
                if self.page.dialog:
                    self.page.dialog.open = False
                    self.page.update()
            except Exception as ex:
                mensaje = str(ex)
                if "400" in mensaje:
                    self.txt_error.value = str(ex)
                else:
                    self.txt_error.value = f"Error al eliminar cliente: {mensaje}"
                self.page.update()
        
        dlg = ft.AlertDialog(
            title=ft.Text("Confirmar Eliminación"),
            content=ft.Text(f"¿Está seguro de eliminar al cliente ID {cliente_id}?"),
            on_confirm=on_confirm,
            on_dismiss=lambda e: setattr(self.page.dialog, "open", False)
        )
        self.page.dialog = dlg
        dlg.open = True
        self.page.update()


# Exportar para importación
VistaClientesClass = ClientesView