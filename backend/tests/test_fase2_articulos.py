"""
Tests para Fase 2: CRUD de Artículos (Spec 002: Gestión de Artículos e Inventario).
Cubre T5, T6, T7 y T8:
- T5: Crear y listar paginado en servicio de artículos
- T6: Obtener por ID y actualizar en servicio de artículos
- T7: Eliminar con regla soft/hard delete en servicio de artículos
- T8: Endpoints CRUD de artículos con auth y roles
"""

import pytest
from decimal import Decimal
from datetime import datetime, timezone
from fastapi import HTTPException

from backend.app.models import Article, InventoryMovement, User, Role
from backend.app.schemas.articles import ArticleCreate, ArticleUpdate
from backend.app.services.auth import AuthService

# Intentar importar servicio y router (fallará en TDD RED inicial)
try:
    from backend.app.services.articles import ArticleService
except ImportError:
    ArticleService = None


@pytest.fixture
def auth_tokens(test_db):
    """Crea roles, usuario admin y usuario vendedor, y genera tokens de sesión."""
    rol_admin = Role(nombre="admin", descripcion="Administrador")
    rol_vendedor = Role(nombre="vendedor", descripcion="Vendedor")
    test_db.add_all([rol_admin, rol_vendedor])
    test_db.flush()

    admin = User(
        correo="admin_crud@test.com",
        hash_clave=AuthService.hash_clave("admin123"),
        rol_id=rol_admin.id,
        activo=True
    )
    vendedor = User(
        correo="vendedor_crud@test.com",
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


class TestT5ServicioCrearYListar:
    """T5 — Servicio de artículos: Crear y listar con filtros y paginación"""

    def test_01_crear_articulo_exitoso(self, test_db):
        """T5 | Hecho cuando: crear_articulo guarda y retorna el artículo correctamente"""
        assert ArticleService is not None, "ServicioArticulos no está implementado"

        datos = ArticleCreate(
            code="ART-9999",
            barcode="7501000000012",
            name="Galletas de Chocolate",
            description="Galletas rellenas",
            cost=Decimal("15.50"),
            price=Decimal("22.00"),
            stock=Decimal("100.000"),
            minimum_stock=Decimal("20.000"),
            unit_of_measure="paquete",
            category="Snacks",
            active=True
        )
        article = ArticleService.crear_articulo(test_db, datos)
        assert article.id is not None
        assert article.code == "ART-9999"
        assert article.barcode == "7501000000012"
        assert article.cost == Decimal("15.50")
        assert article.stock == Decimal("100.000")

    def test_01b_crear_articulo_no_gravado(self, test_db):
        """T5 | Hecho cuando: taxable=False se guarda en el artículo creado"""
        assert ArticleService is not None

        datos = ArticleCreate(
            name="Producto sin IVA",
            cost=Decimal("10.00"),
            price=Decimal("15.00"),
            unit_of_measure="unidad",
            taxable=False,
        )
        article = ArticleService.crear_articulo(test_db, datos)
        assert article.taxable is False

    def test_02_crear_articulo_autogenera_codigo(self, test_db):
        """T5 | Hecho cuando: autogenera código en formato ART-0001, ART-0002 si viene vacío o None"""
        assert ArticleService is not None

        datos1 = ArticleCreate(
            name="Producto Auto 1",
            cost=Decimal("10.00"),
            price=Decimal("15.00"),
            unit_of_measure="unidad"
        )
        art1 = ArticleService.crear_articulo(test_db, datos1)
        assert art1.code == "ART-0001"

        datos2 = ArticleCreate(
            name="Producto Auto 2",
            cost=Decimal("20.00"),
            price=Decimal("25.00"),
            unit_of_measure="unidad"
        )
        art2 = ArticleService.crear_articulo(test_db, datos2)
        assert art2.code == "ART-0002"

    def test_03_crear_articulo_codigo_duplicado_409(self, test_db):
        """T5 | Hecho cuando: Rechaza código interno duplicado con error 409"""
        assert ArticleService is not None

        datos = ArticleCreate(
            code="ART-DUP",
            name="Producto 1",
            cost=Decimal("10.00"),
            price=Decimal("15.00"),
            unit_of_measure="unidad"
        )
        ArticleService.crear_articulo(test_db, datos)

        datos_dup = ArticleCreate(
            code="ART-DUP",
            name="Producto 2",
            cost=Decimal("12.00"),
            price=Decimal("18.00"),
            unit_of_measure="unidad"
        )
        with pytest.raises(HTTPException) as exc:
            ArticleService.crear_articulo(test_db, datos_dup)
        assert exc.value.status_code == 409

    def test_04_crear_articulo_codigo_barras_duplicado_409(self, test_db):
        """T5 | Hecho cuando: Rechaza código de barras duplicado con error 409"""
        assert ArticleService is not None

        datos1 = ArticleCreate(
            code="ART-B1",
            barcode="7501000000012",
            name="Producto Barras 1",
            cost=Decimal("10.00"),
            price=Decimal("15.00"),
            unit_of_measure="unidad"
        )
        ArticleService.crear_articulo(test_db, datos1)

        datos2 = ArticleCreate(
            code="ART-B2",
            barcode="7501000000012",
            name="Producto Barras 2",
            cost=Decimal("12.00"),
            price=Decimal("18.00"),
            unit_of_measure="unidad"
        )
        with pytest.raises(HTTPException) as exc:
            ArticleService.crear_articulo(test_db, datos2)
        assert exc.value.status_code == 409

    def test_05_listar_articulos_paginado_y_filtros(self, test_db):
        """T5 | Hecho cuando: listar_articulos soporta paginación y filtros"""
        assert ArticleService is not None

        # Crear 5 artículos de prueba
        categorias = ["Bebidas", "Bebidas", "Snacks", "Lácteos", "Bebidas"]
        nombres = ["Agua Mineral", "Jugo de Naranja", "Papas Fritas", "Leche Entera", "Refresco Cola"]
        for i in range(5):
            art = Article(
                code=f"ART-{i+1:04d}",
                barcode=f"75010000000{i}0" if i > 0 else None,
                name=nombres[i],
                cost=Decimal("10.00"),
                price=Decimal("15.00"),
                stock=Decimal(str((i + 1) * 10)),
                minimum_stock=Decimal("15.000"),
                unit_of_measure="unidad",
                category=categorias[i],
                active=True if i != 4 else False
            )
            test_db.add(art)
        test_db.commit()

        # Paginación básica
        res = ArticleService.listar_articulos(test_db, page=1, per_page=3)
        assert res["total"] == 5
        assert len(res["articles"]) == 3
        assert res["page"] == 1
        assert res["per_page"] == 3
        assert res["total_pages"] == 2

        # Filtro por nombre (insensible a mayúsculas / parcial)
        res_nombre = ArticleService.listar_articulos(test_db, name="jugo")
        assert res_nombre["total"] == 1
        assert res_nombre["articles"][0].name == "Jugo de Naranja"

        # Filtro por prefijo del nombre (autocompletado de ventas)
        res_prefijo = ArticleService.listar_articulos(test_db, name_prefix="jug")
        assert res_prefijo["total"] == 1
        assert res_prefijo["articles"][0].name == "Jugo de Naranja"
        res_prefijo_sin = ArticleService.listar_articulos(test_db, name_prefix="naranja")
        assert res_prefijo_sin["total"] == 0

        # Filtro por categoría
        res_cat = ArticleService.listar_articulos(test_db, category="Bebidas")
        assert res_cat["total"] == 3

        # Filtro por activo
        res_inactivos = ArticleService.listar_articulos(test_db, active=False)
        assert res_inactivos["total"] == 1
        assert res_inactivos["articles"][0].name == "Refresco Cola"

        # Filtro por stock_minimo (stock >= X)
        res_stock_min = ArticleService.listar_articulos(test_db, minimum_stock=Decimal("30.000"))
        assert res_stock_min["total"] == 3

        # Filtro por stock_maximo (stock <= X)
        res_stock_max = ArticleService.listar_articulos(test_db, maximum_stock=Decimal("20.000"))
        assert res_stock_max["total"] == 2


class TestT6ServicioObtenerYActualizar:
    """T6 — Servicio de artículos: Obtener por ID y actualizar con inmutabilidad"""

    def test_01_obtener_articulo_existente(self, test_db):
        """T6 | Hecho cuando: obtener_articulo devuelve el artículo por ID"""
        assert ArticleService is not None

        art = Article(
            code="ART-0010",
            name="Café Soluble",
            cost=Decimal("25.00"),
            price=Decimal("35.00"),
            unit_of_measure="frasco",
            active=True
        )
        test_db.add(art)
        test_db.commit()

        obtenido = ArticleService.obtener_articulo(test_db, art.id)
        assert obtenido.id == art.id
        assert obtenido.code == "ART-0010"

    def test_02_obtener_articulo_inexistente_404(self, test_db):
        """T6 | Hecho cuando: obtener_articulo lanza 404 si el ID no existe"""
        assert ArticleService is not None

        with pytest.raises(HTTPException) as exc:
            ArticleService.obtener_articulo(test_db, 9999)
        assert exc.value.status_code == 404

    def test_03_actualizar_articulo_exitoso(self, test_db):
        """T6 | Hecho cuando: actualizar_articulo modifica campos permitidos y fecha_actualiza"""
        assert ArticleService is not None

        art = Article(
            code="ART-0011",
            name="Té Verde",
            cost=Decimal("15.00"),
            price=Decimal("20.00"),
            unit_of_measure="caja",
            active=True
        )
        test_db.add(art)
        test_db.commit()

        actualizacion = ArticleUpdate(
            name="Té Verde Orgánico",
            price=Decimal("24.00")
        )
        actualizado = ArticleService.actualizar_articulo(test_db, art.id, actualizacion)
        assert actualizado.name == "Té Verde Orgánico"
        assert actualizado.price == Decimal("24.00")
        assert actualizado.updated_at is not None

    def test_04_actualizar_articulo_rechaza_inmutables_409(self, test_db):
        """T6 | Hecho cuando: Rechaza modificación de id, codigo o codigo_barras con 409"""
        assert ArticleService is not None

        art = Article(
            code="ART-ORIGINAL",
            barcode="7501000000012",
            name="Original",
            cost=Decimal("10.00"),
            price=Decimal("15.00"),
            unit_of_measure="unidad",
            active=True
        )
        test_db.add(art)
        test_db.commit()

        # Intento de cambiar código
        with pytest.raises(HTTPException) as exc1:
            ArticleService.actualizar_articulo(
                test_db, art.id, ArticleUpdate(code="ART-CAMBIADO")
            )
        assert exc1.value.status_code == 409

        # Intento de cambiar código de barras
        with pytest.raises(HTTPException) as exc2:
            ArticleService.actualizar_articulo(
                test_db, art.id, ArticleUpdate(barcode="7501000000029")
            )
        assert exc2.value.status_code == 409

        # Intento de cambiar ID
        with pytest.raises(HTTPException) as exc3:
            ArticleService.actualizar_articulo(
                test_db, art.id, ArticleUpdate(id=888)
            )
        assert exc3.value.status_code == 409


class TestT7ServicioEliminarArticulo:
    """T7 — Servicio de artículos: Eliminar con soft-delete y hard-delete"""

    def test_01_eliminar_sin_movimientos_hard_delete(self, test_db):
        """T7 | Hecho cuando: borra físicamente si no tiene movimientos registrados"""
        assert ArticleService is not None

        art = Article(
            code="ART-SIN-MOV",
            name="Artículo Sin Movimientos",
            cost=Decimal("10.00"),
            price=Decimal("15.00"),
            unit_of_measure="unidad",
            active=True
        )
        test_db.add(art)
        test_db.commit()
        art_id = art.id

        resultado = ArticleService.eliminar_articulo(test_db, art_id)
        assert resultado["deletion_type"] == "fisica"
        assert test_db.query(Article).filter_by(id=art_id).first() is None

    def test_02_eliminar_con_movimientos_soft_delete(self, test_db, auth_tokens):
        """T7 | Hecho cuando: marca activo=false si tiene movimientos registrados"""
        assert ArticleService is not None

        art = Article(
            code="ART-CON-MOV",
            name="Artículo Con Movimientos",
            cost=Decimal("10.00"),
            price=Decimal("15.00"),
            unit_of_measure="unidad",
            active=True
        )
        test_db.add(art)
        test_db.flush()

        mov = InventoryMovement(
            article_id=art.id,
            type="entrada",
            quantity=Decimal("10.000"),
            unit_cost=Decimal("10.00"),
            previous_stock=Decimal("0.000"),
            new_stock=Decimal("10.000"),
            user_id=auth_tokens["admin_id"],
            reference="Compra inicial"
        )
        test_db.add(mov)
        test_db.commit()
        art_id = art.id

        resultado = ArticleService.eliminar_articulo(test_db, art_id)
        assert resultado["deletion_type"] == "logica"

        art_db = test_db.query(Article).filter_by(id=art_id).first()
        assert art_db is not None
        assert art_db.active is False

    def test_03_eliminar_con_movimientos_forzar_fisico_409(self, test_db, auth_tokens):
        """T7 | Hecho cuando: 409 si se intenta borrado físico con movimientos"""
        assert ArticleService is not None

        art = Article(
            code="ART-FORZAR",
            name="Artículo Con Movimientos 2",
            cost=Decimal("10.00"),
            price=Decimal("15.00"),
            unit_of_measure="unidad",
            active=True
        )
        test_db.add(art)
        test_db.flush()

        mov = InventoryMovement(
            article_id=art.id,
            type="entrada",
            quantity=Decimal("5.000"),
            unit_cost=Decimal("10.00"),
            previous_stock=Decimal("0.000"),
            new_stock=Decimal("5.000"),
            user_id=auth_tokens["admin_id"]
        )
        test_db.add(mov)
        test_db.commit()

        with pytest.raises(HTTPException) as exc:
            ArticleService.eliminar_articulo(test_db, art.id, forzar_fisico=True)
        assert exc.value.status_code == 409


class TestT8EndpointsCRUDArticulos:
    """T8 — Endpoints API CRUD de Artículos (/api/v1/articles)"""

    def test_01_post_articulo_admin_exitoso(self, client, auth_tokens):
        """T8 | Hecho cuando: POST /api/v1/articles con admin crea artículo (201/200)"""
        headers = {"Authorization": f"Bearer {auth_tokens['admin_token']}"}
        payload = {
            "code": "ART-API-01",
            "barcode": "7501000000012",
            "name": "Cereal de Maíz",
            "cost": "28.50",
            "price": "39.90",
            "stock": "30.000",
            "minimum_stock": "5.000",
            "unit_of_measure": "caja",
            "category": "Despensa"
        }
        response = client.post("/api/v1/articles", json=payload, headers=headers)
        assert response.status_code in [200, 201]
        data = response.json()
        assert data["code"] == "ART-API-01"
        assert data["cost"] == "28.50"
        assert data["stock"] == "30.000"

    def test_02_post_articulo_vendedor_403(self, client, auth_tokens):
        """T8 | Hecho cuando: POST /api/v1/articles con vendedor devuelve 403 Forbidden"""
        headers = {"Authorization": f"Bearer {auth_tokens['vendedor_token']}"}
        payload = {
            "name": "Cereal Prohibido",
            "cost": "10.00",
            "price": "15.00",
            "unit_of_measure": "caja"
        }
        response = client.post("/api/v1/articles", json=payload, headers=headers)
        assert response.status_code == 403

    def test_03_post_articulo_sin_auth_401(self, client):
        """T8 | Hecho cuando: POST /api/v1/articles sin auth devuelve 401"""
        payload = {"name": "Test", "cost": "1.00", "price": "2.00", "unit_of_measure": "u"}
        response = client.post("/api/v1/articles", json=payload)
        assert response.status_code == 401

    def test_04_get_articulos_admin_y_vendedor_200(self, client, auth_tokens):
        """T8 | Hecho cuando: GET /api/v1/articles accesible por admin y vendedor"""
        # Crear 1 artículo con admin
        headers_admin = {"Authorization": f"Bearer {auth_tokens['admin_token']}"}
        client.post(
            "/api/v1/articles",
            json={"name": "Articulo Lectura", "cost": "5.00", "price": "8.00", "unit_of_measure": "u"},
            headers=headers_admin
        )

        # Consultar con admin
        res_admin = client.get("/api/v1/articles", headers=headers_admin)
        assert res_admin.status_code == 200
        assert res_admin.json()["total"] >= 1

        # Consultar con vendedor
        headers_vendedor = {"Authorization": f"Bearer {auth_tokens['vendedor_token']}"}
        res_vendedor = client.get("/api/v1/articles", headers=headers_vendedor)
        assert res_vendedor.status_code == 200
        assert res_vendedor.json()["total"] >= 1

    def test_05_get_articulo_por_id(self, client, auth_tokens):
        """T8 | Hecho cuando: GET /api/v1/articles/{id} devuelve 200 o 404 si no existe"""
        headers = {"Authorization": f"Bearer {auth_tokens['admin_token']}"}
        crear = client.post(
            "/api/v1/articles",
            json={"name": "Para Detalle", "cost": "11.00", "price": "14.00", "unit_of_measure": "u"},
            headers=headers
        )
        art_id = crear.json()["id"]

        # 200 OK
        res = client.get(f"/api/v1/articles/{art_id}", headers=headers)
        assert res.status_code == 200
        assert res.json()["id"] == art_id

        # 404 Not Found
        res_404 = client.get("/api/v1/articles/9999", headers=headers)
        assert res_404.status_code == 404

    def test_06_put_articulo_admin_exitoso_y_vendedor_403(self, client, auth_tokens):
        """T8 | Hecho cuando: PUT /api/v1/articles/{id} permite a admin y rechaza vendedor (403)"""
        headers_admin = {"Authorization": f"Bearer {auth_tokens['admin_token']}"}
        crear = client.post(
            "/api/v1/articles",
            json={"name": "Antes de Actualizar", "cost": "10.00", "price": "15.00", "unit_of_measure": "u"},
            headers=headers_admin
        )
        art_id = crear.json()["id"]

        # Vendedor -> 403
        headers_vendedor = {"Authorization": f"Bearer {auth_tokens['vendedor_token']}"}
        res_vend = client.put(f"/api/v1/articles/{art_id}", json={"name": "Por Vendedor"}, headers=headers_vendedor)
        assert res_vend.status_code == 403

        # Admin -> 200
        res_adm = client.put(f"/api/v1/articles/{art_id}", json={"name": "Actualizado Por Admin"}, headers=headers_admin)
        assert res_adm.status_code == 200
        assert res_adm.json()["name"] == "Actualizado Por Admin"

    def test_07_put_articulo_inmutables_409(self, client, auth_tokens):
        """T8 | Hecho cuando: PUT modificando campos inmutables (codigo) devuelve 409"""
        headers = {"Authorization": f"Bearer {auth_tokens['admin_token']}"}
        crear = client.post(
            "/api/v1/articles",
            json={"code": "ART-INMUT-1", "name": "Inmutable", "cost": "10.00", "price": "15.00", "unit_of_measure": "u"},
            headers=headers
        )
        art_id = crear.json()["id"]

        res = client.put(f"/api/v1/articles/{art_id}", json={"code": "ART-MODIFICADO"}, headers=headers)
        assert res.status_code == 409

    def test_08_delete_articulo_admin_y_vendedor_403(self, client, auth_tokens):
        """T8 | Hecho cuando: DELETE sólo admin (200) y vendedor recibe 403"""
        headers_admin = {"Authorization": f"Bearer {auth_tokens['admin_token']}"}
        crear = client.post(
            "/api/v1/articles",
            json={"name": "Para Borrar", "cost": "10.00", "price": "15.00", "unit_of_measure": "u"},
            headers=headers_admin
        )
        art_id = crear.json()["id"]

        # Vendedor -> 403
        headers_vendedor = {"Authorization": f"Bearer {auth_tokens['vendedor_token']}"}
        res_vend = client.delete(f"/api/v1/articles/{art_id}", headers=headers_vendedor)
        assert res_vend.status_code == 403

        # Admin -> 200
        res_adm = client.delete(f"/api/v1/articles/{art_id}", headers=headers_admin)
        assert res_adm.status_code in [200, 204]

        # Verificar borrado
        res_get = client.get(f"/api/v1/articles/{art_id}", headers=headers_admin)
        assert res_get.status_code == 404
