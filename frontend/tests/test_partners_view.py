"""Suppliers and customers tabs with role restrictions."""

from __future__ import annotations

from frontend.ui.views.partners_view import CustomerDialog, PartnersView


def test_admin_sees_suppliers_and_customers(qtbot, fake_partners):
    view = PartnersView(fake_partners, is_admin=True)
    qtbot.addWidget(view)

    assert view.tabs.count() == 2
    assert view.tabs.tabText(0) == "Proveedores"
    assert view.tabs.tabText(1) == "Clientes"

    qtbot.waitUntil(lambda: view.customer_model.rowCount() == 2, timeout=3000)
    qtbot.waitUntil(lambda: view.supplier_model.rowCount() == 1, timeout=3000)


def test_seller_only_sees_customers(qtbot, fake_partners):
    view = PartnersView(fake_partners, is_admin=False)
    qtbot.addWidget(view)

    assert view.tabs.count() == 1
    assert view.tabs.tabText(0) == "Clientes"
    assert view.edit_customer_button.isHidden()
    assert view.delete_customer_button.isHidden()
    assert not view.new_customer_button.isHidden()


def test_customer_dialog_rejects_negative_credit(qtbot):
    dialog = CustomerDialog()
    qtbot.addWidget(dialog)

    dialog._on_accept()
    assert dialog.error_label.text() == "El nombre del cliente es obligatorio"

    dialog.name_input.setText("Cliente")
    dialog.credit_input.setText("-10")
    dialog._on_accept()
    assert "mayor o igual a cero" in dialog.error_label.text()

    dialog.credit_input.setText("100.50")
    payload = dialog.data()
    assert payload["nombre"] == "Cliente"
    assert payload["limite_credito"] == 100.5


def test_create_customer_calls_service(qtbot, fake_partners):
    view = PartnersView(fake_partners, is_admin=False)
    qtbot.addWidget(view)
    qtbot.waitUntil(lambda: view.customer_model.rowCount() == 2, timeout=3000)

    dialog = CustomerDialog()
    dialog.name_input.setText("Nuevo")
    payload = dialog.data()
    view.partners_service.create_customer(payload)

    assert fake_partners.created[-1][0] == "customer"
    assert fake_partners.created[-1][1]["nombre"] == "Nuevo"
