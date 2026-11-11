"""
Aplicación principal de VentasPOS Frontend.
Manejo de rutas y navegación entre vistas.
"""

import flet as ft
from frontend.vistas.login import VistaLogin
from frontend.vistas.menu import VistaMenu
from frontend.vistas.usuarios import VistaUsuarios


class VentasPOSApp:
    """
    Aplicación principal que maneja la navegación entre vistas.
    """
    
    def __init__(self, page: ft.Page):
        """
        Inicializa la aplicación.
        
        Args:
            page: Objeto Page de Flet
        """
        self.page = page
        self.page.on_route_change = self.on_route_change
        self.page.on_view_pop = self.on_view_pop
        
        # Configuración de la página
        self.page.title = "VentasPOS"
        self.page.theme_mode = ft.ThemeMode.LIGHT
        
        # Inicializar sesión si no existe
        if not hasattr(self.page.session, "store"):
            self.page.session.store = {}
        
        # Llamar manualmente al handler para la ruta inicial
        # Esto evita problemas de sincronización con navigate()
        self.on_route_change("/login")
    
    def on_route_change(self, route: str):
        """
        Maneja cambios de ruta.
        Configura `page.on_route_change`, maneja `/login`, `/menu`, `/usuarios`
        RF-001, RF-004, RF-006, RF-007, RF-008
        
        Args:
            route: Ruta actual
        """
        # Limpiar la página
        self.page.controls.clear()
        
        # Implementar redirección automática a /login sin token
        token = self.page.session.store.get("token") or ""
        
        if route == "/login":
            # Siempre permitir login
            VistaLogin(self.page)
        elif route == "/menu":
            if not token:
                self.page.navigate("/login")
                return
            VistaMenu(self.page)
        elif route == "/usuarios":
            if not token:
                self.page.navigate("/login")
                return
            VistaUsuarios(self.page)
        else:
            # Ruta desconocida, redirigir a login
            self.page.navigate("/login")
        
        self.page.update()
    
    def on_view_pop(self, view_pop_event: ft.ViewPopEvent):
        """
        Maneja el evento de pop de vista (navegación atrás).
        
        Args:
            view_pop_event: Evento de pop
        """
        # Limpiar la página
        self.page.controls.clear()
        
        # Navegar a login si no hay sesión
        token = self.page.session.store.get("token") or ""
        if not token:
            self.page.navigate("/login")
        else:
            # Forzar recarga de la vista actual
            self.on_route_change(self.page.route)
            self.page.update()


def main(page: ft.Page):
    """
    Función principal de la aplicación.
    
    Args:
        page: Objeto Page de Flet
    """
    VentasPOSApp(page)


# Iniciar la aplicación
if __name__ == "__main__":
    ft.run(main, view=ft.AppView.WEB_BROWSER)
