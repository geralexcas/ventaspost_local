"""
Tests de la ausencia de siembra automática del administrador.
Spec 004: RF-018 | Spec 001: RF-005
"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import backend.app.db as db_module
from backend.app.models import User


@pytest.fixture
def bd_temporal(tmp_path, monkeypatch):
    ruta = tmp_path / "inventario.sqlite"
    engine = create_engine(f"sqlite:///{ruta}", connect_args={"check_same_thread": False})
    monkeypatch.setattr(db_module, "DB_PATH", str(ruta))
    monkeypatch.setattr(db_module, "engine", engine)
    monkeypatch.setattr(
        db_module, "SessionLocal",
        sessionmaker(autocommit=False, autoflush=False, bind=engine)
    )
    yield engine
    engine.dispose()


def test_inicializar_bd_no_crea_usuario_admin(bd_temporal, monkeypatch):
    monkeypatch.setenv("ADMIN_CORREO", "admin@test.com")
    monkeypatch.setenv("ADMIN_CLAVE", "admin123")

    db_module.inicializar_bd()

    db = sessionmaker(bind=bd_temporal)()
    try:
        assert db.query(User).count() == 0
    finally:
        db.close()
