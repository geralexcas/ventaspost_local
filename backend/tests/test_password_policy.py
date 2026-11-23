"""
Tests de la política de clave.
Spec 004: RF-012 | Spec 001: RF-009
"""

import pytest

from backend.app.models import Role
from backend.app.services.users import UserService


MSG_LONGITUD = "La clave debe tener entre 8 y 16 caracteres"
MSG_MAYUSCULA = "Debe contener al menos una mayúscula"
MSG_NUMERO = "Debe contener al menos un número"
MSG_ESPECIAL = "Debe contener al menos un carácter especial"
MSG_ESPACIOS = "No puede contener espacios"


def test_clave_valida_no_devuelve_errores():
    assert UserService.validar_clave("Abcdef1!") == []


@pytest.mark.parametrize("clave", ["Abcdef1!", "Abcdefghijklmn1!"])
def test_limites_de_longitud_validos(clave):
    assert UserService.validar_clave(clave) == []


def test_menos_de_8_caracteres_falla():
    assert MSG_LONGITUD in UserService.validar_clave("Abc1!xy")


def test_mas_de_16_caracteres_falla():
    assert MSG_LONGITUD in UserService.validar_clave("Abcdefghijklmn1!X")


def test_sin_mayuscula_falla():
    assert MSG_MAYUSCULA in UserService.validar_clave("abcdef1!")


def test_sin_numero_falla():
    assert MSG_NUMERO in UserService.validar_clave("Abcdefg!")


def test_sin_caracter_especial_falla():
    assert MSG_ESPECIAL in UserService.validar_clave("Abcdefg1")


def test_con_espacio_falla():
    assert MSG_ESPACIOS in UserService.validar_clave("Abcdef1! ")


@pytest.mark.parametrize("especial", ["!", "@", "_", "-", "#", "."])
def test_caracteres_especiales_aceptados(especial):
    assert UserService.validar_clave(f"Abcdef1{especial}") == []


def test_clave_antigua_admin123_falla_los_requisitos():
    errores = UserService.validar_clave("admin123")
    assert MSG_MAYUSCULA in errores
    assert MSG_ESPECIAL in errores


def test_devuelve_todos_los_requisitos_incumplidos():
    errores = UserService.validar_clave("ab c")
    assert MSG_LONGITUD in errores
    assert MSG_MAYUSCULA in errores
    assert MSG_NUMERO in errores
    assert MSG_ESPECIAL in errores
    assert MSG_ESPACIOS in errores


@pytest.fixture
def rol_admin(test_db):
    rol = Role(nombre="admin", descripcion="Administrador")
    test_db.add(rol)
    test_db.flush()
    return rol


def test_crear_usuario_rechaza_clave_que_no_cumple_politica(test_db, rol_admin):
    with pytest.raises(ValueError, match="no cumple los requisitos") as excinfo:
        UserService.crear_usuario(test_db, "nuevo@test.com", "abcdef1!", "admin")
    assert MSG_MAYUSCULA in str(excinfo.value)


def test_crear_usuario_no_guarda_nada_si_clave_invalida(test_db, rol_admin):
    from backend.app.models import User

    with pytest.raises(ValueError):
        UserService.crear_usuario(test_db, "nuevo@test.com", "admin123", "admin")
    assert test_db.query(User).filter(User.correo == "nuevo@test.com").first() is None


def test_crear_usuario_acepta_clave_que_cumple_politica(test_db, rol_admin):
    usuario = UserService.crear_usuario(test_db, "nuevo@test.com", "Abcdef1!", "admin")
    assert usuario["correo"] == "nuevo@test.com"


def test_login_rechaza_clave_que_no_cumple_politica(client, test_db, rol_admin):
    from backend.app.models import User
    from backend.app.services.auth import AuthService

    test_db.add(User(
        correo="admin@test.com",
        hash_clave=AuthService.hash_clave("Admin123!"),
        rol_id=rol_admin.id,
        activo=True
    ))
    test_db.commit()

    response = client.post("/api/v1/login", json={"correo": "admin@test.com", "clave": "admin123"})

    assert response.status_code == 422
    assert "no cumple los requisitos" in response.json()["detail"]


def test_login_clave_valida_incorrecta_devuelve_401(client, test_db, rol_admin):
    from backend.app.models import User
    from backend.app.services.auth import AuthService

    test_db.add(User(
        correo="admin@test.com",
        hash_clave=AuthService.hash_clave("Admin123!"),
        rol_id=rol_admin.id,
        activo=True
    ))
    test_db.commit()

    response = client.post("/api/v1/login", json={"correo": "admin@test.com", "clave": "Otra123!"})

    assert response.status_code == 401


def test_login_con_clave_correcta_funciona(client, test_db, rol_admin):
    from backend.app.models import User
    from backend.app.services.auth import AuthService

    test_db.add(User(
        correo="admin@test.com",
        hash_clave=AuthService.hash_clave("Admin123!"),
        rol_id=rol_admin.id,
        activo=True
    ))
    test_db.commit()

    response = client.post("/api/v1/login", json={"correo": "admin@test.com", "clave": "Admin123!"})

    assert response.status_code == 200
    assert "token" in response.json()
