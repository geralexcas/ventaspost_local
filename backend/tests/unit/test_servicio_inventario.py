"""
T20 — Tests unitarios del servicio de inventario (RF-012, RF-014).
backend/tests/unit/test_servicio_inventario.py
"""

import pytest
from decimal import Decimal
from datetime import datetime, timezone
from fastapi import HTTPException

from backend.app.models import Article, InventoryMovement
from backend.app.services.inventory import InventoryService


class TestServicioInventario:
    """ServicioInventario: ajuste con promedio ponderado y movimientos."""

    def test_ajuste_promedio_ponderado_ejemplo_spec(self, test_db):
        """stock=50.000 costo=12.50, entra 20.000 a 13.00 -> costo 12.64."""
        art = Article(code="INV-1", name="Coca-Cola", active=True,
                       cost=Decimal("12.50"), price=Decimal("18.00"),
                       stock=Decimal("50.000"), minimum_stock=Decimal("0.000"),
                       unit_of_measure="unidad")
        test_db.add(art)
        test_db.commit()

        res = InventoryService.ajustar_inventario(
            test_db, art.id,
            {"purchase_cost": "13.00", "quantity": "20.000"},
            user_id=1
        )

        assert res["new_cost"] == "12.64"
        assert res["new_stock"] == "70.000"
        assert res["total_cost"] == "884.80"

    def test_ajuste_stock_cero_usa_costo_compra(self, test_db):
        """Con stock 0, el nuevo costo es el costo de compra."""
        art = Article(code="INV-2", name="Papas", active=True,
                       cost=Decimal("0.00"), price=Decimal("10.00"),
                       stock=Decimal("0.000"), minimum_stock=Decimal("0.000"),
                       unit_of_measure="paquete")
        test_db.add(art)
        test_db.commit()

        res = InventoryService.ajustar_inventario(
            test_db, art.id,
            {"purchase_cost": "7.35", "quantity": "10.000"},
            user_id=1
        )

        assert res["new_cost"] == "7.35"
        assert res["new_stock"] == "10.000"

    def test_ajuste_registra_movimiento_entrada(self, test_db):
        """Cada ajuste genera un movimiento 'entrada' con cantidad positiva."""
        art = Article(code="INV-3", name="Agua", active=True,
                       cost=Decimal("5.00"), price=Decimal("8.00"),
                       stock=Decimal("0.000"), minimum_stock=Decimal("0.000"),
                       unit_of_measure="unidad")
        test_db.add(art)
        test_db.commit()

        InventoryService.ajustar_inventario(
            test_db, art.id,
            {"purchase_cost": "5.00", "quantity": "10.000"},
            user_id=1, reference="Factura #1"
        )

        movs = test_db.query(InventoryMovement).filter_by(article_id=art.id).all()
        assert len(movs) == 1
        assert movs[0].type == "entrada"
        assert movs[0].quantity == Decimal("10.000")
        assert movs[0].reference == "Factura #1"

    def test_ajuste_cantidad_no_positiva_422(self, test_db):
        """cantidad <= 0 lanza 422."""
        art = Article(code="INV-4", name="Jugo", active=True,
                       cost=Decimal("5.00"), price=Decimal("8.00"),
                       stock=Decimal("5.000"), minimum_stock=Decimal("0.000"),
                       unit_of_measure="unidad")
        test_db.add(art)
        test_db.commit()

        with pytest.raises(HTTPException) as exc:
            InventoryService.ajustar_inventario(
                test_db, art.id,
                {"purchase_cost": "5.00", "quantity": "0.000"},
                user_id=1
            )
        assert exc.value.status_code == 422

    def test_ajuste_articulo_inexistente_404(self, test_db):
        """Ajustar un id inexistente lanza 404."""
        with pytest.raises(HTTPException) as exc:
            InventoryService.ajustar_inventario(
                test_db, 999,
                {"purchase_cost": "5.00", "quantity": "1.000"},
                user_id=1
            )
        assert exc.value.status_code == 404

    def test_ajuste_articulo_inactivo_409(self, test_db):
        """No se permite ajustar artículos inactivos (409)."""
        art = Article(code="INV-5", name="Descontinuado", active=False,
                       cost=Decimal("5.00"), price=Decimal("8.00"),
                       stock=Decimal("5.000"), minimum_stock=Decimal("0.000"),
                       unit_of_measure="unidad")
        test_db.add(art)
        test_db.commit()

        with pytest.raises(HTTPException) as exc:
            InventoryService.ajustar_inventario(
                test_db, art.id,
                {"purchase_cost": "5.00", "quantity": "1.000"},
                user_id=1
            )
        assert exc.value.status_code == 409

    def test_listar_movimientos_articulo_paginacion(self, test_db):
        """listar_movimientos_articulo pagina y devuelve total correcto."""
        art = Article(code="INV-6", name="Pan", active=True,
                       cost=Decimal("1.00"), price=Decimal("2.00"),
                       stock=Decimal("0.000"), minimum_stock=Decimal("0.000"),
                       unit_of_measure="pieza")
        test_db.add(art)
        test_db.commit()

        for i in range(3):
            test_db.add(InventoryMovement(
                article_id=art.id, type="entrada",
                quantity=Decimal("1.000"), unit_cost=Decimal("1.00"),
                previous_stock=Decimal(f"{i}.000"),
                new_stock=Decimal(f"{i + 1}.000"), user_id=1,
                date=datetime.now(timezone.utc)
            ))
        test_db.commit()

        res = InventoryService.listar_movimientos_articulo(
            test_db, art.id, page=1, per_page=2
        )

        assert res["total"] == 3
        assert len(res["movements"]) == 2
        assert res["total_pages"] == 2

    def test_listar_movimientos_filtro_tipo(self, test_db):
        """listar_movimientos filtra por tipo."""
        art = Article(code="INV-7", name="Leche", active=True,
                       cost=Decimal("1.00"), price=Decimal("2.00"),
                       stock=Decimal("0.000"), minimum_stock=Decimal("0.000"),
                       unit_of_measure="unidad")
        test_db.add(art)
        test_db.commit()

        for type in ("entrada", "entrada", "salida"):
            test_db.add(InventoryMovement(
                article_id=art.id, type=type,
                quantity=Decimal("1.000"), unit_cost=Decimal("1.00"),
                previous_stock=Decimal("0.000"), new_stock=Decimal("1.000"),
                user_id=1, date=datetime.now(timezone.utc)
            ))
        test_db.commit()

        res = InventoryService.listar_movimientos(test_db, type="entrada")
        assert res["total"] == 2
        assert all(m.type == "entrada" for m in res["movements"])
