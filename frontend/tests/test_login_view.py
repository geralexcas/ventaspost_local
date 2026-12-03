"""Login view behaviour: validation, success signal and error reporting."""

from __future__ import annotations

from frontend.ui.views.login_view import LoginView


def test_login_requires_email_and_password(qtbot, fake_auth):
    view = LoginView(fake_auth)
    qtbot.addWidget(view)

    view.submit()

    assert view.error_label.text() == "Por favor, complete todos los campos"
    assert fake_auth.login_calls == []


def test_login_rejects_invalid_email(qtbot, fake_auth):
    view = LoginView(fake_auth)
    qtbot.addWidget(view)

    view.email_input.setText("no-es-un-correo")
    view.password_input.setText("clave-segura")
    view.submit()

    assert view.error_label.text() == "Correo electrónico inválido"
    assert fake_auth.login_calls == []


def test_login_success_emits_payload(qtbot, fake_auth, session_admin):
    view = LoginView(fake_auth)
    qtbot.addWidget(view)

    view.email_input.setText("admin@test.com")
    view.password_input.setText("clave-segura")

    with qtbot.waitSignal(view.login_succeeded, timeout=3000) as blocker:
        view.submit()

    payload = blocker.args[0]
    assert payload["token"] == "token-test"
    assert fake_auth.login_calls == [("admin@test.com", "clave-segura")]
    assert session_admin.is_authenticated
    assert view.password_input.text() == ""


def test_login_backend_error_is_displayed(qtbot, fake_auth):
    fake_auth.login_error = "Credenciales inválidas"
    view = LoginView(fake_auth)
    qtbot.addWidget(view)

    view.email_input.setText("admin@test.com")
    view.password_input.setText("clave-segura")
    view.submit()

    qtbot.waitUntil(lambda: view.error_label.text() == "Credenciales inválidas", timeout=3000)
    assert fake_auth.login_calls == [("admin@test.com", "clave-segura")]
