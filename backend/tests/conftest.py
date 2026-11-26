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
from sqlalchemy.orm import sessionmaker, Session
from backend.app.db import Base, get_db
from backend.app.main import app

# Usar BD en memoria para tests
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function", autouse=True)
def set_testing_env():
    """Establece variable de entorno para desactivar siembra automática."""
    os.environ["TESTING"] = "True"
    yield
    if "TESTING" in os.environ:
        del os.environ["TESTING"]


@pytest.fixture(scope="function")
def test_db():
    """Crea una base de datos en memoria para cada test."""
    # Crear tablas
    Base.metadata.create_all(bind=engine)
    
    # Usar un contexto de prueba
    connection = engine.connect()
    transaction = connection.begin()
    
    # Crear una sesión
    session = TestingSessionLocal(bind=connection)
    
    yield session
    
    # Rollback y cleanup
    session.close()
    transaction.rollback()
    connection.close()
    
    # Borrar todas las tablas después de cada test
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(test_db):
    """Cliente de prueba para la API."""
    # Override get_db para usar la misma sesión de test_db
    def override_get_db():
        try:
            yield test_db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as c:
        yield c

    # Limpiar overrides
    app.dependency_overrides.clear()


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
