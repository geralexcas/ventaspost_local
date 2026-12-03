"""Article catalogue and inventory adjustment screens."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import Any, Callable, Dict, List, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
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
from frontend.api.partners_service import PartnersService
from frontend.models.table_models import ArticleTableModel
from frontend.ui.views.common import PageHeader, configure_table, selected_row
from frontend.ui.widgets import dialogs
from frontend.ui.widgets.toast import show_toast
from frontend.ui.workers import run_async


def parse_serials(text: str) -> List[str]:
    return [part.strip() for part in re.split(r"[\n,]", text or "") if part.strip()]


def _decimal_text(value: str) -> Optional[str]:
    try:
        Decimal(str(value).strip())
    except (InvalidOperation, TypeError, ValueError):
        return None
    return str(value).strip()


class ArticleFormDialog(QDialog):
    """Create/edit an article, including initial purchase and serials."""

    def __init__(
        self,
        article: Optional[Dict[str, Any]] = None,
        suppliers: Optional[List[Dict[str, Any]]] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.article = article or {}
        self.is_edit = bool(article)
        self.setWindowTitle("Editar artículo" if self.is_edit else "Nuevo artículo")
        self.setMinimumWidth(660)
        self.suppliers = suppliers or []
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(14)

        title = QLabel("Editar artículo" if self.is_edit else "Nuevo artículo")
        title.setObjectName("DialogTitle")
        layout.addWidget(title)

        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(10)

        self.name_input = QLineEdit(str(self.article.get("name", "")))
        self.unit_input = QLineEdit(str(self.article.get("unit_of_measure", "")))
        self.category_input = QLineEdit(str(self.article.get("category") or ""))
        self.description_input = QLineEdit(str(self.article.get("description") or ""))
        self.cost_input = QLineEdit(str(self.article.get("cost", "")))
        self.price_input = QLineEdit(str(self.article.get("price", "")))
        self.minimum_input = QLineEdit(str(self.article.get("minimum_stock", "0.000")))
        self.barcode_input = QLineEdit(str(self.article.get("barcode") or ""))
        self.barcode_input.setPlaceholderText("EAN-13 opcional")

        grid.addWidget(QLabel("Nombre *"), 0, 0)
        grid.addWidget(self.name_input, 0, 1, 1, 3)
        grid.addWidget(QLabel("Unidad *"), 1, 0)
        grid.addWidget(self.unit_input, 1, 1)
        grid.addWidget(QLabel("Categoría"), 1, 2)
        grid.addWidget(self.category_input, 1, 3)
        grid.addWidget(QLabel("Descripción"), 2, 0)
        grid.addWidget(self.description_input, 2, 1, 1, 3)
        grid.addWidget(QLabel("Costo *"), 3, 0)
        grid.addWidget(self.cost_input, 3, 1)
        grid.addWidget(QLabel("Precio *"), 3, 2)
        grid.addWidget(self.price_input, 3, 3)
        grid.addWidget(QLabel("Stock mínimo"), 4, 0)
        grid.addWidget(self.minimum_input, 4, 1)

        if not self.is_edit:
            self.stock_input = QLineEdit("0.000")
            grid.addWidget(QLabel("Stock inicial"), 4, 2)
            grid.addWidget(self.stock_input, 4, 3)
            grid.addWidget(QLabel("Código de barras"), 5, 0)
            barcode_row = QHBoxLayout()
            barcode_row.setContentsMargins(0, 0, 0, 0)
            barcode_row.addWidget(self.barcode_input, 1)
            self.generate_button = QPushButton("Generar")
            self.generate_button.setObjectName("SecondaryButton")
            barcode_row.addWidget(self.generate_button)
            grid.addLayout(barcode_row, 5, 1, 1, 3)

        layout.addLayout(grid)

        options = QHBoxLayout()
        self.taxable_check = QCheckBox("Gravado con IVA")
        self.taxable_check.setChecked(bool(self.article.get("taxable", True)))
        options.addWidget(self.taxable_check)

        if self.is_edit:
            self.active_check = QCheckBox("Activo")
            self.active_check.setChecked(bool(self.article.get("active", True)))
            options.addWidget(self.active_check)
        else:
            self.serial_check = QCheckBox("Rastrear por número de serie")
            options.addWidget(self.serial_check)
        options.addStretch(1)
        layout.addLayout(options)

        if not self.is_edit:
            purchase = QGroupBox("Compra inicial (opcional)")
            purchase_layout = QGridLayout(purchase)
            purchase_layout.setHorizontalSpacing(12)
            purchase_layout.setVerticalSpacing(8)
            self.purchase_quantity_input = QLineEdit("")
            self.purchase_cost_input = QLineEdit("")
            self.supplier_combo = QComboBox()
            self.supplier_combo.addItem("(Sin proveedor)", None)
            for supplier in self.suppliers:
                self.supplier_combo.addItem(str(supplier.get("nombre", "")), supplier.get("id"))
            purchase_layout.addWidget(QLabel("Cantidad"), 0, 0)
            purchase_layout.addWidget(self.purchase_quantity_input, 0, 1)
            purchase_layout.addWidget(QLabel("Costo unitario"), 0, 2)
            purchase_layout.addWidget(self.purchase_cost_input, 0, 3)
            purchase_layout.addWidget(QLabel("Proveedor"), 1, 0)
            purchase_layout.addWidget(self.supplier_combo, 1, 1, 1, 3)
            layout.addWidget(purchase)

            self.serials_input = QPlainTextEdit()
            self.serials_input.setPlaceholderText("Un serial por línea (o separados por comas)")
            self.serials_input.setFixedHeight(80)
            self.serials_label = QLabel("Números de serie (uno por unidad comprada)")
            self.serials_label.setVisible(False)
            self.serials_input.setVisible(False)
            layout.addWidget(self.serials_label)
            layout.addWidget(self.serials_input)
            self.serial_check.toggled.connect(self._toggle_serials)
            self.generate_button.clicked.connect(self._generate_barcode)

        self.error_label = QLabel("")
        self.error_label.setObjectName("ErrorText")
        self.error_label.setWordWrap(True)
        layout.addWidget(self.error_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Guardar")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _toggle_serials(self, checked: bool) -> None:
        self.serials_label.setVisible(checked)
        self.serials_input.setVisible(checked)

    def _generate_barcode(self) -> None:
        # The view wires this through ``barcode_generator`` when available.
        generator = getattr(self, "barcode_generator", None)
        if generator is None:
            self.error_label.setText("Generación de código no disponible")
            return
        try:
            self.barcode_input.setText(generator())
        except Exception as exc:  # noqa: BLE001
            self.error_label.setText(str(exc))

    def validation_message(self) -> str:
        if not self.name_input.text().strip():
            return "El nombre es obligatorio"
        if not self.unit_input.text().strip():
            return "La unidad de medida es obligatoria"
        for label, value in (("costo", self.cost_input.text()), ("precio", self.price_input.text())):
            if _decimal_text(value) is None:
                return f"El {label} debe ser un número válido"
        if not self.is_edit and self.serial_check.isChecked():
            serials = parse_serials(self.serials_input.toPlainText())
            repeated = sorted({serial for serial in serials if serials.count(serial) > 1})
            if repeated:
                return "Hay números de serie repetidos: " + ", ".join(repeated)
            if self.purchase_quantity_input.text().strip():
                quantity = self.purchase_quantity_input.text().strip()
                if not re.fullmatch(r"\d+", quantity) or int(quantity) <= 0:
                    return "La cantidad comprada debe ser un entero positivo para artículos con serie"
                if len(serials) != int(quantity):
                    return f"Se requiere un serial por unidad: {quantity} unidades y {len(serials)} seriales"
        return ""

    def _on_accept(self) -> None:
        message = self.validation_message()
        if message:
            self.error_label.setText(message)
            return
        self.error_label.setText("")
        self.accept()

    def data(self) -> Dict[str, Any]:
        if self.is_edit:
            payload: Dict[str, Any] = {
                "name": self.name_input.text().strip(),
                "description": self.description_input.text().strip() or None,
                "unit_of_measure": self.unit_input.text().strip(),
                "category": self.category_input.text().strip() or None,
                "cost": self.cost_input.text().strip(),
                "price": self.price_input.text().strip(),
                "minimum_stock": self.minimum_input.text().strip() or "0.000",
                "active": self.active_check.isChecked(),
            }
            return payload

        payload = {
            "name": self.name_input.text().strip(),
            "description": self.description_input.text().strip() or None,
            "unit_of_measure": self.unit_input.text().strip(),
            "category": self.category_input.text().strip() or None,
            "cost": self.cost_input.text().strip(),
            "price": self.price_input.text().strip(),
            "stock": self.stock_input.text().strip() or "0.000",
            "minimum_stock": self.minimum_input.text().strip() or "0.000",
            "serial_tracked": self.serial_check.isChecked(),
            "taxable": self.taxable_check.isChecked(),
            "supplier_id": self.supplier_combo.currentData(),
        }
        barcode = self.barcode_input.text().strip()
        if barcode:
            payload["barcode"] = barcode
        quantity = self.purchase_quantity_input.text().strip()
        if quantity:
            payload["purchase_quantity"] = quantity
            payload["purchase_cost"] = self.purchase_cost_input.text().strip()
        if self.serial_check.isChecked():
            payload["serial_numbers"] = parse_serials(self.serials_input.toPlainText())
        return payload


class StockAdjustmentDialog(QDialog):
    def __init__(self, article: Dict[str, Any], parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.article = article
        self.setWindowTitle("Ajustar inventario")
        self.setMinimumWidth(420)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(12)

        title = QLabel("Nueva entrada de inventario")
        title.setObjectName("DialogTitle")
        layout.addWidget(title)
        subtitle = QLabel(
            f"{article.get('code', '')} · {article.get('name', '')}\n"
            f"Stock actual: {article.get('stock', '0')} · Costo actual: $ {article.get('cost', '0')}"
        )
        subtitle.setObjectName("PageSubtitle")
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        form = QFormLayout()
        self.cost_input = QLineEdit()
        self.cost_input.setPlaceholderText("Costo unitario de la compra")
        self.quantity_input = QLineEdit()
        self.quantity_input.setPlaceholderText("Cantidad recibida")
        self.reference_input = QLineEdit()
        self.reference_input.setPlaceholderText("Referencia opcional")
        form.addRow("Costo de compra *", self.cost_input)
        form.addRow("Cantidad *", self.quantity_input)
        form.addRow("Referencia", self.reference_input)
        layout.addLayout(form)

        self.error_label = QLabel("")
        self.error_label.setObjectName("ErrorText")
        layout.addWidget(self.error_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Aplicar")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_accept(self) -> None:
        if _decimal_text(self.cost_input.text()) is None:
            self.error_label.setText("Indique un costo de compra válido")
            return
        quantity = _decimal_text(self.quantity_input.text())
        if quantity is None or Decimal(quantity) <= 0:
            self.error_label.setText("Indique una cantidad mayor que cero")
            return
        self.error_label.setText("")
        self.accept()

    def data(self) -> Dict[str, str]:
        return {
            "purchase_cost": self.cost_input.text().strip(),
            "quantity": self.quantity_input.text().strip(),
            "reference": self.reference_input.text().strip(),
        }


class ProductsView(QWidget):
    def __init__(
        self,
        inventory_service: InventoryService,
        partners_service: PartnersService,
        is_admin: bool = True,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.inventory_service = inventory_service
        self.partners_service = partners_service
        self.is_admin = is_admin
        self.model = ArticleTableModel()
        self.suppliers: List[Dict[str, Any]] = []
        self._build_ui()
        if is_admin:
            self._load_suppliers()
        self.refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)

        header = PageHeader("Artículos", "Catálogo, costos promedio ponderados y existencias.")
        self.refresh_button = QPushButton("Actualizar")
        self.refresh_button.setObjectName("SecondaryButton")
        self.refresh_button.clicked.connect(self.refresh)
        header.add_action(self.refresh_button)

        if self.is_admin:
            self.new_button = QPushButton("Nuevo artículo")
            self.new_button.setObjectName("PrimaryButton")
            self.new_button.clicked.connect(self.open_new_dialog)
            header.add_action(self.new_button)

            self.edit_button = QPushButton("Editar")
            self.edit_button.setObjectName("SecondaryButton")
            self.edit_button.clicked.connect(self.open_edit_dialog)
            header.add_action(self.edit_button)

            self.adjust_button = QPushButton("Ajustar stock")
            self.adjust_button.setObjectName("SecondaryButton")
            self.adjust_button.clicked.connect(self.open_adjust_dialog)
            header.add_action(self.adjust_button)

            self.delete_button = QPushButton("Eliminar")
            self.delete_button.setObjectName("DangerButton")
            self.delete_button.clicked.connect(self.delete_selected)
            header.add_action(self.delete_button)

        self.taxable_button = QPushButton("Cambiar IVA")
        self.taxable_button.setObjectName("SecondaryButton")
        self.taxable_button.clicked.connect(self.toggle_taxable)
        header.add_action(self.taxable_button)
        layout.addWidget(header)

        filters = QHBoxLayout()
        filters.setSpacing(8)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar por nombre o EAN-13…")
        self.search_input.returnPressed.connect(self.refresh)
        filters.addWidget(self.search_input, 1)
        self.category_input = QLineEdit()
        self.category_input.setPlaceholderText("Categoría")
        self.category_input.setFixedWidth(160)
        self.category_input.returnPressed.connect(self.refresh)
        filters.addWidget(self.category_input)
        self.active_combo = QComboBox()
        self.active_combo.addItem("Todos", None)
        self.active_combo.addItem("Activos", True)
        self.active_combo.addItem("Inactivos", False)
        self.active_combo.currentIndexChanged.connect(self.refresh)
        filters.addWidget(self.active_combo)
        self.search_button = QPushButton("Buscar")
        self.search_button.setObjectName("SecondaryButton")
        self.search_button.clicked.connect(self.refresh)
        filters.addWidget(self.search_button)
        self.clear_button = QPushButton("Limpiar")
        self.clear_button.setObjectName("GhostButton")
        self.clear_button.clicked.connect(self.clear_filters)
        filters.addWidget(self.clear_button)
        layout.addLayout(filters)

        self.table = configure_table(QTableView(), self.model)
        self.table.doubleClicked.connect(lambda _index: self.open_edit_dialog() if self.is_admin else None)
        layout.addWidget(self.table, 1)

        self.status_label = QLabel("")
        self.status_label.setObjectName("MutedText")
        layout.addWidget(self.status_label)

    # --------------------------------------------------------------- loading
    def clear_filters(self) -> None:
        self.search_input.clear()
        self.category_input.clear()
        self.active_combo.setCurrentIndex(0)
        self.refresh()

    def _filters(self) -> Dict[str, Any]:
        term = self.search_input.text().strip()
        return {
            "name": term,
            "category": self.category_input.text().strip() or None,
            "active": self.active_combo.currentData(),
        }

    def refresh(self) -> None:
        self.status_label.setText("Cargando artículos…")
        self.refresh_button.setDisabled(True)
        run_async(
            self._load_articles,
            on_success=self.apply_articles,
            on_error=self._on_error,
            on_finished=lambda: self.refresh_button.setDisabled(False),
        )

    def _load_articles(self) -> Dict[str, Any]:
        filters = self._filters()
        term = filters.pop("name")
        if term.isdigit() and len(term) == 13:
            article = self.inventory_service.find_by_barcode(term)
            return {"articles": [article] if article else [], "total": 1 if article else 0}
        if term:
            filters["name"] = term
        return self.inventory_service.list_articles(**filters)

    def apply_articles(self, data: Dict[str, Any]) -> None:
        rows = data.get("articles", []) if isinstance(data, dict) else []
        total = data.get("total", len(rows)) if isinstance(data, dict) else len(rows)
        self.model.set_rows(rows)
        self.status_label.setText(f"{total} artículo(s).")
        if rows:
            self.table.selectRow(0)

    def _on_error(self, message: str) -> None:
        self.status_label.setText(f"Error al cargar artículos: {message}")

    def _load_suppliers(
        self,
        on_loaded: Optional[Callable[[], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
        on_finished: Optional[Callable[[], None]] = None,
    ) -> None:
        def apply(suppliers: List[Dict[str, Any]]) -> None:
            self._apply_suppliers(suppliers)
            if on_loaded is not None:
                on_loaded()

        run_async(
            lambda: self.partners_service.list_suppliers(active=True),
            on_success=apply,
            on_error=on_error or (lambda _message: None),
            on_finished=on_finished,
        )

    def _apply_suppliers(self, suppliers: List[Dict[str, Any]]) -> None:
        self.suppliers = list(suppliers or [])

    # --------------------------------------------------------------- actions
    def open_new_dialog(self) -> None:
        if not self.is_admin:
            return
        # Refresca los proveedores antes de abrir el formulario: la lista
        # cargada al crear la vista puede estar desactualizada si el usuario
        # creó un proveedor después.
        self.status_label.setText("Cargando proveedores…")
        self.new_button.setDisabled(True)
        self._load_suppliers(
            on_loaded=self._show_new_dialog,
            on_error=self._on_save_error,
            on_finished=lambda: self.new_button.setDisabled(False),
        )

    def _show_new_dialog(self) -> None:
        self.status_label.setText("")
        dialog = ArticleFormDialog(suppliers=self.suppliers, parent=self)
        dialog.barcode_generator = self.inventory_service.generate_barcode
        self._run_new_article_dialog(dialog)

    def _run_new_article_dialog(self, dialog: ArticleFormDialog) -> None:
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        payload = dialog.data()
        self.status_label.setText("Guardando artículo…")
        run_async(
            lambda: self.inventory_service.create_article(payload),
            on_success=self._on_saved,
            on_error=lambda message: self._on_new_article_error(dialog, message),
        )

    def _on_new_article_error(self, dialog: ArticleFormDialog, message: str) -> None:
        # El backend rechazó el guardado: conserva el formulario abierto con
        # los datos capturados para que el usuario corrija y reintente.
        self.status_label.setText("")
        dialog.error_label.setText(message)
        self._run_new_article_dialog(dialog)

    def open_edit_dialog(self) -> None:
        if not self.is_admin:
            return
        article = selected_row(self.table)
        if not article:
            self.status_label.setText("Seleccione un artículo para editar")
            return
        dialog = ArticleFormDialog(article=article, parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        payload = dialog.data()
        taxable = dialog.taxable_check.isChecked()
        article_id = int(article["id"])

        def save() -> Dict[str, Any]:
            updated = self.inventory_service.update_article(article_id, payload)
            if bool(article.get("taxable", True)) != taxable:
                updated = self.inventory_service.set_taxable(article_id, taxable)
            return updated

        self.status_label.setText("Guardando cambios…")
        run_async(save, on_success=self._on_saved, on_error=self._on_save_error)

    def open_adjust_dialog(self) -> None:
        if not self.is_admin:
            return
        article = selected_row(self.table)
        if not article:
            self.status_label.setText("Seleccione un artículo para ajustar stock")
            return
        dialog = StockAdjustmentDialog(article, parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        data = dialog.data()
        reference = data["reference"] or None
        run_async(
            lambda: self.inventory_service.adjust_inventory(
                int(article["id"]),
                purchase_cost=data["purchase_cost"],
                quantity=data["quantity"],
                reference=reference,
            ),
            on_success=self._on_adjusted,
            on_error=self._on_save_error,
        )

    def _on_adjusted(self, result: Dict[str, Any]) -> None:
        show_toast(
            self,
            f"Inventario actualizado. Nuevo costo: $ {result.get('new_cost', '')} · "
            f"Stock: {result.get('new_stock', '')}",
            "success",
        )
        self.refresh()

    def toggle_taxable(self) -> None:
        article = selected_row(self.table)
        if not article:
            self.status_label.setText("Seleccione un artículo para cambiar su IVA")
            return
        new_value = not bool(article.get("taxable", True))
        run_async(
            lambda: self.inventory_service.set_taxable(int(article["id"]), new_value),
            on_success=lambda _result: self.refresh(),
            on_error=self._on_save_error,
        )

    def delete_selected(self) -> None:
        if not self.is_admin:
            return
        article = selected_row(self.table)
        if not article:
            self.status_label.setText("Seleccione un artículo para eliminar")
            return
        if not dialogs.confirm(
            self,
            "Eliminar artículo",
            f"¿Eliminar «{article.get('name', '')}»? Si tiene movimientos se desactivará.",
        ):
            return
        run_async(
            lambda: self.inventory_service.delete_article(int(article["id"])),
            on_success=lambda _result: self.refresh(),
            on_error=self._on_save_error,
        )

    def _on_saved(self, _result: Any) -> None:
        show_toast(self, "Artículo guardado correctamente", "success")
        self.refresh()

    def _on_save_error(self, message: str) -> None:
        self.status_label.setText(f"Error: {message}")
        dialogs.error(self, message)
