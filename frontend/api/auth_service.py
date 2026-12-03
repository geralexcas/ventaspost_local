"""Authentication service: login, logout and role checks."""

from __future__ import annotations

import re
from typing import Any, Dict

from frontend.api.client import ApiClient
from frontend.api.session import Session


EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 16


class AuthService:
    def __init__(self, client: ApiClient, session: Session):
        self.client = client
        self.session = session

    @staticmethod
    def validate_credentials(email: str, password: str) -> str:
        """Return a user-facing validation message, or an empty string."""
        if not email or not password:
            return "Por favor, complete todos los campos"
        if not EMAIL_RE.match(email):
            return "Correo electrónico inválido"
        if len(password) < MIN_PASSWORD_LENGTH:
            return "La contraseña debe tener al menos 8 caracteres"
        return ""

    @staticmethod
    def validate_email(email: str) -> str:
        if not email:
            return "El correo electrónico es obligatorio"
        if not EMAIL_RE.match(email):
            return "Correo electrónico inválido"
        return ""

    @staticmethod
    def validate_new_password(password: str) -> str:
        """Mirror the backend password policy used when creating users."""
        if len(password) < MIN_PASSWORD_LENGTH or len(password) > MAX_PASSWORD_LENGTH:
            return "La contraseña debe tener entre 8 y 16 caracteres"
        if " " in password:
            return "La contraseña no puede contener espacios"
        if not any(char.isupper() for char in password):
            return "La contraseña debe incluir al menos una mayúscula"
        if not any(char.isdigit() for char in password):
            return "La contraseña debe incluir al menos un número"
        if not any(not char.isalnum() for char in password):
            return "La contraseña debe incluir al menos un carácter especial"
        return ""

    def login(self, email: str, password: str) -> Dict[str, Any]:
        message = self.validate_credentials(email, password)
        if message:
            raise ValueError(message)

        payload = self.client.login(email.strip(), password)
        token = payload.get("token") or ""
        user = payload.get("usuario") or {}
        if not token or not user:
            raise ValueError("Respuesta de autenticación inválida")
        self.session.update(token, user)
        self.client.set_token(token)
        return payload

    def logout(self) -> None:
        try:
            if self.session.token:
                self.client.logout()
        except Exception:
            # Logout must always clear the local session.
            pass
        finally:
            self.client.set_token("")
            self.session.clear()

    def refresh_current_user(self) -> Dict[str, Any]:
        user = self.client.me()
        if not user:
            raise ValueError("Sesión inválida o expirada")
        self.session.user = dict(user)
        return user

    @property
    def is_admin(self) -> bool:
        return self.session.is_admin

    @property
    def is_seller(self) -> bool:
        return self.session.is_seller

    # ------------------------------------------------------------ user admin
    def list_users(self):
        return self.client.list_users()

    def create_user(self, email: str, password: str, role: str):
        return self.client.create_user(email, password, role)

    def update_user(self, user_id: int, email: str, role: str, active: bool):
        return self.client.update_user(user_id, email, role, active)

    def delete_user(self, user_id: int):
        return self.client.delete_user(user_id)
