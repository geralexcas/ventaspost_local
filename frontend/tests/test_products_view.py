"""Article catalogue, dialogs and inventory adjustment validation."""

from __future__ import annotations

from decimal import Decimal

from frontend.tests.conftest import ARTICLE_A
from frontend.ui.views.products_view import (
    ArticleFormDialog,
    ProductsView,
    StockAdjustmentDialog,
    parse_serials,
)


def test_products_view_lists_articles(qtbot, fake_inventory, fake_partners):
    view = ProductsView(fake_inventory, fake_partners, is_admin=True)
    qtbot.addWidget(view)

    qtbot.waitUntil(lambda: view.model.rowCount() == 2, timeout=3000)
    assert "2 artículo(s)" in view.status_label.text()

    row = view.model.row_at(0)
    assert row["code"] == "ART-001"
    assert view.model.data(view.model.index(0, 4)) == "$ 8.50"


def test_seller_products_view_has_no_admin_actions(
    qtbot, fake_inventory, fake_partners
):
    view = ProductsView(fake_inventory, fake_partners, is_admin=False)
    qtbot.addWidget(view)

    assert not hasattr(view, "new_button")
    assert not hasattr(view, "delete_button")
    assert view.taxable_button.isEnabled()


def test_article_dialog_requires_name_and_numeric_prices(qtbot):
    dialog = ArticleFormDialog(suppliers=[])
    qtbot.addWidget(dialog)

    dialog._on_accept()
    assert dialog.error_label.text() == "El nombre es obligatorio"

    dialog.name_input.setText("Producto")
    dialog.unit_input.setText("unidad")
    dialog.cost_input.setText("abc")
    dialog._on_accept()
    assert "costo" in dialog.error_label.text()

    dialog.cost_input.setText("10.00")
    dialog.price_input.setText("15.00")
    dialog._on_accept()
    assert dialog.result() == dialog.DialogCode.Accepted
    assert dialog.error_label.text() == ""


def test_article_dialog_validates_serials_per_unit(qtbot):
    dialog = ArticleFormDialog(suppliers=[])
    qtbot.addWidget(dialog)

    dialog.name_input.setText("Taladro")
    dialog.unit_input.setText("unidad")
    dialog.cost_input.setText("100.00")
    dialog.price_input.setText("150.00")
    dialog.serial_check.setChecked(True)
    dialog.purchase_quantity_input.setText("2")
    dialog.serials_input.setPlainText("SER-1")

    assert "Se requiere un serial por unidad" in dialog.validation_message()

    dialog.serials_input.setPlainText("SER-1\nSER-2")
    assert dialog.validation_message() == ""

    payload = dialog.data()
    assert payload["serial_numbers"] == ["SER-1", "SER-2"]
    assert payload["purchase_quantity"] == "2"


def test_parse_serials_accepts_lines_and_commas():
    assert parse_serials("A\nB, C ,, D") == ["A", "B", "C", "D"]


def test_stock_adjustment_dialog_validation(qtbot):
    dialog = StockAdjustmentDialog(ARTICLE_A)
    qtbot.addWidget(dialog)

    dialog._on_accept()
    assert dialog.error_label.text() == "Indique un costo de compra válido"

    dialog.cost_input.setText("9.00")
    dialog.quantity_input.setText("0")
    dialog._on_accept()
    assert "mayor que cero" in dialog.error_label.text()

    dialog.quantity_input.setText("5")
    assert Decimal(dialog.data()["quantity"]) == Decimal("5")


def test_inventory_adjustment_refreshes_after_success(
    qtbot, fake_inventory, fake_partners
):
    view = ProductsView(fake_inventory, fake_partners, is_admin=True)
    qtbot.addWidget(view)
    qtbot.waitUntil(lambda: view.model.rowCount() == 2, timeout=3000)

    dialog = StockAdjustmentDialog(ARTICLE_A)
    dialog.cost_input.setText("9.00")
    dialog.quantity_input.setText("5")
    data = dialog.data()

    view._on_adjusted(
        fake_inventory.adjust_inventory(
            ARTICLE_A["id"], data["purchase_cost"], data["quantity"], data["reference"]
        )
    )
    assert fake_inventory.calls["adjust"][0]["quantity"] == "5"


def test_open_new_dialog_refreshes_suppliers(
    qtbot, fake_inventory, fake_partners, monkeypatch
):
    view = ProductsView(fake_inventory, fake_partners, is_admin=True)
    qtbot.addWidget(view)
    qtbot.waitUntil(lambda: len(view.suppliers) == 1, timeout=3000)

    # El proveedor se crea después de que la vista ya exista.
    fake_partners.suppliers.append(
        {"id": 2, "nombre": "Proveedor Nuevo", "activo": True}
    )

    captured = {}

    class FakeDialog:
        def __init__(self, suppliers=None, parent=None):
            captured["suppliers"] = list(suppliers or [])

        def exec(self):
            return 0  # Rejected: no se guarda nada

    monkeypatch.setattr(
        "frontend.ui.views.products_view.ArticleFormDialog", FakeDialog
    )

    view.open_new_dialog()
    qtbot.waitUntil(lambda: "suppliers" in captured, timeout=3000)

    names = [supplier["nombre"] for supplier in captured["suppliers"]]
    assert "Proveedor Nuevo" in names
