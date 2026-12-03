"""
Aplicación principal de VentasPOS Frontend.
Manejo de rutas y navegación entre vistas.
"""

import flet as ft
from frontend_legacy.views.login import LoginView
from frontend_legacy.views.menu import MenuView
from frontend_legacy.views.users import UsersView
from frontend_legacy.views.articles import ArticlesView
from frontend_legacy.views.proveedores import ProveedoresView
from frontend_legacy.views.inventory import InventoryAdjustmentView
from frontend_legacy.views.alerts import AlertsView
from frontend_legacy.views.sales import SalesView
from frontend_legacy.views.receipts import ReceiptsView
from frontend_legacy.views.customer_balance import CustomerBalanceView
from frontend_legacy.services.session import obtener_sesion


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
        
        # Llamar manualmente al handler para la ruta inicial
        # Esto evita problemas de sincronización con navigate()
        self.on_route_change("/login")
    
    def on_route_change(self, route):
        """
        Maneja cambios de ruta.
        Configura `page.on_route_change`, maneja `/login`, `/menu`, `/usuarios`
        RF-001, RF-004, RF-006, RF-007, RF-008
        
        Args:
            route: Ruta actual (str) o evento RouteChangeEvent de Flet
        """
        if not isinstance(route, str):
            route = route.route

        # Limpiar la página
        self.page.controls.clear()
        
        # Implementar redirección automática a /login sin token
        token = obtener_sesion(self.page).get("token") or ""
        
        if route == "/login":
            # Siempre permitir login
            LoginView(self.page)
        elif route == "/menu":
            if not token:
                self.page.navigate("/login")
                return
            MenuView(self.page)
        elif route == "/usuarios":
            if not token:
                self.page.navigate("/login")
                return
            UsersView(self.page)
        elif route == "/articulos":
            if not token:
                self.page.navigate("/login")
                return
            ArticlesView(self.page)
        elif route == "/proveedores":
            if not token:
                self.page.navigate("/login")
                return
            ProveedoresView(self.page)
        elif route.startswith("/inventario"):
            if not token:
                self.page.navigate("/login")
                return
            partes = route.split("/")
            article_id = None
            if len(partes) > 2 and partes[2].isdigit():
                article_id = int(partes[2])
            if article_id is None:
                # Sin artículo seleccionado, ir al listado
                self.page.navigate("/articulos")
                return
            InventoryAdjustmentView(self.page, article_id=article_id)
        elif route == "/alertas":
            if not token:
                self.page.navigate("/login")
                return
            AlertsView(self.page)
        elif route == "/ventas":
            if not token:
                self.page.navigate("/login")
                return
            SalesView(self.page)
        elif route == "/recibos":
            if not token:
                self.page.navigate("/login")
                return
            ReceiptsView(self.page)
        elif route == "/saldos":
            if not token:
                self.page.navigate("/login")
                return
            CustomerBalanceView(self.page)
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
        token = obtener_sesion(self.page).get("token") or ""
        if not token:
            self.page.navigate("/login")
        else:
            # Forzar recarga de la vista actual
            self.on_route_change(self.page.route)
            self.page.update()


async def main(page: ft.Page):
    """
    Función principal de la aplicación.
    
    Args:
        page: Objeto Page de Flet
    """
    VentasPOSApp(page)


# Iniciar la aplicación
if __name__ == "__main__":
    ft.run(main, view=ft.AppView.WEB_BROWSER)
