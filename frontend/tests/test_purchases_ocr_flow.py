"""Purchases view: OCR is explicitly unavailable until backend endpoints exist."""

from __future__ import annotations

import pytest

from frontend.api.purchases_service import FeatureUnavailableError
from frontend.ui.views.purchases_view import PurchasesView


def test_ocr_is_reported_as_unavailable(fake_purchases):
    assert fake_purchases.ocr_available() is False
    with pytest.raises(FeatureUnavailableError):
        fake_purchases.extract_invoice("/tmp/factura.pdf")


def test_purchases_view_disables_capture_and_loads_articles(
    qtbot, fake_purchases, fake_inventory
):
    view = PurchasesView(fake_purchases, fake_inventory)
    qtbot.addWidget(view)

    assert view.ocr_button.isEnabled() is False
    qtbot.waitUntil(lambda: view.article_combo.count() > 1, timeout=3000)
    qtbot.waitUntil(lambda: view.movement_model.rowCount() == 1, timeout=3000)


def test_manual_reception_uses_weighted_average_endpoint(
    qtbot, fake_purchases, fake_inventory
):
    view = PurchasesView(fake_purchases, fake_inventory)
    qtbot.addWidget(view)
    qtbot.waitUntil(lambda: view.article_combo.count() > 1, timeout=3000)

    view.article_combo.setCurrentIndex(1)
    view.cost_input.setText("9.00")
    view.quantity_input.setText("5")
    view.reference_input.setText("Factura 001")
    view.receive_stock()

    qtbot.waitUntil(lambda: fake_purchases.received != [], timeout=3000)
    assert fake_purchases.received[0] == {
        "article_id": 1,
        "purchase_cost": "9.00",
        "quantity": "5",
        "reference": "Factura 001",
    }


def test_manual_reception_rejects_invalid_values(
    qtbot, fake_purchases, fake_inventory
):
    view = PurchasesView(fake_purchases, fake_inventory)
    qtbot.addWidget(view)
    qtbot.waitUntil(lambda: view.article_combo.count() > 1, timeout=3000)

    view.receive_stock()
    assert view.status_label.text() == "Seleccione un artículo"

    view.article_combo.setCurrentIndex(1)
    view.cost_input.setText("abc")
    view.quantity_input.setText("1")
    view.receive_stock()
    assert view.status_label.text() == "Indique costo y cantidad numéricos"

    view.cost_input.setText("5")
    view.quantity_input.setText("0")
    view.receive_stock()
    assert "cantidad debe ser mayor que cero" in view.status_label.text()
    assert fake_purchases.received == []


def test_serial_reception_keeps_input_on_error(qtbot, fake_purchases, fake_inventory, monkeypatch):
    calls = []

    def reject(*args, **kwargs):
        calls.append(kwargs)
        raise ValueError("Serial duplicado")

    monkeypatch.setattr(fake_purchases, "receive_stock", reject)
    view = PurchasesView(fake_purchases, fake_inventory)
    qtbot.addWidget(view)
    qtbot.waitUntil(lambda: view.article_combo.count() > 1)
    assert view.serial_input.isHidden()
    view.articles[0]["serial_tracked"] = True
    view.article_combo.setCurrentIndex(1)
    assert not view.serial_input.isHidden()
    view.cost_input.setText("3")
    view.quantity_input.setText("2")
    view.serial_input.setPlainText("AA\nBB")
    view.receive_stock()
    qtbot.waitUntil(lambda: view.receive_button.isEnabled())
    assert calls == [{"serials": ["AA", "BB"]}]
    assert view.serial_input.toPlainText() == "AA\nBB"
