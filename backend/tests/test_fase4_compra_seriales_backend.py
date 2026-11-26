"""
Tests de la Spec 005, Fase 4: tests backend de compra y seriales (T12 a T19).
Consolida y completa la cobertura de las fases anteriores por tarea.
RF-020, RF-021, RF-022
"""

from decimal import Decimal

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.db import Base
import backend.app.models  # noqa: F401
from backend.app.models import Article, InventoryMovement, Proveedor, SerialNumber


@pytest.fixture
def db():
    motor = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=motor)
    sesion = sessionmaker(bind=motor)()
    yield sesion
    sesion.close()
    motor.dispose()


BASE = dict(name="Producto", unit_of_measure="unidad", cost=Decimal("0"),
            price=Decimal("20"), active=True)


# ---------- T12: compra genera entrada y costo promedio correcto ----------

class TestT12CostoPromedio:
    """T12 | RF-020, RF-022 | Hecho cuando: el costo promedio ponderado es el correcto."""

    def test_alta_con_compra_fija_costo_de_compra(self, db):
        from backend.app.services.articles import ArticleService

        art = ArticleService.crear_articulo_con_compra(
            db, datos={**BASE, "code": "T12-A", "purchase_quantity": Decimal("4"),
                       "purchase_cost": Decimal("10.00")}, usuario_id=1)
        assert Decimal(str(art.cost)) == Decimal("10.00")
        assert Decimal(str(art.stock)) == Decimal("4.000")

    def test_entrada_posterior_recalcula_promedio_ponderado(self, db):
        """Stock 4 a 10,00 + 6 a 20,00 => (40 + 120) / 10 = 16,00."""
        from backend.app.services.articles import ArticleService
        from backend.app.services.inventory import InventoryService
        from backend.app.schemas.movements import InventoryAdjustmentRequest

        art = ArticleService.crear_articulo_con_compra(
            db, datos={**BASE, "code": "T12-B", "purchase_quantity": Decimal("4"),
                       "purchase_cost": Decimal("10.00")}, usuario_id=1)

        InventoryService.ajustar_inventario(
            db, art.id,
            InventoryAdjustmentRequest(purchase_cost=Decimal("20.00"), quantity=Decimal("6")),
            user_id=1,
        )
        db.refresh(art)
        assert Decimal(str(art.cost)) == Decimal("16.00")
        assert Decimal(str(art.stock)) == Decimal("10.000")

    def test_promedio_redondea_a_dos_decimales(self, db):
        """Stock 1 a 1,00 + 2 a 2,00 => (1 + 4) / 3 = 1,6666... => 1,67."""
        from backend.app.services.inventory import calcular_costo_promedio

        assert calcular_costo_promedio(Decimal("1"), Decimal("1.00"),
                                       Decimal("2"), Decimal("2.00")) == Decimal("1.67")

    def test_sin_stock_previo_el_costo_es_el_de_compra(self):
        from backend.app.services.inventory import calcular_costo_promedio

        assert calcular_costo_promedio(Decimal("0"), Decimal("99.99"),
                                       Decimal("3"), Decimal("7.50")) == Decimal("7.50")


# ---------- T13: alta sin compra equivale a spec 002 ----------

class TestT13SinCompra:
    """T13 | RF-020 | Hecho cuando: sin compra no hay movimiento y el stock es el indicado."""

    def test_sin_compra_no_genera_movimiento(self, db):
        from backend.app.services.articles import ArticleService

        art = ArticleService.crear_articulo_con_compra(
            db, datos={**BASE, "code": "T13-A"}, usuario_id=1)
        assert db.query(InventoryMovement).filter(
            InventoryMovement.article_id == art.id).count() == 0

    def test_sin_compra_respeta_stock_inicial_de_spec_002(self, db):
        from backend.app.services.articles import ArticleService

        art = ArticleService.crear_articulo_con_compra(
            db, datos={**BASE, "code": "T13-B", "stock": Decimal("5")}, usuario_id=1)
        assert Decimal(str(art.stock)) == Decimal("5.000")
        assert art.serial_tracked is False
        assert art.supplier_id is None


# ---------- T14: supplier_id ----------

class TestT14Proveedor:
    """T14 | RF-020 | Hecho cuando: supplier_id inexistente da 422 y uno válido se guarda."""

    def test_proveedor_inexistente_es_422(self, db):
        from backend.app.services.articles import ArticleService

        with pytest.raises(HTTPException) as exc:
            ArticleService.crear_articulo_con_compra(
                db, datos={**BASE, "code": "T14-A", "supplier_id": 4242}, usuario_id=1)
        assert exc.value.status_code == 422

    def test_proveedor_valido_se_asocia(self, db):
        from backend.app.services.articles import ArticleService

        prov = Proveedor(nombre="Prov T14", activo=True)
        db.add(prov)
        db.commit()

        art = ArticleService.crear_articulo_con_compra(
            db, datos={**BASE, "code": "T14-B", "supplier_id": prov.id}, usuario_id=1)
        assert art.supplier_id == prov.id


# ---------- T15: rastreo exige un serial por unidad ----------

class TestT15UnSerialPorUnidad:
    """T15 | RF-021 | Hecho cuando: faltantes o sobrantes de seriales dan 422."""

    def _rastreado(self, db, code, cantidad, seriales):
        from backend.app.services.articles import ArticleService

        return ArticleService.crear_articulo_con_compra(
            db, datos={**BASE, "code": code, "serial_tracked": True,
                       "purchase_quantity": Decimal(cantidad), "purchase_cost": Decimal("1"),
                       "serial_numbers": seriales}, usuario_id=1)

    def test_faltantes_es_422(self, db):
        with pytest.raises(HTTPException) as exc:
            self._rastreado(db, "T15-F", "3", ["A", "B"])
        assert exc.value.status_code == 422

    def test_sobrantes_es_422(self, db):
        with pytest.raises(HTTPException) as exc:
            self._rastreado(db, "T15-S", "2", ["A", "B", "C"])
        assert exc.value.status_code == 422

    def test_cantidad_exacta_es_valida(self, db):
        art = self._rastreado(db, "T15-OK", "2", ["A", "B"])
        assert db.query(SerialNumber).filter(SerialNumber.article_id == art.id).count() == 2

    def test_sin_seriales_con_compra_es_422(self, db):
        with pytest.raises(HTTPException) as exc:
            self._rastreado(db, "T15-N", "2", [])
        assert exc.value.status_code == 422


# ---------- T16: duplicados en petición y base ----------

class TestT16Duplicados:
    """T16 | RF-021 | Hecho cuando: duplicados en la petición son 422 y en la base son 409."""

    def test_duplicado_en_peticion_es_422(self, db):
        from backend.app.services.articles import ArticleService

        with pytest.raises(HTTPException) as exc:
            ArticleService.crear_articulo_con_compra(
                db, datos={**BASE, "code": "T16-P", "serial_tracked": True,
                           "purchase_quantity": Decimal("2"), "purchase_cost": Decimal("1"),
                           "serial_numbers": ["X", "X"]}, usuario_id=1)
        assert exc.value.status_code == 422

    def test_duplicado_en_base_es_409(self, db):
        from backend.app.services.articles import ArticleService

        ArticleService.crear_articulo_con_compra(
            db, datos={**BASE, "code": "T16-B1", "serial_tracked": True,
                       "purchase_quantity": Decimal("1"), "purchase_cost": Decimal("1"),
                       "serial_numbers": ["Y"]}, usuario_id=1)
        with pytest.raises(HTTPException) as exc:
            ArticleService.crear_articulo_con_compra(
                db, datos={**BASE, "code": "T16-B2", "serial_tracked": True,
                           "purchase_quantity": Decimal("1"), "purchase_cost": Decimal("1"),
                           "serial_numbers": ["Y"]}, usuario_id=1)
        assert exc.value.status_code == 409


# ---------- T17: retiro de serial ----------

class TestT17Retiro:
    """T17 | RF-021 | Hecho cuando: solo in_stock se retira con ajuste; sold/removed dan 409."""

    def _serial(self, db, estado):
        art = Article(code=f"T17-{estado}", name="X", cost=Decimal("1"), price=Decimal("2"),
                      stock=Decimal("3"), minimum_stock=Decimal("0"),
                      unit_of_measure="unidad", active=True, serial_tracked=True)
        db.add(art)
        db.commit()
        reg = SerialNumber(article_id=art.id, serial=f"S-{estado}", status=estado)
        db.add(reg)
        db.commit()
        return reg

    def test_in_stock_genera_ajuste(self, db):
        from backend.app.services.serial_numbers import retirar_serial

        reg = self._serial(db, "in_stock")
        retirar_serial(db, reg.id, usuario_id=1)
        db.commit()
        mov = db.query(InventoryMovement).filter(
            InventoryMovement.article_id == reg.article_id).one()
        assert mov.type == "ajuste"

    @pytest.mark.parametrize("estado", ["sold", "removed"])
    def test_sold_y_removed_son_409(self, db, estado):
        from backend.app.services.serial_numbers import retirar_serial

        reg = self._serial(db, estado)
        with pytest.raises(HTTPException) as exc:
            retirar_serial(db, reg.id, usuario_id=1)
        assert exc.value.status_code == 409


# ---------- T18: rollback ----------

class TestT18Rollback:
    """T18 | RF-020 | Hecho cuando: un fallo en cualquier paso no deja nada a medias."""

    def test_fallo_en_seriales_no_deja_articulo_ni_movimiento(self, db, monkeypatch):
        from backend.app.services import articles as servicio
        from backend.app.services.articles import ArticleService

        def falla(*a, **k):
            raise HTTPException(status_code=409, detail="x")

        monkeypatch.setattr(servicio, "dar_de_alta_seriales", falla)
        with pytest.raises(HTTPException):
            ArticleService.crear_articulo_con_compra(
                db, datos={**BASE, "code": "T18-S", "serial_tracked": True,
                           "purchase_quantity": Decimal("1"), "purchase_cost": Decimal("1"),
                           "serial_numbers": ["Z"]}, usuario_id=1)
        assert db.query(Article).filter(Article.code == "T18-S").count() == 0
        assert db.query(InventoryMovement).count() == 0

    def test_fallo_en_movimiento_no_deja_articulo(self, db, monkeypatch):
        """Un error al confirmar tras crear el movimiento revierte también el artículo."""
        from backend.app.services.articles import ArticleService

        original_commit = db.commit
        llamadas = {"n": 0}

        def commit_falla():
            llamadas["n"] += 1
            raise RuntimeError("fallo simulado al confirmar")

        monkeypatch.setattr(db, "commit", commit_falla)
        with pytest.raises(RuntimeError):
            ArticleService.crear_articulo_con_compra(
                db, datos={**BASE, "code": "T18-M", "purchase_quantity": Decimal("2"),
                           "purchase_cost": Decimal("3")}, usuario_id=1)

        monkeypatch.setattr(db, "commit", original_commit)
        assert db.query(Article).filter(Article.code == "T18-M").count() == 0
        assert db.query(InventoryMovement).count() == 0


# ---------- T19: permisos ----------

class TestT19Permisos:
    """T19 | RF-021 | Hecho cuando: el vendedor no puede dar de alta ni retirar seriales."""

    def test_vendedor_no_da_de_alta_articulo(self, client, headers_vendedor):
        r = client.post("/api/v1/articles", headers=headers_vendedor,
                        json={"name": "X", "unit_of_measure": "u", "cost": "1", "price": "2"})
        assert r.status_code == 403

    def test_vendedor_no_agrega_seriales(self, client, headers_vendedor, headers_admin):
        art = client.post("/api/v1/articles", headers=headers_admin,
                          json={"name": "Y", "unit_of_measure": "u", "cost": "1",
                                "price": "2", "serial_tracked": True}).json()
        r = client.post(f"/api/v1/articles/{art['id']}/serials", headers=headers_vendedor,
                        json={"serial_numbers": ["V-1"]})
        assert r.status_code == 403

    def test_vendedor_no_retira_seriales(self, client, headers_vendedor, headers_admin, test_db):
        art = client.post("/api/v1/articles", headers=headers_admin,
                          json={"name": "Z", "unit_of_measure": "u", "cost": "1", "price": "2",
                                "serial_tracked": True, "purchase_quantity": "1",
                                "purchase_cost": "1", "serial_numbers": ["RZ"]}).json()
        serial = test_db.query(SerialNumber).filter(SerialNumber.article_id == art["id"]).one()
        r = client.delete(f"/api/v1/serials/{serial.id}", headers=headers_vendedor)
        assert r.status_code == 403
