"""
Paquete de rutas (routers) para VentasPOS API.
"""

from backend.app.routes import auth, users, articles, movements

__all__ = ["auth", "users", "articles", "movements"]
