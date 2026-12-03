"""User administration (admin only)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from frontend.api.auth_service import AuthService
from frontend.api.session import Session
from frontend.models.table_models import UserTableModel
from frontend.ui.views.common import PageHeader, configure_table, selected_row
from frontend.ui.widgets import dialogs
from frontend.ui.widgets.toast import show_toast
from frontend.ui.workers import run_async


class UserDialog(QDialog):
    """Create a user or edit an existing one."""

    def __init__(
        self,
        user: Optional[Dict[str, Any]] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.user = user or {}
        self.is_edit = bool(user)
        self.setWindowTitle("Editar usuario" if self.is_edit else "Nuevo usuario")
        self.setMinimumWidth(430)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(12)

        title = QLabel("Editar usuario" if self.is_edit else "Nuevo usuario")
        title.setObjectName("DialogTitle")
        layout.addWidget(title)

        form = QFormLayout()
        self.email_input = QLineEdit(str(self.user.get("correo", "")))
        self.email_input.setPlaceholderText("usuario@dominio.com")

        self.role_combo = QComboBox()
        self.role_combo.addItem("Vendedor", "vendedor")
        self.role_combo.addItem("Administrador", "admin")
        current_role = str(self.user.get("rol", "vendedor"))
        index = self.role_combo.findData(current_role)
        if index >= 0:
            self.role_combo.setCurrentIndex(index)

        form.addRow("Correo", self.email_input)
        if not self.is_edit:
            self.password_input = QLineEdit()
            self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
            self.password_input.setPlaceholderText("8–16 caracteres, mayúscula, número y símbolo")
            form.addRow("Contraseña", self.password_input)
        form.addRow("Rol", self.role_combo)
        layout.addLayout(form)

        if self.is_edit:
            self.active_check = QCheckBox("Usuario activo")
            self.active_check.setChecked(bool(self.user.get("activo", True)))
            layout.addWidget(self.active_check)

        self.error_label = QLabel("")
        self.error_label.setObjectName("ErrorText")
        self.error_label.setWordWrap(True)
        layout.addWidget(self.error_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText(
            "Guardar" if self.is_edit else "Crear"
        )
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_accept(self) -> None:
        email = self.email_input.text().strip()
        message = AuthService.validate_email(email)
        if message:
            self.error_label.setText(message)
            return
        if not self.is_edit:
            message = AuthService.validate_new_password(self.password_input.text())
            if message:
                self.error_label.setText(message)
                return
        self.error_label.setText("")
        self.accept()

    def data(self) -> Dict[str, Any]:
        email = self.email_input.text().strip()
        role = self.role_combo.currentData()
        if self.is_edit:
            return {
                "email": email,
                "role": role,
                "active": self.active_check.isChecked(),
            }
        return {
            "email": email,
            "password": self.password_input.text(),
            "role": role,
        }


class UsersView(QWidget):
    @staticmethod
    def is_allowed(session: Session) -> bool:
        return bool(session and session.is_admin)

    def __init__(
        self,
        auth_service: AuthService,
        session: Session,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.auth_service = auth_service
        self.session = session
        self.model = UserTableModel()
        if not self.is_allowed(session):
            self._build_denied()
            return
        self._build_ui()
        self.refresh()

    def _build_denied(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        box = QLabel("Solo un administrador puede gestionar usuarios.")
        box.setObjectName("DeniedBox")
        box.setWordWrap(True)
        layout.addWidget(box)
        layout.addStretch(1)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)

        header = PageHeader("Usuarios", "Altas, roles y estado de los usuarios admin/vendedor.")
        self.refresh_button = QPushButton("Actualizar")
        self.refresh_button.setObjectName("SecondaryButton")
        self.refresh_button.clicked.connect(self.refresh)
        header.add_action(self.refresh_button)

        self.new_button = QPushButton("Nuevo usuario")
        self.new_button.setObjectName("PrimaryButton")
        self.new_button.clicked.connect(self.open_new_user)
        header.add_action(self.new_button)

        self.edit_button = QPushButton("Editar")
        self.edit_button.setObjectName("SecondaryButton")
        self.edit_button.clicked.connect(self.open_edit_user)
        header.add_action(self.edit_button)

        self.delete_button = QPushButton("Eliminar")
        self.delete_button.setObjectName("DangerButton")
        self.delete_button.clicked.connect(self.delete_selected)
        header.add_action(self.delete_button)
        layout.addWidget(header)

        self.table = configure_table(QTableView(), self.model)
        self.table.doubleClicked.connect(lambda _index: self.open_edit_user())
        layout.addWidget(self.table, 1)

        self.status_label = QLabel("")
        self.status_label.setObjectName("MutedText")
        layout.addWidget(self.status_label)

    # --------------------------------------------------------------- loading
    def refresh(self) -> None:
        self.status_label.setText("Cargando usuarios…")
        run_async(
            self.auth_service.list_users,
            on_success=self.apply_users,
            on_error=lambda message: self.status_label.setText(f"Error: {message}"),
        )

    def apply_users(self, users: List[Dict[str, Any]]) -> None:
        rows = list(users or [])
        self.model.set_rows(rows)
        self.status_label.setText(f"{len(rows)} usuario(s).")
        if rows:
            self.table.selectRow(0)

    # --------------------------------------------------------------- actions
    def open_new_user(self) -> None:
        dialog = UserDialog(parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        data = dialog.data()
        run_async(
            lambda: self.auth_service.create_user(
                data["email"], data["password"], data["role"]
            ),
            on_success=self._on_saved,
            on_error=lambda error: dialogs.error(self, error),
        )

    def open_edit_user(self) -> None:
        user = selected_row(self.table)
        if not user:
            self.status_label.setText("Seleccione un usuario")
            return
        dialog = UserDialog(user, parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        data = dialog.data()
        run_async(
            lambda: self.auth_service.update_user(
                int(user["id"]), data["email"], data["role"], data["active"]
            ),
            on_success=self._on_saved,
            on_error=lambda error: dialogs.error(self, error),
        )

    def _on_saved(self, _result: Any) -> None:
        show_toast(self, "Usuario guardado", "success")
        self.refresh()

    def delete_selected(self) -> None:
        user = selected_row(self.table)
        if not user:
            self.status_label.setText("Seleccione un usuario")
            return
        user_id = int(user.get("id", 0))
        if user_id == self.session.user_id:
            self.status_label.setText("No puede eliminar su propio usuario")
            return
        if not dialogs.confirm(
            self,
            "Eliminar usuario",
            f"¿Eliminar a {user.get('correo', '')}?",
        ):
            return
        run_async(
            lambda: self.auth_service.delete_user(user_id),
            on_success=lambda _result: self.refresh(),
            on_error=lambda error: dialogs.error(self, error),
        )
