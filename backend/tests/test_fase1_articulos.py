"""
Tests para Fase 1: Modelo y Persistencia (Spec 002: Gestión de Artículos e Inventario).
Cubre T1, T2, T3 y T4:
- T1: Modelo SQLAlchemy `articulos`
- T2: Modelo SQLAlchemy `movimientos_inventario`
- T3: Migración para `articulos` y `movimientos_inventario`
- T4: Esquemas Pydantic de request/response para artículos
"""

import pytest
import sqlite3
import tempfile
import os
from decimal import Decimal
from datetime import datetime, timezone
from sqlalchemy import inspect, create_engine
from sqlalchemy.orm import sessionmaker
from pydantic import ValidationError

from backend.app.db import Base
from backend.app.models.user import User
from backend.app.models.role import Role

# Intentar importar modelos y esquemas (fallará antes de su implementación en TDD)
try:
    from backend.app.models.articles import Article
except ImportError:
    try:
        from backend.app.models.articles import Article
    except ImportError:
        Article = None

try:
    from backend.app.models.inventory_movements import InventoryMovement
except ImportError:
    try:
        from backend.app.models.inventory_movements import InventoryMovement
    except ImportError:
        InventoryMovement = None

try:
    from backend.app.schemas.articles import (
        ArticleCreate,
        ArticleUpdate,
        ArticleResponse,
        ArticleListResponse
    )
except ImportError:
    try:
        from backend.app.schemas.articles import (
            ArticleCreate,
            ArticleUpdate,
            ArticleResponse,
            ArticleListResponse
        )
    except ImportError:
        ArticleCreate = None
        ArticleUpdate = None
        ArticleResponse = None
        ArticleListResponse = None


class TestT1ModeloArticulos:
    """T1 — Validar modelo SQLAlchemy articulos"""

    def test_01_modelo_articulo_definido(self):
        """T1 | Hecho cuando: Modelo Articulo existe con tabla articulos"""
        assert Article is not None, "El modelo Articulo no está definido o no se puede importar"
        assert Article.__tablename__ == "articles", "Nombre de tabla incorrecto, debe ser 'articles'"

    def test_02_columnas_modelo_articulo(self):
        """T1 | Hecho cuando: Tabla articulos define todas las columnas requeridas"""
        assert Article is not None
        inspector = inspect(Article)
        columnas = inspector.columns

        columnas_esperadas = [
            "id", "code", "barcode", "name", "description",
            "cost", "price", "stock", "minimum_stock", "unit_of_measure",
            "category", "active", "created_at", "updated_at"
        ]
        for col in columnas_esperadas:
            assert col in columnas, f"Columna '{col}' no existe en modelo Articulo"

        # Validar propiedades de columnas clave
        assert columnas["code"].unique is True, "codigo debe tener restricción UNIQUE"
        assert columnas["code"].nullable is False, "codigo no debe ser nullable"

        assert columnas["barcode"].unique is True, "codigo_barras debe ser UNIQUE"
        assert columnas["barcode"].nullable is True, "codigo_barras debe ser nullable"

        assert columnas["name"].nullable is False, "nombre no debe ser nullable"
        assert columnas["cost"].nullable is False, "costo no debe ser nullable"
        assert columnas["price"].nullable is False, "precio no debe ser nullable"
        assert columnas["stock"].nullable is False, "stock no debe ser nullable"
        assert columnas["minimum_stock"].nullable is False, "stock_minimo no debe ser nullable"
        assert columnas["unit_of_measure"].nullable is False, "unidad_medida no debe ser nullable"
        assert columnas["active"].nullable is False, "activo no debe ser nullable"
        assert columnas["created_at"].nullable is False, "fecha_creacion no debe ser nullable"

    def test_03_indices_modelo_articulo(self):
        """T1 | Hecho cuando: Índices requeridos están definidos en articulos"""
        assert Article is not None
        inspector = inspect(Article)
        columnas = inspector.columns

        # nombre, categoria, activo deben estar indexados
        assert columnas["name"].index is True or any("name" in [c.name for c in idx.columns] for idx in Article.__table__.indexes), "nombre debe estar indexado"
        assert columnas["category"].index is True or any("category" in [c.name for c in idx.columns] for idx in Article.__table__.indexes), "categoria debe estar indexado"
        assert columnas["active"].index is True or any("active" in [c.name for c in idx.columns] for idx in Article.__table__.indexes), "activo debe estar indexado"


class TestT2ModeloMovimientosInventario:
    """T2 — Validar modelo SQLAlchemy movimientos_inventario"""

    def test_01_modelo_movimiento_definido(self):
        """T2 | Hecho cuando: Modelo MovimientoInventario existe con tabla movimientos_inventario"""
        assert InventoryMovement is not None, "El modelo MovimientoInventario no está definido"
        assert InventoryMovement.__tablename__ == "inventory_movements", "Nombre de tabla incorrecto"

    def test_02_columnas_modelo_movimiento(self):
        """T2 | Hecho cuando: Tabla movimientos_inventario define todas las columnas requeridas"""
        assert InventoryMovement is not None
        inspector = inspect(InventoryMovement)
        columnas = inspector.columns

        columnas_esperadas = [
            "id", "article_id", "type", "quantity", "unit_cost",
            "previous_stock", "new_stock", "user_id", "date", "reference"
        ]
        for col in columnas_esperadas:
            assert col in columnas, f"Columna '{col}' no existe en MovimientoInventario"

        assert columnas["article_id"].nullable is False
        assert columnas["type"].nullable is False
        assert columnas["quantity"].nullable is False
        assert columnas["unit_cost"].nullable is False
        assert columnas["previous_stock"].nullable is False
        assert columnas["new_stock"].nullable is False
        assert columnas["user_id"].nullable is False
        assert columnas["date"].nullable is False

    def test_03_indices_y_fks_modelo_movimiento(self):
        """T2 | Hecho cuando: FKs e índices (articulo_id, usuario_id, fecha, tipo) existen"""
        assert InventoryMovement is not None
        inspector = inspect(InventoryMovement)
        columnas = inspector.columns

        # Verificar Foreign Keys
        fks = InventoryMovement.__table__.foreign_keys
        fk_targets = [fk.target_fullname for fk in fks]
        assert "articles.id" in fk_targets, "FK hacia articles.id no encontrada"
        assert "users.id" in fk_targets, "FK hacia users.id no encontrada"

        # Verificar índices requeridos: articulo_id, usuario_id, fecha, tipo
        def tiene_indice(col_name):
            if columnas[col_name].index is True:
                return True
            for idx in InventoryMovement.__table__.indexes:
                if col_name in [c.name for c in idx.columns]:
                    return True
            return False

        assert tiene_indice("article_id"), "articulo_id debe estar indexado"
        assert tiene_indice("user_id"), "usuario_id debe estar indexado"
        assert tiene_indice("date"), "fecha debe estar indexado"
        assert tiene_indice("type"), "tipo debe estar indexado"

    def test_04_relaciones_orm(self, test_db):
        """T1, T2 | Hecho cuando: Relaciones ORM entre Articulo, MovimientoInventario y Usuario funcionan"""
        assert Article is not None and InventoryMovement is not None

        # Crear rol y usuario
        rol = Role(nombre="admin_test_m", descripcion="Admin para test movimientos")
        test_db.add(rol)
        test_db.flush()

        usuario = User(correo="test_mov@example.com", hash_clave="secret", rol_id=rol.id, activo=True)
        test_db.add(usuario)
        test_db.flush()

        # Crear artículo
        article = Article(
            code="ART-0001",
            barcode="7501000000012",
            name="Coca-Cola 600ml",
            cost=Decimal("12.50"),
            price=Decimal("18.00"),
            stock=Decimal("50.000"),
            minimum_stock=Decimal("10.000"),
            unit_of_measure="unidad",
            category="Bebidas",
            active=True
        )
        test_db.add(article)
        test_db.flush()

        # Crear movimiento
        movimiento = InventoryMovement(
            article_id=article.id,
            type="entrada",
            quantity=Decimal("20.000"),
            unit_cost=Decimal("13.00"),
            previous_stock=Decimal("50.000"),
            new_stock=Decimal("70.000"),
            user_id=usuario.id,
            reference="Compra inicial"
        )
        test_db.add(movimiento)
        test_db.commit()

        # Consultar y comprobar relación
        art_db = test_db.query(Article).filter_by(code="ART-0001").first()
        assert len(art_db.movements) == 1
        assert art_db.movements[0].type == "entrada"
        assert art_db.movements[0].article.name == "Coca-Cola 600ml"
        assert art_db.movements[0].usuario.correo == "test_mov@example.com"


class TestT3MigracionFase1:
    """T3 — Migración versión 1 para articulos y movimientos_inventario"""

    def test_01_archivo_migracion_existe(self):
        """T3 | Hecho cuando: Existe archivo de migración en backend/app/migrations/"""
        migraciones_dir = os.path.join(os.path.dirname(__file__), "..", "app", "migrations")
        archivos = os.listdir(migraciones_dir)
        scripts_migracion = [f for f in archivos if f.endswith(".py") and f != "__init__.py"]
        assert len(scripts_migracion) > 0, "No hay scripts de migración en backend/app/migrations/"

    def test_02_aplicar_migracion_sobre_sqlite_vacio(self):
        """T3 | Hecho cuando: La migración aplica sin errores sobre SQLite vacío"""
        from backend.app.migrations import aplicar_migraciones

        # Crear base de datos temporal vacía
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp_db:
            db_path = tmp_db.name

        try:
            # Primero crear tablas requeridas previas (roles, usuarios)
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE roles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre VARCHAR(50) UNIQUE NOT NULL,
                    descripcion VARCHAR(255)
                )
            """)
            cursor.execute("""
                CREATE TABLE usuarios (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    correo VARCHAR(255) UNIQUE NOT NULL,
                    hash_clave VARCHAR(255) NOT NULL,
                    rol_id INTEGER NOT NULL REFERENCES roles(id),
                    activo BOOLEAN NOT NULL DEFAULT 1,
                    fecha_creacion DATETIME NOT NULL,
                    fecha_actualiza DATETIME NOT NULL
                )
            """)
            conn.commit()
            conn.close()

            # Ejecutar migraciones
            aplicar_migraciones(db_path)

            # Verificar que las tablas fueron creadas
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tablas = [r[0] for r in cursor.fetchall()]

            assert "articles" in tablas, "Tabla 'articles' no fue creada por la migración"
            assert "inventory_movements" in tablas, "Tabla 'inventory_movements' no fue creada"

            # Verificar que índices existen
            cursor.execute("SELECT name FROM sqlite_master WHERE type='index'")
            indices = [r[0] for r in cursor.fetchall()]
            cursor.execute("SELECT name FROM pragma_index_info('uq_articulos_codigo')")
            assert [r[0] for r in cursor.fetchall()] == ["code"], "Índice sobre la columna code no encontrado"

            # Verificar inserción sobre tablas migradas
            cursor.execute("""
                INSERT INTO articles (code, name, cost, price, stock, minimum_stock, unit_of_measure, active, created_at)
                VALUES ('ART-MIG-1', 'Articulo Migrado', 10.50, 15.00, 5.0, 1.0, 'unidad', 1, CURRENT_TIMESTAMP)
            """)
            conn.commit()
            cursor.execute("SELECT code, name, cost FROM articles WHERE code='ART-MIG-1'")
            row = cursor.fetchone()
            assert row[0] == "ART-MIG-1"
            assert row[1] == "Articulo Migrado"
            conn.close()
        finally:
            if os.path.exists(db_path):
                os.remove(db_path)


class TestT4EsquemasArticulos:
    """T4 — Esquemas Pydantic de request/response para artículos"""

    def test_01_esquemas_importables(self):
        """T4 | Hecho cuando: Esquemas existen y se pueden importar"""
        assert ArticleCreate is not None, "ArticuloCrear no está definido"
        assert ArticleUpdate is not None, "ArticuloActualizar no está definido"
        assert ArticleResponse is not None, "ArticuloRespuesta no está definido"
        assert ArticleListResponse is not None, "ArticuloListaRespuesta no está definido"

    def test_02_validacion_crear_articulo_valido(self):
        """T4 | Hecho cuando: ArticuloCrear acepta datos válidos"""
        datos = {
            "code": "ART-0001",
            "barcode": "7501000000012",
            "name": "Coca-Cola 600ml",
            "description": "Refresco",
            "cost": "12.50",
            "price": "18.00",
            "stock": "50.000",
            "minimum_stock": "10.000",
            "unit_of_measure": "unidad",
            "category": "Bebidas",
            "active": True
        }
        art = ArticleCreate(**datos)
        assert art.name == "Coca-Cola 600ml"
        assert art.cost == Decimal("12.50")
        assert art.price == Decimal("18.00")
        assert art.stock == Decimal("50.000")

    def test_03_validacion_longitud_campos(self):
        """T4 | Hecho cuando: Valida longitud (nombre <= 200, unidad_medida <= 20, descripcion <= 500)"""
        # Nombre > 200 caracteres debe fallar
        with pytest.raises(ValidationError):
            ArticleCreate(
                name="A" * 201,
                cost="10.00",
                price="15.00",
                unit_of_measure="unidad"
            )

        # Nombre vacío debe fallar
        with pytest.raises(ValidationError):
            ArticleCreate(
                name="",
                cost="10.00",
                price="15.00",
                unit_of_measure="unidad"
            )

        # Unidad de medida > 20 caracteres debe fallar
        with pytest.raises(ValidationError):
            ArticleCreate(
                name="Producto",
                cost="10.00",
                price="15.00",
                unit_of_measure="U" * 21
            )

    def test_04_validacion_decimales_costo_y_precio(self):
        """T4 | Hecho cuando: Costo y precio rechazan más de 2 decimales y valores negativos"""
        # Más de 2 decimales en costo
        with pytest.raises(ValidationError):
            ArticleCreate(
                name="Producto",
                cost="10.555",
                price="15.00",
                unit_of_measure="unidad"
            )

        # Más de 2 decimales en precio
        with pytest.raises(ValidationError):
            ArticleCreate(
                name="Producto",
                cost="10.50",
                price="15.123",
                unit_of_measure="unidad"
            )

        # Costo negativo
        with pytest.raises(ValidationError):
            ArticleCreate(
                name="Producto",
                cost="-1.00",
                price="15.00",
                unit_of_measure="unidad"
            )

        # Precio negativo
        with pytest.raises(ValidationError):
            ArticleCreate(
                name="Producto",
                cost="10.00",
                price="-5.00",
                unit_of_measure="unidad"
            )

    def test_05_validacion_decimales_stock(self):
        """T4 | Hecho cuando: Stock y stock_minimo rechazan más de 3 decimales y negativos"""
        # Stock con 4 decimales
        with pytest.raises(ValidationError):
            ArticleCreate(
                name="Producto",
                cost="10.00",
                price="15.00",
                stock="1.2345",
                unit_of_measure="unidad"
            )

        # Stock mínimo con 4 decimales
        with pytest.raises(ValidationError):
            ArticleCreate(
                name="Producto",
                cost="10.00",
                price="15.00",
                minimum_stock="0.1234",
                unit_of_measure="unidad"
            )

        # Stock negativo
        with pytest.raises(ValidationError):
            ArticleCreate(
                name="Producto",
                cost="10.00",
                price="15.00",
                stock="-1.000",
                unit_of_measure="unidad"
            )

    def test_06_validacion_codigo_barras_ean13(self):
        """T4 | Hecho cuando: Valida formato EAN-13 (13 dígitos y dígito verificador)"""
        # EAN-13 inválido (12 dígitos)
        with pytest.raises(ValidationError):
            ArticleCreate(
                name="Producto",
                cost="10.00",
                price="15.00",
                unit_of_measure="unidad",
                barcode="750100000001"
            )

        # EAN-13 inválido (dígito verificador incorrecto: para 750100000001 es 2, no 3)
        with pytest.raises(ValidationError):
            ArticleCreate(
                name="Producto",
                cost="10.00",
                price="15.00",
                unit_of_measure="unidad",
                barcode="7501000000013"
            )

        # EAN-13 válido (7501000000012)
        art = ArticleCreate(
            name="Producto",
            cost="10.00",
            price="15.00",
            unit_of_measure="unidad",
            barcode="7501000000012"
        )
        assert art.barcode == "7501000000012"

    def test_07_serializacion_articulo_respuesta(self):
        """T4 | Hecho cuando: ArticuloRespuesta serializa montos a string con 2 decimales y stock a 3"""
        datos = {
            "id": 1,
            "code": "ART-0001",
            "barcode": "7501000000012",
            "name": "Coca-Cola 600ml",
            "description": "Refresco",
            "cost": Decimal("12.5"),
            "price": Decimal("18"),
            "stock": Decimal("50"),
            "minimum_stock": Decimal("10"),
            "unit_of_measure": "unidad",
            "category": "Bebidas",
            "active": True,
            "created_at": datetime(2026, 11, 10, 10, 0, 0, tzinfo=timezone.utc),
            "updated_at": datetime(2026, 11, 10, 12, 0, 0, tzinfo=timezone.utc),
        }

        resp = ArticleResponse(**datos)
        json_dict = resp.model_dump(mode="json")

        assert json_dict["cost"] == "12.50", f"Costo serializado debe ser '12.50', fue {json_dict['cost']}"
        assert json_dict["price"] == "18.00", f"Precio serializado debe ser '18.00', fue {json_dict['price']}"
        assert json_dict["stock"] == "50.000", f"Stock serializado debe ser '50.000', fue {json_dict['stock']}"
        assert json_dict["minimum_stock"] == "10.000", f"Stock mínimo serializado debe ser '10.000', fue {json_dict['minimum_stock']}"
        assert json_dict["created_at"] == "2026-11-10T10:00:00Z"

    def test_08_esquema_articulo_lista_respuesta(self):
        """T4 | Hecho cuando: ArticuloListaRespuesta contiene articulos, total, pagina, etc."""
        item = {
            "id": 1,
            "code": "ART-0001",
            "barcode": None,
            "name": "Producto 1",
            "description": None,
            "cost": Decimal("10.00"),
            "price": Decimal("15.00"),
            "stock": Decimal("5.000"),
            "minimum_stock": Decimal("2.000"),
            "unit_of_measure": "unidad",
            "category": None,
            "active": True,
            "created_at": datetime(2026, 11, 10, 10, 0, 0, tzinfo=timezone.utc),
            "updated_at": None
        }
        lista = ArticleListResponse(
            articles=[item],
            total=1,
            page=1,
            per_page=50,
            total_pages=1
        )
        assert len(lista.articles) == 1
        assert lista.total == 1
        assert lista.articles[0].cost == "10.00"
