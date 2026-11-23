"""
Tests de la Fase 3: API Backend.
Valida que los endpoints de la API funcionan correctamente.
"""

import pytest
from backend.app.db import Base, engine
from backend.app.models import User, Role
from backend.app.services.auth import AuthService
import os


class TestAPIAutenticacion:
    """Tests para endpoints de autenticación."""
    
    def test_01_health_check(self, client):
        """RF: - | Hecho cuando: GET /api/v1/health devuelve 200 con status ok"""
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "version" in data
    
    def test_02_login_exitoso(self, client, test_db):
        """RF-001 | Hecho cuando: POST /api/v1/login con credenciales válidas devuelve token y usuario"""
        # Crear admin en BD de prueba
        rol_admin = Role(nombre="admin", descripcion="Administrador")
        test_db.add(rol_admin)
        test_db.commit()
        
        admin_correo = "test_admin@test.com"
        admin_clave = "Admin123!"
        hash_clave = AuthService.hash_clave(admin_clave)
        admin = User(
            correo=admin_correo,
            hash_clave=hash_clave,
            rol_id=rol_admin.id,
            activo=True
        )
        test_db.add(admin)
        test_db.commit()
        
        login_data = {"correo": admin_correo, "clave": admin_clave}
        response = client.post("/api/v1/login", json=login_data)
        
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "usuario" in data
        assert data["usuario"]["correo"] == admin_correo
        assert data["usuario"]["rol"] == "admin"
    
    def test_03_login_credenciales_invalidas(self, client, test_db):
        """RF-001 | Hecho cuando: POST /api/v1/login con clave incorrecta devuelve 401"""
        rol_admin = Role(nombre="admin", descripcion="Administrador")
        test_db.add(rol_admin)
        test_db.commit()
        
        admin_correo = "test@test.com"
        hash_clave = AuthService.hash_clave("Correcta123!")
        admin = User(
            correo=admin_correo,
            hash_clave=hash_clave,
            rol_id=rol_admin.id,
            activo=True
        )
        test_db.add(admin)
        test_db.commit()
        
        login_data = {"correo": admin_correo, "clave": "Incorrecta123!"}
        response = client.post("/api/v1/login", json=login_data)
        
        assert response.status_code == 401
        data = response.json()
        assert "detail" in data
    
    def test_04_login_correo_invalido(self, client):
        """RF-001, RF-009 | Hecho cuando: POST /api/v1/login con correo mal formateado devuelve 422"""
        login_data = {"correo": "correo-invalido", "clave": "test12345"}
        response = client.post("/api/v1/login", json=login_data)
        
        assert response.status_code == 422
    
    def test_05_login_clave_corta(self, client):
        """RF-001, RF-009 | Hecho cuando: POST /api/v1/login con clave <8 devuelve 422"""
        login_data = {"correo": "test@test.com", "clave": "short"}
        response = client.post("/api/v1/login", json=login_data)
        
        assert response.status_code == 422
    
    def test_06_me_sin_token(self, client):
        """RF-008 | Hecho cuando: GET /api/v1/me sin header Authorization devuelve 401"""
        response = client.get("/api/v1/me")
        
        assert response.status_code == 401
    
    def test_07_me_con_token_valido(self, client, test_db):
        """RF-008 | Hecho cuando: GET /api/v1/me con token válido devuelve datos del usuario"""
        rol_admin = Role(nombre="admin", descripcion="Administrador")
        test_db.add(rol_admin)
        test_db.commit()
        
        admin_correo = "test@test.com"
        admin_clave = "Test12345!"
        hash_clave = AuthService.hash_clave(admin_clave)
        admin = User(
            correo=admin_correo,
            hash_clave=hash_clave,
            rol_id=rol_admin.id,
            activo=True
        )
        test_db.add(admin)
        test_db.commit()
        
        login_data = {"correo": admin_correo, "clave": admin_clave}
        login_response = client.post("/api/v1/login", json=login_data)
        assert login_response.status_code == 200
        
        token = login_response.json()["token"]
        
        response = client.get(
            "/api/v1/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["correo"] == admin_correo
        assert data["rol"] == "admin"
        assert "id" in data
    
    def test_08_token_uuid_valido(self, client, test_db):
        """RF-004 | Hecho cuando: Token generado tiene 36 caracteres (UUID4)"""
        rol_admin = Role(nombre="admin", descripcion="Administrador")
        test_db.add(rol_admin)
        test_db.commit()
        
        admin_correo = "test@test.com"
        admin_clave = "Test12345!"
        hash_clave = AuthService.hash_clave(admin_clave)
        admin = User(
            correo=admin_correo,
            hash_clave=hash_clave,
            rol_id=rol_admin.id,
            activo=True
        )
        test_db.add(admin)
        test_db.commit()
        
        login_data = {"correo": admin_correo, "clave": admin_clave}
        response = client.post("/api/v1/login", json=login_data)
        assert response.status_code == 200
        
        token = response.json()["token"]
        assert len(token) == 36
    
    def test_09_solo_1_token_activo_por_usuario(self, client, test_db):
        """RF-004 | Hecho cuando: Segundo login invalida el primer token"""
        rol_admin = Role(nombre="admin", descripcion="Administrador")
        test_db.add(rol_admin)
        test_db.commit()
        
        admin_correo = "test@test.com"
        admin_clave = "Test12345!"
        hash_clave = AuthService.hash_clave(admin_clave)
        admin = User(
            correo=admin_correo,
            hash_clave=hash_clave,
            rol_id=rol_admin.id,
            activo=True
        )
        test_db.add(admin)
        test_db.commit()
        
        login_data = {"correo": admin_correo, "clave": admin_clave}
        
        response1 = client.post("/api/v1/login", json=login_data)
        token1 = response1.json()["token"]
        
        response2 = client.post("/api/v1/login", json=login_data)
        token2 = response2.json()["token"]
        
        response = client.get(
            "/api/v1/me",
            headers={"Authorization": f"Bearer {token1}"}
        )
        
        assert response.status_code == 401
        
        response = client.get(
            "/api/v1/me",
            headers={"Authorization": f"Bearer {token2}"}
        )
        
        assert response.status_code == 200
    
    def test_10_logout(self, client, test_db):
        """RF-004, RF-007 | Hecho cuando: POST /api/v1/logout invalida token, /me con token invalidado devuelve 401"""
        rol_admin = Role(nombre="admin", descripcion="Administrador")
        test_db.add(rol_admin)
        test_db.commit()
        
        admin_correo = "test@test.com"
        admin_clave = "Test12345!"
        hash_clave = AuthService.hash_clave(admin_clave)
        admin = User(
            correo=admin_correo,
            hash_clave=hash_clave,
            rol_id=rol_admin.id,
            activo=True
        )
        test_db.add(admin)
        test_db.commit()
        
        login_data = {"correo": admin_correo, "clave": admin_clave}
        login_response = client.post("/api/v1/login", json=login_data)
        assert login_response.status_code == 200
        
        token = login_response.json()["token"]
        
        response = client.get(
            "/api/v1/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        
        logout_response = client.post(
            "/api/v1/logout",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert logout_response.status_code == 200
        
        response = client.get(
            "/api/v1/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 401


class TestAPIUsuarios:
    """Tests para endpoints de usuarios."""
    
    def test_01_listar_usuarios_como_admin(self, client, test_db):
        """RF-002, RF-006 | Hecho cuando: GET /api/v1/users con token admin devuelve lista de usuarios"""
        rol_admin = Role(nombre="admin", descripcion="Administrador")
        rol_vendedor = Role(nombre="vendedor", descripcion="Vendedor")
        test_db.add_all([rol_admin, rol_vendedor])
        test_db.commit()
        
        admin_correo = "admin@test.com"
        admin_clave = "Admin123!"
        hash_clave = AuthService.hash_clave(admin_clave)
        admin = User(
            correo=admin_correo,
            hash_clave=hash_clave,
            rol_id=rol_admin.id,
            activo=True
        )
        test_db.add(admin)
        test_db.commit()
        
        login_data = {"correo": admin_correo, "clave": admin_clave}
        response = client.post("/api/v1/login", json=login_data)
        token = response.json()["token"]
        
        response = client.get(
            "/api/v1/users",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
    
    def test_02_crear_usuario_como_admin(self, client, test_db):
        """RF-002, RF-006, RF-009 | Hecho cuando: POST /api/v1/users con token admin crea usuario (201)"""
        rol_admin = Role(nombre="admin", descripcion="Administrador")
        rol_vendedor = Role(nombre="vendedor", descripcion="Vendedor")
        test_db.add_all([rol_admin, rol_vendedor])
        test_db.commit()
        
        admin_correo = "admin@test.com"
        admin_clave = "Admin123!"
        hash_clave = AuthService.hash_clave(admin_clave)
        admin = User(
            correo=admin_correo,
            hash_clave=hash_clave,
            rol_id=rol_admin.id,
            activo=True
        )
        test_db.add(admin)
        test_db.commit()
        
        login_data = {"correo": admin_correo, "clave": admin_clave}
        response = client.post("/api/v1/login", json=login_data)
        token = response.json()["token"]
        
        usuario_data = {
            "correo": "nuevo_vendedor@test.com",
            "clave": "Password123!",
            "rol_nombre": "vendedor"
        }
        
        response = client.post(
            "/api/v1/users",
            json=usuario_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["correo"] == "nuevo_vendedor@test.com"
        assert data["rol"] == "vendedor"
    
    def test_03_crear_usuario_correo_duplicado(self, client, test_db):
        """RF-006, RF-009 | Hecho cuando: POST /api/v1/users con correo existente devuelve 409"""
        rol_admin = Role(nombre="admin", descripcion="Administrador")
        rol_vendedor = Role(nombre="vendedor", descripcion="Vendedor")
        test_db.add_all([rol_admin, rol_vendedor])
        test_db.commit()
        
        admin_correo = "admin@test.com"
        admin_clave = "Admin123!"
        hash_clave = AuthService.hash_clave(admin_clave)
        admin = User(
            correo=admin_correo,
            hash_clave=hash_clave,
            rol_id=rol_admin.id,
            activo=True
        )
        test_db.add(admin)
        test_db.commit()
        
        login_data = {"correo": admin_correo, "clave": admin_clave}
        response = client.post("/api/v1/login", json=login_data)
        token = response.json()["token"]
        
        usuario_data = {
            "correo": "duplicado@test.com",
            "clave": "Password123!",
            "rol_nombre": "vendedor"
        }
        
        response = client.post(
            "/api/v1/users",
            json=usuario_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 201
        
        response = client.post(
            "/api/v1/users",
            json=usuario_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 409
    
    def test_04_crear_usuario_rol_invalido(self, client, test_db):
        """RF-006, RF-009 | Hecho cuando: POST /api/v1/users con rol inválido devuelve 422"""
        rol_admin = Role(nombre="admin", descripcion="Administrador")
        test_db.add(rol_admin)
        test_db.commit()
        
        admin_correo = "admin@test.com"
        admin_clave = "Admin123!"
        hash_clave = AuthService.hash_clave(admin_clave)
        admin = User(
            correo=admin_correo,
            hash_clave=hash_clave,
            rol_id=rol_admin.id,
            activo=True
        )
        test_db.add(admin)
        test_db.commit()
        
        login_data = {"correo": admin_correo, "clave": admin_clave}
        response = client.post("/api/v1/login", json=login_data)
        token = response.json()["token"]
        
        usuario_data = {
            "correo": "test@test.com",
            "clave": "Password123!",
            "rol_nombre": "superadmin"
        }
        
        response = client.post(
            "/api/v1/users",
            json=usuario_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 422
    
    def test_05_eliminar_usuario(self, client, test_db):
        """RF-006 | Hecho cuando: DELETE /api/v1/users/{id} con token admin elimina usuario"""
        rol_admin = Role(nombre="admin", descripcion="Administrador")
        rol_vendedor = Role(nombre="vendedor", descripcion="Vendedor")
        test_db.add_all([rol_admin, rol_vendedor])
        test_db.commit()
        
        admin_correo = "admin@test.com"
        admin_clave = "Admin123!"
        hash_clave = AuthService.hash_clave(admin_clave)
        admin = User(
            correo=admin_correo,
            hash_clave=hash_clave,
            rol_id=rol_admin.id,
            activo=True
        )
        test_db.add(admin)
        test_db.commit()
        
        login_data = {"correo": admin_correo, "clave": admin_clave}
        response = client.post("/api/v1/login", json=login_data)
        token = response.json()["token"]
        
        usuario_data = {
            "correo": "eliminar@test.com",
            "clave": "Password123!",
            "rol_nombre": "vendedor"
        }
        
        response = client.post(
            "/api/v1/users",
            json=usuario_data,
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 201
        
        usuario_id = response.json()["id"]
        
        response = client.delete(
            f"/api/v1/users/{usuario_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        
        response = client.get(
            f"/api/v1/users/{usuario_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 404
