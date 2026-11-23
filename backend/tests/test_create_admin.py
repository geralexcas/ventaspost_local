"""
Tests del script de creación de administrador.
Spec 004: RF-010, RF-011, RF-017
"""

import importlib.util
import pathlib

import pytest


_RUTA_SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "scripts" / "create_admin.py"
_spec = importlib.util.spec_from_file_location("create_admin", _RUTA_SCRIPT)
create_admin = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(create_admin)


def _entrada_desde(respuestas):
    """Devuelve una función de entrada que responde con la lista dada, en orden."""
    pendientes = list(respuestas)

    def entrada(prompt=""):
        return pendientes.pop(0)

    return entrada


def test_pedir_correo_normaliza_espacios_y_minusculas():
    correo = create_admin.pedir_correo(_entrada_desde(["  Admin@Ventas.COM "]))
    assert correo == "admin@ventas.com"


def test_pedir_correo_vacio_usa_valor_por_defecto():
    correo = create_admin.pedir_correo(_entrada_desde([""]))
    assert correo == "admin@ventaspos.local"


def test_pedir_correo_con_formato_invalido_vuelve_a_pedir(capsys):
    correo = create_admin.pedir_correo(_entrada_desde(["correo-malo", "xxxxx@gmail.com"]))
    assert correo == "xxxxx@gmail.com"
    assert "inválido" in capsys.readouterr().out.lower()


def test_pedir_correo_rechaza_admin_local():
    entrada = _entrada_desde(["admin@local", "admin@ventaspos.local"])
    assert create_admin.pedir_correo(entrada) == "admin@ventaspos.local"


def test_pedir_clave_devuelve_clave_valida_confirmada():
    clave = create_admin.pedir_clave(_entrada_desde(["Admin123!", "Admin123!"]))
    assert clave == "Admin123!"


def test_pedir_clave_que_no_cumple_politica_vuelve_a_pedir(capsys):
    clave = create_admin.pedir_clave(_entrada_desde(["admin123", "Admin123!", "Admin123!"]))
    assert clave == "Admin123!"
    assert "mayúscula" in capsys.readouterr().out


def test_pedir_clave_confirmacion_distinta_vuelve_a_pedir(capsys):
    clave = create_admin.pedir_clave(
        _entrada_desde(["Admin123!", "Otra123!", "Admin123!", "Admin123!"])
    )
    assert clave == "Admin123!"
    assert "no coinciden" in capsys.readouterr().out.lower()


def test_pedir_clave_no_imprime_la_clave(capsys):
    create_admin.pedir_clave(_entrada_desde(["Admin123!", "Admin123!"]))
    assert "Admin123!" not in capsys.readouterr().out


def test_ruta_usa_la_misma_base_que_el_backend():
    from backend.app.db import DB_PATH

    assert create_admin.DB_PATH == DB_PATH


def test_verificar_base_inexistente_falla_sin_crearla(tmp_path):
    ruta = tmp_path / "no_existe.sqlite"

    with pytest.raises(ValueError, match="no existe"):
        create_admin.verificar_base(str(ruta))

    assert not ruta.exists()


def test_verificar_base_sin_tabla_users_falla(tmp_path):
    import sqlite3

    ruta = tmp_path / "vacia.sqlite"
    sqlite3.connect(ruta).close()

    with pytest.raises(ValueError, match="users"):
        create_admin.verificar_base(str(ruta))


def test_verificar_base_con_esquema_es_valida(tmp_path):
    import sqlite3

    ruta = tmp_path / "con_esquema.sqlite"
    conexion = sqlite3.connect(ruta)
    conexion.execute("CREATE TABLE users (id INTEGER PRIMARY KEY)")
    conexion.commit()
    conexion.close()

    create_admin.verificar_base(str(ruta))


@pytest.fixture
def base(tmp_path):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from backend.app.db import Base
    from backend.app.models import Role

    ruta = tmp_path / "inventario.sqlite"
    engine = create_engine(f"sqlite:///{ruta}")
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine)()
    db.add_all([
        Role(nombre="admin", descripcion="Administrador"),
        Role(nombre="vendedor", descripcion="Vendedor"),
    ])
    db.commit()
    db.close()
    engine.dispose()
    return str(ruta)


def _consultar_usuario(ruta, correo):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from backend.app.models import User

    engine = create_engine(f"sqlite:///{ruta}")
    db = sessionmaker(bind=engine)()
    try:
        usuario = db.query(User).filter(User.correo == correo).first()
        if usuario is None:
            return None
        return {
            "rol": usuario.rol.nombre if usuario.rol else None,
            "hash": usuario.hash_clave,
            "activo": usuario.activo,
        }
    finally:
        db.close()
        engine.dispose()


def _crear_existente(ruta, correo, clave, rol_nombre, activo=True):
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from backend.app.models import Role, User
    from backend.app.services.auth import AuthService

    engine = create_engine(f"sqlite:///{ruta}")
    db = sessionmaker(bind=engine)()
    rol = db.query(Role).filter(Role.nombre == rol_nombre).first()
    db.add(User(correo=correo, hash_clave=AuthService.hash_clave(clave), rol_id=rol.id, activo=activo))
    db.commit()
    db.close()
    engine.dispose()


def test_flujo_crea_admin_nuevo(base):
    codigo = create_admin.ejecutar(
        [], _entrada_desde(["nuevo@test.com"]), _entrada_desde(["Admin123!", "Admin123!"]), ruta=base
    )

    assert codigo == 0
    usuario = _consultar_usuario(base, "nuevo@test.com")
    assert usuario["rol"] == "admin"
    assert usuario["activo"] is True
    assert usuario["hash"] != "Admin123!"


def test_flujo_correo_vacio_usa_admin_por_defecto(base):
    codigo = create_admin.ejecutar(
        [], _entrada_desde([""]), _entrada_desde(["Admin123!", "Admin123!"]), ruta=base
    )

    assert codigo == 0
    assert _consultar_usuario(base, "admin@ventaspos.local")["rol"] == "admin"


def test_flujo_existente_sin_flag_no_cambia_nada_y_no_pide_clave(base, capsys):
    _crear_existente(base, "admin@test.com", "Admin123!", "admin")
    antes = _consultar_usuario(base, "admin@test.com")

    codigo = create_admin.ejecutar(
        [], _entrada_desde(["admin@test.com"]), _entrada_desde([]), ruta=base
    )

    assert codigo == 0
    assert _consultar_usuario(base, "admin@test.com") == antes
    assert "--restablecer" in capsys.readouterr().out


def test_flujo_restablecer_cambia_la_clave_del_admin(base):
    _crear_existente(base, "admin@test.com", "Admin123!", "admin", activo=False)
    hash_antes = _consultar_usuario(base, "admin@test.com")["hash"]

    codigo = create_admin.ejecutar(
        ["--restablecer"], _entrada_desde(["admin@test.com"]), _entrada_desde(["Nueva456#", "Nueva456#"]), ruta=base
    )

    assert codigo == 0
    usuario = _consultar_usuario(base, "admin@test.com")
    assert usuario["hash"] != hash_antes
    assert usuario["activo"] is True


def test_flujo_restablecer_vendedor_rechazado_sin_pedir_clave(base):
    _crear_existente(base, "vendedor@test.com", "Vendedor1!", "vendedor")
    antes = _consultar_usuario(base, "vendedor@test.com")

    codigo = create_admin.ejecutar(
        ["--restablecer"], _entrada_desde(["vendedor@test.com"]), _entrada_desde([]), ruta=base
    )

    assert codigo == 1
    assert _consultar_usuario(base, "vendedor@test.com") == antes


def test_flujo_restablecer_correo_inexistente_crea_admin(base):
    codigo = create_admin.ejecutar(
        ["--restablecer"], _entrada_desde(["nuevo@test.com"]), _entrada_desde(["Admin123!", "Admin123!"]), ruta=base
    )

    assert codigo == 0
    assert _consultar_usuario(base, "nuevo@test.com")["rol"] == "admin"


def test_flujo_base_inexistente_sale_con_error_sin_crearla(tmp_path):
    ruta = tmp_path / "no_existe.sqlite"

    codigo = create_admin.ejecutar(
        [], _entrada_desde(["nuevo@test.com"]), _entrada_desde(["Admin123!", "Admin123!"]), ruta=str(ruta)
    )

    assert codigo == 1
    assert not ruta.exists()


def test_flujo_base_sin_esquema_sale_con_error_sin_cambios(tmp_path, capsys):
    import sqlite3

    ruta = tmp_path / "vacia.sqlite"
    sqlite3.connect(ruta).close()

    codigo = create_admin.ejecutar(
        [], _entrada_desde(["nuevo@test.com"]), _entrada_desde(["Admin123!", "Admin123!"]), ruta=str(ruta)
    )

    assert codigo == 1
    assert "users" in capsys.readouterr().out


def test_flujo_normaliza_el_correo_al_crear(base):
    codigo = create_admin.ejecutar(
        [], _entrada_desde(["  NUEVO@Test.com "]), _entrada_desde(["Admin123!", "Admin123!"]), ruta=base
    )

    assert codigo == 0
    assert _consultar_usuario(base, "nuevo@test.com")["rol"] == "admin"
    assert _consultar_usuario(base, "NUEVO@Test.com") is None


def test_flujo_ctrl_c_sale_con_error_sin_cambios(base, capsys):
    def interrumpir(prompt=""):
        raise KeyboardInterrupt

    codigo = create_admin.ejecutar(
        [], _entrada_desde(["nuevo@test.com"]), interrumpir, ruta=base
    )

    assert codigo == 1
    assert _consultar_usuario(base, "nuevo@test.com") is None
    assert "no se realizaron cambios" in capsys.readouterr().out.lower()


def test_flujo_ctrl_c_durante_confirmacion_no_crea_usuario(base, capsys):
    respuestas_ocultas = iter(["Admin123!"])

    def entrada_oculta(prompt=""):
        try:
            return next(respuestas_ocultas)
        except StopIteration:
            raise KeyboardInterrupt

    codigo = create_admin.ejecutar(
        [], _entrada_desde(["nuevo@test.com"]), entrada_oculta, ruta=base
    )

    assert codigo == 1
    assert _consultar_usuario(base, "nuevo@test.com") is None


def test_flujo_error_en_escritura_hace_rollback(base, monkeypatch, capsys):
    from backend.app.models import User

    def fallo_en_escritura(db, correo, clave, rol_nombre):
        db.add(User(correo=correo, hash_clave="x", rol_id=1, activo=True))
        db.flush()
        raise RuntimeError("fallo simulado")

    monkeypatch.setattr(create_admin.UserService, "crear_usuario", fallo_en_escritura)

    codigo = create_admin.ejecutar(
        [], _entrada_desde(["nuevo@test.com"]), _entrada_desde(["Admin123!", "Admin123!"]), ruta=base
    )

    assert codigo == 1
    assert _consultar_usuario(base, "nuevo@test.com") is None
    assert "fallo simulado" in capsys.readouterr().out


def test_flujo_no_imprime_la_clave(base, capsys):
    create_admin.ejecutar(
        [], _entrada_desde(["nuevo@test.com"]), _entrada_desde(["Admin123!", "Admin123!"]), ruta=base
    )

    assert "Admin123!" not in capsys.readouterr().out
