"""Regression tests for the application lifespan and test session boundaries."""

from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

from backend.app import main
from backend.app.models import CompanySetting


@pytest.mark.parametrize("testing", [True, False])
def test_database_startup(monkeypatch, testing):
    initialize = Mock()
    monkeypatch.setattr(main, "inicializar_bd", initialize)
    if not testing:
        monkeypatch.delenv("TESTING")
    with TestClient(main.app) as client:
        assert initialize.call_count == (0 if testing else 1)
        assert client.get("/api/v1/health").json()["status"] == "ok"
    assert initialize.call_count == (0 if testing else 1)


def test_rollback_preserves_committed_data(test_db):
    key = "test_committed_setting"
    test_db.add(CompanySetting(clave=key, valor="original"))
    test_db.commit()
    test_db.add(CompanySetting(clave=key, valor="duplicate"))
    with pytest.raises(IntegrityError):
        test_db.flush()
    test_db.rollback()
    assert test_db.get(CompanySetting, key).valor == "original"
