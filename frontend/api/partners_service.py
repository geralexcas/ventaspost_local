"""Suppliers and customers operations exposed to the UI."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from frontend.api.client import ApiClient


class PartnersService:
    def __init__(self, client: ApiClient):
        self.client = client

    # ------------------------------------------------------------- suppliers
    def list_suppliers(
        self,
        active: Optional[bool] = None,
        name: Optional[str] = None,
        nit: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        return self.client.list_suppliers(active=active, name=name, nit=nit)

    def create_supplier(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self.client.create_supplier(payload)

    def update_supplier(self, supplier_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self.client.update_supplier(supplier_id, payload)

    def delete_supplier(self, supplier_id: int) -> Dict[str, Any]:
        return self.client.delete_supplier(supplier_id)

    # ------------------------------------------------------------- customers
    def list_customers(
        self, active: Optional[bool] = None, name: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        return self.client.list_customers(active=active, name=name)

    def create_customer(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self.client.create_customer(payload)

    def update_customer(self, customer_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self.client.update_customer(customer_id, payload)

    def delete_customer(self, customer_id: int) -> Dict[str, Any]:
        return self.client.delete_customer(customer_id)
