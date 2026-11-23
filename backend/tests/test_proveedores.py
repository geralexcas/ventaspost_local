"""
Tests para la gestión de Proveedores y Clientes - Spec 003.
RF-010 a RF-011: Gestión de proveedores y clientes.
"""
import pytest
from fastapi.testclient import TestClient


# Usamos los fixtures del conftest.py (automáticamente disponibles):
# - client: TestClient de FastAPI
# - auth_tokens: diccionario con tokens de admin y vendedor
# - headers_admin: headers de autorización para admin
# - headers_vendedor: headers de autorización para vendedor


class TestProveedores:
    """Tests CRUD de proveedores (solo admin)."""

    def test_crear_proveedor_como_admin(self, client, headers_admin):
        """RF-010: Crear proveedor como admin debe devolver 201."""
        response = client.post(
            "/api/v1/proveedores",
            headers=headers_admin,
            json={"nombre": "Proveedor Test", "contacto": "Juan Perez", "telefono": "123456789",
                  "email": "test@test.com", "direccion": "Calle Test 123", "condiciones_pago": "30 dias"}
        )
        assert response.status_code == 201
        data = response.json()
        assert data["nombre"] == "Proveedor Test"
        assert data["activo"] is True
        assert "id" in data

    def test_listar_proveedores_como_admin(self, client, headers_admin):
        """RF-010: Listar proveedores como admin debe devolver 200."""
        # Primero creamos un proveedor
        client.post("/api/v1/proveedores", headers=headers_admin,
                    json={"nombre": "Proveedor Test", "contacto": "Juan Perez", "telefono": "123456789",
                          "email": "test@test.com", "direccion": "Calle Test 123", "condiciones_pago": "30 dias"})
        
        response = client.get("/api/v1/proveedores", headers=headers_admin)
        assert response.status_code == 200
        data = response.json()
        assert len(data["proveedores"]) >= 1
        assert data["proveedores"][0]["nombre"] == "Proveedor Test"

    def test_obtener_proveedor_por_id_como_admin(self, client, headers_admin):
        """RF-010: Obtener proveedor por ID debe devolver 200."""
        # Crear proveedor
        crear = client.post("/api/v1/proveedores", headers=headers_admin,
                            json={"nombre": "Proveedor Test", "contacto": "Juan Perez", "telefono": "123456789",
                                  "email": "test@test.com", "direccion": "Calle Test 123", "condiciones_pago": "30 dias"})
        proveedor_id = crear.json()["id"]
        
        response = client.get(f"/api/v1/proveedores/{proveedor_id}", headers=headers_admin)
        assert response.status_code == 200
        assert response.json()["id"] == proveedor_id

    def test_actualizar_proveedor_como_admin(self, client, headers_admin):
        """RF-010: Actualizar proveedor como admin debe devolver 200."""
        # Crear proveedor
        crear = client.post("/api/v1/proveedores", headers=headers_admin,
                            json={"nombre": "Proveedor Test", "contacto": "Juan Perez", "telefono": "123456789",
                                  "email": "test@test.com", "direccion": "Calle Test 123", "condiciones_pago": "30 dias"})
        proveedor_id = crear.json()["id"]
        
        response = client.put(f"/api/v1/proveedores/{proveedor_id}", headers=headers_admin,
                              json={"nombre": "Proveedor Actualizado", "contacto": "Maria Lopez"})
        assert response.status_code == 200
        assert response.json()["nombre"] == "Proveedor Actualizado"

    def test_eliminar_proveedor_como_admin_sin_articulos(self, client, headers_admin):
        """RF-010: Eliminar proveedor sin artículos debe devolver 200."""
        # Crear proveedor
        crear = client.post("/api/v1/proveedores", headers=headers_admin,
                            json={"nombre": "Proveedor AEliminar", "contacto": "Juan Perez", "telefono": "123456789",
                                  "email": "eliminar@test.com", "direccion": "Calle AEliminar 123", "condiciones_pago": "30 dias"})
        proveedor_id = crear.json()["id"]
        
        response = client.delete(f"/api/v1/proveedores/{proveedor_id}", headers=headers_admin)
        assert response.status_code == 200
        assert "mensaje" in response.json()

    def test_vendedor_no_gestionar_proveedores(self, client, headers_admin, headers_vendedor):
        """RF-010: Vendedor NO debe poder gestionar proveedores (403)."""
        # Test GET
        response = client.get("/api/v1/proveedores", headers=headers_vendedor)
        assert response.status_code == 403
        
        # Test POST
        response = client.post("/api/v1/proveedores", headers=headers_vendedor,
                               json={"nombre": "Probe", "contacto": "Test"})
        assert response.status_code == 403
        
        # Test PUT
        # Primero creamos un proveedor como admin para intentar actualizar
        client.post("/api/v1/proveedores", headers=headers_admin,
                    json={"nombre": "Probe", "contacto": "Test"})
        response = client.put("/api/v1/proveedores/1", headers=headers_vendedor,
                              json={"nombre": "Actualizado"})
        assert response.status_code == 403
        
        # Test DELETE
        response = client.delete("/api/v1/proveedores/1", headers=headers_vendedor)
        assert response.status_code == 403


class TestClientes:
    """Tests CRUD de clientes."""

    def test_crear_cliente_como_admin(self, client, headers_admin):
        """RF-011: Crear cliente como admin debe devolver 201."""
        response = client.post(
            "/api/v1/clientes",
            headers=headers_admin,
            json={"nombre": "Cliente Test", "contacto": "Juan Perez", "telefono": "123456789",
                  "email": "cliente@test.com", "direccion": "Calle Test 123", "limite_credito": 500.0}
        )
        assert response.status_code == 201
        data = response.json()
        assert data["nombre"] == "Cliente Test"
        assert data["activo"] is True
        assert "id" in data

    def test_listar_clientes_como_admin(self, client, headers_admin):
        """RF-011: Listar clientes como admin debe devolver 200."""
        # Crear cliente
        client.post("/api/v1/clientes", headers=headers_admin,
                    json={"nombre": "Cliente Test", "contacto": "Juan Perez", "telefono": "123456789",
                          "email": "cliente@test.com", "direccion": "Calle Test 123", "limite_credito": 500.0})
        
        response = client.get("/api/v1/clientes", headers=headers_admin)
        assert response.status_code == 200
        data = response.json()
        assert len(data["clientes"]) >= 1
        assert data["clientes"][0]["nombre"] == "Cliente Test"

    def test_listar_clientes_como_vendedor(self, client, headers_admin, headers_vendedor):
        """RF-011: Listar clientes como vendedor debe devolver 200."""
        # Crear cliente como admin
        client.post("/api/v1/clientes", headers=headers_admin,
                    json={"nombre": "Cliente Test", "contacto": "Juan Perez", "telefono": "123456789",
                          "email": "cliente@test.com", "direccion": "Calle Test 123", "limite_credito": 500.0})
        
        response = client.get("/api/v1/clientes", headers=headers_vendedor)
        assert response.status_code == 200
        assert len(response.json()["clientes"]) >= 1

    def test_obtener_cliente_por_id_como_admin_o_vendedor(self, client, headers_admin, headers_vendedor):
        """RF-011: Obtener cliente por ID debe devolver 200."""
        # Crear cliente
        crear = client.post("/api/v1/clientes", headers=headers_admin,
                            json={"nombre": "Cliente Test", "contacto": "Juan Perez", "telefono": "123456789",
                                  "email": "cliente@test.com", "direccion": "Calle Test 123", "limite_credito": 500.0})
        cliente_id = crear.json()["id"]
        
        # Test con admin
        response = client.get(f"/api/v1/clientes/{cliente_id}", headers=headers_admin)
        assert response.status_code == 200
        
        # Test con vendedor
        response = client.get(f"/api/v1/clientes/{cliente_id}", headers=headers_vendedor)
        assert response.status_code == 200

    def test_actualizar_cliente_como_admin(self, client, headers_admin):
        """RF-011: Actualizar cliente como admin debe devolver 200."""
        # Crear cliente
        crear = client.post("/api/v1/clientes", headers=headers_admin,
                            json={"nombre": "Cliente Test", "contacto": "Juan Perez", "telefono": "123456789",
                                  "email": "cliente@test.com", "direccion": "Calle Test 123", "limite_credito": 500.0})
        cliente_id = crear.json()["id"]
        
        response = client.put(f"/api/v1/clientes/{cliente_id}", headers=headers_admin,
                              json={"nombre": "Cliente Actualizado", "limite_credito": 1000.0})
        assert response.status_code == 200
        assert response.json()["nombre"] == "Cliente Actualizado"
        assert response.json()["limite_credito"] == 1000.0

    def test_eliminar_cliente_como_admin(self, client, headers_admin):
        """RF-011: Eliminar cliente como admin debe devolver 200."""
        # Crear cliente
        crear = client.post("/api/v1/clientes", headers=headers_admin,
                            json={"nombre": "Cliente AEliminar", "contacto": "Juan Perez", "telefono": "123456789",
                  "email": "eliminar@test.com", "direccion": "Calle AEliminar 123", "limite_credito": 100.0})
        cliente_id = crear.json()["id"]
        
        response = client.delete(f"/api/v1/clientes/{cliente_id}", headers=headers_admin)
        assert response.status_code == 200
        assert "mensaje" in response.json()

    def test_vendedor_no_gestionar_clientes(self, client, headers_admin, headers_vendedor):
        """RF-011: Vendedor NO debe poder gestionar clientes (403 en operaciones de escritura)."""
        # Crear cliente como admin
        client.post("/api/v1/clientes", headers=headers_admin,
                    json={"nombre": "Cliente Probe", "contacto": "Test", "telefono": "999", "email": "probe@test.com",
                          "direccion": "Calle Probe", "limite_credito": 0.0})
        
        # Test POST (intentar crear como vendedor)
        response = client.post("/api/v1/clientes", headers=headers_vendedor,
                               json={"nombre": "Nuevo", "telefono": "111", "email": "nuevo@test.com",
                             "direccion": "Calle Nuevo", "limite_credito": 0.0})
        assert response.status_code == 403
        
        # Test PUT (intentar actualizar como vendedor)
        response = client.put("/api/v1/clientes/1", headers=headers_vendedor,
                              json={"nombre": "Actualizado"})
        assert response.status_code == 403
        
        # Test DELETE (intentar eliminar como vendedor)
        response = client.delete("/api/v1/clientes/1", headers=headers_vendedor)
        assert response.status_code == 403
        
        # Test GET debe funcionar para vendedor
        response = client.get("/api/v1/clientes", headers=headers_vendedor)
        assert response.status_code == 200

    def test_buscar_proveedores_por_nombre(self, client, headers_admin):
        """RF-012: Buscar proveedores por nombre debe devolver 200."""
        # Crear un proveedor para buscar
        client.post("/api/v1/proveedores", headers=headers_admin,
                    json={"nombre": "Proveedor Busqueda", "contacto": "Test", "telefono": "111",
                          "email": "busqueda@test.com", "direccion": "Calle Test", "condiciones_pago": "30 dias"})
        
        # Buscar por nombre
        response = client.get("/api/v1/proveedores?nombre=Busqueda", headers=headers_admin)
        assert response.status_code == 200
        data = response.json()
        assert len(data["proveedores"]) >= 1
        assert any(p["nombre"] == "Proveedor Busqueda" for p in data["proveedores"])

    def test_buscar_clientes_por_nombre(self, client, headers_admin):
        """RF-012: Buscar clientes por nombre debe devolver 200."""
        # Crear un cliente para buscar
        client.post("/api/v1/clientes", headers=headers_admin,
                    json={"nombre": "Cliente Busqueda", "contacto": "Test", "telefono": "111",
                          "email": "busqueda@test.com", "direccion": "Calle Test", "limite_credito": 100.0})
        
        # Buscar por nombre
        response = client.get("/api/v1/clientes?nombre=Busqueda", headers=headers_admin)
        assert response.status_code == 200
        data = response.json()
        assert len(data["clientes"]) >= 1
        assert any(c["nombre"] == "Cliente Busqueda" for c in data["clientes"])

    def test_filtrar_clientes_por_estado_activo(self, client, headers_admin):
        """RF-012: Filtrar clientes por estado activo debe devolver 200."""
        # Crear clientes activos e inactivos
        client.post("/api/v1/clientes", headers=headers_admin,
                    json={"nombre": "Cliente Activo", "contacto": "Test", "telefono": "111",
                          "email": "activo@test.com", "direccion": "Calle Activo", "limite_credito": 100.0})
        client.post("/api/v1/clientes", headers=headers_admin,
                    json={"nombre": "Cliente Inactivo", "contacto": "Test", "telefono": "222",
                          "email": "inactivo@test.com", "direccion": "Calle Inactivo", "limite_credito": 50.0})
        
        # Filtrar por activo=true
        response = client.get("/api/v1/clientes?activo=true", headers=headers_admin)
        assert response.status_code == 200
        data = response.json()
        # Deberían venir solo los clientes activos
        assert all(c["activo"] for c in data["clientes"])