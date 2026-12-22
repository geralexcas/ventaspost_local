from PySide6.QtWidgets import QMessageBox

from frontend.ui.views.cash_report import export_pdf, statement
from frontend.ui.views.cash_view import CashView

OPTIONS = dict(denominations=["10", "1"], categories=["Papel"], business="Demo & Co", tolerance="0.00")


class Register:
    def __init__(self):
        self.calls = []
        self.shift = dict(id=1, operator="test", opening="10.00", automatic=False, phase="open",
                          opened_at="2026-12-21T12:00:00", closed_at=None, options=OPTIONS,
                          requests=[], sale_count=0, void_count=0, version=0,
                          plastico="0.00", credito="0.00", entries=[])

    def get(self, path, **params):
        if path.endswith("history"):
            return dict(items=[], more=False)
        if path.endswith("settings"):
            return OPTIONS
        if path.endswith("pending"):
            return dict(items=[], shifts=[])
        return {}

    def post(self, path, data):
        self.calls.append((path, data))
        if path.endswith("entries"):
            if not data["reason"]:
                raise ValueError("Falta el motivo")
            self.shift.update(version=1, entries=[
                dict(kind="expense", method="efectivo", amount=None, reason=data["reason"],
                     date="2026-12-21T12:01:00")])
        if path.endswith("total"):
            return {"counted": "7.00", "subtotals": {"10": "0.00", "1": "7.00"}}
        if path.endswith("settlement"):
            return dict(reserve="0.00", delivery="7.00")
        if path.endswith("count"):
            self.shift.update(phase="counted", version=2, expected="8.00", counted="7.00",
                              counts=data["counts"], difference="-1.00")
        if path.endswith("close"):
            self.shift.update(phase="pending", version=3)
        return self.shift.copy()


def test_shift_flow(qtbot, monkeypatch):
    client = Register()
    view = CashView(client)
    qtbot.addWidget(view)
    view.show()
    qtbot.waitUntil(lambda: not view.busy)
    assert view.open_panel.isVisible() and not view.tabs.isTabEnabled(1)
    assert view.tabs.count() == 4
    view.opening.setText("10")
    view.open_button.click()
    qtbot.waitUntil(lambda: not view.busy)
    assert view.tabs.isTabEnabled(1)
    assert view.cards["expected"].value.text() == "—"
    view.tabs.setCurrentIndex(1)
    view.kind.setCurrentIndex(1)
    view.amount.setText("2")
    view.add_button.click()
    qtbot.waitUntil(lambda: not view.busy)
    assert view.amount.text() == "2"
    assert "motivo" in view.status.text()
    view.reason.setText("Papel")
    view.add_button.click()
    qtbot.waitUntil(lambda: not view.busy)
    assert view.table.item(0, 4).text() == "Papel"
    assert view.table.item(0, 3).text() == "Oculto"
    view.tabs.setCurrentIndex(2)
    view.inputs["1"].setValue(7)
    qtbot.waitUntil(lambda: "7.00" in view.count_info.text())
    for answer in (QMessageBox.No, QMessageBox.Yes):
        monkeypatch.setattr(QMessageBox, "question", lambda *args: answer)
        view.count_button.click()
        qtbot.waitUntil(lambda: not view.busy)
        if answer == QMessageBox.No:
            assert client.calls[-1][0].endswith("/total")
            assert view.count_button.isVisible()
    assert client.calls[-1] == ("/api/v1/cash/1/count", {"counts": {"1": 7, "10": 0}, "version": 1})
    assert "-1.00" in view.count_info.text() and not view.tabs.isTabEnabled(1)
    view.explanation.setText("Cambio")
    view.close_button.click()
    qtbot.waitUntil(lambda: not view.busy)
    assert view.close_panel.isHidden() and "pendiente" in view.phase.text()


def test_pdf_and_legacy_closure(qtbot, tmp_path):
    shift = dict(Register().shift, closed_at="2026-12-21T15:00:00", phase="closed",
                 counted="10.00", expected="10.00", difference="0.00")
    assert "Sin desglose" in statement(shift)
    shift.update(counts={"10": 1}, reason="<prueba>", delivery="10.00")
    assert "&lt;prueba&gt;" in statement(shift)
    path = tmp_path / "cash.pdf"
    export_pdf(shift, str(path))
    assert path.read_bytes().startswith(b"%PDF") and path.stat().st_size > 1000
