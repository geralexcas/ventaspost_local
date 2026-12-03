"""VentasPOS desktop entry point (PySide6)."""

from __future__ import annotations

import sys
from pathlib import Path

# Allow ``python frontend/main.py`` as well as ``python -m frontend.main``.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtGui import QFont  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from frontend.config import APP_NAME, STYLESHEET_PATH  # noqa: E402
from frontend.ui.views.main_window import MainWindow  # noqa: E402


def load_stylesheet() -> str:
    try:
        return STYLESHEET_PATH.read_text(encoding="utf-8")
    except OSError:
        return ""


def create_application(argv=None) -> QApplication:
    app = QApplication.instance() or QApplication(argv or sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("VentasPOS")
    app.setStyle("Fusion")
    app.setFont(QFont("Noto Sans", 10))
    stylesheet = load_stylesheet()
    if stylesheet:
        app.setStyleSheet(stylesheet)
    return app


def main() -> int:
    app = create_application()
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
