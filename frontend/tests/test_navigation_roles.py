"""Navigation and role-based permissions."""

from __future__ import annotations

from types import SimpleNamespace

from frontend.ui.views.main_window import Workspace
from frontend.ui.widgets.sidebar import Sidebar


def test_sidebar_admin_sees_every_section(qtbot):
    sidebar = Sidebar()
    qtbot.addWidget(sidebar)
    sidebar.set_user({"id": 1, "correo": "admin@test.com", "rol": "admin"})

    assert sidebar.nav_keys() == [
        "dashboard",
        "sales",
        "cash",
        "products",
        "partners",
        "purchases",
        "users",
    ]
    assert sidebar.user_label.text() == "admin@test.com"
    assert sidebar.role_label.text() == "Rol: admin"


def test_sidebar_seller_hides_admin_sections(qtbot):
    sidebar = Sidebar()
    qtbot.addWidget(sidebar)
    sidebar.set_user({"id": 2, "correo": "vendedor@test.com", "rol": "vendedor"})

    assert sidebar.nav_keys() == ["dashboard", "sales", "cash", "products", "partners"]
    assert sidebar.button_for("users") is None
    assert sidebar.button_for("purchases") is None


def _workspace(session, fake_inventory, fake_partners, fake_sales, fake_purchases):
    context = SimpleNamespace(
        session=session,
        inventory=fake_inventory,
        partners=fake_partners,
        sales=fake_sales,
        purchases=fake_purchases,
    )
    return Workspace(context)


def test_workspace_admin_sections(
    qtbot, session_admin, fake_inventory, fake_partners, fake_sales, fake_purchases
):
    workspace = _workspace(
        session_admin, fake_inventory, fake_partners, fake_sales, fake_purchases
    )
    qtbot.addWidget(workspace)

    assert workspace.allowed_keys() == [
        "dashboard",
        "sales",
        "cash",
        "products",
        "partners",
        "purchases",
        "users",
    ]
    assert workspace.current_key == "dashboard"


def test_workspace_seller_cannot_navigate_to_admin_pages(
    qtbot, session_seller, fake_inventory, fake_partners, fake_sales, fake_purchases
):
    workspace = _workspace(
        session_seller, fake_inventory, fake_partners, fake_sales, fake_purchases
    )
    qtbot.addWidget(workspace)

    workspace.navigate("users")
    assert workspace.current_key == "dashboard"
    workspace.navigate("purchases")
    assert workspace.current_key == "dashboard"
