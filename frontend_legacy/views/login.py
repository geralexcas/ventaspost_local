"""
Vista de Login para VentasPOS.
RF-001, RF-004, RF-008
"""

import flet as ft
from frontend_legacy.services.api_client import ApiClient
from frontend_legacy.services.session import guardar_en_sesion
import re


class LoginView:
    """
    Vista de login con formulario de autenticación.
    
    Contiene:
    - Campo de correo electrónico
    - Campo de contraseña
    - Botón de login
    - Mensaje de error
    """
    
    def __init__(self, page: ft.Page):
        """
        Inicializa la vista de login.
        
        Args:
            page: Objeto Page de Flet
        """
        self.page = page
        self.api_cliente = ApiClient()
        
        # Configurar página
        self.page.title = "VentasPOS - Login"
        self.page.vertical_alignment = ft.MainAxisAlignment.CENTER
        self.page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
        
        # Estado
        self.txt_correo = ft.TextField(
            label="Correo electrónico",
            hint_text="Ej: usuario@ejemplo.com",
            width=300,
            autofocus=True
        )
        self.txt_clave = ft.TextField(
            label="Contraseña",
            hint_text="Mínimo 8 caracteres",
            width=300,
            password=True,
            can_reveal_password=True
        )
        self.btn_login = ft.FilledButton(
            "Iniciar Sesión",
            on_click=self.on_login_click,
            width=300
        )
        self.txt_error = ft.Text("", color=ft.Colors.RED, size=14)
        
        # Crear formulario
        self.formulario = ft.Column(
            [
                ft.Text("VentasPOS", size=24, weight=ft.FontWeight.BOLD),
                ft.Text("Iniciar Sesión", size=18, weight=ft.FontWeight.BOLD),
                ft.Divider(height=20, color=ft.Colors.TRANSPARENT),
                self.txt_correo,
                self.txt_clave,
                ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                self.btn_login,
                ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                self.txt_error
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER
        )
        
        # Añadir formulario a la página
        self.page.add(self.formulario)
        self.page.update()
    
    def on_login_click(self, e: ft.ControlEvent, correo=None, clave=None):
        """
        Maneja el click en el botón de login.
        RF-001: Autenticación de usuarios
        
        Valida campos, llaman APICliente.login(), guarda token en sesión, navega a /menu
        
        Args:
            e: Evento de control (opcional, para compatibilidad con Flet)
            correo: Campo de correo (opcional, para tests)
            clave: Campo de clave (opcional, para tests)
        """
        # Obtener valores de los campos
        email = correo.value if correo else self.txt_correo.value
        password = clave.value if clave else self.txt_clave.value
        
        # Validar campos no vacíos
        if not email or not password:
            self.mostrar_error("Por favor, complete todos los campos")
            self.page.update()
            return
        
        # Validar formato de correo
        email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_regex, email):
            self.mostrar_error("Correo electrónico inválido")
            self.page.update()
            return
        
        # Validar longitud de clave
        if len(password) < 8:
            self.mostrar_error("La contraseña debe tener al menos 8 caracteres")
            self.page.update()
            return
        
        try:
            # Intentar login
            respuesta = self.api_cliente.login(email, password)
            
            # Guardar token y usuario en sesión
            guardar_en_sesion(self.page, "token", respuesta["token"])
            guardar_en_sesion(self.page, "usuario", respuesta["usuario"])
            
            # Limpiar mensaje de error
            self.mostrar_error("")
            
            # Navegar a /menu
            self.page.navigate("/menu")
            
        except Exception as ex:
            # Mostrar mensaje de error
            mensaje = str(ex)
            if "401" in mensaje:
                self.mostrar_error("Credenciales inválidas")
            elif "403" in mensaje:
                self.mostrar_error("Usuario inactivo")
            else:
                self.mostrar_error(f"Error al iniciar sesión: {mensaje}")
            self.page.update()
    
    def mostrar_error(self, mensaje: str):
        """Muestra un mensaje de error."""
        self.txt_error.value = mensaje


# Exportar para importación
VistaLoginClass = LoginView
