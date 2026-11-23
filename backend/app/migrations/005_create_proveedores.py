"""
Migración 005: Crear tabla proveedores.
Creación de la tabla proveedores para la Spec 003.
Constitución Punto 3: Datos en SQLite con migraciones versionadas.
"""
VERSION = "005_create_proveedores"
DESCRIPCION = "Crear tabla proveedores"

TABLE_NAME = "proveedores"

COLUMNS_SQL = f"""
CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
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
"""

INDEXES_SQL = [
    f"CREATE UNIQUE INDEX IF NOT EXISTS idx_proveedores_nombre ON {TABLE_NAME}(nombre);",
    f"CREATE INDEX IF NOT EXISTS idx_proveedores_activo ON {TABLE_NAME}(activo);",
]


def up(conn):
    """
    Ejecuta la creación de la tabla proveedores si no existe.

    Args:
        conn: Conexión sqlite3 activa.
    """
    cursor = conn.cursor() if hasattr(conn, "cursor") else conn

    # Verificar si la tabla ya existe
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (TABLE_NAME,),
    )
    if cursor.fetchone() is None:
        cursor.execute(COLUMNS_SQL.strip())
        for idx in INDEXES_SQL:
            cursor.execute(idx)
        conn.commit()
        print(f"✓ Tabla {TABLE_NAME} creada")


def down(conn):
    """
    Revierte la migración eliminando la tabla proveedores.

    Args:
        conn: Conexión sqlite3 activa.
    """
    cursor = conn.cursor() if hasattr(conn, "cursor") else conn
    cursor.execute(f"DROP TABLE IF EXISTS {TABLE_NAME};")
    conn.commit()
    print(f"✓ Tabla {TABLE_NAME} eliminada (reverso)")