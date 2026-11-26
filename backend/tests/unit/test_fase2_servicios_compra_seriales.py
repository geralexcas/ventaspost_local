"""
Tests de la Spec 005, Fase 2: servicios de seriales y alta de artículo con compra.
Cubre T5 a T8:
- T5: servicio de seriales (normalizar, validar duplicados, alta por lote).
- T6: retiro de serial in_stock con movimiento ajuste y reducción de stock.
- T7: alta de artículo con compra vía InventoryService, en una sola transacción.
- T8: supplier_id válido (422 si no existe) y purchase_quantity entera con rastreo.
RF-020, RF-021, RF-022
"""

from decimal import Decimal

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.db import Base
from backend.app.models import Article, InventoryMovement, Proveedor, SerialNumber
import backend.app.models  # noqa: F401  registra todos los modelos


@pytest.fixture
def db():
    motor = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=motor)
    sesion = sessionmaker(bind=motor)()
    yield sesion
    sesion.close()
    motor.dispose()


@pytest.fixture
def proveedor(db):
    prov = Proveedor(nombre="Proveedor Fase2", activo=True)
    db.add(prov)
    db.commit()
    db.refresh(prov)
    return prov


def _articulo_rastreable(db, code="ART-SER", stock="0"):
    art = Article(
        code=code, name="Teléfono", cost=Decimal("0"), price=Decimal("10"),
        stock=Decimal(stock), minimum_stock=Decimal("0"), unit_of_measure="unidad",
        active=True, serial_tracked=True,
    )
    db.add(art)
    db.commit()
    db.refresh(art)
    return art


def _articulo_simple(db, code="ART-SIMPLE"):
    art = Article(
        code=code, name="Lápiz", cost=Decimal("0"), price=Decimal("3"),
        stock=Decimal("0"), minimum_stock=Decimal("0"), unit_of_measure="unidad",
        active=True, serial_tracked=False,
    )
    db.add(art)
    db.commit()
    db.refresh(art)
    return art


# ---------- T5: servicio de seriales (normalizar, duplicados, alta por lote) ----------

class TestT5ServicioSeriales:
    """T5 | RF-021 | Hecho cuando: los seriales se normalizan, validan y se dan de alta por lote."""

    def test_normaliza_recorta_espacios(self):
        from backend.app.services.serial_numbers import normalizar_seriales

        assert normalizar_seriales(["  SN-1  ", "SN-2"]) == ["SN-1", "SN-2"]

    def test_rechaza_serial_vacio_tras_recortar(self):
        from backend.app.services.serial_numbers import normalizar_seriales

        with pytest.raises(HTTPException) as exc:
            normalizar_seriales(["   "])
        assert exc.value.status_code == 422

    def test_rechaza_serial_mayor_de_100_caracteres(self):
        from backend.app.services.serial_numbers import normalizar_seriales

        with pytest.raises(HTTPException) as exc:
            normalizar_seriales(["x" * 101])
        assert exc.value.status_code == 422

    def test_acepta_serial_de_100_caracteres(self):
        from backend.app.services.serial_numbers import normalizar_seriales

        assert normalizar_seriales(["x" * 100]) == ["x" * 100]

    def test_alta_por_lote_crea_un_registro_por_serial(self, db):
        from backend.app.services.serial_numbers import dar_de_alta_seriales

        art = _articulo_rastreable(db)
        dar_de_alta_seriales(db, art.id, ["SN-A", "SN-B", "SN-C"])
        db.commit()

        registros = db.query(SerialNumber).filter(SerialNumber.article_id == art.id).all()
        assert sorted(r.serial for r in registros) == ["SN-A", "SN-B", "SN-C"]
        assert all(r.status == "in_stock" for r in registros)


class TestT5DuplicadosSeriales:
    """T5 | RF-021 | Hecho cuando: duplicados en la petición (422) o activos en la base (409)."""

    def test_duplicado_dentro_de_la_peticion_es_422(self):
        from backend.app.services.serial_numbers import normalizar_seriales

        with pytest.raises(HTTPException) as exc:
            normalizar_seriales(["SN-1", "SN-1"])
        assert exc.value.status_code == 422

    def test_duplicado_en_base_in_stock_es_409(self, db):
        from backend.app.services.serial_numbers import dar_de_alta_seriales

        art = _articulo_rastreable(db)
        dar_de_alta_seriales(db, art.id, ["SN-X"])
        db.commit()

        otro = _articulo_rastreable(db, code="ART-OTRO")
        with pytest.raises(HTTPException) as exc:
            dar_de_alta_seriales(db, otro.id, ["SN-X"])
        assert exc.value.status_code == 409

    def test_serial_retirado_puede_reutilizarse(self, db):
        from backend.app.services.serial_numbers import dar_de_alta_seriales

        art = _articulo_rastreable(db)
        db.add(SerialNumber(article_id=art.id, serial="SN-R", status="removed"))
        db.commit()

        dar_de_alta_seriales(db, art.id, ["SN-R"])
        db.commit()

        activos = db.query(SerialNumber).filter(
            SerialNumber.serial == "SN-R", SerialNumber.status == "in_stock"
        ).count()
        assert activos == 1


# ---------- T6: retiro de serial in_stock ----------

class TestT6RetiroSerial:
    """T6 | RF-021 | Hecho cuando: solo in_stock se retira, con movimiento ajuste y stock -1."""

    def test_retirar_in_stock_genera_ajuste_y_reduce_stock(self, db):
        from backend.app.services.serial_numbers import dar_de_alta_seriales, retirar_serial

        art = _articulo_rastreable(db, stock="2")
        dar_de_alta_seriales(db, art.id, ["SN-1", "SN-2"])
        db.commit()
        serial = db.query(SerialNumber).filter(SerialNumber.serial == "SN-1").one()

        retirar_serial(db, serial.id, usuario_id=1)
        db.commit()
        db.refresh(serial)
        db.refresh(art)

        assert serial.status == "removed"
        assert Decimal(str(art.stock)) == Decimal("1.000")
        mov = db.query(InventoryMovement).filter(
            InventoryMovement.article_id == art.id,
            InventoryMovement.type == "ajuste",
        ).one()
        assert Decimal(str(mov.quantity)) == Decimal("1")

    def test_retirar_sold_es_409(self, db):
        from backend.app.services.serial_numbers import retirar_serial

        art = _articulo_rastreable(db, stock="1")
        vendido = SerialNumber(article_id=art.id, serial="SN-V", status="sold")
        db.add(vendido)
        db.commit()

        with pytest.raises(HTTPException) as exc:
            retirar_serial(db, vendido.id, usuario_id=1)
        assert exc.value.status_code == 409

    def test_retirar_removed_es_409(self, db):
        from backend.app.services.serial_numbers import retirar_serial

        art = _articulo_rastreable(db, stock="1")
        retirado = SerialNumber(article_id=art.id, serial="SN-RM", status="removed")
        db.add(retirado)
        db.commit()

        with pytest.raises(HTTPException) as exc:
            retirar_serial(db, retirado.id, usuario_id=1)
        assert exc.value.status_code == 409

    def test_retirar_serial_inexistente_es_404(self, db):
        from backend.app.services.serial_numbers import retirar_serial

        with pytest.raises(HTTPException) as exc:
            retirar_serial(db, 9999, usuario_id=1)
        assert exc.value.status_code == 404


# ---------- T7 y T8: alta de artículo con compra ----------

DATOS_BASE = dict(
    name="Producto", unit_of_measure="unidad", cost=Decimal("0"),
    price=Decimal("20"), active=True,
)


class TestT7AltaConCompra:
    """T7 | RF-020, RF-022 | Hecho cuando: el alta con compra genera entrada y recalcula costo."""

    def test_alta_con_compra_genera_entrada_y_costo_promedio(self, db):
        from backend.app.services.articles import ArticleService

        art = ArticleService.crear_articulo_con_compra(
            db,
            datos={**DATOS_BASE, "code": "ART-C1", "purchase_quantity": Decimal("4"),
                   "purchase_cost": Decimal("10.00")},
            usuario_id=1,
        )

        assert Decimal(str(art.stock)) == Decimal("4.000")
        assert Decimal(str(art.cost)) == Decimal("10.00")
        mov = db.query(InventoryMovement).filter(InventoryMovement.article_id == art.id).one()
        assert mov.type == "entrada"
        assert mov.reference == "Alta de artículo"

    def test_costo_promedio_con_stock_previo_no_aplica_al_alta(self, db):
        """En el alta el stock previo es 0, así que el costo es el de la compra."""
        from backend.app.services.articles import ArticleService

        art = ArticleService.crear_articulo_con_compra(
            db,
            datos={**DATOS_BASE, "code": "ART-C2", "purchase_quantity": Decimal("3"),
                   "purchase_cost": Decimal("7.50")},
            usuario_id=1,
        )
        assert Decimal(str(art.cost)) == Decimal("7.50")

    def test_alta_sin_compra_equivale_a_spec_002(self, db):
        from backend.app.services.articles import ArticleService

        art = ArticleService.crear_articulo_con_compra(
            db,
            datos={**DATOS_BASE, "code": "ART-C3", "stock": Decimal("5")},
            usuario_id=1,
        )
        assert db.query(InventoryMovement).filter(
            InventoryMovement.article_id == art.id
        ).count() == 0
        assert Decimal(str(art.stock)) == Decimal("5.000")


class TestT8ValidacionesAlta:
    """T8 | RF-020, RF-021 | Hecho cuando: supplier_id se valida y la compra rastreada es entera."""

    def test_supplier_id_inexistente_es_422(self, db):
        from backend.app.services.articles import ArticleService

        with pytest.raises(HTTPException) as exc:
            ArticleService.crear_articulo_con_compra(
                db,
                datos={**DATOS_BASE, "code": "ART-S1", "supplier_id": 9999},
                usuario_id=1,
            )
        assert exc.value.status_code == 422

    def test_supplier_id_valido_se_guarda(self, db, proveedor):
        from backend.app.services.articles import ArticleService

        art = ArticleService.crear_articulo_con_compra(
            db,
            datos={**DATOS_BASE, "code": "ART-S2", "supplier_id": proveedor.id},
            usuario_id=1,
        )
        assert art.supplier_id == proveedor.id

    def test_sin_supplier_id_es_valido(self, db):
        from backend.app.services.articles import ArticleService

        art = ArticleService.crear_articulo_con_compra(
            db, datos={**DATOS_BASE, "code": "ART-S3"}, usuario_id=1
        )
        assert art.supplier_id is None

    def test_compra_rastreada_con_decimales_es_422(self, db):
        from backend.app.services.articles import ArticleService

        with pytest.raises(HTTPException) as exc:
            ArticleService.crear_articulo_con_compra(
                db,
                datos={**DATOS_BASE, "code": "ART-D1", "serial_tracked": True,
                       "purchase_quantity": Decimal("2.5"), "purchase_cost": Decimal("1"),
                       "serial_numbers": ["A", "B"]},
                usuario_id=1,
            )
        assert exc.value.status_code == 422

    def test_compra_rastreada_con_entero_se_acepta(self, db):
        from backend.app.services.articles import ArticleService

        art = ArticleService.crear_articulo_con_compra(
            db,
            datos={**DATOS_BASE, "code": "ART-D2", "serial_tracked": True,
                   "purchase_quantity": Decimal("2"), "purchase_cost": Decimal("1"),
                   "serial_numbers": ["SN-1", "SN-2"]},
            usuario_id=1,
        )
        assert art.serial_tracked is True
        assert db.query(SerialNumber).filter(SerialNumber.article_id == art.id).count() == 2


class TestT7Transaccion:
    """T7/T18 | RF-020 | Hecho cuando: un fallo en seriales no deja artículo ni movimientos."""

    def test_fallo_en_seriales_revierte_articulo_y_movimiento(self, db, monkeypatch):
        from backend.app.services import articles as servicio_articulos
        from backend.app.services.articles import ArticleService

        def falla(*args, **kwargs):
            raise HTTPException(status_code=409, detail="serial en uso")

        monkeypatch.setattr(servicio_articulos, "dar_de_alta_seriales", falla)

        with pytest.raises(HTTPException):
            ArticleService.crear_articulo_con_compra(
                db,
                datos={**DATOS_BASE, "code": "ART-TX", "serial_tracked": True,
                       "purchase_quantity": Decimal("1"), "purchase_cost": Decimal("1"),
                       "serial_numbers": ["SN-T"]},
                usuario_id=1,
            )

        assert db.query(Article).filter(Article.code == "ART-TX").count() == 0
        assert db.query(InventoryMovement).count() == 0
