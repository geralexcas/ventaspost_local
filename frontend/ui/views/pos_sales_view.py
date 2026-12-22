"""Point of sale, receipts and customer balances."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional

from PySide6.QtCore import QTimer, Qt, QStringListModel, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QCompleter,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QTableView,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from frontend.api.inventory_service import InventoryService
from frontend.api.partners_service import PartnersService
from frontend.api.sales_service import SalesService
from frontend.api.session import Session
from frontend.models.table_models import (
    BalanceReceiptTableModel,
    CartTableModel,
    SaleTableModel,
)
from frontend.ui.views.common import PageHeader, configure_table, selected_row
from frontend.ui.widgets import dialogs
from frontend.ui.widgets.barcode_input import BarcodeInput
from frontend.ui.widgets.toast import show_toast
from frontend.ui.workers import run_async


def _is_positive_decimal(value: str) -> bool:
    try:
        return Decimal(str(value).strip()) > 0
    except (InvalidOperation, ValueError):
        return False


class SerialSelectionDialog(QDialog):
    """Pick in-stock serial numbers for a serial-tracked article."""

    def __init__(
        self,
        article: Dict[str, Any],
        serials: List[Dict[str, Any]],
        quantity: int,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.quantity = max(1, quantity)
        self.setWindowTitle("Seleccionar números de serie")
        self.setMinimumWidth(430)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(10)

        title = QLabel(f"Seriales para «{article.get('name', '')}»")
        title.setObjectName("DialogTitle")
        layout.addWidget(title)
        hint = QLabel(f"Seleccione exactamente {self.quantity} serial(es).")
        hint.setObjectName("PageSubtitle")
        layout.addWidget(hint)

        self.list_widget = QListWidget()
        self.list_widget.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        for serial in serials:
            value = str(serial.get("serial") or serial.get("numero") or "")
            item = QListWidgetItem(value)
            item.setData(Qt.ItemDataRole.UserRole, serial)
            self.list_widget.addItem(item)
        layout.addWidget(self.list_widget)

        self.error_label = QLabel("")
        self.error_label.setObjectName("ErrorText")
        layout.addWidget(self.error_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Añadir")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_accept(self) -> None:
        selected = len(self.list_widget.selectedItems())
        if selected != self.quantity:
            self.error_label.setText(
                f"Debe seleccionar {self.quantity} serial(es); hay {selected} seleccionado(s)."
            )
            return
        self.accept()

    def selected_serials(self) -> List[str]:
        return [item.text() for item in self.list_widget.selectedItems()]


class ArticlePickerDialog(QDialog):
    """Let the user choose one article when a name search returns several."""

    def __init__(self, articles: List[Dict[str, Any]], parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.articles = articles
        self.setWindowTitle("Seleccionar artículo")
        self.setMinimumWidth(480)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(10)
        title = QLabel("Seleccione un artículo")
        title.setObjectName("DialogTitle")
        layout.addWidget(title)
        self.list_widget = QListWidget()
        for article in articles:
            item = QListWidgetItem(
                f"{article.get('code', '')} · {article.get('name', '')} · $ {article.get('price', '')}"
            )
            item.setData(Qt.ItemDataRole.UserRole, article)
            self.list_widget.addItem(item)
        if articles:
            self.list_widget.setCurrentRow(0)
        self.list_widget.itemDoubleClicked.connect(lambda _item: self.accept())
        layout.addWidget(self.list_widget)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Añadir")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def selected_article(self) -> Optional[Dict[str, Any]]:
        item = self.list_widget.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None


class SaleDetailDialog(QDialog):
    def __init__(self, sale: Dict[str, Any], parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle(f"Recibo {sale.get('number', '')}")
        self.setMinimumSize(560, 480)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(10)
        title = QLabel(f"Recibo {sale.get('number', '')}")
        title.setObjectName("DialogTitle")
        layout.addWidget(title)

        browser = QTextBrowser()
        lines_html = "".join(
            "<tr>"
            f"<td>{line.get('article_id', '')}</td>"
            f"<td align='right'>{line.get('quantity', '')}</td>"
            f"<td align='right'>{line.get('unit_price', '')}</td>"
            f"<td align='right'>{line.get('tax', '')}</td>"
            f"<td align='right'>{line.get('line_total', '')}</td>"
            "</tr>"
            for line in sale.get("lines", [])
        )
        payments_html = "".join(
            f"<li>{payment.get('type', '')}: $ {payment.get('amount', '')}</li>"
            for payment in sale.get("payments", [])
        )
        browser.setHtml(
            f"<h3>{sale.get('number', '')}</h3>"
            f"<p><b>Estado:</b> {sale.get('status', '')}<br>"
            f"<b>Fecha:</b> {str(sale.get('date') or '')[:19].replace('T', ' ')}</p>"
            "<table border='1' cellspacing='0' cellpadding='4' width='100%'>"
            "<tr><th>Artículo</th><th>Cant.</th><th>Precio</th><th>IVA</th><th>Total</th></tr>"
            f"{lines_html}</table>"
            f"<p><b>Subtotal:</b> $ {sale.get('subtotal_gross', '')}<br>"
            f"<b>Descuento:</b> $ {sale.get('discount', '')}<br>"
            f"<b>IVA:</b> $ {sale.get('tax', '')}<br>"
            f"<b>Total:</b> $ {sale.get('total', '')}</p>"
            f"<p><b>Cobros:</b></p><ul>{payments_html or '<li>Sin cobros</li>'}</ul>"
        )
        layout.addWidget(browser)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText("Cerrar")
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


class PosSalesView(QWidget):
    sale_created = Signal(dict)

    def __init__(
        self,
        inventory_service: InventoryService,
        partners_service: PartnersService,
        sales_service: SalesService,
        session: Session,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.inventory_service = inventory_service
        self.partners_service = partners_service
        self.sales_service = sales_service
        self.session = session
        self.cart_model = CartTableModel()
        self.sales_model = SaleTableModel()
        self.balance_model = BalanceReceiptTableModel()
        self.customers: List[Dict[str, Any]] = []
        self._completers: Dict[QLineEdit, QCompleter] = {}
        self._completion_models: Dict[QLineEdit, QStringListModel] = {}
        self._completion_lookups: Dict[QLineEdit, Dict[str, Dict[str, Any]]] = {}
        self._completion_timers: Dict[QLineEdit, QTimer] = {}
        self._build_ui()
        self.cart_model.rowsInserted.connect(lambda *_args: self._update_estimate())
        self.cart_model.rowsRemoved.connect(lambda *_args: self._update_estimate())
        self.cart_model.dataChanged.connect(lambda *_args: self._update_estimate())
        self.refresh_customers()
        self.refresh_receipts()
        self.refresh_tax_rate()

    # ------------------------------------------------------------------- UI
    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)

        header = PageHeader(
            "Ventas",
            "Emita recibos, cobre en efectivo/plástico y gestione saldos de clientes.",
        )
        self.tax_label = QLabel("IVA: —")
        self.tax_label.setObjectName("Badge")
        self.cash_label = QLabel("Consultando caja…")
        self.cash_label.setObjectName("Badge")
        header.add_action(self.cash_label)
        header.add_action(self.tax_label)
        layout.addWidget(header)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)
        self.tabs.addTab(self._build_pos_tab(), "Nueva venta")
        self.tabs.addTab(self._build_receipts_tab(), "Recibos")
        self.tabs.addTab(self._build_balances_tab(), "Saldos")

    def showEvent(self, event):
        super().showEvent(event)
        self.update_cash("loading")
        run_async(self.sales_service.cash_status, on_success=self.update_cash,
                  on_error=lambda _: self.update_cash("error"))

    def update_cash(self, phase):
        self.cash_label.setText({
            "open": "● Caja abierta", "closed": "● Caja cerrada · Abrir en Caja",
            "pending": "● Cierre pendiente", "counted": "● En arqueo",
            "loading": "Consultando caja…",
        }.get(phase, "Caja sin conexión"))
        color = {"open": "#047857", "closed": "#b91c1c"}.get(phase, "#92400e")
        self.cash_label.setStyleSheet(f"color: {color};")
        for button in (self.emit_button, self.cancel_sale_button, self.payment_button):
            button.setEnabled(phase == "open")

    def _build_pos_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(10)

        scan_row = QHBoxLayout()
        self.barcode_input = BarcodeInput()
        self.barcode_input.barcode_scanned.connect(self.add_by_barcode)
        scan_row.addWidget(self.barcode_input, 2)

        self.name_search_input = QLineEdit()
        self.name_search_input.setPlaceholderText("Buscar por nombre…")
        self.name_search_input.returnPressed.connect(self.add_by_name)
        scan_row.addWidget(self.name_search_input, 1)

        self.quantity_input = QLineEdit("1")
        self.quantity_input.setFixedWidth(70)
        self.quantity_input.setAlignment(Qt.AlignmentFlag.AlignRight)
        scan_row.addWidget(QLabel("Cantidad"))
        scan_row.addWidget(self.quantity_input)

        self.add_button = QPushButton("Añadir")
        self.add_button.setObjectName("PrimaryButton")
        self.add_button.clicked.connect(self.add_by_name)
        scan_row.addWidget(self.add_button)
        layout.addLayout(scan_row)

        customer_row = QHBoxLayout()
        customer_row.addWidget(QLabel("Cliente"))
        self.customer_combo = QComboBox()
        self.customer_combo.setMinimumWidth(320)
        self.customer_combo.currentIndexChanged.connect(self._on_customer_changed)
        customer_row.addWidget(self.customer_combo, 1)
        self.new_customer_button = QPushButton("＋ Nuevo cliente")
        self.new_customer_button.setObjectName("SecondaryButton")
        self.new_customer_button.clicked.connect(self.open_new_customer)
        customer_row.addWidget(self.new_customer_button)
        self.credit_hint = QLabel("El saldo no cubierto por los cobros queda a crédito.")
        self.credit_hint.setObjectName("MutedText")
        customer_row.addWidget(self.credit_hint)
        layout.addLayout(customer_row)

        self.cart_table = configure_table(QTableView(), self.cart_model)
        self.cart_table.setMinimumHeight(220)
        layout.addWidget(self.cart_table, 1)

        cart_actions = QHBoxLayout()
        self.remove_line_button = QPushButton("Quitar línea")
        self.remove_line_button.setObjectName("GhostButton")
        self.remove_line_button.clicked.connect(self.remove_selected_line)
        cart_actions.addWidget(self.remove_line_button)
        self.clear_cart_button = QPushButton("Vaciar carrito")
        self.clear_cart_button.setObjectName("GhostButton")
        self.clear_cart_button.clicked.connect(self.clear_cart)
        cart_actions.addWidget(self.clear_cart_button)
        cart_actions.addStretch(1)
        self.estimate_label = QLabel("Total estimado: $ 0.00")
        self.estimate_label.setObjectName("EstimateLabel")
        cart_actions.addWidget(self.estimate_label)
        layout.addLayout(cart_actions)

        payment = QGroupBox("Cobro y emisión")
        payment_layout = QGridLayout(payment)
        payment_layout.setHorizontalSpacing(12)
        payment_layout.setVerticalSpacing(8)
        self.discount_input = QLineEdit("0.00")
        self.discount_input.setFixedWidth(110)
        self.cash_input = QLineEdit("0.00")
        self.cash_input.setFixedWidth(120)
        self.card_input = QLineEdit("0.00")
        self.card_input.setFixedWidth(120)
        self.emit_button = QPushButton("Cobrar y emitir")
        self.emit_button.setObjectName("PrimaryButton")
        self.emit_button.setMinimumHeight(40)
        self.emit_button.clicked.connect(self.emit_sale)

        payment_layout.addWidget(QLabel("Descuento del recibo"), 0, 0)
        payment_layout.addWidget(self.discount_input, 0, 1)
        payment_layout.addWidget(QLabel("Efectivo"), 0, 2)
        payment_layout.addWidget(self.cash_input, 0, 3)
        payment_layout.addWidget(QLabel("Plástico"), 0, 4)
        payment_layout.addWidget(self.card_input, 0, 5)
        payment_layout.addWidget(self.emit_button, 0, 6)
        layout.addWidget(payment)

        self.result_box = QFrame()
        self.result_box.setObjectName("ResultBox")
        result_layout = QGridLayout(self.result_box)
        result_layout.setContentsMargins(16, 12, 16, 12)
        self.result_number = QLabel("—")
        self.result_subtotal = QLabel("—")
        self.result_discount = QLabel("—")
        self.result_tax = QLabel("—")
        self.result_total = QLabel("—")
        self.result_total.setObjectName("ResultTotal")
        result_layout.addWidget(QLabel("Recibo"), 0, 0)
        result_layout.addWidget(self.result_number, 0, 1)
        result_layout.addWidget(QLabel("Subtotal"), 0, 2)
        result_layout.addWidget(self.result_subtotal, 0, 3)
        result_layout.addWidget(QLabel("IVA"), 1, 0)
        result_layout.addWidget(self.result_tax, 1, 1)
        result_layout.addWidget(QLabel("Descuento"), 1, 2)
        result_layout.addWidget(self.result_discount, 1, 3)
        result_layout.addWidget(QLabel("Total"), 0, 4)
        result_layout.addWidget(self.result_total, 0, 5)
        self.result_box.hide()
        layout.addWidget(self.result_box)

        self.status_label = QLabel("")
        self.status_label.setObjectName("MutedText")
        layout.addWidget(self.status_label)

        self._setup_article_completion()
        return page

    def _build_receipts_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(10)

        filters = QHBoxLayout()
        self.receipt_customer_input = QLineEdit()
        self.receipt_customer_input.setPlaceholderText("ID de cliente (opcional)")
        self.receipt_customer_input.setFixedWidth(200)
        filters.addWidget(self.receipt_customer_input)
        self.receipt_status_combo = QComboBox()
        self.receipt_status_combo.addItem("Todos", None)
        self.receipt_status_combo.addItem("Emitidos", "emitido")
        self.receipt_status_combo.addItem("Anulados", "anulado")
        filters.addWidget(self.receipt_status_combo)
        self.receipt_filter_button = QPushButton("Filtrar")
        self.receipt_filter_button.setObjectName("SecondaryButton")
        self.receipt_filter_button.clicked.connect(self.refresh_receipts)
        filters.addWidget(self.receipt_filter_button)
        self.receipt_detail_button = QPushButton("Ver detalle")
        self.receipt_detail_button.setObjectName("SecondaryButton")
        self.receipt_detail_button.clicked.connect(self.open_receipt_detail)
        filters.addWidget(self.receipt_detail_button)
        self.cancel_sale_button = QPushButton("Anular recibo")
        self.cancel_sale_button.setObjectName("DangerButton")
        self.cancel_sale_button.clicked.connect(self.cancel_selected_sale)
        filters.addWidget(self.cancel_sale_button)
        filters.addStretch(1)
        layout.addLayout(filters)

        self.receipts_table = configure_table(QTableView(), self.sales_model)
        self.receipts_table.doubleClicked.connect(lambda _index: self.open_receipt_detail())
        layout.addWidget(self.receipts_table, 1)
        self.receipts_status = QLabel("")
        self.receipts_status.setObjectName("MutedText")
        layout.addWidget(self.receipts_status)
        return page

    def _build_balances_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(10)

        query = QHBoxLayout()
        self.balance_customer_input = QLineEdit()
        self.balance_customer_input.setPlaceholderText("ID de cliente")
        self.balance_customer_input.setFixedWidth(160)
        query.addWidget(self.balance_customer_input)
        self.balance_query_button = QPushButton("Consultar saldo")
        self.balance_query_button.setObjectName("SecondaryButton")
        self.balance_query_button.clicked.connect(self.query_balance)
        query.addWidget(self.balance_query_button)
        self.balance_value = QLabel("Saldo: —")
        self.balance_value.setObjectName("ResultTotal")
        query.addWidget(self.balance_value)
        query.addStretch(1)
        layout.addLayout(query)

        self.balance_table = configure_table(QTableView(), self.balance_model)
        layout.addWidget(self.balance_table, 1)

        payment = QHBoxLayout()
        self.payment_amount_input = QLineEdit()
        self.payment_amount_input.setPlaceholderText("Importe del abono")
        self.payment_amount_input.setFixedWidth(180)
        payment.addWidget(self.payment_amount_input)
        self.payment_method_combo = QComboBox()
        self.payment_method_combo.addItem("Efectivo", "efectivo")
        self.payment_method_combo.addItem("Plástico", "plastico")
        payment.addWidget(self.payment_method_combo)
        self.payment_button = QPushButton("Registrar abono")
        self.payment_button.setObjectName("PrimaryButton")
        self.payment_button.clicked.connect(self.register_payment)
        payment.addWidget(self.payment_button)
        payment.addStretch(1)
        layout.addLayout(payment)

        self.balance_status = QLabel("")
        self.balance_status.setObjectName("MutedText")
        layout.addWidget(self.balance_status)
        return page

    # ------------------------------------------------------------- customers
    def refresh_tax_rate(self) -> None:
        def apply(rate: str) -> None:
            try:
                percentage = Decimal(str(rate)) * 100
                self.tax_label.setText(f"IVA: {percentage:.0f} %")
            except (InvalidOperation, ValueError):
                self.tax_label.setText("IVA: —")

        run_async(self.sales_service.tax_rate, on_success=apply, on_error=lambda _m: None)

    def refresh_customers(self) -> None:
        run_async(
            lambda: self.partners_service.list_customers(active=True),
            on_success=self.apply_customers,
            on_error=lambda message: self.status_label.setText(f"Error al cargar clientes: {message}"),
        )

    def apply_customers(self, customers: List[Dict[str, Any]]) -> None:
        self.customers = list(customers or [])
        current = self.customer_combo.currentData()
        self.customer_combo.blockSignals(True)
        self.customer_combo.clear()
        self.customer_combo.addItem("Seleccione un cliente…", None)
        for customer in self.customers:
            self.customer_combo.addItem(
                f"{customer.get('nombre', '')} · límite $ {customer.get('limite_credito', '0')}",
                customer.get("id"),
            )
        index = self.customer_combo.findData(current) if current is not None else -1
        self.customer_combo.setCurrentIndex(index if index >= 0 else 0)
        self.customer_combo.blockSignals(False)

    def _on_customer_changed(self, _index: int) -> None:
        self.credit_hint.setVisible(self.customer_combo.currentData() is not None)

    def open_new_customer(self) -> None:
        from frontend.ui.views.partners_view import CustomerDialog

        dialog = CustomerDialog(parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        payload = dialog.data()
        run_async(
            lambda: self.partners_service.create_customer(payload),
            on_success=lambda _result: (show_toast(self, "Cliente creado", "success"), self.refresh_customers()),
            on_error=lambda message: dialogs.error(self, message),
        )

    # --------------------------------------------------------------- add item
    def _setup_article_completion(self) -> None:
        """Sugiere artículos mientras se escribe (prefijo del nombre)."""
        for field in (self.barcode_input, self.name_search_input):
            model = QStringListModel(self)
            completer = QCompleter(model, self)
            completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
            completer.setFilterMode(Qt.MatchFlag.MatchStartsWith)
            completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
            completer.setMaxVisibleItems(10)
            field.setCompleter(completer)
            completer.activated[str].connect(
                lambda text, widget=field: self._on_completion_activated(widget, text)
            )

            timer = QTimer(self)
            timer.setSingleShot(True)
            timer.setInterval(250)
            timer.timeout.connect(lambda widget=field: self._search_completions(widget))

            field.textEdited.connect(
                lambda _text, widget=field: self._schedule_completion(widget)
            )
            self._completers[field] = completer
            self._completion_models[field] = model
            self._completion_lookups[field] = {}
            self._completion_timers[field] = timer

    def _schedule_completion(self, field: QLineEdit) -> None:
        term = field.text().strip()
        # El campo de código de barras solo sugiere cuando se escribe un nombre;
        # los dígitos se reservan para el lector de códigos.
        is_name = any(character.isalpha() for character in term)
        if len(term) < 2 or (field is self.barcode_input and not is_name):
            self._clear_completions(field)
            return
        self._completion_timers[field].start()

    def _search_completions(self, field: QLineEdit) -> None:
        term = field.text().strip()
        if len(term) < 2:
            return
        run_async(
            lambda: self.inventory_service.suggest_articles(term),
            on_success=lambda articles: self._apply_completions(field, term, articles),
            on_error=lambda _message: None,
        )

    def _apply_completions(
        self, field: QLineEdit, term: str, articles: List[Dict[str, Any]]
    ) -> None:
        # Descarta respuestas que llegan cuando el texto ya cambió.
        if field.text().strip() != term:
            return
        prefix = term.lower()
        matches = [
            article
            for article in articles or []
            if str(article.get("name", "")).strip().lower().startswith(prefix)
        ]
        lookup: Dict[str, Dict[str, Any]] = {}
        labels: List[str] = []
        for article in matches[:20]:
            name = str(article.get("name", "")).strip()
            code = str(article.get("code", "")).strip()
            label = f"{name} · {code}" if code else name
            lookup[label] = article
            labels.append(label)

        self._completion_lookups[field] = lookup
        self._completion_models[field].setStringList(labels)
        completer = self._completers[field]
        completer.setCompletionPrefix(term)
        if labels:
            completer.complete()
            # Deja la primera sugerencia seleccionada para que Enter la añada.
            completion_model = completer.completionModel()
            if completion_model.rowCount() > 0:
                completer.popup().setCurrentIndex(completion_model.index(0, 0))
        else:
            completer.popup().hide()

    def _clear_completions(self, field: QLineEdit) -> None:
        self._completion_timers[field].stop()
        self._completion_lookups[field] = {}
        self._completion_models[field].setStringList([])
        self._completers[field].popup().hide()

    def _on_completion_activated(self, field: QLineEdit, text: str) -> None:
        article = self._completion_lookups[field].get(text)
        if not article:
            return
        field.clear()
        self._clear_completions(field)
        self._add_article(article)

    def add_by_barcode(self, barcode: str) -> None:
        code = (barcode or "").strip()
        if not code:
            return
        self.status_label.setText("Buscando código de barras…")
        run_async(
            lambda: self.inventory_service.find_by_barcode(code),
            on_success=lambda article: self._on_barcode_result(article, code),
            on_error=lambda message: self.status_label.setText(f"Error: {message}"),
        )

    def _on_barcode_result(
        self, article: Optional[Dict[str, Any]], code: str = ""
    ) -> None:
        if article:
            self._add_article(article)
            return
        if any(character.isalpha() for character in code):
            # No era un código de barras: se intenta por nombre.
            self._add_by_name_term(code)
            return
        self.status_label.setText("No existe un artículo con ese código de barras")

    def add_by_name(self) -> None:
        self._add_by_name_term(self.name_search_input.text())

    def _add_by_name_term(self, term: str) -> None:
        term = (term or "").strip()
        if not term:
            return
        self.status_label.setText("Buscando artículos…")
        run_async(
            lambda: self.inventory_service.search_articles(term),
            on_success=self._on_search_result,
            on_error=lambda message: self.status_label.setText(f"Error: {message}"),
        )

    def _on_search_result(self, articles: List[Dict[str, Any]]) -> None:
        if not articles:
            self.status_label.setText("No se encontraron artículos")
            return
        if len(articles) == 1:
            self._add_article(articles[0])
            return
        dialog = ArticlePickerDialog(articles, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            article = dialog.selected_article()
            if article:
                self._add_article(article)
        else:
            self.status_label.setText("")

    def _quantity(self) -> str:
        value = self.quantity_input.text().strip() or "1"
        try:
            if Decimal(value) <= 0:
                raise InvalidOperation
        except (InvalidOperation, ValueError):
            self.status_label.setText("La cantidad debe ser mayor que cero")
            return "1"
        return value

    def _add_article(self, article: Dict[str, Any]) -> None:
        quantity = self._quantity()
        if article.get("serial_tracked"):
            try:
                units = int(Decimal(quantity))
            except (InvalidOperation, ValueError):
                self.status_label.setText("La cantidad debe ser entera para artículos con serie")
                return
            run_async(
                lambda: self.inventory_service.available_serials(int(article["id"])),
                on_success=lambda serials: self._prompt_serials(article, serials, units),
                on_error=lambda message: self.status_label.setText(f"Error: {message}"),
            )
            return

        self.cart_model.add_article(article, quantity)
        self.name_search_input.clear()
        self.barcode_input.setFocus()
        self.status_label.setText(f"Añadido: {article.get('name', '')}")
        self._update_estimate()

    def _prompt_serials(
        self, article: Dict[str, Any], serials: List[Dict[str, Any]], units: int
    ) -> None:
        if len(serials) < units:
            self.status_label.setText(
                f"No hay seriales suficientes: se requieren {units} y hay {len(serials)}"
            )
            return
        dialog = SerialSelectionDialog(article, serials, units, parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        self.cart_model.add_article(article, str(units), dialog.selected_serials())
        self.status_label.setText(f"Añadido: {article.get('name', '')}")
        self._update_estimate()

    def remove_selected_line(self) -> None:
        index = self.cart_table.currentIndex()
        if index.isValid():
            self.cart_model.remove_row(index.row())
            self._update_estimate()

    def clear_cart(self) -> None:
        self.cart_model.clear()
        self._update_estimate()

    def _update_estimate(self) -> None:
        self.estimate_label.setText(f"Total estimado: $ {self.cart_model.total_estimated():.2f}")

    # ------------------------------------------------------------------ sale
    def _payment_payload(self) -> Optional[List[Dict[str, str]]]:
        payments = []
        for field, label, kind in (
            (self.cash_input, "efectivo", "efectivo"),
            (self.card_input, "plástico", "plastico"),
        ):
            value = field.text().strip() or "0.00"
            try:
                amount = Decimal(value)
            except (InvalidOperation, ValueError):
                self.status_label.setText(f"Importe en {label} inválido")
                return None
            if amount < 0:
                self.status_label.setText(f"El importe en {label} no puede ser negativo")
                return None
            if amount > 0:
                payments.append({"type": kind, "amount": str(amount)})
        return payments

    def emit_sale(self) -> None:
        customer_id = self.customer_combo.currentData()
        if customer_id is None:
            self.status_label.setText("Seleccione un cliente antes de emitir el recibo")
            return
        if self.cart_model.rowCount() == 0:
            self.status_label.setText("Añada al menos un artículo")
            return
        payments = self._payment_payload()
        if payments is None:
            return
        discount = self.discount_input.text().strip() or "0.00"
        try:
            if Decimal(discount) < 0:
                raise InvalidOperation
        except (InvalidOperation, ValueError):
            self.status_label.setText("El descuento debe ser un número mayor o igual a cero")
            return

        lines = self.cart_model.sale_lines()
        self.emit_button.setDisabled(True)
        self.status_label.setText("Emitiendo recibo…")
        run_async(
            lambda: self.sales_service.create_sale(int(customer_id), lines, discount, payments),
            on_success=self._on_sale_created,
            on_error=self._on_sale_error,
            on_finished=lambda: self.emit_button.setDisabled(False),
        )

    def _on_sale_created(self, sale: Dict[str, Any]) -> None:
        self.result_box.show()
        self.result_number.setText(str(sale.get("number", "")))
        self.result_subtotal.setText(f"$ {sale.get('subtotal_gross', '')}")
        self.result_discount.setText(f"$ {sale.get('discount', '')}")
        self.result_tax.setText(f"$ {sale.get('tax', '')}")
        self.result_total.setText(f"$ {sale.get('total', '')}")
        self.cart_model.clear()
        self.cash_input.setText("0.00")
        self.card_input.setText("0.00")
        self.discount_input.setText("0.00")
        self._update_estimate()
        self.status_label.setText(f"Recibo {sale.get('number', '')} emitido correctamente.")
        self.sale_created.emit(sale)
        show_toast(self, f"Recibo {sale.get('number', '')} emitido", "success")
        self.refresh_receipts()

    def _on_sale_error(self, message: str) -> None:
        self.status_label.setText(f"Error al emitir el recibo: {message}")
        dialogs.error(self, message)

    # -------------------------------------------------------------- receipts
    def refresh_receipts(self) -> None:
        customer_text = self.receipt_customer_input.text().strip()
        customer_id = int(customer_text) if customer_text.isdigit() else None
        status = self.receipt_status_combo.currentData()
        run_async(
            lambda: self.sales_service.list_sales(customer_id=customer_id, status=status),
            on_success=self.apply_receipts,
            on_error=lambda message: self.receipts_status.setText(f"Error: {message}"),
        )

    def apply_receipts(self, sales: List[Dict[str, Any]]) -> None:
        rows = list(sales or [])
        self.sales_model.set_rows(rows)
        self.receipts_status.setText(f"{len(rows)} recibo(s).")
        if rows:
            self.receipts_table.selectRow(0)

    def open_receipt_detail(self) -> None:
        sale = selected_row(self.receipts_table)
        if not sale:
            self.receipts_status.setText("Seleccione un recibo")
            return
        run_async(
            lambda: self.sales_service.get_sale(int(sale["id"])),
            on_success=lambda detail: SaleDetailDialog(detail, parent=self).exec(),
            on_error=lambda message: self.receipts_status.setText(f"Error: {message}"),
        )

    def cancel_selected_sale(self) -> None:
        sale = selected_row(self.receipts_table)
        if not sale:
            self.receipts_status.setText("Seleccione un recibo")
            return
        if sale.get("status") != "emitido":
            self.receipts_status.setText("Solo se pueden anular recibos emitidos")
            return
        if not dialogs.confirm(
            self,
            "Anular recibo",
            f"¿Anular el recibo {sale.get('number', '')}? El inventario se revertirá.",
        ):
            return
        run_async(
            lambda: self.sales_service.cancel_sale(int(sale["id"])),
            on_success=lambda _result: (show_toast(self, "Recibo anulado", "info"), self.refresh_receipts()),
            on_error=lambda message: dialogs.error(self, message),
        )

    # -------------------------------------------------------------- balances
    def _balance_customer_id(self) -> Optional[int]:
        text = self.balance_customer_input.text().strip()
        return int(text) if text.isdigit() else None

    def query_balance(self) -> None:
        customer_id = self._balance_customer_id()
        if customer_id is None:
            self.balance_status.setText("Indique un ID de cliente válido")
            return
        run_async(
            lambda: self.sales_service.customer_balance(customer_id),
            on_success=self.apply_balance,
            on_error=lambda message: self.balance_status.setText(f"Error: {message}"),
        )

    def apply_balance(self, balance: Dict[str, Any]) -> None:
        self.balance_value.setText(f"Saldo: $ {balance.get('balance', '0.00')}")
        rows = balance.get("receipts", []) if isinstance(balance, dict) else []
        self.balance_model.set_rows(rows)
        self.balance_status.setText(f"{len(rows)} recibo(s) con crédito.")

    def register_payment(self) -> None:
        customer_id = self._balance_customer_id()
        if customer_id is None:
            self.balance_status.setText("Indique un ID de cliente válido")
            return
        amount = self.payment_amount_input.text().strip()
        if not _is_positive_decimal(amount):
            self.balance_status.setText("Indique un importe de abono mayor que cero")
            return
        method = self.payment_method_combo.currentData()
        run_async(
            lambda: self.sales_service.register_payment(customer_id, amount, method),
            on_success=lambda _result: (
                show_toast(self, "Abono registrado", "success"),
                self.payment_amount_input.clear(),
                self.query_balance(),
            ),
            on_error=lambda message: dialogs.error(self, message),
        )
