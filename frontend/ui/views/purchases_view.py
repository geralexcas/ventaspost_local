"""Purchases screen.

OCR invoice capture is shown as pending because the backend does not expose
OCR/Ollama endpoints yet. Manual stock reception is fully functional through
the weighted-average inventory endpoint.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional

from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from frontend.api.inventory_service import InventoryService
from frontend.api.purchases_service import PurchasesService
from frontend.models.table_models import MovementTableModel
from frontend.ui.views.common import PageHeader, configure_table
from frontend.ui.widgets.toast import show_toast
from frontend.ui.workers import run_async


class PurchasesView(QWidget):
    def __init__(
        self,
        purchases_service: PurchasesService,
        inventory_service: InventoryService,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.purchases_service = purchases_service
        self.inventory_service = inventory_service
        self.articles: List[Dict[str, Any]] = []
        self.movement_model = MovementTableModel()
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)

        header = PageHeader(
            "Compras",
            "Recepción de mercancía y captura de facturas de proveedor.",
        )
        self.refresh_button = QPushButton("Actualizar")
        self.refresh_button.setObjectName("SecondaryButton")
        self.refresh_button.clicked.connect(self.refresh)
        header.add_action(self.refresh_button)
        layout.addWidget(header)

        pending = QFrame()
        pending.setObjectName("PendingBanner")
        pending_layout = QHBoxLayout(pending)
        pending_layout.setContentsMargins(16, 12, 14, 12)
        pending_layout.setSpacing(12)
        icon = QLabel("🧾")
        icon.setObjectName("PendingIcon")
        pending_layout.addWidget(icon)
        texts = QVBoxLayout()
        texts.setSpacing(2)
        title = QLabel("Captura automática de facturas (OCR + Ollama): pendiente")
        title.setObjectName("PendingTitle")
        texts.addWidget(title)
        description = QLabel(
            "El backend actual no expone endpoints de OCR/Ollama. La vista está lista "
            "para conectarse cuando se implemente esa funcionalidad."
        )
        description.setObjectName("PendingText")
        description.setWordWrap(True)
        texts.addWidget(description)
        pending_layout.addLayout(texts, 1)
        self.ocr_button = QPushButton("Capturar factura")
        self.ocr_button.setObjectName("SecondaryButton")
        self.ocr_button.setEnabled(self.purchases_service.ocr_available())
        self.ocr_button.setToolTip("Pendiente de endpoints OCR/Ollama en el backend")
        pending_layout.addWidget(self.ocr_button)
        layout.addWidget(pending)

        reception = QGroupBox("Recepción manual de mercancía")
        form = QGridLayout(reception)
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(10)
        self.article_combo = QComboBox()
        self.article_combo.setMinimumWidth(360)
        self.cost_input = QLineEdit()
        self.cost_input.setPlaceholderText("Costo unitario")
        self.quantity_input = QLineEdit()
        self.quantity_input.setPlaceholderText("Cantidad")
        self.reference_input = QLineEdit()
        self.reference_input.setPlaceholderText("N.º de factura o referencia")
        self.receive_button = QPushButton("Registrar entrada")
        self.receive_button.setObjectName("PrimaryButton")
        self.receive_button.clicked.connect(self.receive_stock)

        form.addWidget(QLabel("Artículo"), 0, 0)
        form.addWidget(self.article_combo, 0, 1, 1, 3)
        form.addWidget(QLabel("Costo unitario"), 1, 0)
        form.addWidget(self.cost_input, 1, 1)
        form.addWidget(QLabel("Cantidad"), 1, 2)
        form.addWidget(self.quantity_input, 1, 3)
        form.addWidget(QLabel("Referencia"), 2, 0)
        form.addWidget(self.reference_input, 2, 1, 1, 2)
        form.addWidget(self.receive_button, 2, 3)
        self.serial_input = QPlainTextEdit()
        self.serial_input.setPlaceholderText("Números de serie · uno por línea")
        self.serial_input.setMaximumHeight(85)
        self.serial_input.hide()
        form.addWidget(self.serial_input, 3, 1, 1, 3)
        self.article_combo.currentIndexChanged.connect(self._update_serial_input)
        layout.addWidget(reception)

        section = QLabel("Últimas entradas de inventario")
        section.setObjectName("SectionTitle")
        layout.addWidget(section)
        self.movement_table = configure_table(QTableView(), self.movement_model)
        layout.addWidget(self.movement_table, 1)

        self.status_label = QLabel("")
        self.status_label.setObjectName("MutedText")
        layout.addWidget(self.status_label)

    # --------------------------------------------------------------- loading
    def refresh(self) -> None:
        self.status_label.setText("Cargando…")
        self.refresh_button.setDisabled(True)
        run_async(
            self._load_data,
            on_success=self.apply_data,
            on_error=self._on_error,
            on_finished=lambda: self.refresh_button.setDisabled(False),
        )

    def _load_data(self):
        articles = self.inventory_service.list_articles(per_page=100).get("articles", [])
        movements = self.purchases_service.recent_entries()
        return articles, movements

    def apply_data(self, payload) -> None:
        articles, movements = payload
        self.articles = list(articles or [])
        current = self.article_combo.currentData()
        self.article_combo.clear()
        self.article_combo.addItem("Seleccione un artículo…", None)
        for article in self.articles:
            self.article_combo.addItem(
                f"{article.get('code', '')} · {article.get('name', '')}", article.get("id")
            )
        if current is not None:
            index = self.article_combo.findData(current)
            if index >= 0:
                self.article_combo.setCurrentIndex(index)

        rows = movements.get("movements", []) if isinstance(movements, dict) else []
        self.movement_model.set_rows(rows)
        self.status_label.setText(
            f"{len(self.articles)} artículo(s) disponibles · {len(rows)} entrada(s) recientes."
        )

    def _on_error(self, message: str) -> None:
        self.status_label.setText(f"Error al cargar compras: {message}")

    # --------------------------------------------------------------- actions
    def _update_serial_input(self) -> None:
        article_id = self.article_combo.currentData()
        tracked = any(a.get("serial_tracked") and a["id"] == article_id for a in self.articles)
        self.serial_input.clear()
        self.serial_input.setVisible(tracked)

    def receive_stock(self) -> None:
        article_id = self.article_combo.currentData()
        if article_id is None:
            self.status_label.setText("Seleccione un artículo")
            return
        try:
            cost = Decimal(self.cost_input.text().strip())
            quantity = Decimal(self.quantity_input.text().strip())
        except (InvalidOperation, ValueError):
            self.status_label.setText("Indique costo y cantidad numéricos")
            return
        if cost < 0 or quantity <= 0:
            self.status_label.setText("El costo no puede ser negativo y la cantidad debe ser mayor que cero")
            return

        reference = self.reference_input.text().strip() or None
        options = {}
        if not self.serial_input.isHidden():
            options["serials"] = self.serial_input.toPlainText().splitlines()
        self.receive_button.setDisabled(True)
        run_async(
            lambda: self.purchases_service.receive_stock(
                int(article_id), str(cost), str(quantity), reference, **options
            ),
            on_success=self._on_received,
            on_error=self._on_receive_error,
            on_finished=lambda: self.receive_button.setDisabled(False),
        )

    def _on_received(self, result: Dict[str, Any]) -> None:
        show_toast(
            self,
            f"Entrada registrada. Nuevo stock: {result.get('new_stock', '')} · "
            f"Costo promedio: $ {result.get('new_cost', '')}",
            "success",
        )
        self.cost_input.clear()
        self.quantity_input.clear()
        self.serial_input.clear()
        self.reference_input.clear()
        self.refresh()

    def _on_receive_error(self, message: str) -> None:
        self.status_label.setText(f"Error al registrar la entrada: {message}")
