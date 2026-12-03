"""
Tests de la Spec 007, Fase 1: esquema de recibos de venta.
Migración 009, modelos y restricciones de saldo.
RF-070, RF-071, RF-072, RF-074, RF-075, RF-077, D-12.
"""

import importlib
import sqlite3
from decimal import Decimal

import pytest


MIGRACION = "backend.app.migrations.009_sales_receipts"

TABLAS_NUEVAS = [
    "company_settings",
    "sales_receipts",
    "sales_receipt_lines",
    "sales_receipt_payments",
    "customer_payments",
    "payment_applications",
    "customer_refunds",
    "cash_movements",
]


def _modulo():
    return importlib.import_module(MIGRACION)


def _tabla_existe(conn, nombre):
    return conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (nombre,)
    ).fetchone() is not None


def _columnas(conn, tabla):
    return {fila[1]: fila for fila in conn.execute(f"PRAGMA table_info({tabla})").fetchall()}


def _tipo_columna(conn, tabla, columna):
    """Devuelve el tipo declarado de una columna en SQLite (en mayúsculas)."""
    return _columnas(conn, tabla)[columna][2].upper()


def _sql_tabla(conn, tabla):
    fila = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (tabla,)
    ).fetchone()
    return fila[0] if fila else ""


def _esquema_previo(conn):
    """Estado de la base tras la migración 008: articles sin taxable, clientes con limite_credito FLOAT."""
    conn.executescript("""
        CREATE TABLE suppliers (id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT NOT NULL UNIQUE);
        CREATE TABLE articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code VARCHAR(50) NOT NULL UNIQUE,
            name VARCHAR(200) NOT NULL,
            cost NUMERIC(15, 2) NOT NULL,
            price NUMERIC(15, 2) NOT NULL,
            stock NUMERIC(15, 3) NOT NULL DEFAULT 0.000,
            minimum_stock NUMERIC(15, 3) NOT NULL DEFAULT 0.000,
            unit_of_measure VARCHAR(20) NOT NULL,
            active BOOLEAN NOT NULL DEFAULT 1,
            supplier_id INTEGER REFERENCES suppliers(id),
            serial_tracked BOOLEAN NOT NULL DEFAULT 0
        );
        CREATE TABLE clientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre VARCHAR(255) NOT NULL UNIQUE,
            contacto VARCHAR(255),
            telefono VARCHAR(50),
            email VARCHAR(255),
            direccion VARCHAR(500),
            limite_credito FLOAT NOT NULL DEFAULT 0.0,
            activo BOOLEAN NOT NULL DEFAULT 1,
            fecha_creacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.execute("INSERT INTO suppliers (nombre) VALUES ('Proveedor X')")
    conn.execute(
        "INSERT INTO articles (code, name, cost, price, stock, minimum_stock, unit_of_measure, supplier_id) "
        "VALUES ('ART-1', 'Pantalla', 10.50, 15.00, 4.000, 1.000, 'pza', 1)"
    )
    conn.execute(
        "INSERT INTO clientes (nombre, limite_credito) VALUES ('Cliente A', 1500.5)"
    )
    conn.execute(
        "INSERT INTO clientes (nombre, limite_credito) VALUES ('Cliente B', 0.0)"
    )
    conn.commit()


@pytest.fixture
def conn(tmp_path):
    c = sqlite3.connect(tmp_path / "ventaspos.db")
    _esquema_previo(c)
    yield c
    c.close()


# --- T1 / T2: tablas nuevas, columnas y conversión de tipos ---

def test_up_crea_las_ocho_tablas_nuevas(conn):
    _modulo().up(conn)
    for tabla in TABLAS_NUEVAS:
        assert _tabla_existe(conn, tabla), f"falta la tabla {tabla}"


def test_customer_payments_no_tiene_receipt_id(conn):
    _modulo().up(conn)
    assert "receipt_id" not in _columnas(conn, "customer_payments")


def test_customer_refunds_y_cash_movements_existen_con_columnas_clave(conn):
    _modulo().up(conn)
    assert {"customer_id", "receipt_id", "amount", "user_id", "fecha", "motivo"} <= set(
        _columnas(conn, "customer_refunds")
    )
    assert {"tipo", "amount", "origen", "referencia_id", "user_id", "fecha"} <= set(
        _columnas(conn, "cash_movements")
    )


def test_payment_applications_tiene_columnas_fifo(conn):
    _modulo().up(conn)
    assert {"payment_id", "receipt_id", "amount", "fecha"} <= set(
        _columnas(conn, "payment_applications")
    )


def test_articles_gana_taxable_por_defecto_verdadero(conn):
    _modulo().up(conn)
    assert "taxable" in _columnas(conn, "articles")
    conn.execute("INSERT INTO articles (code, name, cost, price, unit_of_measure) VALUES ('ART-2','X',1,2,'pza')")
    taxable = conn.execute("SELECT taxable FROM articles WHERE code='ART-2'").fetchone()[0]
    assert taxable == 1


def test_clientes_gana_saldo_pendiente_en_cero(conn):
    _modulo().up(conn)
    assert "saldo_pendiente" in _columnas(conn, "clientes")
    saldo = conn.execute("SELECT saldo_pendiente FROM clientes WHERE nombre='Cliente A'").fetchone()[0]
    assert Decimal(str(saldo)) == Decimal("0")


def test_limite_credito_pasa_de_float_a_numeric(conn):
    _modulo().up(conn)
    assert _tipo_columna(conn, "clientes", "limite_credito") == "NUMERIC(15,2)"


def test_limite_credito_conserva_los_valores_existentes(conn):
    _modulo().up(conn)
    fila = conn.execute("SELECT limite_credito FROM clientes WHERE nombre='Cliente A'").fetchone()
    assert Decimal(str(fila[0])) == Decimal("1500.50")
    fila = conn.execute("SELECT limite_credito FROM clientes WHERE nombre='Cliente B'").fetchone()
    assert Decimal(str(fila[0])) == Decimal("0.00")


def test_company_settings_guarda_clave_valor(conn):
    _modulo().up(conn)
    columnas = _columnas(conn, "company_settings")
    assert "clave" in columnas and "valor" in columnas


def test_sales_receipts_tiene_numero_unico_y_campos_de_totales(conn):
    _modulo().up(conn)
    columnas = set(_columnas(conn, "sales_receipts"))
    esperadas = {
        "id", "numero", "customer_id", "user_id", "status", "subtotal_bruto",
        "descuento", "base_gravada", "subtotal_exento", "iva", "total", "fecha",
    }
    assert esperadas <= columnas
    assert "UNIQUE" in _sql_tabla(conn, "sales_receipts").upper() or conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='index' AND tbl_name='sales_receipts' "
        "AND sql LIKE '%numero%' AND sql LIKE '%UNIQUE%'"
    ).fetchone() is not None


def test_importes_de_recibos_son_numeric(conn):
    _modulo().up(conn)
    for columna in ["subtotal_bruto", "descuento", "base_gravada", "subtotal_exento", "iva", "total"]:
        assert _tipo_columna(conn, "sales_receipts", columna) == "NUMERIC(15,2)", columna


def test_sales_receipt_lines_guarda_tasa_y_taxable_del_momento(conn):
    _modulo().up(conn)
    columnas = set(_columnas(conn, "sales_receipt_lines"))
    assert {
        "receipt_id", "article_id", "quantity", "unit_price", "taxable", "tax_rate",
        "importe_bruto", "parte_descuento", "iva", "line_total",
    } <= columnas


def test_sales_receipt_payments_tiene_tipo_y_amount(conn):
    _modulo().up(conn)
    assert {"receipt_id", "tipo", "amount", "fecha"} <= set(
        _columnas(conn, "sales_receipt_payments")
    )


def test_up_es_idempotente(conn):
    modulo = _modulo()
    modulo.up(conn)
    modulo.up(conn)
    for tabla in TABLAS_NUEVAS:
        assert _tabla_existe(conn, tabla)
    assert list(_columnas(conn, "articles")).count("taxable") == 1
    assert list(_columnas(conn, "clientes")).count("saldo_pendiente") == 1


def test_up_no_pierde_datos_existentes(conn):
    _modulo().up(conn)
    nombres = [f[0] for f in conn.execute("SELECT nombre FROM clientes ORDER BY id").fetchall()]
    assert nombres == ["Cliente A", "Cliente B"]
    assert conn.execute("SELECT COUNT(*) FROM articles").fetchone()[0] == 1


# --- T3: down() sin perder datos de artículos ni clientes ---

def test_down_revierte_tablas_nuevas(conn):
    modulo = _modulo()
    modulo.up(conn)
    modulo.down(conn)
    for tabla in TABLAS_NUEVAS:
        assert not _tabla_existe(conn, tabla), f"sigue existiendo {tabla}"


def test_down_conserva_articulos_y_clientes(conn):
    modulo = _modulo()
    modulo.up(conn)
    modulo.down(conn)
    assert conn.execute("SELECT COUNT(*) FROM articles").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM clientes").fetchone()[0] == 2
    assert "taxable" not in _columnas(conn, "articles")
    assert "saldo_pendiente" not in _columnas(conn, "clientes")


def test_down_conserva_limite_credito(conn):
    modulo = _modulo()
    modulo.up(conn)
    modulo.down(conn)
    fila = conn.execute("SELECT limite_credito FROM clientes WHERE nombre='Cliente A'").fetchone()
    assert Decimal(str(fila[0])) == Decimal("1500.50")


# --- T4 / T5: modelos y restricción saldo_pendiente >= 0 ---

def test_modelos_nuevos_se_importan_desde_el_paquete():
    from backend.app.models import (
        CompanySetting,
        SalesReceipt,
        SalesReceiptLine,
        SalesReceiptPayment,
        CustomerPayment,
        PaymentApplication,
        CustomerRefund,
        CashMovement,
    )
    assert SalesReceipt.__tablename__ == "sales_receipts"
    assert CompanySetting.__tablename__ == "company_settings"
    assert SalesReceiptLine.__tablename__ == "sales_receipt_lines"
    assert SalesReceiptPayment.__tablename__ == "sales_receipt_payments"
    assert CustomerPayment.__tablename__ == "customer_payments"
    assert PaymentApplication.__tablename__ == "payment_applications"
    assert CustomerRefund.__tablename__ == "customer_refunds"
    assert CashMovement.__tablename__ == "cash_movements"


def test_customer_payment_modelo_no_tiene_receipt_id():
    from backend.app.models import CustomerPayment
    assert "receipt_id" not in CustomerPayment.__table__.columns


def test_article_y_cliente_tienen_campos_nuevos():
    from backend.app.models import Article, Cliente
    assert "taxable" in Article.__table__.columns
    assert "saldo_pendiente" in Cliente.__table__.columns
    assert str(Cliente.__table__.columns["limite_credito"].type).upper().startswith("NUMERIC")


def test_saldo_pendiente_no_admite_negativos_en_bd(conn):
    _modulo().up(conn)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE clientes SET saldo_pendiente = -0.01 WHERE nombre='Cliente A'")


def test_saldo_pendiente_no_admite_negativos_en_modelo(test_db):
    from backend.app.models import Cliente
    cliente = Cliente(nombre="Negativo", limite_credito=Decimal("0"), saldo_pendiente=Decimal("-1.00"))
    test_db.add(cliente)
    with pytest.raises(Exception):
        test_db.flush()
    test_db.rollback()


def test_migraciones_registran_009():
    from backend.app.migrations import MIGRACIONES_REGISTRADAS
    assert "009_sales_receipts" in MIGRACIONES_REGISTRADAS
