"""
Helper de sesión para VentasPOS Frontend.
Abstrae el acceso a la sesión de Flet (page.session.store) de forma
compatible con sesiones en dict (usadas en tests con Mock).
"""

from typing import Any, Dict, Optional


class _StoreAdapter:
    """Expone un SessionStore de Flet con la interfaz de dict que usan las vistas."""

    def __init__(self, store):
        self._store = store

    def get(self, clave: str, default: Optional[Any] = None) -> Any:
        valor = self._store.get(clave)
        return default if valor is None else valor

    def __getitem__(self, clave: str) -> Any:
        return self._store.get(clave)

    def __setitem__(self, clave: str, valor: Any) -> None:
        self._store.set(clave, valor)

    def __contains__(self, clave: str) -> bool:
        return self._store.contains_key(clave)

    def clear(self) -> None:
        self._store.clear()


def obtener_sesion(page) -> Dict[str, Any]:
    """
    Retorna el almacenamiento de sesión de la página.

    Con Flet real devuelve un adaptador sobre page.session.store (SessionStore);
    en tests con sesiones en dict devuelve la propia sesión; nunca lanza excepción.
    """
    sesion = getattr(page, "session", None)
    if sesion is None:
        return {}
    if isinstance(sesion, dict):
        return sesion
    store = getattr(sesion, "store", None)
    if isinstance(store, dict):
        return store
    if store is not None and hasattr(store, "contains_key"):
        return _StoreAdapter(store)
    return {}


def obtener_de_sesion(page, clave: str, default: Optional[Any] = None) -> Any:
    """Lee una clave de la sesión de la página."""
    return obtener_sesion(page).get(clave, default)


def guardar_en_sesion(page, clave: str, valor: Any) -> None:
    """Escribe una clave en la sesión de la página."""
    obtener_sesion(page)[clave] = valor


def limpiar_sesion(page) -> None:
    """Vacía la sesión de la página."""
    sesion = obtener_sesion(page)
    try:
        sesion.clear()
    except Exception:
        pass
