"""Thin wrappers around QMessageBox for consistent Spanish dialogs."""

from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import QMessageBox, QWidget


def confirm(parent: Optional[QWidget], title: str, text: str) -> bool:
    answer = QMessageBox.question(
        parent,
        title,
        text,
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        QMessageBox.StandardButton.No,
    )
    return answer == QMessageBox.StandardButton.Yes


def error(parent: Optional[QWidget], text: str, title: str = "Error") -> None:
    QMessageBox.critical(parent, title, text)


def information(parent: Optional[QWidget], text: str, title: str = "Información") -> None:
    QMessageBox.information(parent, title, text)


def warning(parent: Optional[QWidget], text: str, title: str = "Aviso") -> None:
    QMessageBox.warning(parent, title, text)
