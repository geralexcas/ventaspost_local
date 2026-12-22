"""Shared pytest fixtures for the PySide6 frontend tests.

The ``QT_QPA_PLATFORM`` environment variable is set before any Qt object is
created so the suite runs headless (locally and in CI).
"""

from __future__ import annotations

import os
from types import SimpleNamespace
from typing import Any, Dict, List, Optional

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from frontend.api.auth_service import AuthService
from frontend.api.purchases_service import FeatureUnavailableError
from frontend.api.session import Session


ARTICLE_A = {
    "id": 1,
    "code": "ART-001",
    "barcode": "1234567890128",
    "name": "Café molido 500 g",
    "category": "Abarrotes",
    "cost": "8.50",
    "price": "12.00",
    "stock": "10.000",
    "minimum_stock": "3.000",
    "unit_of_measure": "unidad",
    "taxable": True,
    "active": True,
    "serial_tracked": False,
}

ARTICLE_SERIAL = {
    "id": 2,
    "code": "ART-002",
    "barcode": "2345678901234",
    "name": "Taladro inalámbrico",
    "category": "Herramientas",
    "cost": "100.00",
    "price": "150.00",
    "stock": "2.000",
    "minimum_stock": "1.000",
    "unit_of_measure": "unidad",
    "taxable": True,
    "active": True,
    "serial_tracked": True,
}

SALE = {
    "id": 10,
    "number": "REC-000010",
    "status": "emitido",
    "customer_id": 5,
    "user_id": 1,
    "date": "2026-12-02T10:00:00",
    "subtotal_gross": "24.00",
    "discount": "0.00",
    "taxable_base": "20.17",
    "exempt_subtotal": "0.00",
    "tax": "3.83",
    "total": "24.00",
    "lines": [
        {
            "article_id": 1,
            "quantity": "2",
            "unit_price": "12.00",
            "taxable": True,
            "tax_rate": "0.19",
            "gross_amount": "24.00",
            "discount_share": "0.00",
            "tax": "3.83",
            "line_total": "24.00",
        }
    ],
    "payments": [{"type": "efectivo", "amount": "24.00"}],
}


class FakeAuthService:
    def __init__(self, session: Session, login_result: Optional[dict] = None, login_error: Optional[str] = None):
        self.session = session
        self.login_result = login_result or {
            "token": "token-test",
            "usuario": session.user or {"id": 1, "correo": "admin@test.com", "rol": "admin"},
        }
        self.login_error = login_error
        self.login_calls: List[tuple] = []
        self.logout_calls = 0
        self.users: List[Dict[str, Any]] = [
            {"id": 1, "correo": "admin@test.com", "rol": "admin", "activo": True},
            {"id": 2, "correo": "vendedor@test.com", "rol": "vendedor", "activo": True},
        ]
        self.created_users: List[dict] = []
        self.updated_users: List[dict] = []
        self.deleted_users: List[int] = []

    def validate_credentials(self, email: str, password: str) -> str:
        return AuthService.validate_credentials(email, password)

    def login(self, email: str, password: str) -> dict:
        self.login_calls.append((email, password))
        if self.login_error:
            raise ValueError(self.login_error)
        token = self.login_result.get("token", "")
        user = self.login_result.get("usuario", {})
        self.session.update(token, user)
        return self.login_result

    def logout(self) -> None:
        self.logout_calls += 1
        self.session.clear()

    def list_users(self) -> List[Dict[str, Any]]:
        return list(self.users)

    def create_user(self, email: str, password: str, role: str) -> dict:
        record = {"id": 99, "correo": email, "rol": role, "activo": True}
        self.created_users.append({"email": email, "password": password, "role": role})
        self.users.append(record)
        return record

    def update_user(self, user_id: int, email: str, role: str, active: bool) -> dict:
        self.updated_users.append(
            {"user_id": user_id, "email": email, "role": role, "active": active}
        )
        for user in self.users:
            if user["id"] == user_id:
                user.update({"correo": email, "rol": role, "activo": active})
                return dict(user)
        return {"id": user_id, "correo": email, "rol": role, "activo": active}

    def delete_user(self, user_id: int) -> dict:
        self.deleted_users.append(user_id)
        return {"mensaje": "ok"}


class FakeInventoryService:
    def __init__(self):
        self.articles = [dict(ARTICLE_A), dict(ARTICLE_SERIAL)]
        self.stats = {
            "total_articles": 2,
            "total_active": 2,
            "total_inactive": 0,
            "inventory_value": "217.00",
            "out_of_stock_articles": 0,
            "low_stock_articles": 1,
            "top_category": {"category": "Abarrotes", "quantity": 1},
        }
        self.alerts = {
            "alerts": [
                {
                    "id": 2,
                    "code": "ART-002",
                    "name": "Taladro inalámbrico",
                    "stock": "1.000",
                    "minimum_stock": "1.000",
                    "unit_of_measure": "unidad",
                }
            ],
            "total": 1,
        }
        self.calls: Dict[str, list] = {
            "create": [],
            "update": [],
            "delete": [],
            "adjust": [],
            "taxable": [],
        }

    def list_articles(self, **filters: Any) -> dict:
        rows = list(self.articles)
        name = filters.get("name")
        category = filters.get("category")
        active = filters.get("active")
        if name:
            rows = [row for row in rows if name.lower() in row["name"].lower()]
        if category:
            rows = [row for row in rows if row.get("category") == category]
        if active is not None:
            rows = [row for row in rows if row.get("active") == active]
        return {"articles": rows, "total": len(rows)}

    def find_by_barcode(self, barcode: str) -> Optional[dict]:
        return next((row for row in self.articles if row.get("barcode") == barcode), None)

    def search_articles(self, term: str) -> List[dict]:
        if term.isdigit() and len(term) == 13:
            article = self.find_by_barcode(term)
            return [article] if article else []
        return [row for row in self.articles if term.lower() in row["name"].lower()]

    def suggest_articles(self, term: str) -> List[dict]:
        prefix = (term or "").strip().lower()
        return [
            row
            for row in self.articles
            if row.get("active", True) and row["name"].lower().startswith(prefix)
        ]

    def generate_barcode(self) -> str:
        return "1234567890128"

    def get_article(self, article_id: int) -> dict:
        return next(row for row in self.articles if row["id"] == article_id)

    def create_article(self, payload: dict) -> dict:
        self.calls["create"].append(payload)
        article = dict(ARTICLE_A)
        article.update(payload)
        article["id"] = 100 + len(self.calls["create"])
        self.articles.append(article)
        return article

    def update_article(self, article_id: int, payload: dict) -> dict:
        self.calls["update"].append((article_id, payload))
        article = self.get_article(article_id)
        article.update(payload)
        return article

    def delete_article(self, article_id: int, force: bool = False) -> dict:
        self.calls["delete"].append(article_id)
        return {"mensaje": "ok"}

    def adjust_inventory(self, article_id: int, purchase_cost: str, quantity: str, reference=None) -> dict:
        self.calls["adjust"].append(
            {
                "article_id": article_id,
                "purchase_cost": purchase_cost,
                "quantity": quantity,
                "reference": reference,
            }
        )
        return {
            "article_id": article_id,
            "previous_cost": "8.50",
            "previous_stock": "10.000",
            "new_cost": "9.00",
            "new_stock": "15.000",
            "total_cost": "135.00",
        }

    def set_taxable(self, article_id: int, taxable: bool) -> dict:
        self.calls["taxable"].append((article_id, taxable))
        article = self.get_article(article_id)
        article["taxable"] = taxable
        return article

    def available_serials(self, article_id: int) -> List[dict]:
        return [{"id": 1, "serial": "SER-001", "status": "in_stock"}]

    def statistics(self) -> dict:
        return dict(self.stats)

    def stock_alerts(self, category=None, page=1, per_page=100) -> dict:
        return dict(self.alerts)

    def all_movements(self, **filters: Any) -> dict:
        return {
            "movements": [
                {
                    "id": 1,
                    "article_id": 1,
                    "type": "entrada",
                    "quantity": "5.000",
                    "unit_cost": "8.50",
                    "previous_stock": "5.000",
                    "new_stock": "10.000",
                    "user_id": 1,
                    "date": "2026-12-01T12:00:00",
                    "reference": "Factura 001",
                }
            ],
            "total": 1,
            "page": 1,
            "per_page": 50,
            "total_pages": 1,
        }

    def article_movements(self, article_id: int, page=1, per_page=50) -> dict:
        return self.all_movements()


class FakePartnersService:
    def __init__(self):
        self.suppliers = [
            {
                "id": 1,
                "nombre": "Distribuidora Central",
                "contacto": "Ana",
                "telefono": "555-0101",
                "email": "ana@central.com",
                "direccion": "Calle 1",
                "condiciones_pago": "30 días",
                "nit": "900123456",
                "cuenta_bancaria": "CO-123",
                "activo": True,
            }
        ]
        self.customers = [
            {"id": 5, "nombre": "María Pérez", "contacto": "María", "telefono": "555-0202", "email": "maria@mail.com", "direccion": "Calle 2", "limite_credito": 500.0, "activo": True},
            {"id": 6, "nombre": "Cliente Contado", "contacto": None, "telefono": None, "email": None, "direccion": None, "limite_credito": 0.0, "activo": True},
        ]
        self.created: List[dict] = []
        self.updated: List[tuple] = []
        self.deleted: List[tuple] = []

    def list_suppliers(self, active=None, name=None, nit=None) -> List[dict]:
        rows = list(self.suppliers)
        if active is not None:
            rows = [row for row in rows if row.get("activo") == active]
        if name:
            rows = [row for row in rows if name.lower() in row["nombre"].lower()]
        return rows

    def create_supplier(self, payload: dict) -> dict:
        self.created.append(("supplier", payload))
        return {"id": 20, **payload, "activo": True}

    def update_supplier(self, supplier_id: int, payload: dict) -> dict:
        self.updated.append(("supplier", supplier_id, payload))
        return {"id": supplier_id, **payload}

    def delete_supplier(self, supplier_id: int) -> dict:
        self.deleted.append(("supplier", supplier_id))
        return {"mensaje": "ok"}

    def list_customers(self, active=None, name=None) -> List[dict]:
        rows = list(self.customers)
        if active is not None:
            rows = [row for row in rows if row.get("activo") == active]
        if name:
            rows = [row for row in rows if name.lower() in row["nombre"].lower()]
        return rows

    def create_customer(self, payload: dict) -> dict:
        self.created.append(("customer", payload))
        return {"id": 30, **payload, "activo": True}

    def update_customer(self, customer_id: int, payload: dict) -> dict:
        self.updated.append(("customer", customer_id, payload))
        return {"id": customer_id, **payload}

    def delete_customer(self, customer_id: int) -> dict:
        self.deleted.append(("customer", customer_id))
        return {"mensaje": "ok"}


class FakeSalesService:
    def cash_status(self):
        return "open"

    def __init__(self):
        self.created: List[dict] = []
        self.cancelled: List[int] = []
        self.payments: List[dict] = []
        self.sales = [dict(SALE)]
        self.balance = {
            "customer_id": 5,
            "balance": "24.00",
            "receipts": [{"receipt_id": 10, "number": "REC-000010", "credit": "24.00", "pending": "24.00"}],
        }

    def create_sale(self, customer_id: int, lines: list, discount: str = "0.00", payments=None) -> dict:
        payload = {
            "customer_id": customer_id,
            "lines": lines,
            "discount": discount,
            "payments": payments or [],
        }
        self.created.append(payload)
        return dict(SALE)

    def list_sales(self, customer_id=None, status=None, date_from=None, date_to=None) -> List[dict]:
        rows = list(self.sales)
        if customer_id is not None:
            rows = [row for row in rows if row.get("customer_id") == customer_id]
        if status:
            rows = [row for row in rows if row.get("status") == status]
        return rows

    def get_sale(self, sale_id: int) -> dict:
        return next((row for row in self.sales if row["id"] == sale_id), dict(SALE))

    def cancel_sale(self, sale_id: int) -> dict:
        self.cancelled.append(sale_id)
        return {**SALE, "status": "anulado"}

    def customer_balance(self, customer_id: int) -> dict:
        return dict(self.balance)

    def register_payment(self, customer_id: int, amount: str, method: str) -> dict:
        self.payments.append({"customer_id": customer_id, "amount": amount, "method": method})
        return {"id": 1, "customer_id": customer_id, "amount": amount, "method": method}

    def tax_rate(self) -> str:
        return "0.19"


class FakePurchasesService:
    def __init__(self):
        self.received: List[dict] = []

    @staticmethod
    def ocr_available() -> bool:
        return False

    def extract_invoice(self, file_path: str):
        raise FeatureUnavailableError(
            "La captura automática de facturas (OCR + Ollama) aún no está disponible en el backend."
        )

    def receive_stock(self, article_id: int, purchase_cost: str, quantity: str, reference=None) -> dict:
        self.received.append(
            {
                "article_id": article_id,
                "purchase_cost": purchase_cost,
                "quantity": quantity,
                "reference": reference,
            }
        )
        return {
            "article_id": article_id,
            "new_cost": "9.00",
            "new_stock": "15.000",
            "total_cost": "135.00",
        }

    def recent_entries(self, page=1, per_page=50) -> dict:
        return FakeInventoryService().all_movements()


@pytest.fixture
def session_admin() -> Session:
    return Session(token="token-test", user={"id": 1, "correo": "admin@test.com", "rol": "admin", "activo": True})


@pytest.fixture
def session_seller() -> Session:
    return Session(token="token-test", user={"id": 2, "correo": "vendedor@test.com", "rol": "vendedor", "activo": True})


@pytest.fixture
def fake_auth(session_admin) -> FakeAuthService:
    return FakeAuthService(session_admin)


@pytest.fixture
def fake_inventory() -> FakeInventoryService:
    return FakeInventoryService()


@pytest.fixture
def fake_partners() -> FakePartnersService:
    return FakePartnersService()


@pytest.fixture
def fake_sales() -> FakeSalesService:
    return FakeSalesService()


@pytest.fixture
def fake_purchases() -> FakePurchasesService:
    return FakePurchasesService()


@pytest.fixture
def app_context(session_admin, fake_auth, fake_inventory, fake_partners, fake_sales, fake_purchases):
    return SimpleNamespace(
        session=session_admin,
        auth=fake_auth,
        inventory=fake_inventory,
        partners=fake_partners,
        sales=fake_sales,
        purchases=fake_purchases,
        client=fake_auth,
    )
