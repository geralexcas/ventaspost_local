"""Purchases facade.

The original Flet application never had a purchases module. The current
backend exposes stock reception through the inventory adjustment endpoint
(``adjust-inventory``) and does not expose OCR/Ollama endpoints yet, so the
invoice capture flow is intentionally reported as unavailable.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from frontend.api.client import ApiClient
from frontend.api.inventory_service import InventoryService


class FeatureUnavailableError(RuntimeError):
    """Raised when a feature has no backend support yet."""


class PurchasesService:
    def __init__(self, client: ApiClient, inventory: InventoryService):
        self.client = client
        self.inventory = inventory

    @staticmethod
    def ocr_available() -> bool:
        """Invoice capture requires backend OCR/Ollama endpoints (not present yet)."""
        return False

    def extract_invoice(self, file_path: str) -> Dict[str, Any]:
        raise FeatureUnavailableError(
            "La captura automática de facturas (OCR + Ollama) aún no está "
            "disponible en el backend."
        )

    def receive_stock(
        self,
        article_id: int,
        purchase_cost: str,
        quantity: str,
        reference: Optional[str] = "Recepción manual de compra",
        serials: Optional[list[str]] = None,
    ) -> Dict[str, Any]:
        """Register a manual stock reception using weighted-average costing."""
        return self.inventory.adjust_inventory(
            article_id, purchase_cost=purchase_cost, quantity=quantity, reference=reference,
            serials=serials,
        )

    def recent_entries(self, page: int = 1, per_page: int = 50) -> Dict[str, Any]:
        return self.inventory.all_movements(type="entrada", page=page, per_page=per_page)
