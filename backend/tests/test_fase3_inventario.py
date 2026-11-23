"""
Tests para Fase 3: Inventario y Movimientos (Spec 002: Gestión de Artículos e Inventario).
Cubre T9, T10 y T11:
- T9: Servicio de inventario (ajuste, promedio ponderado, bloqueo transaccional)
- T10: Endpoint de ajuste de inventario y movimientos por artículo
- T11: Endpoint de listado general de movimientos
"""

import pytest
from decimal import Decimal
from datetime import datetime, timezone
from fastapi import HTTPException

from backend.app.models import Article, InventoryMovement, User, Role
from backend.app.schemas.movements import InventoryAdjustmentRequest
from backend.app.services.auth import AuthService

# Intentar importar servicio de inventario (fallará en TDD RED inicial)
try:
    from backend.app.services.inventory import InventoryService
except ImportError:
    InventoryService = None


@pytest.fixture
def auth_tokens_fase3(test_db):
    """Crea roles, usuario admin y usuario vendedor, y genera tokens de sesión."""
    rol_admin = Role(nombre="admin", descripcion="Administrador")
    rol_vendedor = Role(nombre="vendedor", descripcion="Vendedor")
    test_db.add_all([rol_admin, rol_vendedor])
    test_db.flush()

    admin = User(
        correo="admin_inv@test.com",
        hash_clave=AuthService.hash_clave("admin123"),
        rol_id=rol_admin.id,
        activo=True
    )
    vendedor = User(
        correo="vendedor_inv@test.com",
        hash_clave=AuthService.hash_clave("vendedor123"),
        rol_id=rol_vendedor.id,
        activo=True
    )
    test_db.add_all([admin, vendedor])
    test_db.commit()

    token_admin = AuthService.generar_token(test_db, admin.id)
    token_vendedor = AuthService.generar_token(test_db, vendedor.id)

    return {
        "admin_token": token_admin,
        "vendedor_token": token_vendedor,
        "admin_id": admin.id,
        "vendedor_id": vendedor.id
    }


class TestT9ServicioInventario:
    """T9 — Servicio de inventario: Ajuste, promedio ponderado y registro de movimientos"""

    def test_01_ajuste_promedio_ponderado_ejemplo_spec(self, test_db, auth_tokens_fase3):
        """
        T9 | RF-012 | Hecho cuando:
        stock_actual = 50.000, costo_actual = 12.50
        cantidad_nueva = 20.000, costo_nuevo = 13.00
        -> nuevo_costo_promedio = 12.64, stock_final = 70.000, costo_total = 884.80
        """
        assert InventoryService is not None, "ServicioInventario no está implementado"

        art = Article(
            code="ART-EJEMPLO",
            name="Coca-Cola 600ml",
            cost=Decimal("12.50"),
            price=Decimal("18.00"),
            stock=Decimal("50.000"),
            minimum_stock=Decimal("10.000"),
            unit_of_measure="unidad",
            active=True
        )
        test_db.add(art)
        test_db.commit()

        ajuste_req = InventoryAdjustmentRequest(
            purchase_cost=Decimal("13.00"),
            quantity=Decimal("20.000")
        )

        resultado = InventoryService.ajustar_inventario(
            db=test_db,
            article_id=art.id,
            ajuste_in=ajuste_req,
            user_id=auth_tokens_fase3["admin_id"],
            reference="Compra factura #123"
        )

        # Verificar respuesta del servicio
        assert resultado["article_id"] == art.id
        assert resultado["previous_cost"] == "12.50"
        assert resultado["previous_stock"] == "50.000"
        assert resultado["new_cost"] == "12.64"
        assert resultado["new_stock"] == "70.000"
        assert resultado["total_cost"] == "884.80"

        # Verificar actualización del artículo en base de datos
        art_db = test_db.query(Article).filter_by(id=art.id).first()
        assert art_db.cost == Decimal("12.64")
        assert art_db.stock == Decimal("70.000")
        assert art_db.updated_at is not None

        # Verificar registro de movimiento en movimientos_inventario
        movs = test_db.query(InventoryMovement).filter_by(article_id=art.id).all()
        assert len(movs) == 1
        mov = movs[0]
        assert mov.type == "entrada"
        assert mov.quantity == Decimal("20.000")
        assert mov.unit_cost == Decimal("13.00")
        assert mov.previous_stock == Decimal("50.000")
        assert mov.new_stock == Decimal("70.000")
        assert mov.user_id == auth_tokens_fase3["admin_id"]
        assert mov.reference == "Compra factura #123"

    def test_02_ajuste_inventario_stock_cero(self, test_db, auth_tokens_fase3):
        """T9 | RF-012 | Hecho cuando: Si stock_actual = 0, el nuevo costo es costo_compra"""
        assert InventoryService is not None

        art = Article(
            code="ART-CERO",
            name="Producto Nuevo Stock 0",
            cost=Decimal("0.00"),
            price=Decimal("20.00"),
            stock=Decimal("0.000"),
            unit_of_measure="unidad",
            active=True
        )
        test_db.add(art)
        test_db.commit()

        ajuste_req = InventoryAdjustmentRequest(
            purchase_cost=Decimal("15.50"),
            quantity=Decimal("10.000")
        )

        resultado = InventoryService.ajustar_inventario(
            db=test_db,
            article_id=art.id,
            ajuste_in=ajuste_req,
            user_id=auth_tokens_fase3["admin_id"]
        )

        assert resultado["new_cost"] == "15.50"
        assert resultado["new_stock"] == "10.000"
        assert resultado["total_cost"] == "155.00"

    def test_03_ajuste_inventario_articulo_inactivo_409(self, test_db, auth_tokens_fase3):
        """T9 | RF-012 | Hecho cuando: Rechaza ajuste sobre artículo inactivo con error 409"""
        assert InventoryService is not None

        art = Article(
            code="ART-INACTIVO",
            name="Producto Desactivado",
            cost=Decimal("10.00"),
            price=Decimal("15.00"),
            stock=Decimal("5.000"),
            unit_of_measure="unidad",
            active=False
        )
        test_db.add(art)
        test_db.commit()

        ajuste_req = InventoryAdjustmentRequest(
            purchase_cost=Decimal("12.00"),
            quantity=Decimal("5.000")
        )

        with pytest.raises(HTTPException) as exc:
            InventoryService.ajustar_inventario(
                db=test_db,
                article_id=art.id,
                ajuste_in=ajuste_req,
                user_id=auth_tokens_fase3["admin_id"]
            )
        assert exc.value.status_code == 409

    def test_04_ajuste_inventario_articulo_no_encontrado_404(self, test_db, auth_tokens_fase3):
        """T9 | Hecho cuando: 404 si el artículo no existe"""
        assert InventoryService is not None

        ajuste_req = InventoryAdjustmentRequest(
            purchase_cost=Decimal("10.00"),
            quantity=Decimal("5.000")
        )

        with pytest.raises(HTTPException) as exc:
            InventoryService.ajustar_inventario(
                db=test_db,
                article_id=99999,
                ajuste_in=ajuste_req,
                user_id=auth_tokens_fase3["admin_id"]
            )
        assert exc.value.status_code == 404

    def test_05_listar_movimientos_articulo(self, test_db, auth_tokens_fase3):
        """T9 | RF-014 | Hecho cuando: listar_movimientos_articulo devuelve historial ordenado"""
        assert InventoryService is not None

        art = Article(
            code="ART-MOV-LIST",
            name="Producto con Movs",
            cost=Decimal("10.00"),
            price=Decimal("15.00"),
            stock=Decimal("0.000"),
            unit_of_measure="unidad",
            active=True
        )
        test_db.add(art)
        test_db.commit()

        # Realizar 2 ajustes sucesivos
        InventoryService.ajustar_inventario(
            db=test_db,
            article_id=art.id,
            ajuste_in=InventoryAdjustmentRequest(purchase_cost=Decimal("10.00"), quantity=Decimal("5.000")),
            user_id=auth_tokens_fase3["admin_id"]
        )
        InventoryService.ajustar_inventario(
            db=test_db,
            article_id=art.id,
            ajuste_in=InventoryAdjustmentRequest(purchase_cost=Decimal("12.00"), quantity=Decimal("5.000")),
            user_id=auth_tokens_fase3["admin_id"]
        )

        historial = InventoryService.listar_movimientos_articulo(test_db, art.id, page=1, per_page=10)
        assert historial["total"] == 2
        assert len(historial["movements"]) == 2


class TestT10EndpointAjusteYMovimientos:
    """T10 — Endpoints de ajuste de inventario y movimientos por artículo"""

    def test_01_post_ajustar_inventario_admin_200(self, client, auth_tokens_fase3):
        """T10 | RF-012 | Hecho cuando: POST /api/v1/articles/{id}/adjust-inventory devuelve 200 con contrato exacto"""
        headers_admin = {"Authorization": f"Bearer {auth_tokens_fase3['admin_token']}"}

        # Crear artículo
        crear = client.post(
            "/api/v1/articles",
            json={
                "code": "ART-AJUSTE-API",
                "name": "Refresco Cola 600ml",
                "cost": "12.50",
                "price": "18.00",
                "stock": "50.000",
                "unit_of_measure": "unidad"
            },
            headers=headers_admin
        )
        art_id = crear.json()["id"]

        # Ajustar inventario
        payload = {
            "purchase_cost": "13.00",
            "quantity": "20.000"
        }
        res = client.post(f"/api/v1/articles/{art_id}/adjust-inventory", json=payload, headers=headers_admin)
        assert res.status_code == 200
        data = res.json()

        assert data["article_id"] == art_id
        assert data["previous_cost"] == "12.50"
        assert data["previous_stock"] == "50.000"
        assert data["new_cost"] == "12.64"
        assert data["new_stock"] == "70.000"
        assert data["total_cost"] == "884.80"

    def test_02_post_ajustar_inventario_vendedor_403(self, client, auth_tokens_fase3):
        """T10 | RF-012 | Hecho cuando: Vendedor recibe 403 Forbidden al ajustar"""
        headers_admin = {"Authorization": f"Bearer {auth_tokens_fase3['admin_token']}"}
        crear = client.post(
            "/api/v1/articles",
            json={"name": "Para Ajuste Vendedor", "cost": "10.00", "price": "15.00", "unit_of_measure": "u"},
            headers=headers_admin
        )
        art_id = crear.json()["id"]

        headers_vendedor = {"Authorization": f"Bearer {auth_tokens_fase3['vendedor_token']}"}
        payload = {"purchase_cost": "12.00", "quantity": "10.000"}
        res = client.post(f"/api/v1/articles/{art_id}/adjust-inventory", json=payload, headers=headers_vendedor)
        assert res.status_code == 403

    def test_03_post_ajustar_inventario_sin_auth_401(self, client):
        """T10 | Hecho cuando: Solicitud sin auth devuelve 401"""
        res = client.post("/api/v1/articles/1/adjust-inventory", json={"purchase_cost": "10.00", "quantity": "5.000"})
        assert res.status_code == 401

    def test_04_get_movimientos_articulo_admin_y_vendedor_200(self, client, auth_tokens_fase3):
        """T10 | RF-014 | Hecho cuando: GET /api/v1/articles/{id}/movements accesible por admin y vendedor"""
        headers_admin = {"Authorization": f"Bearer {auth_tokens_fase3['admin_token']}"}
        headers_vendedor = {"Authorization": f"Bearer {auth_tokens_fase3['vendedor_token']}"}

        # Crear artículo y ajustar inventario
        crear = client.post(
            "/api/v1/articles",
            json={"name": "Para Movs Historial", "cost": "10.00", "price": "15.00", "unit_of_measure": "u"},
            headers=headers_admin
        )
        art_id = crear.json()["id"]

        client.post(
            f"/api/v1/articles/{art_id}/adjust-inventory",
            json={"purchase_cost": "11.00", "quantity": "5.000"},
            headers=headers_admin
        )

        # Admin consulta
        res_adm = client.get(f"/api/v1/articles/{art_id}/movements", headers=headers_admin)
        assert res_adm.status_code == 200
        assert res_adm.json()["total"] == 1
        assert res_adm.json()["movements"][0]["type"] == "entrada"

        # Vendedor consulta
        res_vend = client.get(f"/api/v1/articles/{art_id}/movements", headers=headers_vendedor)
        assert res_vend.status_code == 200
        assert res_vend.json()["total"] == 1


class TestT11EndpointMovimientosGeneral:
    """T11 — Endpoint de listado general de movimientos (/api/v1/inventory-movements)"""

    def test_01_get_movimientos_general_admin_200(self, client, auth_tokens_fase3):
        """T11 | RF-014 | Hecho cuando: GET /api/v1/inventory-movements accesible por admin con paginación"""
        headers_admin = {"Authorization": f"Bearer {auth_tokens_fase3['admin_token']}"}

        # Crear y ajustar 2 artículos
        for i in range(2):
            crear = client.post(
                "/api/v1/articles",
                json={"name": f"Art General {i}", "cost": "10.00", "price": "15.00", "unit_of_measure": "u"},
                headers=headers_admin
            )
            art_id = crear.json()["id"]
            client.post(
                f"/api/v1/articles/{art_id}/adjust-inventory",
                json={"purchase_cost": "12.00", "quantity": "10.000"},
                headers=headers_admin
            )

        res = client.get("/api/v1/inventory-movements", headers=headers_admin)
        assert res.status_code == 200
        data = res.json()
        assert data["total"] >= 2
        assert len(data["movements"]) >= 2
        assert "page" in data
        assert "per_page" in data
        assert "total_pages" in data

    def test_02_get_movimientos_general_vendedor_403(self, client, auth_tokens_fase3):
        """T11 | RF-014 | Hecho cuando: Vendedor recibe 403 Forbidden en listado general"""
        headers_vendedor = {"Authorization": f"Bearer {auth_tokens_fase3['vendedor_token']}"}
        res = client.get("/api/v1/inventory-movements", headers=headers_vendedor)
        assert res.status_code == 403

    def test_03_get_movimientos_general_anonimo_401(self, client):
        """T11 | Hecho cuando: Solicitud sin auth devuelve 401"""
        res = client.get("/api/v1/inventory-movements")
        assert res.status_code == 401
