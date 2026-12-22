"""Sidebar navigation filtered by the authenticated user's role."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


@dataclass(frozen=True)
class NavItem:
    key: str
    label: str
    icon: str
    admin_only: bool = False


NAV_ITEMS: List[NavItem] = [
    NavItem("dashboard", "Panel", "▦"),
    NavItem("sales", "Ventas", "🛒"),
    NavItem("cash", "Caja", "▣"),
    NavItem("products", "Artículos", "▤"),
    NavItem("partners", "Proveedores y clientes", "👥"),
    NavItem("purchases", "Compras / OCR", "📄", admin_only=True),
    NavItem("users", "Usuarios", "⚙", admin_only=True),
]


class Sidebar(QFrame):
    navigation_requested = Signal(str)
    logout_requested = Signal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setFixedWidth(236)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)

        self._buttons: Dict[str, QPushButton] = {}
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 22, 16, 18)
        layout.setSpacing(6)

        brand = QLabel("VentasPOS")
        brand.setObjectName("SidebarBrand")
        layout.addWidget(brand)
        subtitle = QLabel("Inventario y ventas")
        subtitle.setObjectName("SidebarSubtitle")
        layout.addWidget(subtitle)
        layout.addSpacing(18)

        self._nav_layout = QVBoxLayout()
        self._nav_layout.setSpacing(4)
        layout.addLayout(self._nav_layout)
        layout.addStretch(1)

        self.user_label = QLabel("")
        self.user_label.setObjectName("SidebarUser")
        self.user_label.setWordWrap(True)
        layout.addWidget(self.user_label)

        self.role_label = QLabel("")
        self.role_label.setObjectName("SidebarRole")
        layout.addWidget(self.role_label)

        self.logout_button = QPushButton("Cerrar sesión")
        self.logout_button.setObjectName("SidebarLogout")
        self.logout_button.clicked.connect(self.logout_requested.emit)
        layout.addWidget(self.logout_button)

    # ------------------------------------------------------------------ API
    def set_user(self, user: Optional[Dict]) -> None:
        """Rebuild visible entries for the given user."""
        user = user or {}
        role = str(user.get("rol") or user.get("role") or "")
        admin = role == "admin"

        for button in self._buttons.values():
            self._group.removeButton(button)
            button.deleteLater()
        self._buttons.clear()

        for item in NAV_ITEMS:
            if item.admin_only and not admin:
                continue
            button = QPushButton(f"{item.icon}   {item.label}")
            button.setObjectName("NavButton")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, key=item.key: self.navigation_requested.emit(key))
            self._group.addButton(button)
            self._nav_layout.addWidget(button)
            self._buttons[item.key] = button

        self.user_label.setText(str(user.get("correo") or user.get("email") or "Usuario"))
        self.role_label.setText(f"Rol: {role}" if role else "")

    def nav_keys(self) -> List[str]:
        return list(self._buttons.keys())

    def button_for(self, key: str) -> Optional[QPushButton]:
        return self._buttons.get(key)

    def select(self, key: str) -> None:
        button = self._buttons.get(key)
        if button is not None:
            button.setChecked(True)
