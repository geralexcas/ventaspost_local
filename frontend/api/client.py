"""Centralized HTTP client for the VentasPOS API.

The desktop UI never touches SQLite or backend modules: every operation goes
through this client against ``http://127.0.0.1:8001``.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import httpx

from frontend.config import API_TIMEOUT, API_URL


class ApiError(Exception):
    """Raised when the backend answers with an error status or is unreachable."""

    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


def _detail_message(payload: Any, fallback: str) -> str:
    """Extract a human readable message from a FastAPI error payload."""
    if isinstance(payload, dict):
        detail = payload.get("detail")
        if isinstance(detail, str):
            return detail
        if isinstance(detail, list):
            parts = []
            for item in detail:
                if isinstance(item, dict):
                    location = ".".join(str(p) for p in item.get("loc", []) if p != "body")
                    message = item.get("msg", "")
                    parts.append(f"{location}: {message}" if location else message)
                else:
                    parts.append(str(item))
            if parts:
                return "; ".join(parts)
    return fallback


class ApiClient:
    """Thin, thread-safe wrapper around the REST API.

    A fresh ``httpx.Client`` is used per request so calls made from Qt worker
    threads never share mutable connection state.
    """

    def __init__(self, base_url: Optional[str] = None, timeout: Optional[float] = None):
        self.base_url = (base_url or API_URL).rstrip("/")
        self.timeout = float(timeout or API_TIMEOUT)
        self.token = ""

    # ------------------------------------------------------------------ core
    def set_token(self, token: Optional[str]) -> None:
        self.token = token or ""

    def _headers(self, extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        if extra:
            headers.update(extra)
        return headers

    def _request(
        self,
        method: str,
        path: str,
        *,
        json: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        files: Optional[Dict[str, Any]] = None,
    ) -> Any:
        try:
            with httpx.Client(base_url=self.base_url, timeout=self.timeout) as client:
                response = client.request(
                    method,
                    path,
                    json=json,
                    params=params,
                    files=files,
                    headers=self._headers(),
                )
        except httpx.HTTPError as exc:
            raise ApiError(f"No se pudo conectar con el servidor: {exc}") from exc

        if response.status_code >= 400:
            try:
                payload = response.json()
            except ValueError:
                payload = None
            message = _detail_message(payload, response.text or "Error del servidor")
            raise ApiError(message, status_code=response.status_code)

        if response.status_code == 204 or not response.content:
            return {}
        try:
            return response.json()
        except ValueError:
            return {"raw": response.text}

    def get(self, path: str, **params: Any) -> Any:
        return self._request("GET", path, params=params or None)

    def post(self, path: str, payload: Optional[Dict[str, Any]] = None) -> Any:
        return self._request("POST", path, json=payload)

    def put(self, path: str, payload: Optional[Dict[str, Any]] = None) -> Any:
        return self._request("PUT", path, json=payload)

    def delete(self, path: str, **params: Any) -> Any:
        return self._request("DELETE", path, params=params or None)

    # ------------------------------------------------------------------ auth
    def login(self, email: str, password: str) -> Dict[str, Any]:
        data = self.post("/api/v1/login", {"correo": email, "clave": password})
        self.set_token(data.get("token"))
        return data

    def logout(self) -> Dict[str, Any]:
        data = self.post("/api/v1/logout")
        self.set_token("")
        return data

    def me(self) -> Dict[str, Any]:
        return self.get("/api/v1/me")

    # ----------------------------------------------------------------- users
    def list_users(self) -> List[Dict[str, Any]]:
        return self.get("/api/v1/users") or []

    def create_user(self, email: str, password: str, role: str) -> Dict[str, Any]:
        return self.post(
            "/api/v1/users",
            {"correo": email, "clave": password, "rol_nombre": role},
        )

    def update_user(
        self, user_id: int, email: str, role: str, active: bool
    ) -> Dict[str, Any]:
        return self.put(
            f"/api/v1/users/{user_id}",
            {"correo": email, "rol": role, "activo": active},
        )

    def delete_user(self, user_id: int) -> Dict[str, Any]:
        return self.delete(f"/api/v1/users/{user_id}")

    # ------------------------------------------------------------- suppliers
    def list_suppliers(
        self,
        active: Optional[bool] = None,
        name: Optional[str] = None,
        nit: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        params: Dict[str, Any] = {}
        if active is not None:
            params["activo"] = active
        if name:
            params["nombre"] = name
        if nit:
            params["nit"] = nit
        data = self.get("/api/v1/proveedores", **params)
        return (data or {}).get("proveedores", [])

    def create_supplier(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self.post("/api/v1/proveedores", payload)

    def update_supplier(self, supplier_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self.put(f"/api/v1/proveedores/{supplier_id}", payload)

    def delete_supplier(self, supplier_id: int) -> Dict[str, Any]:
        return self.delete(f"/api/v1/proveedores/{supplier_id}")

    # ------------------------------------------------------------- customers
    def list_customers(
        self, active: Optional[bool] = None, name: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        params: Dict[str, Any] = {}
        if active is not None:
            params["activo"] = active
        if name:
            params["nombre"] = name
        data = self.get("/api/v1/clientes", **params)
        return (data or {}).get("clientes", [])

    def create_customer(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self.post("/api/v1/clientes", payload)

    def update_customer(self, customer_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self.put(f"/api/v1/clientes/{customer_id}", payload)

    def delete_customer(self, customer_id: int) -> Dict[str, Any]:
        return self.delete(f"/api/v1/clientes/{customer_id}")

    # -------------------------------------------------------------- articles
    def list_articles(self, **filters: Any) -> Dict[str, Any]:
        clean = {k: v for k, v in filters.items() if v not in (None, "")}
        return self.get("/api/v1/articles", **clean) or {}

    def get_article(self, article_id: int) -> Dict[str, Any]:
        return self.get(f"/api/v1/articles/{article_id}")

    def create_article(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self.post("/api/v1/articles", payload)

    def update_article(self, article_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self.put(f"/api/v1/articles/{article_id}", payload)

    def delete_article(self, article_id: int, force: bool = False) -> Dict[str, Any]:
        return self.delete(f"/api/v1/articles/{article_id}", forzar_fisico=force)

    def adjust_inventory(
        self, article_id: int, purchase_cost: str, quantity: str, reference: Optional[str] = None,
        serials: Optional[list[str]] = None,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"purchase_cost": purchase_cost, "quantity": quantity}
        if serials:
            payload["serials"] = serials
        if reference:
            payload["reference"] = reference
        return self.post(f"/api/v1/articles/{article_id}/adjust-inventory", payload)

    def list_article_movements(
        self, article_id: int, page: int = 1, per_page: int = 50
    ) -> Dict[str, Any]:
        return self.get(
            f"/api/v1/articles/{article_id}/movements",
            page=page,
            per_page=per_page,
        ) or {}

    def list_all_movements(self, **filters: Any) -> Dict[str, Any]:
        clean = {k: v for k, v in filters.items() if v not in (None, "")}
        return self.get("/api/v1/inventory-movements", **clean) or {}

    def stock_alerts(self, category: Optional[str] = None, page: int = 1, per_page: int = 100) -> Dict[str, Any]:
        params: Dict[str, Any] = {"page": page, "per_page": per_page}
        if category:
            params["category"] = category
        return self.get("/api/v1/articles/stock-alerts", **params) or {}

    def statistics(self) -> Dict[str, Any]:
        return self.get("/api/v1/articles/statistics") or {}

    def search_by_barcode(self, barcode: str) -> Dict[str, Any]:
        return self.get(f"/api/v1/articles/search-by-barcode/{barcode}")

    def generate_barcode(self) -> Dict[str, Any]:
        return self.post("/api/v1/articles/generate-barcode")

    def set_taxable(self, article_id: int, taxable: bool) -> Dict[str, Any]:
        return self.put(f"/api/v1/articles/{article_id}/taxable", {"taxable": taxable})

    # ---------------------------------------------------------------- serials
    def list_serials(self, article_id: int, status: Optional[str] = None) -> List[Dict[str, Any]]:
        params: Dict[str, Any] = {}
        if status:
            params["status"] = status
        data = self.get(f"/api/v1/articles/{article_id}/serials", **params) or {}
        return data.get("serials", data if isinstance(data, list) else [])

    def add_serials(self, article_id: int, serials: List[str]) -> Dict[str, Any]:
        return self.post(f"/api/v1/articles/{article_id}/serials", {"serial_numbers": serials})

    def remove_serial(self, serial_id: int) -> Dict[str, Any]:
        return self.delete(f"/api/v1/serials/{serial_id}")

    # ------------------------------------------------------------------ sales
    def create_sale(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self.post("/api/v1/sales", payload)

    def list_sales(self, **filters: Any) -> List[Dict[str, Any]]:
        clean = {k: v for k, v in filters.items() if v not in (None, "")}
        data = self.get("/api/v1/sales", **clean) or {}
        return data.get("sales", [])

    def get_sale(self, sale_id: int) -> Dict[str, Any]:
        return self.get(f"/api/v1/sales/{sale_id}")

    def cancel_sale(self, sale_id: int) -> Dict[str, Any]:
        return self.post(f"/api/v1/sales/{sale_id}/cancel")

    def register_payment(self, customer_id: int, amount: str, method: str) -> Dict[str, Any]:
        return self.post(
            f"/api/v1/clientes/{customer_id}/abonos",
            {"amount": amount, "method": method},
        )

    def customer_balance(self, customer_id: int) -> Dict[str, Any]:
        return self.get(f"/api/v1/clientes/{customer_id}/saldo") or {}

    # ------------------------------------------------------------------- tax
    def get_tax_rate(self) -> Dict[str, Any]:
        return self.get("/api/v1/settings/tax-rate") or {}

    def set_tax_rate(self, rate: str) -> Dict[str, Any]:
        return self.put("/api/v1/settings/tax-rate", {"tasa_iva": rate})

    # --------------------------------------------------------------- helpers
    def health(self) -> Dict[str, Any]:
        return self.get("/api/v1/health")
