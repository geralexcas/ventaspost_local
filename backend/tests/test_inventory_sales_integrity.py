"""Regression tests for spec 010."""
from decimal import Decimal
import pytest
from fastapi import HTTPException
import backend.tests.test_fase5_inventario_seriales as helpers
from backend.app.services.inventory import InventoryService
from backend.app.services.sales import calcular_totales


@pytest.fixture
def sale():
    engine = helpers.create_engine("sqlite://")
    helpers.Base.metadata.create_all(engine)
    with helpers.sessionmaker(bind=engine)() as db:
        user = helpers._preparar_usuario(db)
        customer = helpers._cliente(db, "Test")
        yield db, customer, user
    engine.dispose()


def test_fractional_stock(sale):
    db, customer, user = sale
    item = helpers._articulo(db, "A", stock="0.300")
    db.commit()
    for quantity, amount in [("0.100", "1.19"), ("0.200", "2.38")]:
        helpers._emitir(db, customer, user, [helpers._linea(item, quantity)],
                        pagos=[dict(tipo="efectivo", amount=amount)])
    assert helpers._stock(db, item) == 0
    for quantity, code in [("0.001", 409), ("0.0001", 422)]:
        with pytest.raises(HTTPException) as error:
            helpers._emitir(db, customer, user, [helpers._linea(item, quantity)],
                            pagos=[dict(tipo="efectivo", amount="0.01")])
        assert error.value.status_code == code


def test_serial_unique_across_lines(sale):
    db, customer, user = sale
    item = helpers._articulo(db, "B", stock="2", rastreable=True)
    helpers._seriales(db, item, ["A", "B"])
    db.commit()
    lines = [helpers._linea(item, seriales=["A"]) for _ in range(2)]
    with pytest.raises(HTTPException) as error:
        helpers._emitir(db, customer, user, lines,
                        pagos=[dict(tipo="efectivo", amount="23.80")])
    assert error.value.status_code in (409, 422)
    assert helpers._stock(db, item) == 2


def test_tracked_receipt_requires_serials(sale):
    db, _, user = sale
    item = helpers._articulo(db, "C", stock="0", rastreable=True)
    db.commit()
    with pytest.raises(HTTPException) as error:
        InventoryService.ajustar_inventario(
            db, item.id, dict(purchase_cost="3", quantity="2"), user.id)
    assert error.value.status_code in (409, 422)
    assert helpers._stock(db, item) == 0


def test_nonnegative_discount():
    lines = [dict(importe_bruto=Decimal("1"), taxable=True) for _ in range(4)]
    result = calcular_totales(lines, "0.02", "0.19")
    parts = [line["parte_descuento"] for line in result["lineas"]]
    assert sum(parts) == Decimal("0.02")
    assert parts == [Decimal("0.01"), Decimal("0.01"), Decimal("0"), Decimal("0")]


def test_tracked_reception_is_atomic(sale):
    db, _, user = sale
    item = helpers._articulo(db, "D", stock="0", rastreable=True)
    db.commit()
    request = dict(purchase_cost="3", quantity="2", serials=["A", "B"])
    InventoryService.ajustar_inventario(db, item.id, request, user.id)
    with pytest.raises(HTTPException) as error:
        InventoryService.ajustar_inventario(db, item.id, dict(request, serials=["C", "A"]), user.id)
    assert error.value.status_code == 409
    assert helpers._stock(db, item) == 2
    assert db.query(helpers.SerialNumber).count() == 2
    assert db.query(helpers.InventoryMovement).count() == 1


def test_serial_adjustment_http_contract(client, headers_admin):
    article = client.post("/api/v1/articles", headers=headers_admin, json={
        "code": "TRACK-010", "name": "Monitor", "unit_of_measure": "unidad",
        "cost": "0", "price": "25.00", "active": True, "serial_tracked": True,
        "purchase_quantity": "1", "purchase_cost": "3", "serial_numbers": ["M1"],
    })
    assert article.status_code == 201, article.text
    assert article.json()["serial_tracked"] is True
    path = f"/api/v1/articles/{article.json()['id']}/adjust-inventory"
    payload = {"purchase_cost": "6", "quantity": "2"}
    for serials, expected in [([], 422), (["M2", " M2 "], 422), (["M1", "M2"], 409)]:
        response = client.post(path, headers=headers_admin, json=dict(payload, serials=serials))
        assert response.status_code == expected, response.text
    response = client.post(path, headers=headers_admin, json=dict(payload, serials=["M2", "M3"]))
    assert response.status_code == 200, response.text
    assert response.json()["new_stock"] == "3.000"
    assert response.json()["new_cost"] == "5.00"


def test_discount_cannot_exceed_last_line():
    lines = [dict(importe_bruto=Decimal("1"), taxable=True) for _ in range(3)]
    lines.append(dict(importe_bruto=Decimal("0"), taxable=False))
    result = calcular_totales(lines, "0.01", "0.19")
    assert result["subtotal_exento"] == 0
    assert result["base_gravada"] == Decimal("2.99")
    assert result["lineas"][-1]["importe_neto"] == 0


def test_serial_lost_before_confirmation_rolls_back(sale, monkeypatch):
    db, customer, user = sale
    item = helpers._articulo(db, "E", stock="2", rastreable=True)
    helpers._seriales(db, item, ["A", "B"])
    db.commit()
    original = InventoryService.registrar_salida

    def simulate_conflict(*args, **kwargs):
        original(*args, **kwargs)
        db.query(helpers.SerialNumber).filter_by(serial="A").update(
            {"status": "sold"}, synchronize_session=False
        )

    monkeypatch.setattr(InventoryService, "registrar_salida", simulate_conflict)
    with pytest.raises(HTTPException) as error:
        helpers._emitir(db, customer, user, [helpers._linea(item, seriales=["A"])],
                        pagos=[dict(tipo="efectivo", amount="11.90")])
    assert error.value.status_code == 409
    assert helpers._stock(db, item) == 2
    assert db.query(helpers.SalesReceipt).count() == 0
    assert db.query(helpers.SalesReceiptPayment).count() == 0
    assert db.query(helpers.InventoryMovement).count() == 0
