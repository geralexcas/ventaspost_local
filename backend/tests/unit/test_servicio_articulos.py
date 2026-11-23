"""
T20 — Tests unitarios del servicio de artículos (RF-010, RF-011).
backend/tests/unit/test_servicio_articulos.py
"""

import pytest
from decimal import Decimal
from fastapi import HTTPException

from backend.app.models import Article, InventoryMovement
from backend.app.services.articles import ArticleService
from backend.app.schemas.articles import ArticleCreate, ArticleUpdate


class TestServicioArticulos:
    """ServicioArticulos: crear, listar, obtener, actualizar, eliminar."""

    def test_crear_autogenera_codigo_secuencial(self, test_db):
        """Crear sin codigo genera ART-0001 y ART-0002 secuencialmente."""
        art1 = ArticleService.crear_articulo(test_db, ArticleCreate(
            name="Producto A", unit_of_measure="unidad",
            cost=Decimal("10.00"), price=Decimal("15.00")
        ))
        art2 = ArticleService.crear_articulo(test_db, ArticleCreate(
            name="Producto B", unit_of_measure="unidad",
            cost=Decimal("10.00"), price=Decimal("15.00")
        ))

        assert art1.code == "ART-0001"
        assert art2.code == "ART-0002"

    def test_crear_rechaza_codigo_duplicado_409(self, test_db):
        """Crear con codigo existente lanza 409."""
        ArticleService.crear_articulo(test_db, ArticleCreate(
            code="ART-DUP", name="Producto A", unit_of_measure="unidad",
            cost=Decimal("10.00"), price=Decimal("15.00")
        ))

        with pytest.raises(HTTPException) as exc:
            ArticleService.crear_articulo(test_db, ArticleCreate(
                code="ART-DUP", name="Producto B", unit_of_measure="unidad",
                cost=Decimal("10.00"), price=Decimal("15.00")
            ))

        assert exc.value.status_code == 409

    def test_listar_filtros_y_paginacion(self, test_db):
        """Listar filtra por nombre, categoria, activo y pagina resultados."""
        test_db.add_all([
            Article(code="L1", name="Coca-Cola 600ml", category="Bebidas",
                     cost=Decimal("1.00"), price=Decimal("2.00"),
                     stock=Decimal("5.000"), minimum_stock=Decimal("0.000"),
                     unit_of_measure="unidad", active=True),
            Article(code="L2", name="Coca-Cola 3L", category="Bebidas",
                     cost=Decimal("1.00"), price=Decimal("2.00"),
                     stock=Decimal("5.000"), minimum_stock=Decimal("0.000"),
                     unit_of_measure="unidad", active=False),
            Article(code="L3", name="Papas Fritas", category="Snacks",
                     cost=Decimal("1.00"), price=Decimal("2.00"),
                     stock=Decimal("5.000"), minimum_stock=Decimal("0.000"),
                     unit_of_measure="paquete", active=True),
        ])
        test_db.commit()

        res_nombre = ArticleService.listar_articulos(test_db, name="Coca-Cola")
        assert res_nombre["total"] == 2

        res_activos = ArticleService.listar_articulos(test_db, active=True)
        assert res_activos["total"] == 2

        res_cat = ArticleService.listar_articulos(test_db, category="Snacks")
        assert res_cat["total"] == 1
        assert res_cat["articles"][0].code == "L3"

        res_pag = ArticleService.listar_articulos(
            test_db, page=2, per_page=2
        )
        assert res_pag["total"] == 3
        assert len(res_pag["articles"]) == 1
        assert res_pag["total_pages"] == 2

    def test_obtener_inexistente_404(self, test_db):
        """Obtener un id inexistente lanza 404."""
        with pytest.raises(HTTPException) as exc:
            ArticleService.obtener_articulo(test_db, 999)

        assert exc.value.status_code == 404

    def test_actualizar_rechaza_campos_inmutables_409(self, test_db):
        """Actualizar codigo/codigo_barras distintos lanza 409."""
        art = ArticleService.crear_articulo(test_db, ArticleCreate(
            code="ART-IM", name="Producto", unit_of_measure="unidad",
            cost=Decimal("10.00"), price=Decimal("15.00")
        ))

        with pytest.raises(HTTPException) as exc:
            ArticleService.actualizar_articulo(test_db, art.id, ArticleUpdate(
                code="ART-OTRO"
            ))
        assert exc.value.status_code == 409

    def test_actualizar_campos_mutables(self, test_db):
        """Actualizar nombre/precio/activo funciona y fija fecha_actualiza."""
        art = ArticleService.crear_articulo(test_db, ArticleCreate(
            name="Producto", unit_of_measure="unidad",
            cost=Decimal("10.00"), price=Decimal("15.00")
        ))

        actualizado = ArticleService.actualizar_articulo(
            test_db, art.id, ArticleUpdate(name="Producto Nuevo",
                                                price=Decimal("18.00"))
        )

        assert actualizado.name == "Producto Nuevo"
        assert actualizado.price == Decimal("18.00")
        assert actualizado.updated_at is not None

    def test_eliminar_sin_movimientos_borrado_fisico(self, test_db):
        """Sin movimientos: borrado físico (ya no existe en BD)."""
        art = ArticleService.crear_articulo(test_db, ArticleCreate(
            name="Producto", unit_of_measure="unidad",
            cost=Decimal("10.00"), price=Decimal("15.00")
        ))

        ArticleService.eliminar_articulo(test_db, art.id)

        assert test_db.query(Article).filter_by(id=art.id).first() is None

    def test_eliminar_con_movimientos_soft_delete_y_409(self, test_db):
        """Con movimientos: soft-delete por defecto y 409 si forzar_fisico."""
        art = ArticleService.crear_articulo(test_db, ArticleCreate(
            name="Producto", unit_of_measure="unidad",
            cost=Decimal("10.00"), price=Decimal("15.00")
        ))
        test_db.add(InventoryMovement(
            article_id=art.id, type="entrada", quantity=Decimal("5.000"),
            unit_cost=Decimal("10.00"), previous_stock=Decimal("0.000"),
            new_stock=Decimal("5.000"), user_id=1,
            date=__import__("datetime").datetime.now(__import__("datetime").timezone.utc)
        ))
        test_db.commit()

        # Soft delete por defecto
        ArticleService.eliminar_articulo(test_db, art.id)
        art_db = test_db.query(Article).filter_by(id=art.id).first()
        assert art_db is not None
        assert art_db.active is False

        # Reactivar y forzar físico -> 409
        art_db.active = True
        test_db.commit()
        with pytest.raises(HTTPException) as exc:
            ArticleService.eliminar_articulo(test_db, art.id, forzar_fisico=True)
        assert exc.value.status_code == 409
