"""
Respaldo previo a migraciones de la base de datos SQLite.
Spec 006, RF-060: copia ventaspos.db a ventaspos.db.bak-<fecha> antes de migrar.
"""

import os
import shutil
from datetime import datetime


def crear_respaldo(ruta_db: str) -> str:
    """
    Copia el archivo de base de datos a una ruta con sufijo `.bak-<fecha>`.

    Args:
        ruta_db: Ruta del archivo SQLite a respaldar.

    Returns:
        Ruta del archivo de respaldo creado.

    Raises:
        FileNotFoundError: si la base de origen no existe.
        OSError: si la copia falla. En ese caso no queda respaldo parcial.
    """
    if not os.path.isfile(ruta_db):
        raise FileNotFoundError(f"La base de datos no existe: {ruta_db}")

    fecha = datetime.now().strftime("%Y%m%d-%H%M%S")
    destino = f"{ruta_db}.bak-{fecha}"
    shutil.copy2(ruta_db, destino)
    return destino
