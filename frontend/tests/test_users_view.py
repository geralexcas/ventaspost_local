"""User management is restricted to administrators."""

from __future__ import annotations

from frontend.ui.views.users_view import UserDialog, UsersView


def test_seller_cannot_open_user_management(qtbot, fake_auth, session_seller):
    view = UsersView(fake_auth, session_seller)
    qtbot.addWidget(view)

    assert UsersView.is_allowed(session_seller) is False
    assert not hasattr(view, "table")


def test_admin_lists_users_and_creates_one(qtbot, fake_auth, session_admin):
    view = UsersView(fake_auth, session_admin)
    qtbot.addWidget(view)
    qtbot.waitUntil(lambda: view.model.rowCount() == 2, timeout=3000)

    assert UsersView.is_allowed(session_admin) is True
    assert fake_auth.list_users() == view.model.rows()

    fake_auth.create_user("nuevo@test.com", "clave-segura", "vendedor")
    assert fake_auth.created_users[-1] == {
        "email": "nuevo@test.com",
        "password": "clave-segura",
        "role": "vendedor",
    }


def test_admin_cannot_delete_own_user(qtbot, fake_auth, session_admin):
    view = UsersView(fake_auth, session_admin)
    qtbot.addWidget(view)
    qtbot.waitUntil(lambda: view.model.rowCount() == 2, timeout=3000)

    view.table.selectRow(0)
    view.delete_selected()

    assert view.status_label.text() == "No puede eliminar su propio usuario"
    assert fake_auth.deleted_users == []


def test_user_dialog_enforces_password_policy(qtbot):
    dialog = UserDialog()
    qtbot.addWidget(dialog)

    dialog.email_input.setText("nuevo@test.com")
    dialog.password_input.setText("clave-segura")
    dialog._on_accept()
    assert "mayúscula" in dialog.error_label.text()

    dialog.password_input.setText("Clave-2026!")
    dialog._on_accept()
    assert dialog.result() == dialog.DialogCode.Accepted
    data = dialog.data()
    assert data["email"] == "nuevo@test.com"
    assert data["role"] == "vendedor"
    assert data["password"] == "Clave-2026!"


def test_user_dialog_edits_role_and_active_state(qtbot):
    user = {"id": 2, "correo": "vendedor@test.com", "rol": "vendedor", "activo": True}
    dialog = UserDialog(user)
    qtbot.addWidget(dialog)

    assert not hasattr(dialog, "password_input")
    dialog.role_combo.setCurrentIndex(dialog.role_combo.findData("admin"))
    dialog.active_check.setChecked(False)
    dialog._on_accept()

    assert dialog.result() == dialog.DialogCode.Accepted
    assert dialog.data() == {
        "email": "vendedor@test.com",
        "role": "admin",
        "active": False,
    }
