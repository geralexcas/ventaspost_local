"""Inventory and article operations exposed to the UI."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from frontend.api.client import ApiClient


class InventoryService:
    def __init__(self, client: ApiClient):
        self.client = client

    # -------------------------------------------------------------- articles
    def list_articles(self, **filters: Any) -> Dict[str, Any]:
        return self.client.list_articles(**filters)

    def get_article(self, article_id: int) -> Dict[str, Any]:
        return self.client.get_article(article_id)

    def create_article(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self.client.create_article(payload)

    def update_article(self, article_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self.client.update_article(article_id, payload)

    def delete_article(self, article_id: int, force: bool = False) -> Dict[str, Any]:
        return self.client.delete_article(article_id, force=force)

    def search_articles(self, term: str) -> List[Dict[str, Any]]:
        """Search by EAN-13 barcode or by partial name.

        Returns a list so callers can handle both cases uniformly.
        """
        term = (term or "").strip()
        if not term:
            return []
        if term.isdigit() and len(term) == 13:
            article = self.client.search_by_barcode(term)
            return [article] if article else []
        data = self.client.list_articles(name=term, per_page=50)
        return data.get("articles", [])

    def suggest_articles(self, term: str) -> List[Dict[str, Any]]:
        """Return active articles whose name starts with ``term`` (autocomplete)."""
        term = (term or "").strip()
        if not term:
            return []
        data = self.client.list_articles(name_prefix=term, active=True, per_page=50)
        return data.get("articles", [])

    def find_by_barcode(self, barcode: str) -> Optional[Dict[str, Any]]:
        barcode = (barcode or "").strip()
        if not barcode:
            return None
        try:
            return self.client.search_by_barcode(barcode)
        except Exception:
            return None

    def generate_barcode(self) -> str:
        data = self.client.generate_barcode()
        return str(data.get("barcode", ""))

    def set_taxable(self, article_id: int, taxable: bool) -> Dict[str, Any]:
        return self.client.set_taxable(article_id, taxable)

    # ------------------------------------------------------------- inventory
    def adjust_inventory(
        self,
        article_id: int,
        purchase_cost: str,
        quantity: str,
        reference: Optional[str] = None,
        serials: Optional[list[str]] = None,
    ) -> Dict[str, Any]:
        return self.client.adjust_inventory(article_id, purchase_cost, quantity, reference, serials=serials)

    def article_movements(self, article_id: int, page: int = 1, per_page: int = 50) -> Dict[str, Any]:
        return self.client.list_article_movements(article_id, page=page, per_page=per_page)

    def all_movements(self, **filters: Any) -> Dict[str, Any]:
        return self.client.list_all_movements(**filters)

    def stock_alerts(self, category: Optional[str] = None, page: int = 1, per_page: int = 100) -> Dict[str, Any]:
        return self.client.stock_alerts(category=category, page=page, per_page=per_page)

    def statistics(self) -> Dict[str, Any]:
        return self.client.statistics()

    # --------------------------------------------------------------- serials
    def available_serials(self, article_id: int) -> List[Dict[str, Any]]:
        serials = self.client.list_serials(article_id, status="in_stock")
        return [s for s in serials if str(s.get("status", "in_stock")) == "in_stock"]

    def add_serials(self, article_id: int, serials: List[str]) -> Dict[str, Any]:
        return self.client.add_serials(article_id, serials)

    def remove_serial(self, serial_id: int) -> Dict[str, Any]:
        return self.client.remove_serial(serial_id)
