"""Barcode input tuned for EAN-13 keyboard-wedge scanners."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLineEdit, QWidget


class BarcodeInput(QLineEdit):
    """A QLineEdit that emits the scanned code when Enter is pressed.

    Keyboard-wedge scanners type the digits and send Enter, so ``returnPressed``
    is the natural trigger. Short accidental inputs are ignored.
    """

    barcode_scanned = Signal(str)

    def __init__(self, parent: Optional[QWidget] = None, min_length: int = 8):
        super().__init__(parent)
        self.min_length = min_length
        self.setObjectName("BarcodeInput")
        self.setPlaceholderText("Escanee un código EAN-13 o escriba el nombre y pulse Enter")
        self.setClearButtonEnabled(True)
        self.returnPressed.connect(self._emit_scan)

    def _emit_scan(self) -> None:
        text = self.text().strip()
        if not text:
            return
        # Un código escaneado es numérico y largo; los nombres pueden ser cortos.
        if len(text) >= self.min_length or any(character.isalpha() for character in text):
            self.barcode_scanned.emit(text)
            self.clear()

    def submit_text(self) -> None:
        """Programmatic equivalent of pressing Enter (used by tests)."""
        self._emit_scan()
