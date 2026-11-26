"""
Tests de la Spec 005, Fase 1: modelos y migración 008.
Cubre T1 a T4:
- T1: migración 008 (columnas supplier_id y serial_tracked, tabla serial_numbers, índice único parcial).
- T2: modelo SerialNumber registrado.
- T3: Article con supplier_id y serial_tracked, y relación con el proveedor.
- T4: migraciones aplicadas y verificadas en SQLite.
RF-020, RF-021
"""

import sqlite3

import pytest


def _columnas(conn, tabla):
    return {fila[1]: fila for fila in conn.execute(f"PRAGMA table_info({tabla})").fetchall()}


def _tabla_existe(conn, tabla):
    return conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (tabla,)
    ).fetchone() is not None


def _indices(conn, tabla):
    return {fila[1] for fila in conn.execute(f"PRAGMA index_list({tabla})").fetchall()}


@pytest.fixture
def base_migrada(tmp_path):
    """Base SQLite con todas las migraciones aplicadas (incluida la 008)."""
    from backend.app.migrations import aplicar_migraciones

    ruta = str(tmp_path / "ventaspos.db")
    aplicar_migraciones(ruta)
    conn = sqlite3.connect(ruta)
    conn.execute("PRAGMA foreign_keys = ON")
    yield conn
    conn.close()


class TestT1Migracion008:
    """T1 | RF-020, RF-021 | Hecho cuando: la migración 008 crea lo que exige la spec."""

    def test_migracion_008_esta_registrada_despues_de_007(self):
        from backend.app.migrations import MIGRACIONES_REGISTRADAS

        assert "008_article_purchase_and_serials" in MIGRACIONES_REGISTRADAS
        assert MIGRACIONES_REGISTRADAS.index("008_article_purchase_and_serials") > \
            MIGRACIONES_REGISTRADAS.index("007_rename_proveedores_to_suppliers")

    def test_articles_tiene_supplier_id_y_serial_tracked(self, base_migrada):
        columnas = _columnas(base_migrada, "articles")
        assert "supplier_id" in columnas
        assert "serial_tracked" in columnas

    def test_supplier_id_es_nullable_sin_default(self, base_migrada):
        fila = _columnas(base_migrada, "articles")["supplier_id"]
        notnull = fila[3]
        assert notnull == 0

    def test_serial_tracked_no_nulo_con_default_cero(self, base_migrada):
        fila = _columnas(base_migrada, "articles")["serial_tracked"]
        notnull, default = fila[3], fila[4]
        assert notnull == 1
        assert str(default) in ("0", "'0'")

    def test_crea_tabla_serial_numbers_con_columnas_de_la_spec(self, base_migrada):
        assert _tabla_existe(base_migrada, "serial_numbers")
        columnas = set(_columnas(base_migrada, "serial_numbers"))
        assert {"id", "article_id", "serial", "status", "created_at"} <= columnas

    def test_serial_numbers_tiene_indices_de_la_spec(self, base_migrada):
        indices = _indices(base_migrada, "serial_numbers")
        assert any("article_id" in n for n in indices) or \
            any("article" in n for n in indices)
        assert any("status" in n for n in indices)

    def test_indice_unico_parcial_solo_para_in_stock(self, base_migrada):
        base_migrada.execute(
            "INSERT INTO articles (code, name, cost, price, unit_of_measure) "
            "VALUES ('ART-1', 'A', 1, 1, 'unidad')"
        )
        base_migrada.execute(
            "INSERT INTO articles (code, name, cost, price, unit_of_measure) "
            "VALUES ('ART-2', 'B', 1, 1, 'unidad')"
        )
        base_migrada.execute(
            "INSERT INTO serial_numbers (article_id, serial, status) "
            "VALUES (1, 'SN-001', 'in_stock')"
        )
        with pytest.raises(sqlite3.IntegrityError):
            base_migrada.execute(
                "INSERT INTO serial_numbers (article_id, serial, status) "
                "VALUES (2, 'SN-001', 'in_stock')"
            )

    def test_serial_repetido_permitido_si_el_anterior_no_esta_in_stock(self, base_migrada):
        base_migrada.execute(
            "INSERT INTO articles (code, name, cost, price, unit_of_measure) "
            "VALUES ('ART-1', 'A', 1, 1, 'unidad')"
        )
        base_migrada.execute(
            "INSERT INTO serial_numbers (article_id, serial, status) "
            "VALUES (1, 'SN-009', 'removed')"
        )
        base_migrada.execute(
            "INSERT INTO serial_numbers (article_id, serial, status) "
            "VALUES (1, 'SN-009', 'in_stock')"
        )
        base_migrada.commit()

    def test_status_por_defecto_es_in_stock(self, base_migrada):
        base_migrada.execute(
            "INSERT INTO articles (code, name, cost, price, unit_of_measure) "
            "VALUES ('ART-1', 'A', 1, 1, 'unidad')"
        )
        base_migrada.execute(
            "INSERT INTO serial_numbers (article_id, serial) VALUES (1, 'SN-100')"
        )
        status = base_migrada.execute(
            "SELECT status FROM serial_numbers WHERE serial='SN-100'"
        ).fetchone()[0]
        assert status == "in_stock"


class TestT1Idempotencia:
    """T1 | RF-020 | Hecho cuando: volver a aplicar la migración no falla ni duplica nada."""

    def test_up_es_idempotente(self, tmp_path):
        from backend.app.migrations import aplicar_migraciones
        import importlib

        ruta = str(tmp_path / "ventaspos.db")
        aplicar_migraciones(ruta)
        modulo = importlib.import_module("backend.app.migrations.008_article_purchase_and_serials")

        conn = sqlite3.connect(ruta)
        try:
            modulo.up(conn)
            modulo.up(conn)
            columnas = _columnas(conn, "articles")
            assert list(columnas).count("supplier_id") == 1
            assert list(columnas).count("serial_tracked") == 1
        finally:
            conn.close()


class TestT1Reversion:
    """T1 | RF-020 | Hecho cuando: down() revierte los cambios de la 008."""

    def test_down_elimina_tabla_serial_numbers(self, tmp_path):
        from backend.app.migrations import aplicar_migraciones
        import importlib

        ruta = str(tmp_path / "ventaspos.db")
        aplicar_migraciones(ruta)
        modulo = importlib.import_module("backend.app.migrations.008_article_purchase_and_serials")

        conn = sqlite3.connect(ruta)
        try:
            modulo.down(conn)
            assert not _tabla_existe(conn, "serial_numbers")
            columnas = _columnas(conn, "articles")
            assert "supplier_id" not in columnas
            assert "serial_tracked" not in columnas
        finally:
            conn.close()


class TestT1DatosExistentes:
    """T1 | RF-020 | Hecho cuando: los artículos previos quedan sin impacto."""

    def test_articulos_previos_quedan_sin_rastreo_y_sin_proveedor(self, tmp_path):
        from backend.app.migrations import aplicar_migraciones
        import importlib

        ruta = str(tmp_path / "ventaspos.db")
        aplicar_migraciones(ruta)

        conn = sqlite3.connect(ruta)
        try:
            conn.execute(
                "DELETE FROM _migraciones WHERE version = '008_article_purchase_and_serials'"
            )
            conn.execute("DROP TABLE IF EXISTS serial_numbers")
            conn.execute(
                "ALTER TABLE articles DROP COLUMN supplier_id"
            )
            conn.execute(
                "ALTER TABLE articles DROP COLUMN serial_tracked"
            )
            conn.execute(
                "INSERT INTO articles (code, name, cost, price, unit_of_measure) "
                "VALUES ('ART-PREV', 'Previo', 5, 9, 'unidad')"
            )
            conn.commit()
        finally:
            conn.close()

        modulo = importlib.import_module("backend.app.migrations.008_article_purchase_and_serials")
        conn = sqlite3.connect(ruta)
        try:
            modulo.up(conn)
            fila = conn.execute(
                "SELECT supplier_id, serial_tracked, name FROM articles WHERE code='ART-PREV'"
            ).fetchone()
            assert fila[0] is None
            assert fila[1] == 0
            assert fila[2] == "Previo"
        finally:
            conn.close()


class TestT2ModeloSerialNumber:
    """T2 | RF-021 | Hecho cuando: SerialNumber existe, está registrado y mapea la tabla."""

    def test_modelo_existe_y_apunta_a_serial_numbers(self):
        from backend.app.models.serial_number import SerialNumber

        assert SerialNumber.__tablename__ == "serial_numbers"

    def test_modelo_registrado_en_paquete(self):
        from backend.app import models

        assert "SerialNumber" in models.__all__

    def test_columnas_del_modelo(self):
        from backend.app.models.serial_number import SerialNumber

        columnas = {c.name for c in SerialNumber.__table__.columns}
        assert {"id", "article_id", "serial", "status", "created_at"} <= columnas

    def test_status_valores_permitidos(self):
        from backend.app.models.serial_number import SerialNumber

        assert SerialNumber.ESTADOS == ("in_stock", "sold", "removed")


class TestT3ArticleConCompra:
    """T3 | RF-020 | Hecho cuando: Article expone supplier_id, serial_tracked y la relación."""

    def test_article_tiene_columnas_nuevas(self):
        from backend.app.models.articles import Article

        columnas = {c.name for c in Article.__table__.columns}
        assert "supplier_id" in columnas
        assert "serial_tracked" in columnas

    def test_supplier_id_apunta_a_suppliers(self):
        from backend.app.models.articles import Article

        fks = [fk.target_fullname for fk in Article.__table__.columns["supplier_id"].foreign_keys]
        assert fks == ["suppliers.id"]

    def test_serial_tracked_por_defecto_false(self):
        from backend.app.models.articles import Article

        columna = Article.__table__.columns["serial_tracked"]
        assert columna.default is not None
        assert columna.default.arg is False

    def test_relacion_con_proveedor_y_seriales(self):
        from backend.app.models.articles import Article

        assert hasattr(Article, "proveedor")
        assert hasattr(Article, "serials")


class TestT4VerificacionSQLite:
    """T4 | RF-020, RF-021 | Hecho cuando: las migraciones se aplican sobre base vacía y sobre base con datos."""

    def test_base_nueva_tiene_todo_el_esquema(self, tmp_path):
        from backend.app.migrations import aplicar_migraciones

        ruta = str(tmp_path / "nueva.db")
        aplicadas = aplicar_migraciones(ruta)

        assert "008_article_purchase_and_serials" in aplicadas
        conn = sqlite3.connect(ruta)
        try:
            assert _tabla_existe(conn, "serial_numbers")
            assert "supplier_id" in _columnas(conn, "articles")
        finally:
            conn.close()

    def test_migrar_base_con_articulos_no_pierde_datos(self, tmp_path):
        from backend.app.migrations import aplicar_migraciones

        ruta = str(tmp_path / "con_datos.db")
        aplicar_migraciones(ruta)
        conn = sqlite3.connect(ruta)
        conn.execute(
            "INSERT INTO articles (code, name, cost, price, unit_of_measure, stock) "
            "VALUES ('ART-X', 'Conservar', 2, 3, 'unidad', 4)"
        )
        conn.commit()
        conn.close()

        aplicar_migraciones(ruta)

        conn = sqlite3.connect(ruta)
        try:
            fila = conn.execute(
                "SELECT name, stock FROM articles WHERE code='ART-X'"
            ).fetchone()
            assert fila == ("Conservar", 4)
        finally:
            conn.close()
