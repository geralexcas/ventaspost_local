"""Qt table models used by the different views.

Models only translate backend dictionaries into rows; business calculations
remain in the FastAPI backend.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any, Callable, Dict, List, Optional

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtGui import QBrush, QColor, QFont

MUTED = "#6b7280"
DANGER = "#dc2626"
SUCCESS = "#059669"
WARNING = "#b45309"


def _money(value: Any) -> str:
    return f"$ {value}" if value not in (None, "") else ""


def _decimal(value: Any) -> Decimal:
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return Decimal("0")


@dataclass
class Column:
    header: str
    key: str = ""
    width: int = 120
    align: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
    formatter: Optional[Callable[[Dict[str, Any]], str]] = None
    money: bool = False


class BaseTableModel(QAbstractTableModel):
    """Read-only list model driven by a list of dictionaries."""

    def __init__(self, columns: List[Column], rows: Optional[List[Dict[str, Any]]] = None, parent=None):
        super().__init__(parent)
        self.columns = columns
        self._rows: List[Dict[str, Any]] = list(rows or [])

    # ------------------------------------------------------------- Qt API
    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self._rows)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self.columns)

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole):  # noqa: N802
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        if orientation == Qt.Orientation.Horizontal and 0 <= section < len(self.columns):
            return self.columns[section].header
        return str(section + 1)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self._rows)):
            return None
        row = self._rows[index.row()]
        column = self.columns[index.column()]

        if role == Qt.ItemDataRole.DisplayRole:
            if column.formatter:
                return column.formatter(row)
            value = row.get(column.key, "")
            if value is None:
                return ""
            if column.money:
                return _money(value)
            return str(value)

        if role == Qt.ItemDataRole.TextAlignmentRole:
            return int(column.align)

        if role == Qt.ItemDataRole.FontRole and column.key == "number":
            font = QFont()
            font.setBold(True)
            return font

        if role == Qt.ItemDataRole.ForegroundRole:
            brush = self.foreground(row, column)
            if brush is not None:
                return QBrush(QColor(brush))

        if role == Qt.ItemDataRole.UserRole:
            return row
        return None

    def foreground(self, row: Dict[str, Any], column: Column) -> Optional[str]:
        """Hook for subclasses to colour cells."""
        return None

    # ----------------------------------------------------------- mutation
    def set_rows(self, rows: Optional[List[Dict[str, Any]]]) -> None:
        self.beginResetModel()
        self._rows = list(rows or [])
        self.endResetModel()

    def rows(self) -> List[Dict[str, Any]]:
        return list(self._rows)

    def row_at(self, row: int) -> Optional[Dict[str, Any]]:
        if 0 <= row < len(self._rows):
            return self._rows[row]
        return None

    def index_of(self, predicate: Callable[[Dict[str, Any]], bool]) -> int:
        for position, row in enumerate(self._rows):
            if predicate(row):
                return position
        return -1

    # -------------------------------------------------------------- helpers
    def apply_column_widths(self, view) -> None:
        for position, column in enumerate(self.columns):
            view.setColumnWidth(position, column.width)


class ArticleTableModel(BaseTableModel):
    def __init__(self, rows=None, parent=None):
        super().__init__(
            [
                Column("Código", "code", 120),
                Column("C. de barras", "barcode", 130),
                Column("Nombre", "name", 220),
                Column("Categoría", "category", 130),
                Column("Costo", "cost", 100, money=True),
                Column("Precio", "price", 100, money=True),
                Column("Stock", "stock", 90, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
                Column("Mínimo", "minimum_stock", 80, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
                Column("IVA", "taxable", 80, formatter=lambda r: "Exento" if not r.get("taxable", True) else "19%"),
                Column("Activo", "active", 80, formatter=lambda r: "Sí" if r.get("active", True) else "No"),
            ],
            rows,
            parent,
        )

    def foreground(self, row: Dict[str, Any], column: Column) -> Optional[str]:
        if column.key == "active" and not row.get("active", True):
            return MUTED
        if column.key == "stock":
            try:
                if Decimal(str(row.get("stock", "0"))) <= Decimal(str(row.get("minimum_stock", "0"))):
                    return DANGER
            except (InvalidOperation, TypeError, ValueError):
                pass
        if column.key == "taxable" and not row.get("taxable", True):
            return WARNING
        return None


class AlertTableModel(BaseTableModel):
    def __init__(self, rows=None, parent=None):
        super().__init__(
            [
                Column("Código", "code", 120),
                Column("Nombre", "name", 240),
                Column("Stock", "stock", 100, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
                Column("Mínimo", "minimum_stock", 100, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
                Column("Unidad", "unit_of_measure", 110),
            ],
            rows,
            parent,
        )

    def foreground(self, row: Dict[str, Any], column: Column) -> Optional[str]:
        return DANGER if column.key == "stock" else None


class SupplierTableModel(BaseTableModel):
    def __init__(self, rows=None, parent=None):
        super().__init__(
            [
                Column("ID", "id", 60, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
                Column("Nombre", "nombre", 220),
                Column("Contacto", "contacto", 150),
                Column("Teléfono", "telefono", 130),
                Column("Email", "email", 190),
                Column("NIT", "nit", 120),
                Column("Cuenta bancaria", "cuenta_bancaria", 160),
                Column("Activo", "activo", 70, formatter=lambda r: "Sí" if r.get("activo") else "No"),
            ],
            rows,
            parent,
        )


class CustomerTableModel(BaseTableModel):
    def __init__(self, rows=None, parent=None):
        super().__init__(
            [
                Column("ID", "id", 60, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
                Column("Nombre", "nombre", 230),
                Column("Contacto", "contacto", 150),
                Column("Teléfono", "telefono", 130),
                Column("Email", "email", 190),
                Column("Límite crédito", "limite_credito", 120, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, money=True),
                Column("Activo", "activo", 70, formatter=lambda r: "Sí" if r.get("activo") else "No"),
            ],
            rows,
            parent,
        )


class UserTableModel(BaseTableModel):
    def __init__(self, rows=None, parent=None):
        super().__init__(
            [
                Column("ID", "id", 60, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
                Column("Correo", "correo", 280),
                Column("Rol", "rol", 120),
                Column("Activo", "activo", 80, formatter=lambda r: "Sí" if r.get("activo") else "No"),
            ],
            rows,
            parent,
        )


class SaleTableModel(BaseTableModel):
    def __init__(self, rows=None, parent=None):
        super().__init__(
            [
                Column("Número", "number", 140),
                Column("Fecha", "date", 170, formatter=lambda r: str(r.get("date") or "")[:19].replace("T", " ")),
                Column("Estado", "status", 100, formatter=lambda r: str(r.get("status", "")).capitalize()),
                Column("Subtotal", "subtotal_gross", 110, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, money=True),
                Column("IVA", "tax", 100, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, money=True),
                Column("Total", "total", 110, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, money=True),
            ],
            rows,
            parent,
        )

    def foreground(self, row: Dict[str, Any], column: Column) -> Optional[str]:
        if column.key == "status" and row.get("status") == "anulado":
            return DANGER
        return None


class MovementTableModel(BaseTableModel):
    def __init__(self, rows=None, parent=None):
        super().__init__(
            [
                Column("Tipo", "type", 100),
                Column("Cantidad", "quantity", 100, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
                Column("Costo unit.", "unit_cost", 110, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, money=True),
                Column("Stock ant.", "previous_stock", 100, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
                Column("Stock nuevo", "new_stock", 100, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
                Column("Fecha", "date", 160, formatter=lambda r: str(r.get("date") or "")[:19].replace("T", " ")),
                Column("Referencia", "reference", 180),
            ],
            rows,
            parent,
        )


class BalanceReceiptTableModel(BaseTableModel):
    def __init__(self, rows=None, parent=None):
        super().__init__(
            [
                Column("Recibo", "number", 160),
                Column("Crédito", "credit", 130, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, money=True),
                Column("Pendiente", "pending", 130, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, money=True),
            ],
            rows,
            parent,
        )


class SerialTableModel(BaseTableModel):
    def __init__(self, rows=None, parent=None):
        super().__init__(
            [
                Column("Serial", "serial", 220),
                Column("Estado", "status", 120, formatter=lambda r: str(r.get("status", "")).replace("_", " ").capitalize()),
            ],
            rows,
            parent,
        )


class CartTableModel(BaseTableModel):
    """Editable-by-call cart model for the POS screen.

    Rows hold the full article payload plus the requested quantity and serials.
    """

    def __init__(self, parent=None):
        super().__init__(
            [
                Column("Código", "code", 110),
                Column("Artículo", "name", 250),
                Column("Cantidad", "quantity", 90, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter),
                Column("Precio unit.", "price", 120, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, money=True),
                Column("Estimado", "estimated", 120, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, money=True),
            ],
            parent=parent,
        )

    @staticmethod
    def _row_from(article: Dict[str, Any], quantity: str, serials: Optional[List[str]] = None) -> Dict[str, Any]:
        qty = _decimal(quantity)
        price = _decimal(article.get("price", "0"))
        return {
            "article_id": article.get("id"),
            "code": article.get("code", ""),
            "name": article.get("name", ""),
            "quantity": str(qty),
            "price": article.get("price", "0.00"),
            "estimated": f"{qty * price:.2f}",
            "serials": list(serials or []),
            "serials_required": bool(article.get("serial_tracked", False)),
            "article": article,
        }

    def add_article(
        self,
        article: Dict[str, Any],
        quantity: str = "1",
        serials: Optional[List[str]] = None,
    ) -> int:
        """Add an article or increase an existing line. Returns the row index."""
        existing = self.index_of(lambda row: row.get("article_id") == article.get("id"))
        if existing >= 0 and not article.get("serial_tracked", False):
            row = self._rows[existing]
            new_qty = _decimal(row["quantity"]) + _decimal(quantity)
            row.update(self._row_from(article, str(new_qty), row.get("serials")))
            self.dataChanged.emit(self.index(existing, 0), self.index(existing, len(self.columns) - 1))
            return existing

        row = self._row_from(article, quantity, serials)
        self.beginInsertRows(QModelIndex(), len(self._rows), len(self._rows))
        self._rows.append(row)
        self.endInsertRows()
        return len(self._rows) - 1

    def remove_row(self, row: int) -> None:
        if 0 <= row < len(self._rows):
            self.beginRemoveRows(QModelIndex(), row, row)
            self._rows.pop(row)
            self.endRemoveRows()

    def clear(self) -> None:
        self.set_rows([])

    def set_quantity(self, row: int, quantity: str) -> None:
        if not (0 <= row < len(self._rows)):
            return
        item = self._rows[row]
        item.update(self._row_from(item["article"], quantity, item.get("serials")))
        self.dataChanged.emit(self.index(row, 0), self.index(row, len(self.columns) - 1))

    def total_estimated(self) -> Decimal:
        total = Decimal("0")
        for row in self._rows:
            total += _decimal(row.get("estimated", "0"))
        return total

    def sale_lines(self) -> List[Dict[str, Any]]:
        lines = []
        for row in self._rows:
            line = {"article_id": row["article_id"], "quantity": row["quantity"]}
            if row.get("serials_required"):
                line["serials"] = row.get("serials") or []
            lines.append(line)
        return lines

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if role == Qt.ItemDataRole.TextAlignmentRole and index.isValid():
            return int(self.columns[index.column()].align)
        return super().data(index, role)


class SimpleListModel(BaseTableModel):
    """Small helper model for dialogs (serials, search results)."""

    def __init__(self, headers: List[str], keys: List[str], rows=None, parent=None):
        super().__init__(
            [Column(header, key) for header, key in zip(headers, keys)],
            rows,
            parent,
        )
