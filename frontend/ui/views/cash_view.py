"""Cash register, blind counts, supervisor decisions and closing history."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QGridLayout,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox, QPushButton,
    QSpinBox, QTabWidget, QTableWidget, QTableWidgetItem, QTextBrowser, QVBoxLayout, QWidget,
)

from frontend.ui.views.cash_report import (
    KINDS, METHODS, entry_detail, export_pdf, local_time, print_statement, request_text, statement,
)
from frontend.ui.views.common import PageHeader, StatCard, configure_table
from frontend.ui.workers import run_async

ROOT = "/api/v1/cash"
PHASES = {"closed": "Caja cerrada", "open": "Caja abierta", "counted": "Conteo confirmado",
          "pending": "Cierre pendiente de autorización"}


def row(*widgets):
    container = QWidget()
    layout = QHBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    for widget in widgets:
        layout.addWidget(widget)
    return container


def field(hint):
    widget = QLineEdit()
    widget.setPlaceholderText(hint)
    widget.setMaxLength(250)
    return widget


def button(text, callback, primary=False):
    widget = QPushButton(text)
    widget.setObjectName("PrimaryButton" if primary else "SecondaryButton")
    widget.clicked.connect(callback)
    return widget


def table(headers):
    widget = configure_table(QTableWidget(0, len(headers)))
    widget.setHorizontalHeaderLabels(headers)
    widget.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    return widget


def fill(widget, rows):
    widget.setRowCount(len(rows))
    for i, values in enumerate(rows):
        for j, value in enumerate(values):
            item = QTableWidgetItem(str(value))
            item.setToolTip(str(value))
            widget.setItem(i, j, item)


class CashView(QWidget):
    def __init__(self, client, parent=None, is_admin=False):
        super().__init__(parent)
        self.client = client
        self.admin = is_admin
        self.shift = {}
        self.options = {}
        self.page = 1
        self.busy = False
        self.inputs = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 18, 24, 18)
        self.header = PageHeader("Caja", "Turnos, movimientos y arqueo de efectivo")
        self.phase = QLabel()
        self.phase.setObjectName("Badge")
        self.header.add_action(self.phase)
        if self.admin:
            self.header.add_action(button("Configurar", self.configure))
        self.header.add_action(button("Actualizar", self.refresh))
        layout.addWidget(self.header)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)
        self.build_summary()
        self.build_entries()
        self.build_count()
        self.build_history()
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.PlainText)
        layout.addWidget(self.status)
        self.render({})

    def tab(self, title):
        panel = QWidget()
        self.tabs.addTab(panel, title)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)
        return layout

    def build_summary(self):
        layout = self.tab("Resumen")
        self.opening = field("Fondo inicial")
        self.note = field("Observaciones de apertura")
        self.open_button = button("Abrir caja", self.open_shift, True)
        self.open_panel = row(QLabel("Fondo inicial"), self.opening, self.note, self.open_button)
        layout.addWidget(self.open_panel)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.summary.setTextFormat(Qt.PlainText)
        layout.addWidget(self.summary)
        grid = QGridLayout()
        self.cards = {}
        for i, (key, title) in enumerate([
            ("expected", "Efectivo esperado"), ("net_sales", "Ventas netas"),
            ("plastico", "Tarjeta neta"), ("credito", "Ventas a crédito"),
            ("payment", "Abonos"), ("expense", "Gastos"),
        ]):
            card = StatCard(title)
            card.caption.hide()
            card.layout().setContentsMargins(12, 8, 12, 8)
            self.cards[key] = card
            grid.addWidget(card, i // 3, i % 3)
        layout.addLayout(grid)
        self.activity = QTextBrowser()
        self.activity.setMinimumHeight(65)
        layout.addWidget(self.activity, 1)
        if self.admin:
            self.active_shifts = QComboBox()
            self.pending = QComboBox()
            self.comment = field("Comentario de revisión")
            layout.addWidget(row(QLabel("Turnos activos"), self.active_shifts,
                                 button("Consultar", self.inspect_active)))
            layout.addWidget(row(QLabel("Solicitudes"), self.pending,
                                 button("Ver detalle", self.inspect_pending)))
            self.approve = button("Aprobar / Recibir", lambda: self.resolve(True), True)
            self.reject = button("Rechazar", lambda: self.resolve(False))
            layout.addWidget(row(self.comment, self.reject, self.approve))

    def build_entries(self):
        layout = self.tab("Movimientos")
        self.kind = QComboBox()
        choices = ["deposit", "expense", "withdrawal"]
        if self.admin:
            choices.extend(["correction_in", "correction_out"])
        for key in choices:
            self.kind.addItem(KINDS[key], key)
        self.category = QComboBox()
        self.previous_id = field("N.º de turno cerrado")
        self.amount = field("Importe")
        self.reason = field("Motivo obligatorio")
        self.beneficiary = field("Beneficiario")
        self.support = field("Referencia del soporte")
        self.add_button = button("Registrar", self.add_entry, True)
        layout.addWidget(row(self.kind, self.category, self.previous_id, self.amount, self.reason))
        layout.addWidget(row(self.beneficiary, self.support, self.add_button))
        self.kind.currentIndexChanged.connect(self.kind_changed)
        self.kind_changed()
        self.table = table(["Fecha", "Movimiento", "Medio", "Importe", "Detalle"])
        layout.addWidget(self.table, 1)

    def kind_changed(self):
        kind = self.kind.currentData()
        self.category.setVisible(kind == "expense")
        self.previous_id.setVisible(kind.startswith("correction"))
        self.add_button.setText("Solicitar retiro" if kind == "withdrawal" and not self.admin else "Registrar")

    def build_count(self):
        layout = self.tab("Arqueo y cierre")
        self.count_info = QLabel()
        self.count_info.setWordWrap(True)
        self.count_info.setTextFormat(Qt.PlainText)
        layout.addWidget(self.count_info)
        self.denominations = table(["Denominación", "Cantidad", "Subtotal"])
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(300)
        self.timer.timeout.connect(self.update_total)
        layout.addWidget(self.denominations, 1)
        self.count_button = button("Revisar conteo…", self.preview, True)
        layout.addWidget(self.count_button)
        self.reserve = field("Fondo para el próximo turno")
        self.explanation = field("Justificación obligatoria si hay diferencia")
        self.close_button = button("Revisar cierre…", self.close_shift, True)
        self.close_panel = row(QLabel("Reserva"), self.reserve, self.explanation, self.close_button)
        layout.addWidget(self.close_panel)
        self.count_log = QTextBrowser()
        layout.addWidget(self.count_log, 1)

    def build_history(self):
        layout = self.tab("Historial")
        self.since = field("Desde · AAAA-MM-DD")
        self.until = field("Hasta · AAAA-MM-DD")
        self.operator = field("Correo del cajero")
        self.operator.setVisible(self.admin)
        layout.addWidget(row(self.since, self.until, self.operator,
                             button("Filtrar", lambda: self.load_history(1))))
        self.history = table(["Turno", "Fecha de cierre", "Cajero", "Contado", "Diferencia"])
        self.history.cellDoubleClicked.connect(lambda *_: self.show_detail())
        layout.addWidget(self.history, 1)
        self.previous = button("Anterior", lambda: self.load_history(self.page - 1))
        self.next = button("Siguiente", lambda: self.load_history(self.page + 1))
        self.page_label = QLabel()
        layout.addWidget(row(self.previous, self.page_label, self.next,
                             button("Detalle e impresión", self.show_detail, True)))

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def request(self, action, success):
        if self.busy:
            return
        self.busy = True
        self.setEnabled(False)
        self.status.setText("Procesando…")

        def finish():
            self.busy = False
            self.setEnabled(True)
            self.status.clear()

        def done(data):
            finish()
            success(data)

        def failed(message):
            finish()
            self.status.setText(message)

        run_async(action, on_success=done, on_error=failed)

    def refresh(self):
        def fetch():
            shift = self.client.get(ROOT + "/current") or {}
            options = self.client.get(ROOT + "/settings")
            pending = self.client.get(ROOT + "/pending") if self.admin else None
            return shift, options, pending

        def loaded(data):
            shift, self.options, pending = data
            self.render(shift)
            if pending is not None:
                self.active_shifts.clear()
                self.pending.clear()
                for item in pending["shifts"]:
                    self.active_shifts.addItem(
                        f"#{item['id']} · {item['operator']} · {PHASES[item['phase']]}", item["id"])
                for item in pending["items"]:
                    self.pending.addItem(f"#{item['shift_id']} · {KINDS[item['kind']]} · {item['amount']}", item)
                self.approve.setEnabled(bool(pending["items"]))
                self.reject.setEnabled(bool(pending["items"]))
            self.load_history(1)

        self.request(fetch, loaded)

    def load_history(self, page):
        params = dict(page=page)
        for key, widget in (("since", self.since), ("until", self.until), ("operator", self.operator)):
            if widget.text().strip():
                params[key] = widget.text().strip()

        def loaded(data):
            self.page = page
            self.page_label.setText(f"Página {page}")
            self.previous.setEnabled(page > 1)
            self.next.setEnabled(data["more"])
            fill(self.history, [(s["id"], local_time(s["closed_at"]), s["operator"],
                                 s["counted"], s["difference"]) for s in data["items"]])
            if data["items"]:
                self.history.selectRow(0)

        self.request(lambda: self.client.get(ROOT + "/history", **params), loaded)

    def render(self, shift):
        changed = self.shift.get("id") != shift.get("id")
        self.shift = shift
        phase = shift.get("phase", "closed")
        opened = phase == "open"
        blind = opened and not self.admin
        self.phase.setText(PHASES[phase])
        color = {"open": "#047857", "closed": "#b91c1c"}.get(phase, "#92400e")
        self.phase.setStyleSheet(f"color: {color};")
        self.open_panel.setVisible(not shift)
        self.tabs.setTabEnabled(1, opened)
        self.tabs.setTabEnabled(2, bool(shift))
        self.denominations.setVisible(opened)
        self.count_button.setVisible(opened)
        self.close_panel.setVisible(phase == "counted")
        self.count_log.setVisible(not opened)
        for key, card in self.cards.items():
            card.set_value(shift.get(key, "—"))
        if not shift:
            self.tabs.setCurrentIndex(0)
            self.summary.setText("Abra un turno para vender, anular recibos o registrar abonos.")
            self.activity.setPlainText("Consulte los cierres anteriores en Historial.")
            self.opening.setText(self.options.get("suggested", "0.00"))
            self.table.setRowCount(0)
            return
        if changed:
            self.reserve.setText("0")
            self.explanation.clear()
            self.category.clear()
            self.category.addItems(shift["options"]["categories"])
            self.inputs.clear()
            units = shift["options"]["denominations"]
            self.denominations.setRowCount(len(units))
            for i, unit in enumerate(units):
                self.denominations.setItem(i, 0, QTableWidgetItem(unit))
                spin = QSpinBox()
                spin.setRange(0, 99999999)
                spin.setValue(shift.get("counts", {}).get(unit, 0))
                self.denominations.setCellWidget(i, 1, spin)
                self.denominations.setRowHeight(i, 38)
                self.inputs[unit] = spin
                spin.valueChanged.connect(lambda _: self.timer.start())
                self.denominations.setItem(i, 2, QTableWidgetItem("0.00"))
        text = (f"Turno #{shift['id']} · {shift['operator']} · {local_time(shift['opened_at'])}"
                f" · Fondo {shift['opening']} · {shift['sale_count']} recibos · {shift['void_count']} anulaciones")
        if blind:
            text += "\nArqueo ciego. El efectivo esperado se mostrará después de confirmar el conteo."
        self.summary.setText(text)
        rows = [(local_time(e["date"]), KINDS[e["kind"]], METHODS[e["method"]],
                 e["amount"] or "Oculto", entry_detail(e)) for e in shift["entries"]]
        fill(self.table, rows)
        requests = [request_text(item) for item in shift["requests"]]
        self.activity.setPlainText("\n".join(requests + ["   ·   ".join(r) for r in rows[:6]]) or
                                   "Aún no hay movimientos.")
        if opened:
            self.count_info.setText("Cuente el efectivo físico. Al confirmar se bloquearán los movimientos.")
        else:
            self.count_info.setText(f"{PHASES[phase]} · Esperado {shift['expected']} · "
                                    f"Contado {shift['counted']} · Diferencia {shift['difference']}")
            self.count_log.setPlainText("\n".join(requests) or "Revise la reserva antes de cerrar.")
            self.tabs.setCurrentIndex(2)

    def open_shift(self):
        payload = {"amount": self.opening.text().strip(), "note": self.note.text()}
        self.request(lambda: self.client.post(ROOT + "/open", payload), self.saved)

    def add_entry(self):
        path = f"{ROOT}/{self.shift['id']}/entries"
        payload = dict(amount=self.amount.text().strip(), kind=self.kind.currentData(),
                       reason=self.reason.text(), category=self.category.currentText(),
                       beneficiary=self.beneficiary.text(), support=self.support.text())
        if payload["kind"].startswith("correction"):
            payload["previous_id"] = self.previous_id.text()
        self.request(lambda: self.client.post(path, payload), self.saved)

    def saved(self, shift):
        for widget in (self.note, self.amount, self.reason, self.beneficiary, self.support, self.previous_id):
            widget.clear()
        if shift["phase"] == "closed":
            self.since.clear()
            self.until.clear()
            self.operator.clear()
            self.report(shift)
            self.refresh()
        else:
            self.render(shift)
            self.status.setText("Operación registrada · " + PHASES[shift["phase"]])

    def update_total(self):
        if self.busy or self.shift.get("phase") != "open":
            return
        path = f"{ROOT}/{self.shift['id']}/total"
        payload = dict(counts={k: w.value() for k, w in self.inputs.items()}, version=self.shift["version"])

        def current():
            return (self.shift.get("phase") == "open" and path == f"{ROOT}/{self.shift['id']}/total"
                    and payload["version"] == self.shift["version"]
                    and payload["counts"] == {k: w.value() for k, w in self.inputs.items()})

        def show(data):
            if current():
                self.count_info.setText(f"Contado: {data['counted']} · Al confirmar se bloqueará la caja.")
                for i, unit in enumerate(self.inputs):
                    self.denominations.item(i, 2).setText(data["subtotals"][unit])

        run_async(lambda: self.client.post(path, payload), on_success=show,
                  on_error=lambda message: self.count_info.setText(message) if current() else None)

    def preview(self):
        self.timer.stop()
        path = f"{ROOT}/{self.shift['id']}"
        payload = dict(counts={k: w.value() for k, w in self.inputs.items()}, version=self.shift["version"])

        def confirm(result):
            message = (f"Total contado: {result['counted']}\n\n¿Confirmar el conteo y bloquear la caja? "
                       "No podrá modificarlo ni registrar más movimientos.")
            if QMessageBox.question(self, "Conteo definitivo", message,
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
                self.request(lambda: self.client.post(path + "/count", payload), self.render)

        self.request(lambda: self.client.post(path + "/total", payload), confirm)

    def close_shift(self):
        path = f"{ROOT}/{self.shift['id']}/close"
        payload = dict(reserve=self.reserve.text().strip() or "0", reason=self.explanation.text(),
                       version=self.shift["version"])
        def confirm(result):
            message = (f"Contado: {self.shift['counted']} · Reserva: {result['reserve']}\n"
                       f"Entrega al administrador: {result['delivery']}\n"
                       "¿Confirmar el cierre o enviarlo a autorización?")
            if QMessageBox.question(self, "Cierre de caja", message,
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
                self.request(lambda: self.client.post(path, payload), self.saved)

        self.request(lambda: self.client.post(f"{ROOT}/{self.shift['id']}/settlement", payload), confirm)

    def configure(self):
        if not self.options:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Configuración para próximos turnos")
        dialog.resize(580, 220)
        form = QFormLayout(dialog)
        fields = {}
        for key, label in (("business", "Negocio"), ("tolerance", "Tolerancia"),
                           ("denominations", "Denominaciones (separar con ;)"),
                           ("categories", "Categorías (separar con ;)")):
            value = self.options[key]
            fields[key] = QLineEdit("; ".join(value) if isinstance(value, list) else value)
            form.addRow(label, fields[key])
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec():
            payload = {k: w.text().strip() for k, w in fields.items()}
            for k in ("denominations", "categories"):
                payload[k] = [s.strip() for s in payload[k].split(";")]
            self.request(lambda: self.client.post(ROOT + "/settings", payload), lambda _: self.refresh())

    def resolve(self, approve):
        item = self.pending.currentData()
        if not item:
            return
        if item["kind"] == "delivery" and not approve:
            self.status.setText("Si aún no recibió la entrega, déjela pendiente.")
            return
        action = "Confirmar recepción" if item["kind"] == "delivery" else ("Aprobar" if approve else "Rechazar")
        message = f"¿{action} en turno #{item['shift_id']}?\n{request_text(item)}"
        if QMessageBox.question(self, "Supervisión", message,
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return
        payload = dict(approve=approve, comment=self.comment.text())
        def completed(_):
            self.comment.clear()
            self.refresh()
        self.request(lambda: self.client.post(f"{ROOT}/requests/{item['id']}", payload), completed)

    def inspect_active(self):
        self.fetch_report(self.active_shifts.currentData())

    def inspect_pending(self):
        item = self.pending.currentData()
        if item:
            self.fetch_report(item["shift_id"])

    def show_detail(self):
        index = self.history.currentRow()
        if index >= 0:
            self.fetch_report(self.history.item(index, 0).text())

    def fetch_report(self, shift_id):
        if shift_id:
            self.request(lambda: self.client.get(f"{ROOT}/{shift_id}"), self.report)

    def report(self, shift):
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Caja · Turno #{shift['id']}")
        dialog.resize(790, 640)
        layout = QVBoxLayout(dialog)
        browser = QTextBrowser()
        browser.setHtml(statement(shift))
        layout.addWidget(browser)

        def pdf():
            filename, _ = QFileDialog.getSaveFileName(dialog, "Guardar cierre",
                                                       f"Cierre-{shift['id']}.pdf", "PDF (*.pdf)")
            if filename:
                export_pdf(shift, filename if filename.lower().endswith(".pdf") else filename + ".pdf")

        def print_copy():
            printer = QPrinter(QPrinter.HighResolution)
            if QPrintDialog(printer, dialog).exec():
                print_statement(shift, printer)

        if shift["closed_at"]:
            layout.addWidget(row(button("Exportar PDF", pdf), button("Imprimir", print_copy)))
        layout.addWidget(button("Volver", dialog.accept))
        dialog.exec()
