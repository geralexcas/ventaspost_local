"""Application context: wires the HTTP client, session and domain services."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from frontend.api.auth_service import AuthService
from frontend.api.client import ApiClient
from frontend.api.inventory_service import InventoryService
from frontend.api.partners_service import PartnersService
from frontend.api.purchases_service import PurchasesService
from frontend.api.sales_service import SalesService
from frontend.api.session import Session


@dataclass
class AppContext:
    client: ApiClient
    session: Session = field(default_factory=Session)
    auth: AuthService = field(init=False)
    inventory: InventoryService = field(init=False)
    partners: PartnersService = field(init=False)
    purchases: PurchasesService = field(init=False)
    sales: SalesService = field(init=False)

    def __post_init__(self) -> None:
        self.auth = AuthService(self.client, self.session)
        self.inventory = InventoryService(self.client)
        self.partners = PartnersService(self.client)
        self.purchases = PurchasesService(self.client, self.inventory)
        self.sales = SalesService(self.client)

    @classmethod
    def build(cls, base_url: Optional[str] = None) -> "AppContext":
        return cls(client=ApiClient(base_url=base_url))

    def reset_after_logout(self) -> None:
        self.auth.logout()
