"""
Migración 008: Compra de artículos y números de serie.
Spec 005, RF-020 y RF-021.
Constitución Punto 3: Datos en SQLite con migraciones versionadas.
"""
VERSION = "008_article_purchase_and_serials"
DESCRIPCION = "Añadir supplier_id y serial_tracked a articles; crear serial_numbers"

TABLA_ARTICULOS = "articles"
TABLA_SERIALES = "serial_numbers"

COLUMNAS_NUEVAS_SQL = {
    "supplier_id": f"ALTER TABLE {TABLA_ARTICULOS} ADD COLUMN supplier_id INTEGER REFERENCES suppliers(id);",
    "serial_tracked": f"ALTER TABLE {TABLA_ARTICULOS} ADD COLUMN serial_tracked BOOLEAN NOT NULL DEFAULT 0;",
}

TABLA_SERIALES_SQL = f"""
CREATE TABLE IF NOT EXISTS {TABLA_SERIALES} (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id INTEGER NOT NULL REFERENCES {TABLA_ARTICULOS}(id),
    serial TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'in_stock' CHECK (status IN ('in_stock', 'sold', 'removed')),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""

INDICES_SQL = [
    f"CREATE UNIQUE INDEX IF NOT EXISTS idx_serial_numbers_serial_in_stock "
    f"ON {TABLA_SERIALES}(serial) WHERE status = 'in_stock';",
    f"CREATE INDEX IF NOT EXISTS idx_serial_numbers_article_id ON {TABLA_SERIALES}(article_id);",
    f"CREATE INDEX IF NOT EXISTS idx_serial_numbers_status ON {TABLA_SERIALES}(status);",
]


def _existe_tabla(cursor, nombre):
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (nombre,))
    return cursor.fetchone() is not None


def _columnas(cursor, tabla):
    return [fila[1] for fila in cursor.execute(f"PRAGMA table_info({tabla})").fetchall()]


def up(conn):
    """
    Añade supplier_id y serial_tracked a articles y crea serial_numbers con sus índices.
    Idempotente: no vuelve a añadir columnas ni tablas existentes.

    Args:
        conn: Conexión sqlite3 activa.
    """
    cursor = conn.cursor() if hasattr(conn, "cursor") else conn

    columnas = _columnas(cursor, TABLA_ARTICULOS)
    for nombre, sentencia in COLUMNAS_NUEVAS_SQL.items():
        if nombre not in columnas:
            cursor.execute(sentencia)

    cursor.execute(TABLA_SERIALES_SQL.strip())
    for indice in INDICES_SQL:
        cursor.execute(indice)

    conn.commit()
    print(f"✓ Migración {VERSION} aplicada")


def down(conn):
    """
    Revierte la migración: elimina serial_numbers y las columnas añadidas a articles.

    Args:
        conn: Conexión sqlite3 activa.
    """
    cursor = conn.cursor() if hasattr(conn, "cursor") else conn

    cursor.execute(f"DROP TABLE IF EXISTS {TABLA_SERIALES};")

    columnas = _columnas(cursor, TABLA_ARTICULOS)
    for nombre in COLUMNAS_NUEVAS_SQL:
        if nombre in columnas:
            cursor.execute(f"ALTER TABLE {TABLA_ARTICULOS} DROP COLUMN {nombre};")

    conn.commit()
    print(f"✓ Migración {VERSION} revertida")
