"""
Tests de la Spec 006, Fase 6 (cierre): respaldo previo a migrar en el arranque.
RF-060: antes de aplicar migraciones se copia la base a ventaspos.db.bak-<fecha>;
si la copia falla, la migración no se ejecuta.
"""

import os
import sqlite3
from unittest.mock import patch

import pytest


def _base_con_proveedores(ruta):
    conn = sqlite3.connect(ruta)
    conn.execute(
        "CREATE TABLE proveedores (id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "nombre TEXT NOT NULL, activo BOOLEAN DEFAULT 1)"
    )
    conn.execute("INSERT INTO proveedores (nombre) VALUES ('Original')")
    conn.commit()
    conn.close()


class TestRespaldoEnArranque:

    def test_arranque_crea_respaldo_antes_de_migrar(self, tmp_path):
        from backend.app.migrations import aplicar_migraciones_con_respaldo

        ruta = str(tmp_path / "ventaspos.db")
        _base_con_proveedores(ruta)

        aplicadas = aplicar_migraciones_con_respaldo(ruta)

        assert "007_rename_proveedores_to_suppliers" in aplicadas
        respaldos = [n for n in os.listdir(tmp_path) if n.startswith("ventaspos.db.bak-")]
        assert len(respaldos) == 1

    def test_respaldo_conserva_el_estado_previo(self, tmp_path):
        from backend.app.migrations import aplicar_migraciones_con_respaldo

        ruta = str(tmp_path / "ventaspos.db")
        _base_con_proveedores(ruta)

        aplicar_migraciones_con_respaldo(ruta)

        respaldo = next(
            str(tmp_path / n) for n in os.listdir(tmp_path) if n.startswith("ventaspos.db.bak-")
        )
        conn = sqlite3.connect(respaldo)
        tablas = {f[0] for f in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        conn.close()
        assert "proveedores" in tablas
        assert "suppliers" not in tablas

    def test_si_falla_el_respaldo_no_se_migra(self, tmp_path):
        from backend.app.migrations import aplicar_migraciones_con_respaldo

        ruta = str(tmp_path / "ventaspos.db")
        _base_con_proveedores(ruta)

        with patch("backend.app.migrations.backup.shutil.copy2", side_effect=OSError("disco lleno")):
            with pytest.raises(OSError):
                aplicar_migraciones_con_respaldo(ruta)

        conn = sqlite3.connect(ruta)
        tablas = {f[0] for f in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        conn.close()
        assert "proveedores" in tablas
        assert "suppliers" not in tablas

    def test_base_nueva_sin_pendientes_no_crea_respaldo(self, tmp_path):
        from backend.app.migrations import aplicar_migraciones, aplicar_migraciones_con_respaldo

        ruta = str(tmp_path / "ventaspos.db")
        aplicar_migraciones(ruta)

        aplicadas = aplicar_migraciones_con_respaldo(ruta)

        assert aplicadas == []
        assert not any(n.startswith("ventaspos.db.bak-") for n in os.listdir(tmp_path))
