"""
Vista de Gestión de Proveedores para VentasPOS.
RF-010: Gestión de proveedores (solo accesible por administradores).
"""
import flet as ft
from frontend_legacy.services.api_client import ApiClient
from frontend_legacy.services.session import (
    obtener_sesion, guardar_en_sesion, limpiar_sesion
)


class ProveedoresView:
    """
    Vista para gestión de proveedores (solo accesible por administradores).
    
    Contiene:
    - Tabla de proveedores
    - Formulario para crear/actualizar proveedor
    - Botones para editar/eliminar proveedor
    """
    
    def __init__(self, page: ft.Page):
        """
        Inicializa la vista de gestión de proveedores.
        
        Args:
            page: Objeto Page de Flet
        """
        self.page = page
        self.api_cliente = ApiClient()
        
        # Configurar página
        self.page.title = "VentasPOS - Gestionar Proveedores"
        self.page.vertical_alignment = ft.MainAxisAlignment.START
        self.page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
        
        # Verificar autenticación y rol
        self.verificar_acceso()
        
        # Estado
        self.proveedores = []
        self.txt_nombre = ft.TextField(label="Nombre", width=250)
        self.txt_contacto = ft.TextField(label="Contacto", width=250)
        self.txt_telefono = ft.TextField(label="Teléfono", width=250)
        self.txt_email = ft.TextField(label="Email", width=250)
        self.txt_direccion = ft.TextField(label="Dirección", width=250, multiline=True, min_lines=2, max_lines=3)
        self.txt_condiciones_pago = ft.TextField(label="Condiciones de Pago", width=250)
        self.txt_nit = ft.TextField(label="NIT", width=250)
        self.txt_cuenta_bancaria = ft.TextField(label="Cuenta bancaria", width=250)
        self.txt_error = ft.Text("", color=ft.Colors.RED, size=14)
        
        # Tabla de proveedores
        self.tabla_proveedores = ft.DataTable(
            heading_row_height=48,
            columns=[
                ft.DataColumn(ft.Text("ID")),
                ft.DataColumn(ft.Text("Nombre")),
                ft.DataColumn(ft.Text("Contacto")),
                ft.DataColumn(ft.Text("Teléfono")),
                ft.DataColumn(ft.Text("Email")),
                ft.DataColumn(ft.Text("Dirección")),
                ft.DataColumn(ft.Text("Condiciones Pago")),
                ft.DataColumn(ft.Text("NIT")),
                ft.DataColumn(ft.Text("Cuenta bancaria")),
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
        Verifica que el usuario tiene rol de administrador.
        RF-010: Acceso restringido a administradores
        
        Si no es admin, redirige a /menu
        """
        sesion = obtener_sesion(self.page)
        token = sesion.get("token") or ""
        usuario = sesion.get("usuario", {}) or {}
        
        if not token or usuario.get("rol") != "admin":
            self.page.navigate("/menu")
            return
        
        # Validar token con backend
        usuario_validado = self.api_cliente.get_me(token)
        if not usuario_validado or usuario_validado.get("rol") != "admin":
            limpiar_sesion(self.page)
            self.page.navigate("/login")
            return
    
    def crear_ui(self):
        """Crea la interfaz de usuario."""
        # Cargar proveedores
        self.cargar_proveedores()
        
        # Barra superior fija: volver al menú y guardar (siempre visibles)
        barra_superior = ft.Row(
            [
                ft.FilledButton(
                    "Volver al Menú",
                    on_click=lambda e: self.page.navigate("/menu"),
                    width=150
                ),
                ft.Text("Gestión de Proveedores", size=20, weight=ft.FontWeight.BOLD),
                ft.FilledButton(
                    "Guardar Proveedor",
                    on_click=self.on_guardar_click,
                    width=150
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )

        # Formulario de datos del proveedor
        formulario = ft.Column(
            [
                ft.Text("Datos del proveedor", size=16, weight=ft.FontWeight.BOLD),
                self.txt_nombre,
                self.txt_contacto,
                self.txt_telefono,
                self.txt_email,
                self.txt_direccion,
                self.txt_condiciones_pago,
                self.txt_nit,
                self.txt_cuenta_bancaria,
                self.txt_error,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )

        # Tabla con scroll horizontal (ocupa el resto de la pantalla)
        tabla = ft.Row(
            [self.tabla_proveedores],
            scroll=ft.ScrollMode.AUTO,
        )

        # Layout principal: barra arriba, tabla y formulario debajo
        self.page.add(
            ft.Column(
                [
                    barra_superior,
                    ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                    tabla,
                    ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                    formulario,
                ],
                expand=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            )
        )
        self.page.update()
    
    def cargar_proveedores(self):
        """Carga y muestra la lista de proveedores."""
        token = obtener_sesion(self.page).get("token") or ""
        
        try:
            data = self.api_cliente.listar_proveedores(token)
            self.proveedores = data.get("proveedores", [])
            self.actualizar_tabla()
            self.page.update()
        except Exception as ex:
            self.txt_error.value = f"Error al cargar proveedores: {str(ex)}"
            self.page.update()
    
    def actualizar_tabla(self):
        """Actualiza la tabla con los datos de proveedores."""
        rows = []
        for prov in self.proveedores:
            prov_id = prov.get("id", 0)
            nombre = prov.get("nombre", "")
            contacto = prov.get("contacto", "") or "-"
            telefono = prov.get("telefono", "") or "-"
            email = prov.get("email", "") or "-"
            direccion = prov.get("direccion", "") or "-"
            condiciones_pago = prov.get("condiciones_pago", "") or "-"
            nit = prov.get("nit", "") or "-"
            cuenta_bancaria = prov.get("cuenta_bancaria", "") or "-"
            activo = "Sí" if prov.get("activo", False) else "No"
            
            # Botones de editar/eliminar
            btn_eliminar = ft.IconButton(
                icon=ft.Icons.DELETE,
                tooltip="Eliminar proveedor",
                on_click=lambda e, pid=prov_id: self.on_eliminar_click(pid),
                icon_color=ft.Colors.RED
            )
            btn_editar = ft.IconButton(
                icon=ft.Icons.EDIT,
                tooltip="Editar proveedor",
                on_click=lambda e, pid=prov_id: self.on_editar_click(pid),
                icon_color=ft.Colors.BLUE
            )
            
            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(str(prov_id))),
                        ft.DataCell(ft.Text(nombre)),
                        ft.DataCell(ft.Text(contacto)),
                        ft.DataCell(ft.Text(telefono)),
                        ft.DataCell(ft.Text(email)),
                        ft.DataCell(ft.Text(direccion)),
                        ft.DataCell(ft.Text(condiciones_pago)),
                        ft.DataCell(ft.Text(nit)),
                        ft.DataCell(ft.Text(cuenta_bancaria)),
                        ft.DataCell(ft.Text(activo)),
                        ft.DataCell(ft.Row([btn_editar, btn_eliminar], alignment=ft.MainAxisAlignment.END)),
                    ]
                )
            )
        
        self.tabla_proveedores.rows = rows
        self.page.update()
    
    def on_guardar_click(self, e: ft.ControlEvent):
        """Maneja el click en el botón guardar proveedor."""
        nombre = self.txt_nombre.value
        contacto = self.txt_contacto.value or None
        telefono = self.txt_telefono.value or None
        email = self.txt_email.value or None
        direccion = self.txt_direccion.value or None
        condiciones_pago = self.txt_condiciones_pago.value or None
        nit = self.txt_nit.value or None
        cuenta_bancaria = self.txt_cuenta_bancaria.value or None
        
        # Validar campos obligatorios
        if not nombre:
            self.txt_error.value = "Por favor, ingrese el nombre del proveedor"
            self.page.update()
            return
        
        token = obtener_sesion(self.page).get("token") or ""
        
        try:
            # Intentar crear (si no tiene ID es crear, si tiene es actualizar)
            # Por simplicidad, siempre intentamos crear con el ID si existe
            respuesta = self.api_cliente.crear_proveedor(
                token, nombre, contacto, telefono, email, direccion, condiciones_pago,
                nit=nit, cuenta_bancaria=cuenta_bancaria
            )
            
            # Limpiar formulario
            self.txt_nombre.value = ""
            self.txt_contacto.value = ""
            self.txt_telefono.value = ""
            self.txt_email.value = ""
            self.txt_direccion.value = ""
            self.txt_condiciones_pago.value = ""
            self.txt_nit.value = ""
            self.txt_cuenta_bancaria.value = ""
            self.txt_error.value = ""
            
            # Recargar lista de proveedores
            self.cargar_proveedores()
            
            self.page.update()
            
        except Exception as ex:
            mensaje = str(ex)
            if "409" in mensaje:
                self.txt_error.value = "Ya existe un proveedor con ese nombre"
            elif "400" in mensaje and "artículos" in mensaje.lower():
                self.txt_error.value = "No se puede eliminar/actualizar proveedor que tiene artículos asociados"
            else:
                self.txt_error.value = f"Error al guardar proveedor: {mensaje}"
            self.page.update()
    
    def on_editar_click(self, proveedor_id: int):
        """Maneja el click en editar proveedor - precargar datos en el formulario."""
        prov = next((p for p in self.proveedores if p.get("id") == proveedor_id), None)
        if prov:
            self.txt_nombre.value = prov.get("nombre", "")
            self.txt_contacto.value = prov.get("contacto") or ""
            self.txt_telefono.value = prov.get("telefono") or ""
            self.txt_email.value = prov.get("email") or ""
            self.txt_direccion.value = prov.get("direccion") or ""
            self.txt_condiciones_pago.value = prov.get("condiciones_pago") or ""
            self.txt_nit.value = prov.get("nit") or ""
            self.txt_cuenta_bancaria.value = prov.get("cuenta_bancaria") or ""
            self.txt_error.value = ""
            self.page.update()
    
    def on_eliminar_click(self, proveedor_id: int):
        """Maneja el click en eliminar proveedor."""
        token = obtener_sesion(self.page).get("token") or ""
        
        def on_confirm(e):
            try:
                self.api_cliente.eliminar_proveedor(token, proveedor_id)
                self.cargar_proveedores()
                self.page.update()
                # Cerrar diálogo si está abierto
                if self.page.dialog:
                    self.page.dialog.open = False
                    self.page.update()
            except Exception as ex:
                mensaje = str(ex)
                if "400" in mensaje and "artículos" in mensaje.lower():
                    self.txt_error.value = "No se puede eliminar proveedor que tiene artículos asociados"
                else:
                    self.txt_error.value = f"Error al eliminar proveedor: {mensaje}"
                self.page.update()
        
        dlg = ft.AlertDialog(
            title=ft.Text("Confirmar Eliminación"),
            content=ft.Text(f"¿Está seguro de eliminar el proveedor ID {proveedor_id}?"),
            on_confirm=on_confirm,
            on_dismiss=lambda e: setattr(self.page.dialog, "open", False)
        )
        self.page.dialog = dlg
        dlg.open = True
        self.page.update()


# Exportar para importación
VistaProveedoresClass = ProveedoresView