"""
Tests unitarios de la Spec 006, Fase 2: validación de NIT y cuenta bancaria en el servicio.
T7 a T11. RF-061, RF-062, RF-064.
"""
import pytest
from fastapi import HTTPException
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine

from backend.app.db import Base
from backend.app.models.proveedor import Proveedor
from backend.app.services import proveedores as srv


@pytest.fixture
def db(tmp_path):
    motor = create_engine(f"sqlite:///{tmp_path / 'prov.db'}")
    Base.metadata.create_all(bind=motor)
    sesion = sessionmaker(bind=motor)()
    yield sesion
    sesion.close()
    motor.dispose()


def _crear(db, nombre="Proveedor X", **extra):
    return srv.crear_proveedor(db, nombre=nombre, **extra)


# ---------- T7: validación de NIT ----------

class TestT7Nit:
    def test_nit_valido_se_guarda_y_normaliza(self, db):
        p = _crear(db, nit="12-345678-9")
        assert p.nit == "12-345678-9"
        assert p.nit_normalizado == "123456789"

    def test_nit_con_espacios_externos_se_recorta(self, db):
        p = _crear(db, nit="  12345678  ")
        assert p.nit == "12345678"

    def test_nit_con_espacio_interno_es_422(self, db):
        with pytest.raises(HTTPException) as exc:
            _crear(db, nit="12 345678")
        assert exc.value.status_code == 422

    def test_nit_con_letras_es_422(self, db):
        with pytest.raises(HTTPException) as exc:
            _crear(db, nit="12A45678")
        assert exc.value.status_code == 422

    def test_nit_menos_de_5_digitos_es_422(self, db):
        with pytest.raises(HTTPException) as exc:
            _crear(db, nit="1234")
        assert exc.value.status_code == 422

    def test_nit_mas_de_20_caracteres_es_422(self, db):
        with pytest.raises(HTTPException) as exc:
            _crear(db, nit="1" * 21)
        assert exc.value.status_code == 422

    def test_nit_vacio_se_guarda_como_null(self, db):
        p = _crear(db, nit="")
        assert p.nit is None
        assert p.nit_normalizado is None

    def test_nit_solo_espacios_se_guarda_como_null(self, db):
        p = _crear(db, nit="   ")
        assert p.nit is None

    def test_varios_proveedores_sin_nit_no_chocan(self, db):
        _crear(db, nombre="A")
        _crear(db, nombre="B")
        assert db.query(Proveedor).filter(Proveedor.nit.is_(None)).count() == 2


# ---------- T9 (parcial): unicidad de NIT ----------

class TestT9UnicidadNit:
    def test_nit_duplicado_exacto_es_409(self, db):
        _crear(db, nombre="A", nit="12345678")
        with pytest.raises(HTTPException) as exc:
            _crear(db, nombre="B", nit="12345678")
        assert exc.value.status_code == 409

    def test_nit_con_guiones_distintos_pero_mismos_digitos_es_409(self, db):
        _crear(db, nombre="A", nit="12-345678")
        with pytest.raises(HTTPException) as exc:
            _crear(db, nombre="B", nit="12345678")
        assert exc.value.status_code == 409

    def test_actualizar_a_nit_de_otro_es_409(self, db):
        _crear(db, nombre="A", nit="11111111")
        b = _crear(db, nombre="B", nit="22222222")
        with pytest.raises(HTTPException) as exc:
            srv.actualizar_proveedor(db, b.id, nit="11-111-111")
        assert exc.value.status_code == 409

    def test_actualizar_conservando_mismo_nit_no_es_conflicto(self, db):
        a = _crear(db, nombre="A", nit="11111111")
        srv.actualizar_proveedor(db, a.id, nit="11111111", contacto="nuevo")
        db.refresh(a)
        assert a.nit == "11111111"

    def test_conflicto_de_base_de_datos_se_devuelve_como_409(self, db, monkeypatch):
        """Si la validación previa se salta, el índice único debe dar 409 y no 500."""
        _crear(db, nombre="A", nit="99999999")
        monkeypatch.setattr(srv, "_buscar_nit_normalizado", lambda *a, **k: None)
        with pytest.raises(HTTPException) as exc:
            _crear(db, nombre="B", nit="99999999")
        assert exc.value.status_code == 409


# ---------- T8: cuenta bancaria ----------

class TestT8CuentaBancaria:
    def test_cuenta_numerica_valida(self, db):
        p = _crear(db, cuenta_bancaria="12345678")
        assert p.cuenta_bancaria == "12345678"

    def test_iban_con_letras_se_acepta_y_se_guarda_en_mayusculas(self, db):
        p = _crear(db, cuenta_bancaria="es91 2100 0418 4502 0005 1332")
        assert p.cuenta_bancaria == "ES9121000418450200051332"

    def test_guiones_y_espacios_internos_se_quitan(self, db):
        p = _crear(db, cuenta_bancaria="1234-5678-9012")
        assert p.cuenta_bancaria == "123456789012"

    def test_caracter_invalido_es_422(self, db):
        with pytest.raises(HTTPException) as exc:
            _crear(db, cuenta_bancaria="1234#5678")
        assert exc.value.status_code == 422

    def test_longitud_7_es_422(self, db):
        with pytest.raises(HTTPException) as exc:
            _crear(db, cuenta_bancaria="1234567")
        assert exc.value.status_code == 422

    def test_longitud_35_es_422(self, db):
        with pytest.raises(HTTPException) as exc:
            _crear(db, cuenta_bancaria="1" * 35)
        assert exc.value.status_code == 422

    def test_longitud_8_y_34_son_validas(self, db):
        _crear(db, nombre="A", cuenta_bancaria="1" * 8)
        _crear(db, nombre="B", cuenta_bancaria="1" * 34)

    def test_cadena_vacia_se_guarda_como_null(self, db):
        p = _crear(db, cuenta_bancaria="")
        assert p.cuenta_bancaria is None

    def test_no_es_unica(self, db):
        _crear(db, nombre="A", cuenta_bancaria="12345678")
        _crear(db, nombre="B", cuenta_bancaria="12345678")


# ---------- T10: PUT con vacío borra, omitido conserva ----------

class TestT10Actualizacion:
    def test_put_con_cadena_vacia_borra_nit(self, db):
        a = _crear(db, nombre="A", nit="12345678", cuenta_bancaria="12345678")
        srv.actualizar_proveedor(db, a.id, nit="", cuenta_bancaria="")
        db.refresh(a)
        assert a.nit is None
        assert a.nit_normalizado is None
        assert a.cuenta_bancaria is None

    def test_put_sin_campo_conserva_valor(self, db):
        a = _crear(db, nombre="A", nit="12345678", cuenta_bancaria="12345678")
        srv.actualizar_proveedor(db, a.id, contacto="otro")
        db.refresh(a)
        assert a.nit == "12345678"
        assert a.cuenta_bancaria == "12345678"

    def test_put_nit_invalido_es_422_y_no_cambia_nada(self, db):
        a = _crear(db, nombre="A", nit="12345678")
        with pytest.raises(HTTPException) as exc:
            srv.actualizar_proveedor(db, a.id, nit="12 34")
        assert exc.value.status_code == 422
        db.refresh(a)
        assert a.nit == "12345678"


# ---------- T11: filtros ----------

class TestT11Filtros:
    def test_filtro_nit_es_exacto_sobre_normalizado(self, db):
        _crear(db, nombre="A", nit="12-345678")
        _crear(db, nombre="B", nit="99999999")
        resultado = srv.listar_proveedores(db, nit="12345678")
        assert [p.nombre for p in resultado] == ["A"]

    def test_filtro_nit_no_es_parcial(self, db):
        _crear(db, nombre="A", nit="12345678")
        assert srv.listar_proveedores(db, nit="1234") == []

    def test_filtro_nombre_sigue_siendo_parcial(self, db):
        _crear(db, nombre="Distribuidora Norte")
        resultado = srv.listar_proveedores(db, nombre="norte")
        assert len(resultado) == 1

    def test_filtro_nit_con_guiones_en_la_consulta_se_normaliza(self, db):
        _crear(db, nombre="A", nit="12345678")
        resultado = srv.listar_proveedores(db, nit="12-345-678")
        assert len(resultado) == 1
