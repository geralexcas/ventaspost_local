"""
Migración 010: vínculo de números de serie vendidos con su recibo.
Spec 007, RF-076 y RF-077: al anular un recibo hay que saber qué seriales devolver a in_stock.
Constitución Punto 3: Datos en SQLite con migraciones versionadas.
"""
VERSION = "010_serial_sold_receipt"
DESCRIPCION = "Añadir sold_receipt_id a serial_numbers"

TABLA = "serial_numbers"
COLUMNA = "sold_receipt_id"
SENTENCIA_ADD = f"ALTER TABLE {TABLA} ADD COLUMN {COLUMNA} INTEGER REFERENCES sales_receipts(id);"
INDICE = f"CREATE INDEX IF NOT EXISTS idx_serial_numbers_sold_receipt_id ON {TABLA}({COLUMNA});"


def _columnas(cursor):
    return [fila[1] for fila in cursor.execute(f"PRAGMA table_info({TABLA})").fetchall()]


def up(conn):
    """
    Añade sold_receipt_id a serial_numbers con su índice. Idempotente.

    Args:
        conn: Conexión sqlite3 activa.
    """
    cursor = conn.cursor() if hasattr(conn, "cursor") else conn
    if COLUMNA not in _columnas(cursor):
        cursor.execute(SENTENCIA_ADD)
    cursor.execute(INDICE)
    conn.commit()
    print(f"✓ Migración {VERSION} aplicada")


def down(conn):
    """
    Revierte la migración: elimina sold_receipt_id de serial_numbers.

    Args:
        conn: Conexión sqlite3 activa.
    """
    cursor = conn.cursor() if hasattr(conn, "cursor") else conn
    cursor.execute("DROP INDEX IF EXISTS idx_serial_numbers_sold_receipt_id;")
    if COLUMNA in _columnas(cursor):
        cursor.execute(f"ALTER TABLE {TABLA} DROP COLUMN {COLUMNA};")
    conn.commit()
    print(f"✓ Migración {VERSION} revertida")
