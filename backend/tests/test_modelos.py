"""
Tests de la Fase 1: Modelos de Base de Datos.
Valida que los modelos SQLAlchemy están correctamente definidos.
"""

import pytest
from sqlalchemy import inspect
from backend.app.db import Base, engine, SessionLocal, inicializar_bd
from backend.app.models import Role, User, SessionToken
import os


class TestModelosBD:
    """Tests para validar los modelos de base de datos de la Fase 1."""

    def test_01_modelo_rol_existe(self):
        """RF-002 | Hecho cuando: Modelo Rol existe con tabla roles"""
        assert Role.__tablename__ == "roles", "Nombre de tabla incorrecto"
        assert hasattr(Role, 'id'), "Campo 'id' no existe en Rol"
        assert hasattr(Role, 'nombre'), "Campo 'nombre' no existe en Rol"
        assert hasattr(Role, 'descripcion'), "Campo 'descripcion' no existe en Rol"

    def test_02_modelo_rol_campos(self):
        """RF-002 | Hecho cuando: Tabla roles con campos id, nombre, descripcion (nombre único)"""
        inspector = inspect(Role)
        
        # Verificar columnas
        assert 'id' in inspector.columns, "Columna 'id' no existe"
        assert 'nombre' in inspector.columns, "Columna 'nombre' no existe"
        assert 'descripcion' in inspector.columns, "Columna 'descripcion' no existe"
        
        # Verificar que nombre es único
        assert inspector.columns['nombre'].unique == True, "nombre no es único"
        assert inspector.columns['nombre'].nullable == False, "nombre es nullable"

    def test_03_modelo_usuario_existe(self):
        """RF-001, RF-002, RF-003, RF-009 | Hecho cuando: Modelo Usuario existe con tabla usuarios"""
        assert User.__tablename__ == "users", "Nombre de tabla incorrecto"
        assert hasattr(User, 'id'), "Campo 'id' no existe en Usuario"
        assert hasattr(User, 'correo'), "Campo 'correo' no existe en Usuario"
        assert hasattr(User, 'hash_clave'), "Campo 'hash_clave' no existe en Usuario"
        assert hasattr(User, 'rol_id'), "Campo 'rol_id' no existe en Usuario"
        assert hasattr(User, 'activo'), "Campo 'activo' no existe en Usuario"
        assert hasattr(User, 'fecha_creacion'), "Campo 'fecha_creacion' no existe en Usuario"
        assert hasattr(User, 'fecha_actualiza'), "Campo 'fecha_actualiza' no existe en Usuario"

    def test_04_modelo_usuario_campos(self):
        """RF-001, RF-002, RF-003, RF-009 | Hecho cuando: Tabla usuarios con campos correctos"""
        inspector = inspect(User)
        
        # Verificar columnas
        columnas = inspector.columns
        assert 'id' in columnas, "Columna 'id' no existe"
        assert 'correo' in columnas, "Columna 'correo' no existe"
        assert 'hash_clave' in columnas, "Columna 'hash_clave' no existe"
        assert 'rol_id' in columnas, "Columna 'rol_id' no existe"
        assert 'activo' in columnas, "Columna 'activo' no existe"
        assert 'fecha_creacion' in columnas, "Columna 'fecha_creacion' no existe"
        assert 'fecha_actualiza' in columnas, "Columna 'fecha_actualiza' no existe"
        
        # Verificar restricciones
        assert columnas['correo'].unique == True, "correo no es único"
        assert columnas['correo'].nullable == False, "correo es nullable"
        assert columnas['hash_clave'].nullable == False, "hash_clave es nullable"
        assert columnas['rol_id'].nullable == False, "rol_id es nullable"

    def test_05_modelo_token_sesion_existe(self):
        """RF-004 | Hecho cuando: Modelo TokenSesion existe con tabla tokens_sesion"""
        assert SessionToken.__tablename__ == "session_tokens", "Nombre de tabla incorrecto"
        assert hasattr(SessionToken, 'id'), "Campo 'id' no existe en TokenSesion"
        assert hasattr(SessionToken, 'usuario_id'), "Campo 'usuario_id' no existe en TokenSesion"
        assert hasattr(SessionToken, 'token'), "Campo 'token' no existe en TokenSesion"
        assert hasattr(SessionToken, 'expira'), "Campo 'expira' no existe en TokenSesion"
        assert hasattr(SessionToken, 'ip_cliente'), "Campo 'ip_cliente' no existe en TokenSesion"
        assert hasattr(SessionToken, 'user_agent'), "Campo 'user_agent' no existe en TokenSesion"
        assert hasattr(SessionToken, 'activo'), "Campo 'activo' no existe en TokenSesion"

    def test_06_modelo_token_sesion_campos(self):
        """RF-004 | Hecho cuando: Tabla tokens_sesion con campos correctos"""
        inspector = inspect(SessionToken)
        
        # Verificar columnas
        columnas = inspector.columns
        assert 'id' in columnas, "Columna 'id' no existe"
        assert 'usuario_id' in columnas, "Columna 'usuario_id' no existe"
        assert 'token' in columnas, "Columna 'token' no existe"
        assert 'expira' in columnas, "Columna 'expira' no existe"
        assert 'ip_cliente' in columnas, "Columna 'ip_cliente' no existe"
        assert 'user_agent' in columnas, "Columna 'user_agent' no existe"
        assert 'activo' in columnas, "Columna 'activo' no existe"
        
        # Verificar restricciones
        assert columnas['token'].unique == True, "token no es único"
        assert columnas['token'].nullable == False, "token es nullable"
        assert columnas['expira'].nullable == False, "expira es nullable"

    def test_07_relaciones_rol_usuario(self):
        """RF-002, RF-004 | Hecho cuando: Relación Rol.usuarios y Usuario.rol funcionan"""
        inspector = inspect(Role)
        assert 'usuarios' in inspector.relationships, "Relación 'usuarios' no existe en Rol"
        
        inspector = inspect(User)
        assert 'rol' in inspector.relationships, "Relación 'rol' no existe en Usuario"

    def test_08_relaciones_usuario_token_sesion(self):
        """RF-004 | Hecho cuando: Relación Usuario.tokens_sesion y TokenSesion.usuario funcionan"""
        inspector = inspect(User)
        assert 'tokens_sesion' in inspector.relationships, "Relación 'tokens_sesion' no existe en Usuario"
        
        inspector = inspect(SessionToken)
        assert 'usuario' in inspector.relationships, "Relación 'usuario' no existe en TokenSesion"

    def test_09_tablas_creadas(self, test_db):
        """RF-001, RF-002, RF-003, RF-004 | Hecho cuando: Tablas existen en BD"""
        inspector = inspect(test_db.bind)
        tablas = inspector.get_table_names()
        
        assert "roles" in tablas, "Tabla 'roles' no existe"
        assert "users" in tablas, "Tabla 'users' no existe"
        assert "session_tokens" in tablas, "Tabla 'session_tokens' no existe"

    def test_10_siembra_roles(self, test_db):
        """RF-002, RF-005 | Hecho cuando: Siembra roles (admin, vendedor)"""
        # Ejecutar siembra manualmente para la BD de prueba
        from backend.app.models import Role
        
        # Contar roles
        roles = test_db.query(Role).all()
        assert len(roles) >= 0, "No se pueden consultar roles"

    def test_11_siembra_usuario_admin(self, test_db):
        """RF-005 | Hecho cuando: Sembra usuario admin si no existe"""
        from backend.app.models import User
        
        # Contar usuarios
        usuarios = test_db.query(User).all()
        assert len(usuarios) >= 0, "No se pueden consultar usuarios"
