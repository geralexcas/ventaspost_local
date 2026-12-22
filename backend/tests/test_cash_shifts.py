from contextlib import closing
import importlib
import sqlite3

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.app.db import Base
from backend.app.routes.cash import Closure, Settings
from backend.app.models import User

from backend.app.services import cash_shifts as ledger
from backend.app.services.customer_balance import registrar_abono
from backend.app.services.sales import anular_recibo, crear_recibo
from backend.tests.test_fase6_anulacion import _articulo, _cliente, _linea

ROOT = "/api/v1/cash"


@pytest.fixture
def test_db(tmp_path):
    # Request rollbacks must not discard committed users or earlier shift events.
    engine = create_engine(f"sqlite:///{tmp_path / 'cash.db'}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    with Session(engine, autoflush=False) as session:
        yield session
    engine.dispose()


def test_migration_is_repeatable_and_preserves_existing_shifts():
    migration = importlib.import_module("backend.app.migrations.011_cash_shifts")
    controls = importlib.import_module("backend.app.migrations.012_cash_controls")
    with closing(sqlite3.connect(":memory:")) as db:
        migration.up(db)
        db.execute("INSERT INTO cash_shifts(user_id, automatic, opening) VALUES(1,0,100)")
        migration.up(db)
        controls.up(db)
        controls.up(db)
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("INSERT INTO cash_shifts(user_id, automatic, opening) VALUES(1,0,200)")
        assert db.execute("SELECT opening FROM cash_shifts").fetchone() == (100,)


def test_mixed_sale_payment_and_void_between_shifts(test_db, auth_tokens):
    db = test_db
    user_id = auth_tokens["vendedor_id"]
    customer = _cliente(db, "Test")
    item = _articulo(db, "SHIFT", taxable=False)
    db.commit()
    ledger.configure(db, Settings(business="Demo", tolerance="0", categories=["Otros"], denominations=["10"]))
    user = db.get(User, user_id)
    admin = db.get(User, auth_tokens["admin_id"])
    with pytest.raises(HTTPException) as error:
        crear_recibo(db, customer.id, user_id, [_linea(item)])
    assert error.value.status_code == 409
    ledger.start(db, user_id, "0")
    receipt = crear_recibo(db, customer.id, user_id, [_linea(item)], pagos=[
        {"tipo": "efectivo", "amount": "50"}, {"tipo": "plastico", "amount": "20"}])
    registrar_abono(db, customer.id, "10", "efectivo", user_id)
    registrar_abono(db, customer.id, "5", "plastico", user_id)
    shift = ledger.active(db, user_id)
    assert not shift.automatic
    summary = ledger.describe(db, shift, admin)
    assert (summary["expected"], summary["plastico"], summary["credito"]) == ("60.00", "25.00", "30.00")
    ledger.confirm_count(db, user, shift.id, shift.version, {"10.00": 6})
    ledger.close(db, user, shift.id, Closure(version=shift.version, reason="Test"))
    db.commit()
    ledger.start(db, user_id, "0")
    anular_recibo(db, receipt.id, user_id)
    current = ledger.describe(db, ledger.active(db, user_id), admin)
    assert current["expected"] == "-65.00"
    assert current["plastico"] == "-20.00"
    assert current["credito"] == "-30.00"
    assert ledger.describe(db, shift, admin)["expected"] == "60.00"


def test_controls(client, headers_vendedor, headers_admin):
    def submit(path, admin=False, status=200, **data):
        r = client.post(ROOT + path, headers=headers_admin if admin else headers_vendedor, json=data)
        assert r.status_code == status, r.text
        return r.json()

    def read(path, admin=False):
        r = client.get(ROOT + path, headers=headers_admin if admin else headers_vendedor)
        assert r.status_code == 200, r.text
        return r.json()

    assert read("/current") == {}
    for value in ["-1", "0.001", "NaN", "Infinity"]:
        submit("/open", status=422, amount=value)
    config = dict(business="Demo", tolerance="2", categories=["Papel"], denominations=["1", "10"])
    submit("/settings", status=403, **config)
    submit("/settings", admin=True, **config)
    shift = submit("/open", amount="100")
    path = f"/{shift['id']}"
    assert "expected" not in shift and "expected" not in read(path)
    submit(path + "/entries", admin=True, status=409, kind="expense", reason="Test", amount="5")
    submit(path + "/entries", status=422, amount="10", kind="expense", reason=" ")
    submit(path + "/entries", status=422, amount="10", kind="expense", reason="Test", category="X")
    submit(path + "/entries", amount="50", kind="deposit", reason="Test")
    submit(path + "/entries", amount="8", kind="expense", reason="Test", category="Papel")
    state = submit(path + "/entries", amount="2", kind="withdrawal", reason="Test")
    assert read(path, True)["expected"] == "142.00"
    assert all(e["amount"] is None for e in state["entries"])
    decision = "/requests/" + str(read("/pending", True)["items"][0]["id"])
    counts = {"10.00": 13, "1.00": 5}
    submit(path + "/count", status=409, counts=counts, version=state["version"])
    submit(decision, status=403, approve=True)
    submit(decision, admin=True, approve=True)
    submit(decision, admin=True, status=409, approve=True)
    assert read(path, True)["expected"] == "140.00"
    submit(path + "/count", status=409, counts=counts, version=0)
    version = read("/current")["version"]
    for bad in ({"1.00": -1}, {"1.00": True}, {"20": 1}, {}):
        submit(path + "/count", status=422, counts=bad, version=version)
    assert submit(path + "/total", counts=counts, version=version) == {
        "counted": "135.00", "subtotals": {"10.00": "130.00", "1.00": "5.00"}}
    state = submit(path + "/count", counts=counts, version=version)
    assert state["difference"] == "-5.00"
    submit(path + "/count", status=409, counts=counts, version=state["version"])
    submit(path + "/entries", status=409, kind="deposit", amount="5", reason="Test")
    submit(path + "/close", status=422, version=state["version"])
    submit(path + "/close", status=422, version=state["version"], reserve="150", reason="Test")
    state = submit(path + "/close", version=state["version"], reserve="35", reason="Faltante")
    assert state["phase"] == "pending"
    decision = "/requests/" + str(read("/pending", True)["items"][0]["id"])
    submit(decision, admin=True, approve=False, comment="Revise")
    state = read("/current")
    assert state["phase"] == "counted" and state["counted"] == "135.00"
    submit(path + "/close", version=state["version"], reserve="35", reason="Error de cambio")
    decision = "/requests/" + str(read("/pending", True)["items"][0]["id"])
    submit(decision, admin=True, approve=True)
    assert read("/current") == {}
    delivery = read("/pending", True)["items"][0]
    assert delivery["amount"] == "100.00"
    submit("/requests/" + str(delivery["id"]), admin=True, approve=True)
    assert read("/settings")["suggested"] == "35.00"
    assert read("/history?until=2000-01-01")["items"] == []
    assert read("/history?operator=vend", True)["items"][0]["difference"] == "-5.00"
    assert len(read(path)["entries"]) == 3
    admin = submit("/open", admin=True, amount="0")
    corrected = submit(f"/{admin['id']}/entries", admin=True, amount="5", kind="correction_in",
                       previous_id=shift["id"], reason="Encontrado")
    assert corrected["expected"] == "5.00" and read(path)["expected"] == "140.00"


def test_seller_cannot_read_admin_shift(client, headers_admin, headers_vendedor):
    shift = client.post(ROOT + "/open", json={"amount": "0"}, headers=headers_admin).json()
    path = ROOT + "/" + str(shift["id"])
    assert client.get(path, headers=headers_vendedor).status_code == 404
    result = client.post(path + "/count", json={"counts": {"50": 0}, "version": 0}, headers=headers_admin)
    closure = client.post(path + "/close", json={"version": result.json()["version"]}, headers=headers_admin)
    assert closure.json()["phase"] == "closed"
    assert client.get(ROOT + "/history", headers=headers_vendedor).json()["items"] == []


def test_duplicate_open(client, headers_admin):
    for status in (200, 409):
        assert client.post(ROOT + "/open", json={"amount": "0"}, headers=headers_admin).status_code == status


def test_concurrent_approval_count_and_close(test_db, auth_tokens):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from backend.app.models import CashEntry, CashRequest
    from backend.app.routes.cash import Decision, Movement

    engine = test_db.get_bind()
    seller_id = auth_tokens["vendedor_id"]
    seller = test_db.get(User, seller_id)
    shift = ledger.start(test_db, seller_id, "100000")
    shift_id = shift.id
    ledger.manual(test_db, seller, shift_id, Movement(
        kind="withdrawal", amount="10000", reason="Recogida"))
    request_id = ledger.requests_for(test_db, shift).one().id
    test_db.commit()

    def race(command):
        ready = Barrier(2, timeout=10)

        def attempt():
            with Session(engine) as db:
                cashier = db.get(User, seller_id)
                admin = db.get(User, auth_tokens["admin_id"])
                ready.wait()
                try:
                    command(db, cashier, admin)
                    db.commit()
                    return 200
                except HTTPException as exc:
                    db.rollback()
                    return exc.status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(attempt) for _ in range(2)]
            assert sorted(job.result() for job in jobs) == [200, 409]

    race(lambda db, _, admin: ledger.decision(db, admin, request_id, Decision(approve=True)))
    assert test_db.query(CashEntry).filter_by(shift_id=shift_id).count() == 1
    count_version = ledger.active(test_db, seller_id).version
    race(lambda db, user, _: ledger.confirm_count(db, user, shift_id, count_version, {"10000": 9}))
    counted = ledger.active(test_db, seller_id)
    assert counted.counted == counted.expected == 9000000
    closure = Closure(version=counted.version)
    race(lambda db, user, _: ledger.close(db, user, shift_id, closure))
    assert ledger.active(test_db, seller_id) is None
    assert test_db.query(CashRequest).filter_by(shift_id=shift_id, kind="delivery").count() == 1
