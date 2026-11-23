"""
Crea o restablece el usuario administrador de VentasPOS.
Spec 004: RF-010 a RF-017
"""

import argparse
import os
import pathlib
import re
import sqlite3
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.app.db import DB_PATH
from backend.app.models import User
from backend.app.services.users import UserService

CORREO_POR_DEFECTO = "admin@ventaspos.local"


def verificar_base(ruta=None):
    ruta = ruta or DB_PATH
    if not os.path.isfile(ruta):
        raise ValueError(
            f"La base de datos no existe: {ruta}. "
            "Inicie la aplicación una vez para crearla."
        )

    uri = pathlib.Path(ruta).resolve().as_uri() + "?mode=ro"
    conexion = sqlite3.connect(uri, uri=True)
    try:
        tabla = conexion.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='users'"
        ).fetchone()
    finally:
        conexion.close()

    if tabla is None:
        raise ValueError(
            "La base de datos no tiene el esquema (falta la tabla 'users'). "
            "Inicie la aplicación para aplicar las migraciones."
        )


def pedir_correo(entrada):
    while True:
        correo = entrada(f"Correo del administrador [{CORREO_POR_DEFECTO}]: ").strip().lower()
        if correo == "":
            return CORREO_POR_DEFECTO
        if re.match(UserService.EMAIL_REGEX, correo):
            return correo
        print("Correo electrónico inválido. Intente de nuevo.")


def pedir_clave(entrada_oculta):
    while True:
        clave = entrada_oculta("Clave: ")
        errores = UserService.validar_clave(clave)
        if errores:
            for error in errores:
                print(f"- {error}")
            continue
        confirmacion = entrada_oculta("Repita la clave: ")
        if confirmacion != clave:
            print("Las claves no coinciden. Intente de nuevo.")
            continue
        return clave


def ejecutar(argv, entrada, entrada_oculta, ruta=None):
    parser = argparse.ArgumentParser(description="Crea o restablece el administrador de VentasPOS.")
    parser.add_argument("--restablecer", action="store_true",
                        help="Restablece la clave si el correo ya existe")
    args = parser.parse_args(argv)

    ruta = ruta or DB_PATH
    try:
        verificar_base(ruta)
    except ValueError as e:
        print(f"Error: {e}")
        return 1

    engine = create_engine(f"sqlite:///{ruta}")
    db = sessionmaker(bind=engine)()
    try:
        correo = pedir_correo(entrada)
        usuario = db.query(User).filter(User.correo == correo).first()

        if usuario is not None and not args.restablecer:
            print(f"El usuario {correo} ya existe. Use --restablecer para cambiar su clave.")
            return 0

        if usuario is not None and (usuario.rol is None or usuario.rol.nombre != "admin"):
            rol = usuario.rol.nombre if usuario.rol else "desconocido"
            print(f"No se puede restablecer un usuario con rol '{rol}'. Use otro correo.")
            return 1

        clave = pedir_clave(entrada_oculta)

        if usuario is not None:
            UserService.restablecer_admin(db, correo, clave)
            print(f"Clave del administrador restablecida: {correo}")
        else:
            UserService.crear_usuario(db, correo, clave, "admin")
            print(f"Administrador creado: {correo}")
        return 0
    except ValueError as e:
        db.rollback()
        print(f"Error: {e}")
        return 1
    except KeyboardInterrupt:
        db.rollback()
        print("\nOperación cancelada. No se realizaron cambios.")
        return 1
    except Exception as e:
        db.rollback()
        print(f"Error inesperado, no se realizaron cambios: {e}")
        return 1
    finally:
        db.close()
        engine.dispose()


def main():
    import getpass
    sys.exit(ejecutar(sys.argv[1:], input, getpass.getpass))


if __name__ == "__main__":
    main()
