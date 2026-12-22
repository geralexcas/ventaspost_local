"""Sales, receipts, customer balances and tax-rate operations."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from frontend.api.client import ApiClient


class SalesService:
    def __init__(self, client: ApiClient):
        self.client = client

    def cash_status(self) -> str:
        return self.client.get("/api/v1/cash/status")["phase"]

    def create_sale(
        self,
        customer_id: int,
        lines: List[Dict[str, Any]],
        discount: str = "0.00",
        payments: Optional[List[Dict[str, str]]] = None,
    ) -> Dict[str, Any]:
        payload = {
            "customer_id": customer_id,
            "lines": lines,
            "discount": discount or "0.00",
            "payments": payments or [],
        }
        return self.client.create_sale(payload)

    def list_sales(
        self,
        customer_id: Optional[int] = None,
        status: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        return self.client.list_sales(
            customer_id=customer_id,
            status=status,
            date_from=date_from,
            date_to=date_to,
        )

    def get_sale(self, sale_id: int) -> Dict[str, Any]:
        return self.client.get_sale(sale_id)

    def cancel_sale(self, sale_id: int) -> Dict[str, Any]:
        return self.client.cancel_sale(sale_id)

    def register_payment(self, customer_id: int, amount: str, method: str) -> Dict[str, Any]:
        return self.client.register_payment(customer_id, amount, method)

    def customer_balance(self, customer_id: int) -> Dict[str, Any]:
        return self.client.customer_balance(customer_id)

    def tax_rate(self) -> str:
        data = self.client.get_tax_rate()
        return str(data.get("tasa_iva", "0"))

    def set_tax_rate(self, rate: str) -> str:
        data = self.client.set_tax_rate(rate)
        return str(data.get("tasa_iva", rate))
