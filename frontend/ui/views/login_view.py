"""Login screen."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from frontend.api.auth_service import AuthService
from frontend.ui.workers import run_async


class LoginView(QWidget):
    login_succeeded = Signal(dict)

    def __init__(self, auth_service: AuthService, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.auth_service = auth_service
        self._build_ui()

    def _build_ui(self) -> None:
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addStretch(1)

        card = QFrame()
        card.setObjectName("LoginCard")
        card.setFixedWidth(420)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(40, 38, 40, 34)
        layout.setSpacing(12)

        brand = QLabel("VentasPOS")
        brand.setObjectName("LoginBrand")
        brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(brand)

        title = QLabel("Iniciar sesión")
        title.setObjectName("LoginTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("Sistema local de inventario y ventas")
        subtitle.setObjectName("LoginSubtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitle)
        layout.addSpacing(14)

        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("Correo electrónico")
        self.email_input.setObjectName("LoginInput")
        self.email_input.returnPressed.connect(self._focus_password)
        layout.addWidget(self.email_input)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Contraseña")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setObjectName("LoginInput")
        self.password_input.returnPressed.connect(self.submit)
        layout.addWidget(self.password_input)

        self.error_label = QLabel("")
        self.error_label.setObjectName("ErrorText")
        self.error_label.setWordWrap(True)
        self.error_label.setMinimumHeight(20)
        layout.addWidget(self.error_label)
        layout.addSpacing(4)

        self.login_button = QPushButton("Entrar")
        self.login_button.setObjectName("PrimaryButton")
        self.login_button.setMinimumHeight(42)
        self.login_button.clicked.connect(self.submit)
        layout.addWidget(self.login_button)

        footer = QLabel("FastAPI · SQLite · 127.0.0.1")
        footer.setObjectName("LoginFooter")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addSpacing(10)
        layout.addWidget(footer)

        outer.addWidget(card, 0, Qt.AlignmentFlag.AlignVCenter)
        outer.addStretch(1)

    def _focus_password(self) -> None:
        self.password_input.setFocus()

    def validation_message(self) -> str:
        return self.auth_service.validate_credentials(
            self.email_input.text().strip(), self.password_input.text()
        )

    def submit(self) -> None:
        message = self.validation_message()
        if message:
            self.show_error(message)
            return

        email = self.email_input.text().strip()
        password = self.password_input.text()
        self.set_busy(True)
        self.error_label.setText("")
        run_async(
            lambda: self.auth_service.login(email, password),
            on_success=self._on_login_success,
            on_error=self._on_login_error,
            on_finished=lambda: self.set_busy(False),
        )

    def _on_login_success(self, payload: dict) -> None:
        self.password_input.clear()
        self.login_succeeded.emit(payload)

    def _on_login_error(self, message: str) -> None:
        self.show_error(message)

    def show_error(self, message: str) -> None:
        self.error_label.setText(message)

    def set_busy(self, busy: bool) -> None:
        self.login_button.setDisabled(busy)
        self.login_button.setText("Entrando…" if busy else "Entrar")
