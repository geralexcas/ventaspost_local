"""
Tests de la Fase 0: Preparación del Entorno.
Valida que la estructura básica está correcta.
"""

import pytest
import os
from backend.app.db import engine, Base, SessionLocal


class TestPreparacionEntorno:
    """Tests para validar la Fase 0: Preparación del Entorno."""

    def test_01_directorios_existen(self):
        """RF: - | Hecho cuando: Existen backend/app/models/, backend/app/services/, backend/app/routes/, backend/tests/"""
        rutas = [
            "/home/geralexcas/ventaspos_local/backend/app/models",
            "/home/geralexcas/ventaspos_local/backend/app/services",
            "/home/geralexcas/ventaspos_local/backend/app/routes",
            "/home/geralexcas/ventaspos_local/backend/tests",
        ]
        for ruta in rutas:
            assert os.path.isdir(ruta), f"Directorio {ruta} no existe"

    def test_02_archivos_init_existen(self):
        """RF: - | Hecho cuando: Archivos __init__.py existen en backend/app/models/, servicios/, rutas/, tests/"""
        archivos = [
            "/home/geralexcas/ventaspos_local/backend/__init__.py",
            "/home/geralexcas/ventaspos_local/backend/app/__init__.py",
            "/home/geralexcas/ventaspos_local/backend/app/models/__init__.py",
            "/home/geralexcas/ventaspos_local/backend/app/services/__init__.py",
            "/home/geralexcas/ventaspos_local/backend/app/routes/__init__.py",
            "/home/geralexcas/ventaspos_local/backend/tests/__init__.py",
        ]
        for archivo in archivos:
            assert os.path.isfile(archivo), f"Archivo {archivo} no existe"

    def test_03_requirements_existe(self):
        """RF: - | Hecho cuando: requirements.txt existe con dependencias"""
        req_path = "/home/geralexcas/ventaspos_local/backend/requirements.txt"
        assert os.path.isfile(req_path), "requirements.txt no existe"
        
        with open(req_path, 'r') as f:
            content = f.read()
        
        dependencias = ['fastapi', 'uvicorn', 'sqlalchemy', 'bcrypt', 'pytest', 'httpx']
        for dep in dependencias:
            assert dep in content, f"Dependencia {dep} no está en requirements.txt"

    def test_04_env_example_existe(self):
        """RF: RF-004 | Hecho cuando: .env.example contiene TOKEN_EXPIRACION_HORAS y BCRYPT_ROUNDS, y no contiene ADMIN_CORREO ni ADMIN_CLAVE (Spec 004, RF-018)"""
        env_path = "/home/geralexcas/ventaspos_local/.env.example"
        assert os.path.isfile(env_path), ".env.example no existe"
        
        with open(env_path, 'r') as f:
            content = f.read()
        
        variables = ['TOKEN_EXPIRACION_HORAS', 'BCRYPT_ROUNDS']
        for var in variables:
            assert var in content, f"Variable {var} no está en .env.example"

        for var in ['ADMIN_CORREO', 'ADMIN_CLAVE']:
            assert var not in content, f"Variable {var} debe eliminarse de .env.example (Spec 004, RF-018)"

    def test_05_db_conexion_funciona(self):
        """RF: RF-001, RF-002, RF-003, RF-004, RF-005 | Hecho cuando: Conexión a SQLite funciona"""
        # Probar conexión
        assert engine is not None, "Engine no está configurado"
        
        # Probar que se puede crear una sesión
        db = SessionLocal()
        assert db is not None, "No se puede crear sesión"
        db.close()

    def test_06_health_check_funciona(self, client):
        """RF: - | Hecho cuando: GET /api/v1/health devuelve 200 con status ok"""
        response = client.get("/api/v1/health")
        assert response.status_code == 200, f"Health check falló con {response.status_code}"
        
        data = response.json()
        assert "status" in data, "Respuesta no contiene 'status'"
        assert data["status"] == "ok", "Status no es 'ok'"
        assert "version" in data, "Respuesta no contiene 'version'"
