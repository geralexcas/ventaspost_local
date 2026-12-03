"""
Vista de Menú para VentasPOS.
RF-002, RF-008
"""

import flet as ft
from frontend_legacy.services.api_client import ApiClient
from frontend_legacy.services.session import (
    obtener_sesion, guardar_en_sesion, limpiar_sesion
)


class MenuView:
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
        self.api_cliente = ApiClient()
        
        # Configurar página
        self.page.title = "VentasPOS - Menú"
        self.page.vertical_alignment = ft.MainAxisAlignment.CENTER
        self.page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
        
        # Obtener datos del usuario desde sesión
        sesion = obtener_sesion(self.page)
        usuario = sesion.get("usuario", {}) or {}
        token = sesion.get("token") or ""
        
        # Verificar si hay sesión válida
        if not token or not usuario:
            self.page.navigate("/login")
            return
        
        # Verificar token con backend
        usuario_validado = self.api_cliente.get_me(token)
        if not usuario_validado:
            limpiar_sesion(self.page)
            self.page.navigate("/login")
            return
        
        # Actualizar datos de usuario en sesión
        guardar_en_sesion(self.page, "usuario", usuario_validado)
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
        
        # Botones de artículos e inventario (Spec 002)
        self.btn_articulos = ft.FilledButton(
            "Artículos",
            on_click=lambda e: self.page.navigate("/articulos"),
            width=200
        )
        self.btn_proveedores = None
        if usuario.get("rol") == "admin":
            self.btn_proveedores = ft.FilledButton(
                "Proveedores",
                on_click=lambda e: self.page.navigate("/proveedores"),
                width=200
            )
        self.btn_alertas = ft.FilledButton(
            "Alertas de Stock",
            on_click=lambda e: self.page.navigate("/alertas"),
            width=200
        )
        # Ajuste de inventario: solo admin (escritura)
        self.btn_inventario = None
        if usuario.get("rol") == "admin":
            self.btn_inventario = ft.FilledButton(
                "Ajustar Inventario",
                on_click=lambda e: self.page.navigate("/articulos"),
                width=200
            )
        
        # Ventas, recibos y saldos (Spec 007, RF-079): admin y vendedor
        self.btn_ventas = ft.FilledButton(
            "Ventas",
            on_click=lambda e: self.page.navigate("/ventas"),
            width=200
        )
        self.btn_recibos = ft.FilledButton(
            "Recibos",
            on_click=lambda e: self.page.navigate("/recibos"),
            width=200
        )
        self.btn_saldos = ft.FilledButton(
            "Saldos de clientes",
            on_click=lambda e: self.page.navigate("/saldos"),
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
        
        controles.append(self.btn_articulos)
        controles.append(ft.Divider(height=10, color=ft.Colors.TRANSPARENT))
        if self.btn_proveedores:
            controles.append(self.btn_proveedores)
            controles.append(ft.Divider(height=10, color=ft.Colors.TRANSPARENT))
        controles.append(self.btn_alertas)
        controles.append(ft.Divider(height=10, color=ft.Colors.TRANSPARENT))
        controles.append(self.btn_ventas)
        controles.append(ft.Divider(height=10, color=ft.Colors.TRANSPARENT))
        controles.append(self.btn_recibos)
        controles.append(ft.Divider(height=10, color=ft.Colors.TRANSPARENT))
        controles.append(self.btn_saldos)
        controles.append(ft.Divider(height=10, color=ft.Colors.TRANSPARENT))
        
        if self.btn_inventario:
            controles.append(self.btn_inventario)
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
        token = obtener_sesion(self.page).get("token") or ""
        
        if token:
            try:
                self.api_cliente.logout(token)
            except Exception:
                pass  # Ignorar error en logout, igual limpiamos sesión
        
        # Limpiar sesión
        limpiar_sesion(self.page)
        
        # Navegar a login
        self.page.navigate("/login")


# Exportar para importación
VistaMenuClass = MenuView
