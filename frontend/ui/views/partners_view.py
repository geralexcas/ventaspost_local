"""Suppliers and customers management."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTabWidget,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from frontend.api.partners_service import PartnersService
from frontend.models.table_models import CustomerTableModel, SupplierTableModel
from frontend.ui.views.common import PageHeader, configure_table, selected_row
from frontend.ui.widgets import dialogs
from frontend.ui.widgets.toast import show_toast
from frontend.ui.workers import run_async


class SupplierDialog(QDialog):
    def __init__(self, supplier: Optional[Dict[str, Any]] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.supplier = supplier or {}
        self.is_edit = bool(supplier)
        self.setWindowTitle("Editar proveedor" if self.is_edit else "Nuevo proveedor")
        self.setMinimumWidth(520)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(12)

        title = QLabel("Editar proveedor" if self.is_edit else "Nuevo proveedor")
        title.setObjectName("DialogTitle")
        layout.addWidget(title)

        form = QFormLayout()
        self.name_input = QLineEdit(str(self.supplier.get("nombre", "")))
        self.contact_input = QLineEdit(str(self.supplier.get("contacto") or ""))
        self.phone_input = QLineEdit(str(self.supplier.get("telefono") or ""))
        self.email_input = QLineEdit(str(self.supplier.get("email") or ""))
        self.address_input = QLineEdit(str(self.supplier.get("direccion") or ""))
        self.terms_input = QLineEdit(str(self.supplier.get("condiciones_pago") or ""))
        self.nit_input = QLineEdit(str(self.supplier.get("nit") or ""))
        self.bank_input = QLineEdit(str(self.supplier.get("cuenta_bancaria") or ""))

        form.addRow("Nombre *", self.name_input)
        form.addRow("Contacto", self.contact_input)
        form.addRow("Teléfono", self.phone_input)
        form.addRow("Email", self.email_input)
        form.addRow("Dirección", self.address_input)
        form.addRow("Condiciones de pago", self.terms_input)
        form.addRow("NIT", self.nit_input)
        form.addRow("Cuenta bancaria", self.bank_input)
        layout.addLayout(form)

        self.active_check = QCheckBox("Activo")
        self.active_check.setChecked(bool(self.supplier.get("activo", True)))
        if self.is_edit:
            layout.addWidget(self.active_check)

        self.error_label = QLabel("")
        self.error_label.setObjectName("ErrorText")
        layout.addWidget(self.error_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Guardar")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_accept(self) -> None:
        if not self.name_input.text().strip():
            self.error_label.setText("El nombre del proveedor es obligatorio")
            return
        self.accept()

    def data(self) -> Dict[str, Any]:
        payload = {
            "nombre": self.name_input.text().strip(),
            "contacto": self.contact_input.text().strip() or None,
            "telefono": self.phone_input.text().strip() or None,
            "email": self.email_input.text().strip() or None,
            "direccion": self.address_input.text().strip() or None,
            "condiciones_pago": self.terms_input.text().strip() or None,
            "nit": self.nit_input.text().strip() or None,
            "cuenta_bancaria": self.bank_input.text().strip() or None,
        }
        if self.is_edit:
            payload["activo"] = self.active_check.isChecked()
        return payload


class CustomerDialog(QDialog):
    def __init__(self, customer: Optional[Dict[str, Any]] = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.customer = customer or {}
        self.is_edit = bool(customer)
        self.setWindowTitle("Editar cliente" if self.is_edit else "Nuevo cliente")
        self.setMinimumWidth(500)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(12)

        title = QLabel("Editar cliente" if self.is_edit else "Nuevo cliente")
        title.setObjectName("DialogTitle")
        layout.addWidget(title)

        form = QFormLayout()
        self.name_input = QLineEdit(str(self.customer.get("nombre", "")))
        self.contact_input = QLineEdit(str(self.customer.get("contacto") or ""))
        self.phone_input = QLineEdit(str(self.customer.get("telefono") or ""))
        self.email_input = QLineEdit(str(self.customer.get("email") or ""))
        self.address_input = QLineEdit(str(self.customer.get("direccion") or ""))
        self.credit_input = QLineEdit(str(self.customer.get("limite_credito", "0.00")))
        form.addRow("Nombre *", self.name_input)
        form.addRow("Contacto", self.contact_input)
        form.addRow("Teléfono", self.phone_input)
        form.addRow("Email", self.email_input)
        form.addRow("Dirección", self.address_input)
        form.addRow("Límite de crédito", self.credit_input)
        layout.addLayout(form)

        self.active_check = QCheckBox("Activo")
        self.active_check.setChecked(bool(self.customer.get("activo", True)))
        if self.is_edit:
            layout.addWidget(self.active_check)

        self.error_label = QLabel("")
        self.error_label.setObjectName("ErrorText")
        layout.addWidget(self.error_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Guardar")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_accept(self) -> None:
        if not self.name_input.text().strip():
            self.error_label.setText("El nombre del cliente es obligatorio")
            return
        try:
            if Decimal(self.credit_input.text().strip() or "0") < 0:
                raise InvalidOperation
        except (InvalidOperation, ValueError):
            self.error_label.setText("El límite de crédito debe ser un número mayor o igual a cero")
            return
        self.accept()

    def data(self) -> Dict[str, Any]:
        payload = {
            "nombre": self.name_input.text().strip(),
            "contacto": self.contact_input.text().strip() or None,
            "telefono": self.phone_input.text().strip() or None,
            "email": self.email_input.text().strip() or None,
            "direccion": self.address_input.text().strip() or None,
            "limite_credito": float(self.credit_input.text().strip() or "0"),
        }
        if self.is_edit:
            payload["activo"] = self.active_check.isChecked()
        return payload


class PartnersView(QWidget):
    def __init__(
        self,
        partners_service: PartnersService,
        is_admin: bool = True,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.partners_service = partners_service
        self.is_admin = is_admin
        self.supplier_model = SupplierTableModel()
        self.customer_model = CustomerTableModel()
        self._build_ui()
        if is_admin:
            self.refresh_suppliers()
        self.refresh_customers()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)

        header = PageHeader(
            "Proveedores y clientes",
            "Datos fiscales de proveedores y cartera de clientes.",
        )
        self.refresh_button = QPushButton("Actualizar")
        self.refresh_button.setObjectName("SecondaryButton")
        self.refresh_button.clicked.connect(self.refresh_all)
        header.add_action(self.refresh_button)
        layout.addWidget(header)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)

        if self.is_admin:
            self.suppliers_page = self._build_suppliers_page()
            self.tabs.addTab(self.suppliers_page, "Proveedores")
        self.customers_page = self._build_customers_page()
        self.tabs.addTab(self.customers_page, "Clientes")

    # ------------------------------------------------------------- suppliers
    def _build_suppliers_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(10)

        toolbar = QHBoxLayout()
        self.new_supplier_button = QPushButton("Nuevo proveedor")
        self.new_supplier_button.setObjectName("PrimaryButton")
        self.new_supplier_button.clicked.connect(self.open_new_supplier)
        toolbar.addWidget(self.new_supplier_button)

        self.edit_supplier_button = QPushButton("Editar")
        self.edit_supplier_button.setObjectName("SecondaryButton")
        self.edit_supplier_button.clicked.connect(self.open_edit_supplier)
        toolbar.addWidget(self.edit_supplier_button)

        self.delete_supplier_button = QPushButton("Eliminar")
        self.delete_supplier_button.setObjectName("DangerButton")
        self.delete_supplier_button.clicked.connect(self.delete_supplier)
        toolbar.addWidget(self.delete_supplier_button)
        toolbar.addStretch(1)
        layout.addLayout(toolbar)

        self.supplier_table = configure_table(QTableView(), self.supplier_model)
        self.supplier_table.doubleClicked.connect(lambda _index: self.open_edit_supplier())
        layout.addWidget(self.supplier_table, 1)
        self.supplier_status = QLabel("")
        self.supplier_status.setObjectName("MutedText")
        layout.addWidget(self.supplier_status)
        return page

    def refresh_all(self) -> None:
        if self.is_admin:
            self.refresh_suppliers()
        self.refresh_customers()

    def refresh_suppliers(self) -> None:
        if not self.is_admin:
            return
        self.supplier_status.setText("Cargando proveedores…")
        run_async(
            lambda: self.partners_service.list_suppliers(),
            on_success=self.apply_suppliers,
            on_error=lambda message: self.supplier_status.setText(f"Error: {message}"),
        )

    def apply_suppliers(self, suppliers: List[Dict[str, Any]]) -> None:
        rows = list(suppliers or [])
        self.supplier_model.set_rows(rows)
        self.supplier_status.setText(f"{len(rows)} proveedor(es).")
        if rows:
            self.supplier_table.selectRow(0)

    def open_new_supplier(self) -> None:
        if not self.is_admin:
            return
        dialog = SupplierDialog(parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        payload = dialog.data()
        run_async(
            lambda: self.partners_service.create_supplier(payload),
            on_success=lambda _result: (show_toast(self, "Proveedor creado", "success"), self.refresh_suppliers()),
            on_error=lambda message: dialogs.error(self, message),
        )

    def open_edit_supplier(self) -> None:
        if not self.is_admin:
            return
        supplier = selected_row(self.supplier_table)
        if not supplier:
            self.supplier_status.setText("Seleccione un proveedor")
            return
        dialog = SupplierDialog(supplier, parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        payload = dialog.data()
        supplier_id = int(supplier["id"])
        run_async(
            lambda: self.partners_service.update_supplier(supplier_id, payload),
            on_success=lambda _result: (show_toast(self, "Proveedor actualizado", "success"), self.refresh_suppliers()),
            on_error=lambda message: dialogs.error(self, message),
        )

    def delete_supplier(self) -> None:
        if not self.is_admin:
            return
        supplier = selected_row(self.supplier_table)
        if not supplier:
            self.supplier_status.setText("Seleccione un proveedor")
            return
        if not dialogs.confirm(
            self,
            "Eliminar proveedor",
            f"¿Eliminar «{supplier.get('nombre', '')}»? No se puede si tiene artículos asociados.",
        ):
            return
        supplier_id = int(supplier["id"])
        run_async(
            lambda: self.partners_service.delete_supplier(supplier_id),
            on_success=lambda _result: self.refresh_suppliers(),
            on_error=lambda message: dialogs.error(self, message),
        )

    # ------------------------------------------------------------- customers
    def _build_customers_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(10)

        toolbar = QHBoxLayout()
        self.new_customer_button = QPushButton("Nuevo cliente")
        self.new_customer_button.setObjectName("PrimaryButton")
        self.new_customer_button.clicked.connect(self.open_new_customer)
        toolbar.addWidget(self.new_customer_button)

        self.edit_customer_button = QPushButton("Editar")
        self.edit_customer_button.setObjectName("SecondaryButton")
        self.edit_customer_button.clicked.connect(self.open_edit_customer)
        self.edit_customer_button.setVisible(self.is_admin)
        toolbar.addWidget(self.edit_customer_button)

        self.delete_customer_button = QPushButton("Eliminar")
        self.delete_customer_button.setObjectName("DangerButton")
        self.delete_customer_button.clicked.connect(self.delete_customer)
        self.delete_customer_button.setVisible(self.is_admin)
        toolbar.addWidget(self.delete_customer_button)
        toolbar.addStretch(1)
        layout.addLayout(toolbar)

        self.customer_table = configure_table(QTableView(), self.customer_model)
        self.customer_table.doubleClicked.connect(
            lambda _index: self.open_edit_customer() if self.is_admin else None
        )
        layout.addWidget(self.customer_table, 1)
        self.customer_status = QLabel("")
        self.customer_status.setObjectName("MutedText")
        layout.addWidget(self.customer_status)
        return page

    def refresh_customers(self) -> None:
        self.customer_status.setText("Cargando clientes…")
        run_async(
            lambda: self.partners_service.list_customers(),
            on_success=self.apply_customers,
            on_error=lambda message: self.customer_status.setText(f"Error: {message}"),
        )

    def apply_customers(self, customers: List[Dict[str, Any]]) -> None:
        rows = list(customers or [])
        self.customer_model.set_rows(rows)
        self.customer_status.setText(f"{len(rows)} cliente(s).")
        if rows:
            self.customer_table.selectRow(0)

    def open_new_customer(self) -> None:
        dialog = CustomerDialog(parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        payload = dialog.data()
        run_async(
            lambda: self.partners_service.create_customer(payload),
            on_success=lambda _result: (show_toast(self, "Cliente creado", "success"), self.refresh_customers()),
            on_error=lambda message: dialogs.error(self, message),
        )

    def open_edit_customer(self) -> None:
        if not self.is_admin:
            return
        customer = selected_row(self.customer_table)
        if not customer:
            self.customer_status.setText("Seleccione un cliente")
            return
        dialog = CustomerDialog(customer, parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        payload = dialog.data()
        customer_id = int(customer["id"])
        run_async(
            lambda: self.partners_service.update_customer(customer_id, payload),
            on_success=lambda _result: (show_toast(self, "Cliente actualizado", "success"), self.refresh_customers()),
            on_error=lambda message: dialogs.error(self, message),
        )

    def delete_customer(self) -> None:
        if not self.is_admin:
            return
        customer = selected_row(self.customer_table)
        if not customer:
            self.customer_status.setText("Seleccione un cliente")
            return
        if not dialogs.confirm(
            self,
            "Eliminar cliente",
            f"¿Eliminar a «{customer.get('nombre', '')}»?",
        ):
            return
        customer_id = int(customer["id"])
        run_async(
            lambda: self.partners_service.delete_customer(customer_id),
            on_success=lambda _result: self.refresh_customers(),
            on_error=lambda message: dialogs.error(self, message),
        )
