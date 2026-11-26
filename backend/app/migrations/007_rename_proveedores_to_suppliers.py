"""
Migración 007: Renombrar tabla proveedores a suppliers y añadir datos fiscales.
Spec 006, RF-060 y RF-061.
Constitución Punto 3: Datos en SQLite con migraciones versionadas.
Enmienda 2026-11-18: solo se renombra la tabla; columnas y campos JSON quedan en español.
"""
VERSION = "007_rename_proveedores_to_suppliers"
DESCRIPCION = "Renombrar proveedores a suppliers y añadir nit y cuenta_bancaria"

TABLA_ANTIGUA = "proveedores"
TABLA_NUEVA = "suppliers"

INDICES_ANTIGUOS = ["idx_proveedores_nombre", "idx_proveedores_activo"]

INDICES_NUEVOS_SQL = [
    f"CREATE INDEX IF NOT EXISTS idx_suppliers_activo ON {TABLA_NUEVA}(activo);",
    f"CREATE INDEX IF NOT EXISTS idx_suppliers_nombre ON {TABLA_NUEVA}(nombre);",
]

COLUMNAS_NUEVAS_SQL = [
    f"ALTER TABLE {TABLA_NUEVA} ADD COLUMN nit TEXT;",
    f"ALTER TABLE {TABLA_NUEVA} ADD COLUMN nit_normalizado TEXT;",
    f"ALTER TABLE {TABLA_NUEVA} ADD COLUMN cuenta_bancaria TEXT;",
]

INDICE_NIT_SQL = (
    f"CREATE UNIQUE INDEX IF NOT EXISTS idx_suppliers_nit "
    f"ON {TABLA_NUEVA}(nit_normalizado) WHERE nit_normalizado IS NOT NULL;"
)


def _existe_tabla(cursor, nombre):
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (nombre,))
    return cursor.fetchone() is not None


def _columnas(cursor, tabla):
    return [fila[1] for fila in cursor.execute(f"PRAGMA table_info({tabla})").fetchall()]


def up(conn):
    """
    Renombra proveedores a suppliers, elimina índices antiguos y crea los nuevos.
    Añade nit, nit_normalizado y cuenta_bancaria, con índice único parcial sobre nit_normalizado.
    Idempotente: si no existe proveedores, no hace nada.

    Args:
        conn: Conexión sqlite3 activa.
    """
    cursor = conn.cursor() if hasattr(conn, "cursor") else conn

    if not _existe_tabla(cursor, TABLA_ANTIGUA):
        return

    for indice in INDICES_ANTIGUOS:
        cursor.execute(f"DROP INDEX IF EXISTS {indice};")

    cursor.execute(f"ALTER TABLE {TABLA_ANTIGUA} RENAME TO {TABLA_NUEVA};")

    columnas = _columnas(cursor, TABLA_NUEVA)
    for sentencia in COLUMNAS_NUEVAS_SQL:
        nombre_columna = sentencia.split("ADD COLUMN ")[1].split(" ")[0]
        if nombre_columna not in columnas:
            cursor.execute(sentencia)

    for sentencia in INDICES_NUEVOS_SQL:
        cursor.execute(sentencia)
    cursor.execute(INDICE_NIT_SQL)

    conn.commit()
    print(f"✓ Tabla {TABLA_ANTIGUA} renombrada a {TABLA_NUEVA}")


def down(conn):
    """
    Revierte el renombrado: suppliers vuelve a proveedores, sin columnas nuevas
    y con los índices antiguos.

    Args:
        conn: Conexión sqlite3 activa.
    """
    cursor = conn.cursor() if hasattr(conn, "cursor") else conn

    if not _existe_tabla(cursor, TABLA_NUEVA):
        return

    if _existe_tabla(cursor, TABLA_ANTIGUA):
        filas = cursor.execute(f"SELECT COUNT(*) FROM {TABLA_ANTIGUA}").fetchone()[0]
        if filas > 0:
            raise RuntimeError(
                f"No se puede revertir: la tabla '{TABLA_ANTIGUA}' ya existe y tiene {filas} fila(s). "
                "Revise los datos manualmente antes de revertir."
            )
        cursor.execute(f"DROP TABLE {TABLA_ANTIGUA};")

    cursor.execute("DROP INDEX IF EXISTS idx_suppliers_nit;")
    cursor.execute("DROP INDEX IF EXISTS idx_suppliers_activo;")
    cursor.execute("DROP INDEX IF EXISTS idx_suppliers_nombre;")

    columnas = _columnas(cursor, TABLA_NUEVA)
    for columna in ["nit", "nit_normalizado", "cuenta_bancaria"]:
        if columna in columnas:
            cursor.execute(f"ALTER TABLE {TABLA_NUEVA} DROP COLUMN {columna};")

    cursor.execute(f"ALTER TABLE {TABLA_NUEVA} RENAME TO {TABLA_ANTIGUA};")

    cursor.execute(
        f"CREATE UNIQUE INDEX IF NOT EXISTS idx_proveedores_nombre ON {TABLA_ANTIGUA}(nombre);"
    )
    cursor.execute(
        f"CREATE INDEX IF NOT EXISTS idx_proveedores_activo ON {TABLA_ANTIGUA}(activo);"
    )

    conn.commit()
    print(f"✓ Tabla {TABLA_NUEVA} revertida a {TABLA_ANTIGUA}")
