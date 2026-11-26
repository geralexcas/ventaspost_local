"""
Tests de la Spec 006, Fase 4 (huecos): permisos completos y migración sobre base con suppliers.
T18 (caso faltante), T24. RF-060, RF-062.
"""
import sqlite3
import importlib

import pytest


RUTA = "/api/v1/proveedores"


# ---------- T24: vendedor recibe 403 en TODOS los endpoints de proveedores ----------

class TestT24PermisosCompletos:
    @pytest.fixture
    def proveedor_id(self, client, headers_admin):
        r = client.post(RUTA, headers=headers_admin,
                        json={"nombre": "Prov Permisos", "nit": "12345678"})
        return r.json()["id"]

    def test_vendedor_403_en_get_por_id(self, client, headers_vendedor, proveedor_id):
        r = client.get(f"{RUTA}/{proveedor_id}", headers=headers_vendedor)
        assert r.status_code == 403

    def test_vendedor_403_en_put(self, client, headers_vendedor, proveedor_id):
        r = client.put(f"{RUTA}/{proveedor_id}", headers=headers_vendedor, json={"nit": "99999999"})
        assert r.status_code == 403

    def test_vendedor_403_en_delete(self, client, headers_vendedor, proveedor_id):
        r = client.delete(f"{RUTA}/{proveedor_id}", headers=headers_vendedor)
        assert r.status_code == 403

    def test_vendedor_no_puede_modificar_el_nit_aunque_intente(self, client, headers_admin,
                                                               headers_vendedor, proveedor_id):
        client.put(f"{RUTA}/{proveedor_id}", headers=headers_vendedor, json={"nit": "99999999"})
        r = client.get(f"{RUTA}/{proveedor_id}", headers=headers_admin)
        assert r.json()["nit"] == "12345678"


# ---------- T18: migración sobre base que ya tiene suppliers ----------

@pytest.fixture
def modulo_007():
    return importlib.import_module("backend.app.migrations.007_rename_proveedores_to_suppliers")


class TestT18MigracionConSuppliersExistente:
    def test_up_no_altera_suppliers_si_ya_existe_y_no_hay_proveedores(self, tmp_path, modulo_007):
        """Caso: base donde suppliers ya existe y 'proveedores' no. up() no debe romper ni duplicar."""
        conn = sqlite3.connect(tmp_path / "ya_migrada.db")
        conn.execute("CREATE TABLE suppliers (id INTEGER PRIMARY KEY, nombre TEXT NOT NULL)")
        conn.execute("INSERT INTO suppliers (nombre) VALUES ('Existente')")
        conn.commit()
        try:
            modulo_007.up(conn)
            filas = conn.execute("SELECT nombre FROM suppliers").fetchall()
            assert filas == [("Existente",)]
        finally:
            conn.close()

    def test_up_no_pierde_datos_si_ambas_tablas_existen(self, tmp_path, modulo_007):
        """Ambas tablas presentes con datos: up() no debe borrar ni sobrescribir."""
        conn = sqlite3.connect(tmp_path / "ambas.db")
        conn.execute("CREATE TABLE proveedores (id INTEGER PRIMARY KEY, nombre TEXT)")
        conn.execute("CREATE TABLE suppliers (id INTEGER PRIMARY KEY, nombre TEXT)")
        conn.execute("INSERT INTO proveedores (nombre) VALUES ('Viejo')")
        conn.execute("INSERT INTO suppliers (nombre) VALUES ('Nuevo')")
        conn.commit()
        try:
            with pytest.raises(sqlite3.OperationalError):
                modulo_007.up(conn)
            assert conn.execute("SELECT nombre FROM proveedores").fetchall() == [("Viejo",)]
            assert conn.execute("SELECT nombre FROM suppliers").fetchall() == [("Nuevo",)]
        finally:
            conn.close()
