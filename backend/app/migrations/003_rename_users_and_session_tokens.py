"""
Migración 003: Renombrar tablas usuarios y tokens_sesion al inglés.
usuarios -> users, tokens_sesion -> session_tokens.
SQLite actualiza automáticamente las claves foráneas que referencian las tablas renombradas.
Constitución Punto 3: Datos en SQLite con migraciones versionadas.
"""

VERSION = "003_rename_users_and_session_tokens"
DESCRIPCION = "Renombrar tablas usuarios y tokens_sesion a users y session_tokens"

RENOMBRADOS = [
    ("usuarios", "users"),
    ("tokens_sesion", "session_tokens"),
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
