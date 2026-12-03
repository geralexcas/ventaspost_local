"""Dashboard with inventory statistics and low-stock alerts."""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QTableView, QVBoxLayout, QWidget

from frontend.api.inventory_service import InventoryService
from frontend.models.table_models import AlertTableModel
from frontend.ui.views.common import PageHeader, StatCard, configure_table
from frontend.ui.widgets.alert_banner import AlertBanner
from frontend.ui.workers import run_async


class DashboardView(QWidget):
    navigate_requested = Signal(str)

    def __init__(self, inventory_service: InventoryService, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.inventory_service = inventory_service
        self.alert_model = AlertTableModel()
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(14)

        header = PageHeader(
            "Panel de control",
            "Resumen del inventario y artículos que requieren reposición.",
        )
        self.refresh_button = QPushButton("Actualizar")
        self.refresh_button.setObjectName("SecondaryButton")
        self.refresh_button.clicked.connect(self.refresh)
        header.add_action(self.refresh_button)
        layout.addWidget(header)

        cards = QHBoxLayout()
        cards.setSpacing(12)
        self.card_active = StatCard("Artículos activos", "—", "En catálogo")
        self.card_value = StatCard("Valor del inventario", "—", "Costo promedio ponderado")
        self.card_out = StatCard("Agotados", "—", "Stock en cero")
        self.card_low = StatCard("Bajo mínimo", "—", "Requieren reposición")
        for card in (self.card_active, self.card_value, self.card_out, self.card_low):
            cards.addWidget(card)
        layout.addLayout(cards)

        self.alert_banner = AlertBanner()
        self.alert_banner.action_clicked.connect(lambda: self.navigate_requested.emit("products"))
        layout.addWidget(self.alert_banner)

        section = QLabel("Alertas de stock mínimo")
        section.setObjectName("SectionTitle")
        layout.addWidget(section)

        self.alert_table = configure_table(QTableView(), self.alert_model)
        self.alert_table.doubleClicked.connect(lambda _index: self.navigate_requested.emit("products"))
        layout.addWidget(self.alert_table, 1)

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

    def _load_data(self) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        return self.inventory_service.statistics(), self.inventory_service.stock_alerts()

    def apply_data(self, payload: Tuple[Dict[str, Any], Dict[str, Any]]) -> None:
        stats, alerts = payload
        self.apply_statistics(stats)
        self.apply_alerts(alerts)

    def apply_statistics(self, stats: Dict[str, Any]) -> None:
        self.card_active.set_value(str(stats.get("total_active", 0)), "En catálogo")
        self.card_value.set_value(f"$ {stats.get('inventory_value', '0.00')}", "Costo promedio ponderado")
        self.card_out.set_value(str(stats.get("out_of_stock_articles", 0)), "Stock en cero")
        self.card_low.set_value(str(stats.get("low_stock_articles", 0)), "Requieren reposición")

    def apply_alerts(self, alerts: Dict[str, Any]) -> None:
        rows = alerts.get("alerts", []) if isinstance(alerts, dict) else []
        total = int(alerts.get("total", len(rows)) if isinstance(alerts, dict) else len(rows))
        self.alert_model.set_rows(rows)
        self.alert_banner.set_count(total)
        self.status_label.setText(
            f"{total} alerta(s) de stock." if total else "Sin alertas de stock. Todo en orden."
        )

    def _on_error(self, message: str) -> None:
        self.status_label.setText(f"No se pudo cargar el panel: {message}")
