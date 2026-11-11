"""
Vista de Menú para VentasPOS.
RF-002, RF-008
"""

import flet as ft
from frontend.servicios.api_cliente import APICliente


class VistaMenu:
    """
    Vista principal que muestra el menú según el rol del usuario.
    
    Muestra:
    - Datos del usuario autenticado
    - Botón de logout
    - Opciones según rol (admin ve gestión de usuarios)
    """
    
    def __init__(self, page: ft.Page):
        """
        Inicializa la vista de menú.
        
        Args:
            page: Objeto Page de Flet
        """
        self.page = page
        self.api_cliente = APICliente()
        
        # Configurar página
        self.page.title = "VentasPOS - Menú"
        self.page.vertical_alignment = ft.MainAxisAlignment.CENTER
        self.page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
        
        # Obtener datos del usuario desde sesión
        usuario = self.page.session.store.get("usuario", {})
        token = self.page.session.store.get("token") or ""
        
        # Verificar si hay sesión válida
        if not token or not usuario:
            self.page.navigate("/login")
            return
        
        # Verificar token con backend
        usuario_validado = self.api_cliente.get_me(token)
        if not usuario_validado:
            self.page.session.clear()
            self.page.navigate("/login")
            return
        
        # Actualizar datos de usuario en sesión
        self.page.session["usuario"] = usuario_validado
        usuario = usuario_validado
        
        # Crear UI
        self.txt_bienvenido = ft.Text(
            f"Bienvenido, {usuario.get('correo', '')}",
            size=18,
            weight=ft.FontWeight.BOLD
        )
        self.txt_rol = ft.Text(
            f"Rol: {usuario.get('rol', '')}",
            size=16
        )
        
        self.btn_logout = ft.FilledButton(
            "Cerrar Sesión",
            on_click=self.on_logout_click,
            width=200
        )
        
        # Botón para gestión de usuarios (solo admin)
        self.btn_usuarios = None
        if usuario.get("rol") == "admin":
            self.btn_usuarios = ft.FilledButton(
                "Gestionar Usuarios",
                on_click=lambda e: self.page.navigate("/usuarios"),
                width=200
            )
        
        # Crear layout
        controles = [
            ft.Text("VentasPOS", size=24, weight=ft.FontWeight.BOLD),
            ft.Divider(height=20, color=ft.Colors.TRANSPARENT),
            self.txt_bienvenido,
            self.txt_rol,
            ft.Divider(height=40, color=ft.Colors.TRANSPARENT),
            ft.Text("Opciones:", size=16, weight=ft.FontWeight.BOLD),
            ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
        ]
        
        if self.btn_usuarios:
            controles.append(self.btn_usuarios)
            controles.append(ft.Divider(height=10, color=ft.Colors.TRANSPARENT))
        
        controles.append(self.btn_logout)
        
        self.contenido = ft.Column(
            controles,
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER
        )
        
        # Añadir a página
        self.page.add(self.contenido)
        self.page.update()
    
    def on_logout_click(self, e: ft.ControlEvent):
        """
        Maneja el click en el botón de logout.
        RF-004, RF-007: Cierre de sesión
        
        Llama APICliente.logout(), limpia sesión, navega a /login
        """
        token = self.page.session.store.get("token") or ""
        
        if token:
            try:
                self.api_cliente.logout(token)
            except Exception:
                pass  # Ignorar error en logout, igual limpiamos sesión
        
        # Limpiar sesión
        self.page.session.clear()
        
        # Navegar a login
        self.page.navigate("/login")


# Exportar para importación
VistaMenuClass = VistaMenu
