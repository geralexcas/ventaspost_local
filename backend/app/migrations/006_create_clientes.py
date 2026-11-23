"""
Migración 006: Crear tabla clientes.
Creación de la tabla clientes para la Spec 003.
Constitución Punto 3: Datos en SQLite con migraciones versionadas.
"""
VERSION = "006_create_clientes"
DESCRIPCION = "Crear tabla clientes"

TABLE_NAME = "clientes"

COLUMNS_SQL = f"""
CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    contacto TEXT,
    telefono TEXT,
    email TEXT,
    direccion TEXT,
    limite_credito REAL NOT NULL DEFAULT 0.0,
    activo BOOLEAN NOT NULL DEFAULT 1,
    fecha_creacion DATETIME NOT NULL DEFAULT (datetime('now'))
);
"""

INDEXES_SQL = [
    f"CREATE UNIQUE INDEX IF NOT EXISTS idx_clientes_email ON {TABLE_NAME}(email);",
    f"CREATE INDEX IF NOT EXISTS idx_clientes_nombre ON {TABLE_NAME}(nombre);",
    f"CREATE INDEX IF NOT EXISTS idx_clientes_activo ON {TABLE_NAME}(activo);",
]


def up(conn):
    """
    Ejecuta la creación de la tabla clientes si no existe.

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
    Revierte la migración eliminando la tabla clientes.

    Args:
        conn: Conexión sqlite3 activa.
    """
    cursor = conn.cursor() if hasattr(conn, "cursor") else conn
    cursor.execute(f"DROP TABLE IF EXISTS {TABLE_NAME};")
    conn.commit()
    print(f"✓ Tabla {TABLE_NAME} eliminada (reverso)")