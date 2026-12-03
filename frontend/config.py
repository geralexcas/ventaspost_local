"""Runtime configuration for the VentasPOS desktop frontend."""

import os
from pathlib import Path

APP_NAME = "VentasPOS"
APP_VERSION = "1.0.0"

API_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8001").rstrip("/")
API_TIMEOUT = float(os.getenv("API_TIMEOUT", "30"))

UI_DIR = Path(__file__).resolve().parent / "ui"
STYLES_DIR = UI_DIR / "styles"
ASSETS_DIR = UI_DIR / "assets"
STYLESHEET_PATH = STYLES_DIR / "main.qss"

DEFAULT_PAGE_SIZE = 50
