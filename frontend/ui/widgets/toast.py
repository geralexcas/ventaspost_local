"""Non-intrusive toast notifications."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QLabel, QWidget


class Toast(QLabel):
    """Small overlay label anchored to the bottom-right of its parent."""

    def __init__(self, parent: QWidget, text: str, level: str = "info", timeout: int = 3200):
        super().__init__(text, parent)
        self.setObjectName(f"Toast{level.capitalize()}")
        self.setWordWrap(True)
        self.setMaximumWidth(420)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.adjustSize()
        self._reposition()
        self.show()
        self.raise_()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.close)
        self._timer.start(timeout)

    def _reposition(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        margin = 24
        self.move(
            max(margin, parent.width() - self.width() - margin),
            max(margin, parent.height() - self.height() - margin),
        )


def show_toast(parent: QWidget, text: str, level: str = "info", timeout: int = 3200) -> Toast:
    if not text:
        return Toast(parent, "", level, timeout)
    return Toast(parent, text, level, timeout)
