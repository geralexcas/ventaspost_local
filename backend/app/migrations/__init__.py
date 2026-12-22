"""
Paquete de migraciones para la base de datos SQLite.
Constitución Punto 3: Datos en SQLite con migraciones versionadas.
"""

import os
import sqlite3
import importlib
from typing import Optional, Union

MIGRACIONES_REGISTRADAS = [
    "001_crear_articulos_y_movimientos",
    "002_rename_tables_to_english",
    "003_rename_users_and_session_tokens",
    "004_rename_articles_columns_to_english",
    "005_create_proveedores",
    "006_create_clientes",
    "007_rename_proveedores_to_suppliers",
    "008_article_purchase_and_serials",
    "009_sales_receipts",
    "010_serial_sold_receipt",
    "011_cash_shifts",
    "012_cash_controls",
]


def aplicar_migraciones(db_or_path: Optional[Union[str, sqlite3.Connection]] = None) -> list[str]:
    """
    Ejecuta todas las migraciones versionadas pendientes sobre SQLite.

    Args:
        db_or_path: Ruta a archivo SQLite, conexión sqlite3 o None (usa DB_PATH de db.py).

    Returns:
        Lista de nombres de migraciones aplicadas.
    """
    cerrar_al_terminar = False

    if db_or_path is None:
        from backend.app.db import DB_PATH
        conn = sqlite3.connect(DB_PATH)
        cerrar_al_terminar = True
    elif isinstance(db_or_path, str):
        conn = sqlite3.connect(db_or_path)
        cerrar_al_terminar = True
    else:
        conn = db_or_path

    aplicadas = []
    try:
        cursor = conn.cursor()

        # Tabla de control de versiones de migraciones
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS _migraciones (
                version VARCHAR(100) PRIMARY KEY,
                aplicada_en DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()

        # Obtener migraciones ya aplicadas
        cursor.execute("SELECT version FROM _migraciones")
        migraciones_previas = {row[0] for row in cursor.fetchall()}

        for nombre_migracion in MIGRACIONES_REGISTRADAS:
            if nombre_migracion not in migraciones_previas:
                # Importar dinámicamente y ejecutar
                modulo = importlib.import_module(f"backend.app.migrations.{nombre_migracion}")
                modulo.up(conn)

                # Registrar migración aplicada
                cursor.execute(
                    "INSERT INTO _migraciones (version) VALUES (?)",
                    (nombre_migracion,)
                )
                conn.commit()
                aplicadas.append(nombre_migracion)
                print(f"✓ Migración aplicada: {nombre_migracion}")

    finally:
        if cerrar_al_terminar:
            conn.close()

    return aplicadas


def hay_migraciones_pendientes(ruta: str) -> bool:
    """Indica si la base en `ruta` tiene migraciones registradas sin aplicar."""
    conn = sqlite3.connect(ruta)
    try:
        existe = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='_migraciones'"
        ).fetchone()
        if not existe:
            return True
        aplicadas = {fila[0] for fila in conn.execute("SELECT version FROM _migraciones")}
    finally:
        conn.close()
    return any(m not in aplicadas for m in MIGRACIONES_REGISTRADAS)


def aplicar_migraciones_con_respaldo(ruta: str) -> list[str]:
    """
    Copia la base a `.bak-<fecha>` si hay migraciones pendientes y luego las aplica.
    Spec 006, RF-060: si la copia falla, la excepción se propaga y no se migra.

    Args:
        ruta: Ruta del archivo SQLite.

    Returns:
        Lista de nombres de migraciones aplicadas.
    """
    from backend.app.migrations.backup import crear_respaldo

    if os.path.isfile(ruta) and hay_migraciones_pendientes(ruta):
        crear_respaldo(ruta)
    return aplicar_migraciones(ruta)


__all__ = [
    "aplicar_migraciones",
    "aplicar_migraciones_con_respaldo",
    "hay_migraciones_pendientes",
    "MIGRACIONES_REGISTRADAS",
]
