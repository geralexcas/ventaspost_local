"""
Migración 002: Renombrar tablas de negocio al inglés.
articulos -> articles, movimientos_inventario -> inventory_movements.
SQLite actualiza automáticamente las claves foráneas que referencian las tablas renombradas.
Constitución Punto 3: Datos en SQLite con migraciones versionadas.
"""

VERSION = "002_rename_tables_to_english"
DESCRIPCION = "Renombrar tablas articulos y movimientos_inventario a articles e inventory_movements"

RENOMBRADOS = [
    ("articulos", "articles"),
    ("movimientos_inventario", "inventory_movements"),
]


def _existe_tabla(cursor, nombre):
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (nombre,))
    return cursor.fetchone() is not None


def up(conn):
    """
    Renombra las tablas si existen con el nombre antiguo y no existe aún el nuevo.

    Args:
        conn: Conexión sqlite3 activa.
    """
    cursor = conn.cursor() if hasattr(conn, "cursor") else conn

    for antiguo, nuevo in RENOMBRADOS:
        if _existe_tabla(cursor, antiguo) and not _existe_tabla(cursor, nuevo):
            cursor.execute(f"ALTER TABLE {antiguo} RENAME TO {nuevo};")

    if hasattr(conn, "commit"):
        conn.commit()


def down(conn):
    """
    Revierte el renombrado de tablas.
    """
    cursor = conn.cursor() if hasattr(conn, "cursor") else conn

    for antiguo, nuevo in RENOMBRADOS:
        if _existe_tabla(cursor, nuevo) and not _existe_tabla(cursor, antiguo):
            cursor.execute(f"ALTER TABLE {nuevo} RENAME TO {antiguo};")

    if hasattr(conn, "commit"):
        conn.commit()
