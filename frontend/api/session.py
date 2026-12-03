"""In-memory session state for the desktop client."""

from dataclasses import dataclass, field
from typing import Any, Dict


@dataclass
class Session:
    """Authenticated user session. Tokens are never persisted to disk."""

    token: str = ""
    user: Dict[str, Any] = field(default_factory=dict)

    @property
    def is_authenticated(self) -> bool:
        return bool(self.token and self.user)

    @property
    def role(self) -> str:
        return str(self.user.get("rol") or self.user.get("role") or "")

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def is_seller(self) -> bool:
        return self.role == "vendedor"

    @property
    def user_id(self) -> int:
        try:
            return int(self.user.get("id") or 0)
        except (TypeError, ValueError):
            return 0

    @property
    def email(self) -> str:
        return str(self.user.get("correo") or self.user.get("email") or "")

    @property
    def display_name(self) -> str:
        return self.email or "Usuario"

    def update(self, token: str, user: Dict[str, Any]) -> None:
        self.token = token or ""
        self.user = dict(user or {})

    def clear(self) -> None:
        self.token = ""
        self.user = {}
