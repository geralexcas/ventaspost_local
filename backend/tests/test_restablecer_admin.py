"""
Tests del restablecimiento del administrador.
Spec 004: RF-013, RF-004
"""

import pytest

from backend.app.models import Role, User, SessionToken
from backend.app.services.auth import AuthService
from backend.app.services.users import UserService


@pytest.fixture
def roles(test_db):
    rol_admin = Role(nombre="admin", descripcion="Administrador")
    rol_vendedor = Role(nombre="vendedor", descripcion="Vendedor")
    test_db.add_all([rol_admin, rol_vendedor])
    test_db.flush()
    return {"admin": rol_admin, "vendedor": rol_vendedor}


def _crear_usuario(test_db, correo, clave, rol, activo=True):
    usuario = User(
        correo=correo,
        hash_clave=AuthService.hash_clave(clave),
        rol_id=rol.id,
        activo=activo
    )
    test_db.add(usuario)
    test_db.commit()
    return usuario


def test_restablecer_cambia_la_clave(test_db, roles):
    _crear_usuario(test_db, "admin@test.com", "Admin123!", roles["admin"])

    UserService.restablecer_admin(test_db, "admin@test.com", "Nueva456#")

    usuario = test_db.query(User).filter(User.correo == "admin@test.com").first()
    assert AuthService.verificar_clave("Nueva456#", usuario.hash_clave)
    assert not AuthService.verificar_clave("Admin123!", usuario.hash_clave)


def test_restablecer_reactiva_y_deja_rol_admin(test_db, roles):
    _crear_usuario(test_db, "admin@test.com", "Admin123!", roles["admin"], activo=False)

    resultado = UserService.restablecer_admin(test_db, "admin@test.com", "Nueva456#")

    assert resultado["activo"] is True
    assert resultado["rol"] == "admin"


def test_restablecer_invalida_tokens_del_usuario(test_db, roles):
    usuario = _crear_usuario(test_db, "admin@test.com", "Admin123!", roles["admin"])
    token = AuthService.generar_token(test_db, usuario.id)
    assert AuthService.validar_token(test_db, token) is not None

    UserService.restablecer_admin(test_db, "admin@test.com", "Nueva456#")

    assert AuthService.validar_token(test_db, token) is None
    activos = test_db.query(SessionToken).filter(
        SessionToken.usuario_id == usuario.id,
        SessionToken.activo == True
    ).count()
    assert activos == 0


def test_restablecer_rechaza_vendedor_sin_cambios(test_db, roles):
    vendedor = _crear_usuario(test_db, "vendedor@test.com", "Vendedor1!", roles["vendedor"])
    hash_original = vendedor.hash_clave

    with pytest.raises(ValueError, match="vendedor"):
        UserService.restablecer_admin(test_db, "vendedor@test.com", "Nueva456#")

    test_db.refresh(vendedor)
    assert vendedor.hash_clave == hash_original
    assert vendedor.rol_id == roles["vendedor"].id


def test_restablecer_correo_inexistente_falla(test_db, roles):
    with pytest.raises(ValueError, match="no existe"):
        UserService.restablecer_admin(test_db, "nadie@test.com", "Nueva456#")


def test_restablecer_clave_invalida_no_cambia_nada(test_db, roles):
    usuario = _crear_usuario(test_db, "admin@test.com", "Admin123!", roles["admin"])
    hash_original = usuario.hash_clave

    with pytest.raises(ValueError, match="no cumple los requisitos"):
        UserService.restablecer_admin(test_db, "admin@test.com", "admin123")

    test_db.refresh(usuario)
    assert usuario.hash_clave == hash_original
