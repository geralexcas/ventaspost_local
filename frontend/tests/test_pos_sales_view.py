"""Point of sale: barcode entry, cart totals, mixed payments and permissions."""

from __future__ import annotations

from decimal import Decimal

from frontend.tests.conftest import ARTICLE_A, ARTICLE_SERIAL
from frontend.ui.views.pos_sales_view import PosSalesView


def _make_view(qtbot, inventory, partners, sales, session):
    view = PosSalesView(inventory, partners, sales, session)
    qtbot.addWidget(view)
    qtbot.waitUntil(lambda: view.customer_combo.count() > 1, timeout=3000)
    return view


def test_barcode_scan_adds_article_to_cart(
    qtbot, fake_inventory, fake_partners, fake_sales, session_admin
):
    view = _make_view(qtbot, fake_inventory, fake_partners, fake_sales, session_admin)

    view.barcode_input.setText(ARTICLE_A["barcode"])
    view.barcode_input.submit_text()

    qtbot.waitUntil(lambda: view.cart_model.rowCount() == 1, timeout=3000)
    row = view.cart_model.row_at(0)
    assert row["article_id"] == ARTICLE_A["id"]
    assert row["quantity"] == "1"
    assert view.estimate_label.text() == "Total estimado: $ 12.00"


def test_same_article_is_merged_into_one_line(
    qtbot, fake_inventory, fake_partners, fake_sales, session_admin
):
    view = _make_view(qtbot, fake_inventory, fake_partners, fake_sales, session_admin)

    for _ in range(2):
        view.barcode_input.setText(ARTICLE_A["barcode"])
        view.barcode_input.submit_text()
        qtbot.waitUntil(lambda: view.cart_model.rowCount() == 1, timeout=3000)

    qtbot.waitUntil(
        lambda: view.cart_model.row_at(0)["quantity"] == "2", timeout=3000
    )
    assert view.cart_model.rowCount() == 1


def test_sale_with_mixed_payments_uses_backend_totals(
    qtbot, fake_inventory, fake_partners, fake_sales, session_admin
):
    view = _make_view(qtbot, fake_inventory, fake_partners, fake_sales, session_admin)

    view.barcode_input.setText(ARTICLE_A["barcode"])
    view.barcode_input.submit_text()
    qtbot.waitUntil(lambda: view.cart_model.rowCount() == 1, timeout=3000)

    index = view.customer_combo.findData(5)
    assert index >= 0
    view.customer_combo.setCurrentIndex(index)
    view.cash_input.setText("10.00")
    view.card_input.setText("14.00")

    with qtbot.waitSignal(view.sale_created, timeout=5000):
        view.emit_sale()

    payload = fake_sales.created[-1]
    assert payload["customer_id"] == 5
    assert payload["lines"] == [{"article_id": ARTICLE_A["id"], "quantity": "1"}]
    assert payload["discount"] == "0.00"
    assert payload["payments"] == [
        {"type": "efectivo", "amount": "10.00"},
        {"type": "plastico", "amount": "14.00"},
    ]
    assert view.result_number.text() == "REC-000010"
    assert view.result_total.text() == "$ 24.00"
    assert view.cart_model.rowCount() == 0


def test_sale_requires_customer_and_cart(
    qtbot, fake_inventory, fake_partners, fake_sales, session_admin
):
    view = _make_view(qtbot, fake_inventory, fake_partners, fake_sales, session_admin)

    view.emit_sale()
    assert view.status_label.text() == "Seleccione un cliente antes de emitir el recibo"

    index = view.customer_combo.findData(5)
    view.customer_combo.setCurrentIndex(index)
    view.emit_sale()
    assert view.status_label.text() == "Añada al menos un artículo"
    assert fake_sales.created == []


def test_negative_payment_is_rejected(
    qtbot, fake_inventory, fake_partners, fake_sales, session_admin
):
    view = _make_view(qtbot, fake_inventory, fake_partners, fake_sales, session_admin)

    view.barcode_input.setText(ARTICLE_A["barcode"])
    view.barcode_input.submit_text()
    qtbot.waitUntil(lambda: view.cart_model.rowCount() == 1, timeout=3000)

    index = view.customer_combo.findData(5)
    view.customer_combo.setCurrentIndex(index)
    view.cash_input.setText("-1.00")
    view.emit_sale()

    assert view.status_label.text() == "El importe en efectivo no puede ser negativo"
    assert fake_sales.created == []


def test_serial_tracked_article_requests_serials(
    qtbot, fake_inventory, fake_partners, fake_sales, session_admin, monkeypatch
):
    view = _make_view(qtbot, fake_inventory, fake_partners, fake_sales, session_admin)

    captured = {}

    def fake_prompt(article, serials, units):
        captured["article"] = article
        captured["serials"] = serials
        captured["units"] = units

    monkeypatch.setattr(view, "_prompt_serials", fake_prompt)
    view.barcode_input.setText(ARTICLE_SERIAL["barcode"])
    view.barcode_input.submit_text()

    qtbot.waitUntil(lambda: captured.get("article") is not None, timeout=3000)
    assert captured["units"] == 1
    assert captured["serials"] == [{"id": 1, "serial": "SER-001", "status": "in_stock"}]
    assert view.cart_model.rowCount() == 0


def test_receipt_list_and_cancel(
    qtbot, fake_inventory, fake_partners, fake_sales, session_admin, monkeypatch
):
    view = _make_view(qtbot, fake_inventory, fake_partners, fake_sales, session_admin)
    qtbot.waitUntil(lambda: view.sales_model.rowCount() == 1, timeout=3000)

    monkeypatch.setattr("frontend.ui.widgets.dialogs.confirm", lambda *args, **kwargs: True)
    view.receipts_table.selectRow(0)
    view.cancel_selected_sale()

    qtbot.waitUntil(lambda: fake_sales.cancelled == [10], timeout=3000)


def test_balance_query_and_payment(
    qtbot, fake_inventory, fake_partners, fake_sales, session_admin
):
    view = _make_view(qtbot, fake_inventory, fake_partners, fake_sales, session_admin)

    view.balance_customer_input.setText("5")
    view.query_balance()
    qtbot.waitUntil(lambda: view.balance_model.rowCount() == 1, timeout=3000)
    assert view.balance_value.text() == "Saldo: $ 24.00"

    view.payment_amount_input.setText("10.00")
    view.register_payment()
    qtbot.waitUntil(lambda: fake_sales.payments != [], timeout=3000)
    assert fake_sales.payments[0] == {
        "customer_id": 5,
        "amount": "10.00",
        "method": "efectivo",
    }


def test_discount_must_be_non_negative(
    qtbot, fake_inventory, fake_partners, fake_sales, session_admin
):
    view = _make_view(qtbot, fake_inventory, fake_partners, fake_sales, session_admin)

    view.barcode_input.setText(ARTICLE_A["barcode"])
    view.barcode_input.submit_text()
    qtbot.waitUntil(lambda: view.cart_model.rowCount() == 1, timeout=3000)
    index = view.customer_combo.findData(5)
    view.customer_combo.setCurrentIndex(index)
    view.discount_input.setText("-5")

    view.emit_sale()
    assert view.status_label.text() == "El descuento debe ser un número mayor o igual a cero"


def test_estimated_total_uses_decimal_math(
    qtbot, fake_inventory, fake_partners, fake_sales, session_admin
):
    view = _make_view(qtbot, fake_inventory, fake_partners, fake_sales, session_admin)
    view.cart_model.add_article(ARTICLE_A, "3")
    assert view.cart_model.total_estimated() == Decimal("36.00")


def _add_memory_articles(inventory) -> None:
    inventory.articles.extend(
        [
            {
                "id": 3,
                "code": "ART-003",
                "name": "Memoria USB 32 GB",
                "category": "Tecnología",
                "cost": "5.00",
                "price": "9.00",
                "stock": "10.000",
                "minimum_stock": "1.000",
                "unit_of_measure": "unidad",
                "taxable": True,
                "active": True,
                "serial_tracked": False,
            },
            {
                "id": 4,
                "code": "ART-004",
                "name": "Tarjeta Memoria SD",
                "category": "Tecnología",
                "cost": "4.00",
                "price": "7.00",
                "stock": "10.000",
                "minimum_stock": "1.000",
                "unit_of_measure": "unidad",
                "taxable": True,
                "active": True,
                "serial_tracked": False,
            },
        ]
    )


def test_name_search_suggests_articles_starting_with_term(
    qtbot, fake_inventory, fake_partners, fake_sales, session_admin
):
    _add_memory_articles(fake_inventory)
    view = _make_view(qtbot, fake_inventory, fake_partners, fake_sales, session_admin)

    view.name_search_input.setFocus()
    qtbot.keyClicks(view.name_search_input, "memoria")

    label = "Memoria USB 32 GB · ART-003"
    qtbot.waitUntil(
        lambda: label in view._completion_lookups[view.name_search_input],
        timeout=3000,
    )
    # Solo se sugieren coincidencias por prefijo, no por subcadena.
    assert "Tarjeta Memoria SD · ART-004" not in view._completion_lookups[view.name_search_input]


def test_barcode_field_suggests_names_and_adds_selected(
    qtbot, fake_inventory, fake_partners, fake_sales, session_admin
):
    _add_memory_articles(fake_inventory)
    view = _make_view(qtbot, fake_inventory, fake_partners, fake_sales, session_admin)

    view.barcode_input.setFocus()
    qtbot.keyClicks(view.barcode_input, "memo")

    label = "Memoria USB 32 GB · ART-003"
    qtbot.waitUntil(
        lambda: label in view._completion_lookups[view.barcode_input],
        timeout=3000,
    )

    view._on_completion_activated(view.barcode_input, label)
    qtbot.waitUntil(lambda: view.cart_model.rowCount() == 1, timeout=3000)
    assert view.cart_model.row_at(0)["article_id"] == 3


def test_barcode_field_falls_back_to_name_search(
    qtbot, fake_inventory, fake_partners, fake_sales, session_admin
):
    _add_memory_articles(fake_inventory)
    view = _make_view(qtbot, fake_inventory, fake_partners, fake_sales, session_admin)

    view.barcode_input.setText("memoria usb")
    view.barcode_input.submit_text()

    qtbot.waitUntil(lambda: view.cart_model.rowCount() == 1, timeout=3000)
    assert view.cart_model.row_at(0)["article_id"] == 3


def test_closed_register_blocks_operations(qtbot, fake_inventory, fake_partners, fake_sales, session_seller):
    fake_sales.cash_status = lambda: "closed"
    view = _make_view(qtbot, fake_inventory, fake_partners, fake_sales, session_seller)
    view.show()
    qtbot.waitUntil(lambda: "cerrada" in view.cash_label.text())
    for button in (view.emit_button, view.payment_button, view.cancel_sale_button):
        assert not button.isEnabled()
    assert view.balance_query_button.isEnabled()
