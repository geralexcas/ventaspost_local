"""
Tests de la Spec 006, Fase 1: migración 007 (renombrado proveedores -> suppliers) y respaldo.
RF-060, RF-064 (índices).
"""

import importlib
import os
import sqlite3

import pytest

from backend.app.migrations.backup import crear_respaldo


MIGRACION = "backend.app.migrations.007_rename_proveedores_to_suppliers"

COLUMNAS_ORIGINALES = [
    "id", "nombre", "contacto", "telefono", "email",
    "direccion", "condiciones_pago", "activo", "fecha_creacion",
]


def _modulo():
    return importlib.import_module(MIGRACION)


def _crear_esquema_previo(conn):
    """Crea la tabla proveedores tal como la deja la migración 005, con sus índices."""
    conn.execute("""
        CREATE TABLE proveedores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL UNIQUE,
            contacto TEXT,
            telefono TEXT,
            email TEXT,
            direccion TEXT,
            condiciones_pago TEXT,
            activo BOOLEAN NOT NULL DEFAULT 1,
            fecha_creacion DATETIME NOT NULL DEFAULT (datetime('now'))
        );
    """)
    conn.execute("CREATE UNIQUE INDEX idx_proveedores_nombre ON proveedores(nombre);")
    conn.execute("CREATE INDEX idx_proveedores_activo ON proveedores(activo);")
    conn.commit()


def _indices(conn, tabla):
    filas = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='index' AND tbl_name=? AND name NOT LIKE 'sqlite_%'",
        (tabla,),
    ).fetchall()
    return {f[0] for f in filas}


def _tabla_existe(conn, nombre):
    return conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (nombre,)
    ).fetchone() is not None


def _columnas(conn, tabla):
    return [fila[1] for fila in conn.execute(f"PRAGMA table_info({tabla})").fetchall()]


@pytest.fixture
def conn_previa(tmp_path):
    """Base con la tabla proveedores en su estado previo y dos filas de prueba."""
    conn = sqlite3.connect(tmp_path / "ventaspos.db")
    _crear_esquema_previo(conn)
    conn.execute(
        "INSERT INTO proveedores (nombre, contacto, telefono, email, direccion, condiciones_pago, activo) "
        "VALUES ('Proveedor A', 'Ana', '555-1', 'a@x.com', 'Calle 1', '30 dias', 1)"
    )
    conn.execute(
        "INSERT INTO proveedores (nombre, contacto, telefono, email, direccion, condiciones_pago, activo) "
        "VALUES ('Proveedor B', NULL, NULL, NULL, NULL, NULL, 0)"
    )
    conn.commit()
    yield conn
    conn.close()


# ---------- T1: respaldo ----------

class TestT1Respaldo:
    def test_crea_copia_con_sufijo_bak_y_fecha(self, tmp_path):
        origen = tmp_path / "ventaspos.db"
        origen.write_bytes(b"contenido de prueba")

        destino = crear_respaldo(str(origen))

        assert os.path.isfile(destino)
        assert os.path.basename(destino).startswith("ventaspos.db.bak-")
        assert os.path.dirname(destino) == str(tmp_path)
        with open(destino, "rb") as f:
            assert f.read() == b"contenido de prueba"

    def test_falla_si_el_origen_no_existe(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            crear_respaldo(str(tmp_path / "no_existe.db"))

    def test_no_crea_respaldo_si_falla_la_copia(self, tmp_path, monkeypatch):
        origen = tmp_path / "ventaspos.db"
        origen.write_bytes(b"x")

        def copia_fallida(*args, **kwargs):
            raise OSError("disco lleno")

        monkeypatch.setattr("backend.app.migrations.backup.shutil.copy2", copia_fallida)

        with pytest.raises(OSError):
            crear_respaldo(str(origen))
        assert not any(n.startswith("ventaspos.db.bak-") for n in os.listdir(tmp_path))


# ---------- T2: renombrado idempotente y eliminación de índices antiguos ----------

class TestT2Renombrado:
    def test_renombra_tabla_a_suppliers_y_conserva_datos(self, conn_previa):
        _modulo().up(conn_previa)

        assert _tabla_existe(conn_previa, "suppliers")
        assert not _tabla_existe(conn_previa, "proveedores")
        filas = conn_previa.execute(
            "SELECT nombre, activo FROM suppliers ORDER BY nombre"
        ).fetchall()
        assert filas == [("Proveedor A", 1), ("Proveedor B", 0)]

    def test_no_renombra_columnas(self, conn_previa):
        _modulo().up(conn_previa)

        columnas = _columnas(conn_previa, "suppliers")
        for col in COLUMNAS_ORIGINALES:
            assert col in columnas

    def test_elimina_indices_antiguos_y_crea_nuevos(self, conn_previa):
        _modulo().up(conn_previa)

        indices = _indices(conn_previa, "suppliers")
        assert "idx_proveedores_nombre" not in indices
        assert "idx_proveedores_activo" not in indices
        assert "idx_suppliers_activo" in indices

    def test_es_idempotente(self, conn_previa):
        _modulo().up(conn_previa)
        _modulo().up(conn_previa)

        assert _tabla_existe(conn_previa, "suppliers")
        total = conn_previa.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0]
        assert total == 2

    def test_no_hace_nada_si_no_existe_proveedores(self, tmp_path):
        conn = sqlite3.connect(tmp_path / "vacia.db")
        try:
            _modulo().up(conn)
            assert not _tabla_existe(conn, "suppliers")
        finally:
            conn.close()


# ---------- T3: columnas nuevas e índice único parcial de nit ----------

class TestT3ColumnasNuevas:
    def test_agrega_nit_nit_normalizado_y_cuenta_bancaria(self, conn_previa):
        _modulo().up(conn_previa)

        columnas = _columnas(conn_previa, "suppliers")
        assert "nit" in columnas
        assert "nit_normalizado" in columnas
        assert "cuenta_bancaria" in columnas

    def test_nuevas_columnas_son_nulas_en_filas_existentes(self, conn_previa):
        _modulo().up(conn_previa)

        valores = conn_previa.execute(
            "SELECT nit, nit_normalizado, cuenta_bancaria FROM suppliers"
        ).fetchall()
        assert valores == [(None, None, None), (None, None, None)]

    def test_indice_unico_parcial_rechaza_nit_normalizado_repetido(self, conn_previa):
        _modulo().up(conn_previa)
        conn_previa.execute(
            "UPDATE suppliers SET nit='12-345', nit_normalizado='12345' WHERE nombre='Proveedor A'"
        )
        conn_previa.commit()

        with pytest.raises(sqlite3.IntegrityError):
            conn_previa.execute(
                "UPDATE suppliers SET nit='12345', nit_normalizado='12345' WHERE nombre='Proveedor B'"
            )

    def test_varios_nulos_en_nit_normalizado_son_permitidos(self, conn_previa):
        _modulo().up(conn_previa)

        # Dos filas con nit_normalizado NULL no deben chocar con el índice parcial.
        conn_previa.execute("UPDATE suppliers SET nit_normalizado=NULL")
        conn_previa.commit()
        total = conn_previa.execute(
            "SELECT COUNT(*) FROM suppliers WHERE nit_normalizado IS NULL"
        ).fetchone()[0]
        assert total == 2


# ---------- T4: down() ----------

class TestT4Reversion:
    def test_down_renombra_suppliers_de_vuelta_a_proveedores(self, conn_previa):
        modulo = _modulo()
        modulo.up(conn_previa)
        modulo.down(conn_previa)

        assert _tabla_existe(conn_previa, "proveedores")
        assert not _tabla_existe(conn_previa, "suppliers")

    def test_down_conserva_datos(self, conn_previa):
        modulo = _modulo()
        modulo.up(conn_previa)
        modulo.down(conn_previa)

        total = conn_previa.execute("SELECT COUNT(*) FROM proveedores").fetchone()[0]
        assert total == 2

    def test_down_quita_columnas_nuevas(self, conn_previa):
        modulo = _modulo()
        modulo.up(conn_previa)
        modulo.down(conn_previa)

        columnas = _columnas(conn_previa, "proveedores")
        assert "nit" not in columnas
        assert "nit_normalizado" not in columnas
        assert "cuenta_bancaria" not in columnas

    def test_down_funciona_si_proveedores_ya_existe_vacia(self, conn_previa):
        """Caso real: create_all recrea 'proveedores' tras la migración. down() no debe fallar."""
        modulo = _modulo()
        modulo.up(conn_previa)
        conn_previa.execute(
            "CREATE TABLE proveedores (id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT)"
        )
        conn_previa.commit()

        modulo.down(conn_previa)

        assert _tabla_existe(conn_previa, "proveedores")
        assert not _tabla_existe(conn_previa, "suppliers")
        total = conn_previa.execute("SELECT COUNT(*) FROM proveedores").fetchone()[0]
        assert total == 2

    def test_down_restaura_indices_antiguos(self, conn_previa):
        modulo = _modulo()
        modulo.up(conn_previa)
        modulo.down(conn_previa)

        indices = _indices(conn_previa, "proveedores")
        assert "idx_proveedores_nombre" in indices
        assert "idx_proveedores_activo" in indices


# ---------- T6: modelo SQLAlchemy apunta a suppliers ----------

class TestT6Modelo:
    def test_modelo_usa_tabla_suppliers(self):
        from backend.app.models.proveedor import Proveedor
        assert Proveedor.__tablename__ == "suppliers"

    def test_modelo_tiene_columnas_nuevas(self):
        from backend.app.models.proveedor import Proveedor
        columnas = {c.name for c in Proveedor.__table__.columns}
        assert {"nit", "nit_normalizado", "cuenta_bancaria"} <= columnas

    def test_modelo_conserva_columnas_en_espanol(self):
        from backend.app.models.proveedor import Proveedor
        columnas = {c.name for c in Proveedor.__table__.columns}
        assert {"nombre", "contacto", "telefono", "email", "direccion",
                "condiciones_pago", "activo", "fecha_creacion"} <= columnas

    def test_create_all_sobre_base_migrada_no_choca(self, tmp_path):
        """Caso que antes fallaba: migrar y luego create_all no debe chocar con índices."""
        from sqlalchemy import create_engine
        from backend.app.db import Base
        from backend.app.migrations import aplicar_migraciones
        import backend.app.models  # noqa: F401  registra todos los modelos

        ruta = str(tmp_path / "migrada.db")
        aplicar_migraciones(ruta)
        motor = create_engine(f"sqlite:///{ruta}")
        Base.metadata.create_all(bind=motor)
        motor.dispose()


# ---------- T5: registro en el paquete de migraciones ----------

class TestT5Registro:
    def test_migracion_007_esta_registrada(self):
        from backend.app.migrations import MIGRACIONES_REGISTRADAS
        assert "007_rename_proveedores_to_suppliers" in MIGRACIONES_REGISTRADAS

    def test_migracion_007_va_despues_de_006(self):
        from backend.app.migrations import MIGRACIONES_REGISTRADAS
        assert MIGRACIONES_REGISTRADAS.index("007_rename_proveedores_to_suppliers") > \
            MIGRACIONES_REGISTRADAS.index("006_create_clientes")

    def test_aplicar_migraciones_crea_suppliers_en_base_nueva(self, tmp_path):
        from backend.app.migrations import aplicar_migraciones

        ruta = str(tmp_path / "nueva.db")
        aplicar_migraciones(ruta)

        conn = sqlite3.connect(ruta)
        try:
            assert _tabla_existe(conn, "suppliers")
            assert not _tabla_existe(conn, "proveedores")
        finally:
            conn.close()
