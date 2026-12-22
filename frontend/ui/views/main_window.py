"""Main window: login gate, sidebar shell and lazy view navigation."""

from __future__ import annotations

from typing import Dict, Optional

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from frontend.config import APP_NAME
from frontend.context import AppContext
from frontend.ui.views.cash_view import CashView
from frontend.ui.views.dashboard_view import DashboardView
from frontend.ui.views.login_view import LoginView
from frontend.ui.views.partners_view import PartnersView
from frontend.ui.views.pos_sales_view import PosSalesView
from frontend.ui.views.products_view import ProductsView
from frontend.ui.views.purchases_view import PurchasesView
from frontend.ui.views.users_view import UsersView
from frontend.ui.widgets.sidebar import Sidebar
from frontend.ui.workers import run_async


class Workspace(QWidget):
    """Sidebar + stacked pages for an authenticated session."""

    logout_completed = Signal()

    def __init__(self, context: AppContext, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.context = context
        self.pages: Dict[str, QWidget] = {}
        self.current_key = ""
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.sidebar = Sidebar()
        self.sidebar.set_user(self.context.session.user)
        self.sidebar.navigation_requested.connect(self.navigate)
        self.sidebar.logout_requested.connect(self.logout)
        layout.addWidget(self.sidebar)

        self.stack = QStackedWidget()
        self.stack.setObjectName("ContentStack")
        layout.addWidget(self.stack, 1)

        self.navigate("dashboard")

    # -------------------------------------------------------------- routing
    def allowed_keys(self) -> list[str]:
        keys = ["dashboard", "sales", "cash", "products", "partners"]
        if self.context.session.is_admin:
            keys.extend(["purchases", "users"])
        return keys

    def _create_page(self, key: str) -> Optional[QWidget]:
        if key not in self.allowed_keys():
            return None
        admin = self.context.session.is_admin

        if key == "dashboard":
            page = DashboardView(self.context.inventory)
            page.navigate_requested.connect(self.navigate)
            return page
        if key == "cash":
            return CashView(self.context.client, is_admin=admin)
        if key == "sales":
            return PosSalesView(
                self.context.inventory,
                self.context.partners,
                self.context.sales,
                self.context.session,
            )
        if key == "products":
            return ProductsView(
                self.context.inventory, self.context.partners, is_admin=admin
            )
        if key == "partners":
            return PartnersView(self.context.partners, is_admin=admin)
        if key == "purchases":
            return PurchasesView(self.context.purchases, self.context.inventory)
        if key == "users":
            return UsersView(self.context.auth, self.context.session)
        return None

    def navigate(self, key: str) -> None:
        if key not in self.allowed_keys():
            return
        page = self.pages.get(key)
        if page is None:
            page = self._create_page(key)
            if page is None:
                return
            self.pages[key] = page
            self.stack.addWidget(page)
        self.stack.setCurrentWidget(page)
        self.current_key = key
        self.sidebar.select(key)

    # --------------------------------------------------------------- session
    def logout(self) -> None:
        run_async(
            self.context.auth.logout,
            on_success=lambda _result: self.logout_completed.emit(),
            on_error=lambda _message: self.logout_completed.emit(),
        )


class MainWindow(QMainWindow):
    def __init__(self, context: Optional[AppContext] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.context = context or AppContext.build()
        self.workspace: Optional[Workspace] = None
        self.setWindowTitle(APP_NAME)
        self.setMinimumSize(1120, 700)
        self.resize(1280, 780)

        self.root = QStackedWidget()
        self.setCentralWidget(self.root)

        self.login_view = LoginView(self.context.auth)
        self.login_view.login_succeeded.connect(self._on_login_succeeded)
        self.root.addWidget(self.login_view)

    def _on_login_succeeded(self, _payload: dict) -> None:
        self.show_workspace()

    def show_workspace(self) -> None:
        if self.workspace is not None:
            self.root.removeWidget(self.workspace)
            self.workspace.deleteLater()
        self.workspace = Workspace(self.context)
        self.workspace.logout_completed.connect(self._on_logout_completed)
        self.root.addWidget(self.workspace)
        self.root.setCurrentWidget(self.workspace)
        if self.context.session.is_seller:
            self.workspace.navigate("cash")
        self.setWindowTitle(f"{APP_NAME} — {self.context.session.display_name}")

    def _on_logout_completed(self) -> None:
        if self.workspace is not None:
            self.root.removeWidget(self.workspace)
            self.workspace.deleteLater()
            self.workspace = None
        self.login_view.password_input.clear()
        self.login_view.email_input.clear()
        self.root.setCurrentWidget(self.login_view)
        self.setWindowTitle(APP_NAME)
        self.login_view.email_input.setFocus()
