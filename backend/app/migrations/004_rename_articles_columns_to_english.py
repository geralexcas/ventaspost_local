"""
Migración 004: Renombrar columnas de articles e inventory_movements al inglés.
Spec 002 versión 1.2 (convención de nombres en inglés).
SQLite actualiza automáticamente los índices y claves foráneas que usan las columnas renombradas.
Constitución Punto 3: Datos en SQLite con migraciones versionadas.
"""

VERSION = "004_rename_articles_columns_to_english"
DESCRIPCION = "Renombrar columnas de articles e inventory_movements a inglés"

COLUMNAS = {
    "articles": [
        ("codigo", "code"),
        ("codigo_barras", "barcode"),
        ("nombre", "name"),
        ("descripcion", "description"),
        ("costo", "cost"),
        ("precio", "price"),
        ("stock_minimo", "minimum_stock"),
        ("unidad_medida", "unit_of_measure"),
        ("categoria", "category"),
        ("activo", "active"),
        ("fecha_creacion", "created_at"),
        ("fecha_actualiza", "updated_at"),
    ],
    "inventory_movements": [
        ("articulo_id", "article_id"),
        ("tipo", "type"),
        ("cantidad", "quantity"),
        ("costo_unitario", "unit_cost"),
        ("stock_anterior", "previous_stock"),
        ("stock_nuevo", "new_stock"),
        ("usuario_id", "user_id"),
        ("fecha", "date"),
        ("referencia", "reference"),
    ],
}


def _columnas(cursor, tabla):
    cursor.execute(f"PRAGMA table_info({tabla})")
    return {fila[1] for fila in cursor.fetchall()}


def up(conn):
    """
    Renombra cada columna si existe con el nombre antiguo y no existe aún el nuevo.

    Args:
        conn: Conexión sqlite3 activa.
    """
    cursor = conn.cursor() if hasattr(conn, "cursor") else conn

    for tabla, renombres in COLUMNAS.items():
        existentes = _columnas(cursor, tabla)
        if not existentes:
            continue
        for antiguo, nuevo in renombres:
            if antiguo in existentes and nuevo not in existentes:
                cursor.execute(f"ALTER TABLE {tabla} RENAME COLUMN {antiguo} TO {nuevo};")

    if hasattr(conn, "commit"):
        conn.commit()


def down(conn):
    """
    Revierte el renombrado de columnas.
    """
    cursor = conn.cursor() if hasattr(conn, "cursor") else conn

    for tabla, renombres in COLUMNAS.items():
        existentes = _columnas(cursor, tabla)
        if not existentes:
            continue
        for antiguo, nuevo in renombres:
            if nuevo in existentes and antiguo not in existentes:
                cursor.execute(f"ALTER TABLE {tabla} RENAME COLUMN {nuevo} TO {antiguo};")

    if hasattr(conn, "commit"):
        conn.commit()
