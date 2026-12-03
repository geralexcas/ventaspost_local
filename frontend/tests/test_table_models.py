"""Qt table models behave like read-only views over backend dictionaries."""

from __future__ import annotations

from PySide6.QtCore import Qt

from frontend.models.table_models import (
    ArticleTableModel,
    CartTableModel,
    CustomerTableModel,
)
from frontend.tests.conftest import ARTICLE_A, ARTICLE_SERIAL


def test_article_model_exposes_display_and_alignment(qtbot):
    model = ArticleTableModel([ARTICLE_A])

    assert model.rowCount() == 1
    assert model.columnCount() == 10
    assert model.headerData(6, Qt.Orientation.Horizontal) == "Stock"
    assert model.data(model.index(0, 4)) == "$ 8.50"
    assert model.data(model.index(0, 9)) == "Sí"
    assert model.data(model.index(0, 0), Qt.ItemDataRole.UserRole)["id"] == 1


def test_article_model_flags_low_stock_in_red(qtbot):
    low = dict(ARTICLE_SERIAL)
    low["stock"] = "1.000"
    model = ArticleTableModel([low])
    brush = model.data(model.index(0, 6), Qt.ItemDataRole.ForegroundRole)
    assert brush is not None
    assert brush.color().name() == "#dc2626"


def test_customer_model_formats_credit_limit(qtbot):
    model = CustomerTableModel(
        [{"id": 5, "nombre": "María", "limite_credito": 500.0, "activo": True}]
    )
    assert model.data(model.index(0, 5)) == "$ 500.0"


def test_cart_model_merges_quantities_and_builds_lines(qtbot):
    model = CartTableModel()
    assert model.add_article(ARTICLE_A, "1") == 0
    assert model.add_article(ARTICLE_A, "2") == 0

    assert model.rowCount() == 1
    assert model.row_at(0)["quantity"] == "3"
    assert model.total_estimated() == __import__("decimal").Decimal("36.00")
    assert model.sale_lines() == [{"article_id": 1, "quantity": "3"}]


def test_cart_model_keeps_serial_tracked_lines_separate():
    model = CartTableModel()
    model.add_article(ARTICLE_SERIAL, "1", ["SER-1"])
    model.add_article(ARTICLE_SERIAL, "1", ["SER-2"])

    assert model.rowCount() == 2
    lines = model.sale_lines()
    assert lines == [
        {"article_id": 2, "quantity": "1", "serials": ["SER-1"]},
        {"article_id": 2, "quantity": "1", "serials": ["SER-2"]},
    ]


def test_remove_and_clear_cart():
    model = CartTableModel()
    model.add_article(ARTICLE_A, "1")
    model.add_article(ARTICLE_SERIAL, "1", ["SER-1"])
    assert model.rowCount() == 2

    model.remove_row(0)
    assert model.rowCount() == 1
    model.clear()
    assert model.rowCount() == 0
