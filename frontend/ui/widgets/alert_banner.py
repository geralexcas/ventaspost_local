"""Low-stock alert banner."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QWidget


class AlertBanner(QFrame):
    action_clicked = Signal()

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("AlertBanner")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 10, 12, 10)
        layout.setSpacing(12)

        self.icon = QLabel("⚠")
        self.icon.setObjectName("AlertIcon")
        layout.addWidget(self.icon)

        self.message = QLabel("")
        self.message.setObjectName("AlertText")
        self.message.setWordWrap(True)
        layout.addWidget(self.message, 1)

        self.button = QPushButton("Revisar stock")
        self.button.setObjectName("GhostButton")
        self.button.clicked.connect(self.action_clicked.emit)
        layout.addWidget(self.button)
        self.hide()

    def set_count(self, count: int) -> None:
        if count > 0:
            self.message.setText(
                f"{count} artículo(s) en o por debajo del stock mínimo. Revisa la reposición."
            )
            self.show()
        else:
            self.message.setText("")
            self.hide()
