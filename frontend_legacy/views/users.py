"""
Vista de Gestión de Usuarios para VentasPOS.
RF-002, RF-006
"""

import flet as ft
from frontend_legacy.services.api_client import ApiClient
from frontend_legacy.services.session import (
    obtener_sesion, guardar_en_sesion, limpiar_sesion
)
import re


class UsersView:
    """
    Vista para gestión de usuarios (solo accesible por administradores).
    
    Contiene:
    - Tabla de usuarios
    - Formulario para crear usuario
    - Botón para eliminar usuario
    """
    
    def __init__(self, page: ft.Page):
        """
        Inicializa la vista de gestión de usuarios.
        
        Args:
            page: Objeto Page de Flet
        """
        self.page = page
        self.api_cliente = ApiClient()
        
        # Configurar página
        self.page.title = "VentasPOS - Gestionar Usuarios"
        self.page.vertical_alignment = ft.MainAxisAlignment.START
        self.page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
        
        # Verificar autenticación y rol
        self.verificar_acceso()
        
        # Estado
        self.usuarios = []
        self.txt_correo = ft.TextField(label="Correo", hint_text="Ej: usuario@ejemplo.com", width=250)
        self.txt_clave = ft.TextField(label="Contraseña", hint_text="Mínimo 8 caracteres", width=250, password=True)
        self.dd_rol = ft.Dropdown(
            label="Rol",
            options=[
                ft.dropdown.Option("admin"),
                ft.dropdown.Option("vendedor")
            ],
            width=250
        )
        self.txt_error = ft.Text("", color=ft.Colors.RED, size=14)
        
        # Tabla de usuarios
        self.tabla_usuarios = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("ID")),
                ft.DataColumn(ft.Text("Correo")),
                ft.DataColumn(ft.Text("Rol")),
                ft.DataColumn(ft.Text("Activo")),
                ft.DataColumn(ft.Text("Acciones")),
            ],
            rows=[],
            width=800
        )
        
        # Crear UI
        self.crear_ui()
    
    def verificar_acceso(self):
        """
        Verifica que el usuario tiene rol de administrador.
        RF-002: Acceso restringido a administradores
        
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
        # Cargar usuarios
        self.cargar_usuarios()
        
        # Botón para refrescar
        btn_refrescar = ft.FilledButton(
            "Refrescar",
            on_click=lambda e: self.cargar_usuarios(),
            width=150
        )
        
        # Formulario de creación
        formulario = ft.Column(
            [
                ft.Text("Crear Nuevo Usuario", size=16, weight=ft.FontWeight.BOLD),
                ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                ft.Row([self.txt_correo, self.txt_clave], alignment=ft.MainAxisAlignment.CENTER),
                ft.Row([self.dd_rol], alignment=ft.MainAxisAlignment.CENTER),
                self.txt_error,
                ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                ft.FilledButton(
                    "Crear Usuario",
                    on_click=self.on_crear_usuario_click,
                    width=150
                )
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER
        )
        
        # Layout principal
        self.page.add(
            ft.Column(
                [
                    ft.Text("Gestión de Usuarios", size=20, weight=ft.FontWeight.BOLD),
                    ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                    ft.Row([btn_refrescar], alignment=ft.MainAxisAlignment.CENTER),
                    ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                    self.tabla_usuarios,
                    ft.Divider(height=20, color=ft.Colors.TRANSPARENT),
                    formulario,
                    ft.Divider(height=20, color=ft.Colors.TRANSPARENT),
                    ft.FilledButton(
                        "Volver al Menú",
                        on_click=lambda e: self.page.navigate("/menu"),
                        width=150
                    )
                ],
                alignment=ft.MainAxisAlignment.START,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER
            )
        )
        self.page.update()
    
    def cargar_usuarios(self):
        """
        Carga y muestra la lista de usuarios.
        RF-006: Consulta de usuarios
        """
        token = obtener_sesion(self.page).get("token") or ""
        
        try:
            self.usuarios = self.api_cliente.listar_usuarios(token)
            self.actualizar_tabla()
            self.page.update()
        except Exception as ex:
            self.txt_error.value = f"Error al cargar usuarios: {str(ex)}"
            self.page.update()
    
    def actualizar_tabla(self):
        """Actualiza la tabla con los datos de usuarios."""
        rows = []
        sesion = obtener_sesion(self.page)
        token = sesion.get("token") or ""
        usuario_actual_id = (sesion.get("usuario", {}) or {}).get("id", 0)
        
        for usuario in self.usuarios:
            usuario_id = usuario.get("id", 0)
            correo = usuario.get("correo", "")
            rol = usuario.get("rol", "")
            activo = "Sí" if usuario.get("activo", False) else "No"
            
            # Botón de eliminar (no permitir eliminar a sí mismo)
            btn_eliminar = ft.FilledButton(
                "Eliminar",
                on_click=lambda e, uid=usuario_id: self.on_eliminar_click(uid),
                disabled=usuario_id == usuario_actual_id
            ) if usuario_id != usuario_actual_id else ft.Text("-", color=ft.Colors.GREY)
            
            rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(str(usuario_id))),
                        ft.DataCell(ft.Text(correo)),
                        ft.DataCell(ft.Text(rol)),
                        ft.DataCell(ft.Text(activo)),
                        ft.DataCell(btn_eliminar if isinstance(btn_eliminar, ft.FilledButton) else ft.Text("-")),
                    ]
                )
            )
        
        self.tabla_usuarios.rows = rows
    
    def on_crear_usuario_click(self, e: ft.ControlEvent):
        """
        Maneja el click en el botón de crear usuario.
        RF-006, RF-009: Creación de usuarios con validación
        """
        correo = self.txt_correo.value
        clave = self.txt_clave.value
        rol = self.dd_rol.value
        token = obtener_sesion(self.page).get("token") or ""
        
        # Validar campos
        if not correo or not clave or not rol:
            self.txt_error.value = "Por favor, complete todos los campos"
            self.page.update()
            return
        
        # Validar formato de correo
        email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_regex, correo):
            self.txt_error.value = "Correo electrónico inválido"
            self.page.update()
            return
        
        # Validar longitud de clave
        if len(clave) < 8:
            self.txt_error.value = "La contraseña debe tener al menos 8 caracteres"
            self.page.update()
            return
        
        try:
            # Crear usuario
            respuesta = self.api_cliente.crear_usuario(token, correo, clave, rol)
            
            # Limpiar formulario
            self.txt_correo.value = ""
            self.txt_clave.value = ""
            self.dd_rol.value = None
            self.txt_error.value = ""
            
            # Recargar lista de usuarios
            self.cargar_usuarios()
            
            self.page.update()
            
        except Exception as ex:
            mensaje = str(ex)
            if "409" in mensaje:
                self.txt_error.value = "El correo ya está en uso"
            elif "422" in mensaje:
                self.txt_error.value = f"Error de validación: {mensaje}"
            else:
                self.txt_error.value = f"Error al crear usuario: {mensaje}"
            self.page.update()
    
    def on_eliminar_click(self, usuario_id: int):
        """
        Maneja el click en el botón de eliminar usuario.
        RF-006: Eliminación de usuarios
        """
        token = obtener_sesion(self.page).get("token") or ""
        
        try:
            # Mostrar diálogo de confirmación
            def on_confirm(e):
                try:
                    self.api_cliente.eliminar_usuario(token, usuario_id)
                    self.cargar_usuarios()
                    self.page.update()
                    dlg.open = False
                    self.page.update()
                except Exception as ex:
                    mensaje = str(ex)
                    if "400" in mensaje and "últim" in mensaje.lower():
                        self.txt_error.value = "No se puede eliminar el último administrador"
                    elif "400" in mensaje:
                        self.txt_error.value = str(ex)
                    else:
                        self.txt_error.value = f"Error al eliminar usuario: {mensaje}"
                    self.page.update()
            
            dlg = ft.AlertDialog(
                title=ft.Text("Confirmar Eliminación"),
                content=ft.Text(f"¿Está seguro de eliminar al usuario con ID {usuario_id}?"),
                on_confirm=on_confirm,
                on_dismiss=lambda e: setattr(dlg, "open", False)
            )
            self.page.dialog = dlg
            dlg.open = True
            self.page.update()
            
        except Exception as ex:
            self.txt_error.value = f"Error al eliminar usuario: {str(ex)}"
            self.page.update()


# Exportar para importación
VistaUsuariosClass = UsersView
