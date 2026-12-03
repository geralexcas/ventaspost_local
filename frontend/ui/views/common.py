"""Shared view helpers: page headers, stat cards and table setup."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QSizePolicy,
    QTableView,
    QVBoxLayout,
    QWidget,
)


class PageHeader(QWidget):
    def __init__(self, title: str, subtitle: str = "", parent: Optional[QWidget] = None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 8)
        layout.setSpacing(12)
        texts = QVBoxLayout()
        texts.setSpacing(2)
        self.title = QLabel(title)
        self.title.setObjectName("PageTitle")
        texts.addWidget(self.title)
        self.subtitle = QLabel(subtitle)
        self.subtitle.setObjectName("PageSubtitle")
        self.subtitle.setWordWrap(True)
        texts.addWidget(self.subtitle)
        layout.addLayout(texts, 1)
        self.actions = QHBoxLayout()
        self.actions.setSpacing(8)
        layout.addLayout(self.actions)

    def add_action(self, widget: QWidget) -> None:
        self.actions.addWidget(widget)


class StatCard(QFrame):
    def __init__(self, title: str, value: str = "—", caption: str = "", parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("StatCard")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(2)
        self.title = QLabel(title)
        self.title.setObjectName("CardTitle")
        layout.addWidget(self.title)
        self.value = QLabel(value)
        self.value.setObjectName("CardValue")
        layout.addWidget(self.value)
        self.caption = QLabel(caption)
        self.caption.setObjectName("CardCaption")
        layout.addWidget(self.caption)

    def set_value(self, value: str, caption: Optional[str] = None) -> None:
        self.value.setText(value)
        if caption is not None:
            self.caption.setText(caption)


def configure_table(view: QTableView, model=None) -> QTableView:
    view.setAlternatingRowColors(True)
    view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    view.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    view.setSortingEnabled(False)
    view.verticalHeader().setVisible(False)
    view.horizontalHeader().setStretchLastSection(True)
    view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
    view.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    view.setShowGrid(False)
    view.setWordWrap(False)
    if model is not None:
        view.setModel(model)
        if hasattr(model, "apply_column_widths"):
            model.apply_column_widths(view)
    return view


def selected_row(view: QTableView) -> Optional[dict]:
    index = view.currentIndex()
    if not index.isValid():
        return None
    model = view.model()
    if model is None or not hasattr(model, "row_at"):
        return None
    return model.row_at(index.row())


def selected_row_index(view: QTableView) -> int:
    index = view.currentIndex()
    return index.row() if index.isValid() else -1


def hline() -> QFrame:
    line = QFrame()
    line.setFrameShape(QFrame.Shape.HLine)
    line.setObjectName("Separator")
    return line
