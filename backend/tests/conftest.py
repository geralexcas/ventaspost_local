"""
Fixtures para tests de la Spec 001: Autenticación y Gestión de Usuarios.
"""

import pytest
import os
import atexit
import shutil
import tempfile

# Aislar la base de datos de los tests: backend.app.db lee RUTA_DATOS al importarse.
# Sin esto, los tests que importan `engine` de db.py borran la base de producción.
_RUTA_DATOS_TESTS = tempfile.mkdtemp(prefix="ventaspos_tests_")
os.environ["RUTA_DATOS"] = _RUTA_DATOS_TESTS
atexit.register(shutil.rmtree, _RUTA_DATOS_TESTS, ignore_errors=True)

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from backend.app.db import Base, get_db
from backend.app.main import app


@pytest.fixture(autouse=True)
def set_testing_env(monkeypatch):
    monkeypatch.setenv("TESTING", "True")


@pytest.fixture
def test_db():
    """Una conexión por prueba, compartida con el hilo de TestClient."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    try:
        Base.metadata.create_all(engine)
        with Session(engine, autoflush=False) as session:
            yield session
    finally:
        engine.dispose()


@pytest.fixture
def client(test_db, monkeypatch):
    """Usar la sesión aislada y restaurar las dependencias incluso si falla la prueba."""
    monkeypatch.setitem(app.dependency_overrides, get_db, lambda: test_db)
    with TestClient(app) as client:
        yield client


@pytest.fixture(scope="function")
def auth_tokens(test_db):
    """Crea roles admin/vendedor con usuarios activos y retorna tokens de sesión.

    Usada por backend/tests/unit/ y backend/tests/integration/ (Fase 8).
    """
    from backend.app.models import User, Role
    from backend.app.services.auth import AuthService

    rol_admin = Role(nombre="admin", descripcion="Administrador")
    rol_vendedor = Role(nombre="vendedor", descripcion="Vendedor")
    test_db.add_all([rol_admin, rol_vendedor])
    test_db.flush()

    admin = User(
        correo="admin_fase8@test.com",
        hash_clave=AuthService.hash_clave("admin123"),
        rol_id=rol_admin.id,
        activo=True
    )
    vendedor = User(
        correo="vendedor_fase8@test.com",
        hash_clave=AuthService.hash_clave("vendedor123"),
        rol_id=rol_vendedor.id,
        activo=True
    )
    test_db.add_all([admin, vendedor])
    test_db.commit()

    return {
        "admin_token": AuthService.generar_token(test_db, admin.id),
        "vendedor_token": AuthService.generar_token(test_db, vendedor.id),
        "admin_id": admin.id,
        "vendedor_id": vendedor.id
    }


def headers_admin(auth_tokens) -> dict:
    """Headers de autorización para peticiones como admin."""
    return {"Authorization": f"Bearer {auth_tokens['admin_token']}"}


def headers_vendedor(auth_tokens) -> dict:
    """Headers de autorización para peticiones como vendedor."""
    return {"Authorization": f"Bearer {auth_tokens['vendedor_token']}"}


@pytest.fixture(name="headers_admin")
def headers_admin_fixture(auth_tokens) -> dict:
    """Fixture de headers de admin (equivale a llamar a headers_admin)."""
    return headers_admin(auth_tokens)


@pytest.fixture(name="headers_vendedor")
def headers_vendedor_fixture(auth_tokens) -> dict:
    """Fixture de headers de vendedor (equivale a llamar a headers_vendedor)."""
    return headers_vendedor(auth_tokens)
