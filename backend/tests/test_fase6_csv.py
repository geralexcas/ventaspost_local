"""
Tests para Fase 6: Exportación/Importación CSV (Spec 002: Gestión de Artículos e Inventario).
Cubre T16 y T17:
- T16: Servicio de CSV (exportar/importar)
- T17: Endpoints GET /export-csv y POST /import-csv

Convención de numeración de filas en detalles_errores:
la cabecera es la fila 1 del archivo, la primera fila de datos es la fila 2.
"""

import csv
import io
import pytest
from decimal import Decimal

from backend.app.models import Article

# Intentar importar servicio de CSV (fallará en TDD RED inicial)
try:
    from backend.app.services.csv_articles import CsvArticleService
except ImportError:
    CsvArticleService = None

HEADER_EXPORT = [
    "id", "codigo", "codigo_barras", "nombre", "descripcion",
    "costo", "precio", "stock", "stock_minimo", "unidad_medida",
    "categoria", "activo"
]

EAN_VALIDO = "4006381333931"


def _csv(filas: list[str]) -> str:
    """Construye contenido CSV (separador ';') con header + filas de datos."""
    lineas = [";".join(HEADER_EXPORT)]
    lineas.extend(filas)
    return "\n".join(lineas) + "\n"


class TestT16ServicioCsv:
    """T16 — Servicio de exportación/importación CSV (RF-016)"""

    def _articulo(self, **kwargs) -> Article:
        base = dict(
            code="ART-0001",
            name="Coca-Cola 600ml",
            cost=Decimal("12.50"),
            price=Decimal("18.00"),
            stock=Decimal("5.000"),
            minimum_stock=Decimal("10.000"),
            unit_of_measure="unidad",
            active=True
        )
        base.update(kwargs)
        return Article(**base)

    def test_01_exportar_csv_formato_y_campos(self, test_db):
        """
        T16 | RF-016 | Hecho cuando:
        Exporta CSV con separador ';', UTF-8, header en la primera línea y
        los campos del spec (decimales costo/precio 2, stock 3, activo true/false).
        """
        assert CsvArticleService is not None, "ServicioCsvArticulos no está implementado"

        test_db.add_all([
            self._articulo(barcode=EAN_VALIDO, category="Bebidas",
                           description="Refresco de cola"),
            self._articulo(code="ART-0002", name="Papas Fritas",
                           cost=Decimal("9.99"), price=Decimal("15.00"),
                           stock=Decimal("0.500"), minimum_stock=Decimal("2.000"),
                           unit_of_measure="paquete", active=False),
        ])
        test_db.commit()

        contenido = CsvArticleService.exportar_csv(test_db)
        filas = list(csv.reader(io.StringIO(contenido), delimiter=";"))

        # Header exacto del spec
        assert filas[0] == HEADER_EXPORT
        # Dos filas de datos
        assert len(filas) == 3

        fila1 = dict(zip(HEADER_EXPORT, filas[1]))
        assert fila1["codigo"] == "ART-0001"
        assert fila1["codigo_barras"] == EAN_VALIDO
        assert fila1["costo"] == "12.50"
        assert fila1["precio"] == "18.00"
        assert fila1["stock"] == "5.000"
        assert fila1["stock_minimo"] == "10.000"
        assert fila1["unidad_medida"] == "unidad"
        assert fila1["categoria"] == "Bebidas"
        assert fila1["activo"] == "true"

        fila2 = dict(zip(HEADER_EXPORT, filas[2]))
        assert fila2["codigo"] == "ART-0002"
        assert fila2["costo"] == "9.99"
        assert fila2["stock"] == "0.500"
        assert fila2["activo"] == "false"

    def test_02_exportar_csv_catalogo_vacio_solo_header(self, test_db):
        """
        T16 | RF-016 | Hecho cuando:
        Con catálogo vacío, exporta solo la línea de header.
        """
        assert CsvArticleService is not None, "ServicioCsvArticulos no está implementado"

        contenido = CsvArticleService.exportar_csv(test_db)
        filas = list(csv.reader(io.StringIO(contenido), delimiter=";"))

        assert len(filas) == 1
        assert filas[0] == HEADER_EXPORT

    def test_03_exportar_csv_caracteres_especiales(self, test_db):
        """
        T16 | RF-016 | Hecho cuando:
        Exporta correctamente nombres con acentos/ñ y comas (el separador es ';').
        """
        assert CsvArticleService is not None, "ServicioCsvArticulos no está implementado"

        test_db.add(self._articulo(name="Café Ñoño, Premium 250g"))
        test_db.commit()

        contenido = CsvArticleService.exportar_csv(test_db)
        filas = list(csv.reader(io.StringIO(contenido), delimiter=";"))

        assert filas[1][3] == "Café Ñoño, Premium 250g"
        assert "Café" in contenido  # UTF-8

    def test_04_importar_crea_articulos_nuevos(self, test_db):
        """
        T16 | RF-016 | Hecho cuando:
        Importa filas sin id y crea artículos nuevos (codigo autogenerado si falta).
        """
        assert CsvArticleService is not None, "ServicioCsvArticulos no está implementado"

        contenido = _csv([
            ";ART-1001;;Coca-Cola 600ml;;12.50;18.00;5.000;10.000;unidad;Bebidas;true",
            ";;;Agua Mineral 1L;;8.00;12.00;0.000;0.000;unidad;;true",
        ])

        resumen = CsvArticleService.importar_csv(test_db, contenido)

        assert resumen["total_rows"] == 2
        assert resumen["processed"] == 2
        assert resumen["created"] == 2
        assert resumen["updated"] == 0
        assert resumen["errors"] == 0
        assert resumen["error_details"] == []

        art1 = test_db.query(Article).filter_by(code="ART-1001").one()
        assert art1.name == "Coca-Cola 600ml"
        assert art1.cost == Decimal("12.50")
        assert art1.stock == Decimal("5.000")
        assert art1.active is True

        art2 = test_db.query(Article).filter_by(name="Agua Mineral 1L").one()
        assert art2.code.startswith("ART-")  # autogenerado

    def test_05_importar_actualiza_por_id_solo_mutables(self, test_db):
        """
        T16 | RF-016 | Hecho cuando:
        Si id está presente y existe, actualiza solo campos mutables
        (codigo y codigo_barras no cambian).
        """
        assert CsvArticleService is not None, "ServicioCsvArticulos no está implementado"

        art = self._articulo(barcode=EAN_VALIDO)
        test_db.add(art)
        test_db.commit()
        id_original = art.id

        contenido = _csv([
            f"{id_original};ART-0001;{EAN_VALIDO};Coca-Cola 1L;;14.00;20.00;8.000;5.000;unidad;Bebidas;true",
        ])

        resumen = CsvArticleService.importar_csv(test_db, contenido)

        assert resumen["total_rows"] == 1
        assert resumen["processed"] == 1
        assert resumen["created"] == 0
        assert resumen["updated"] == 1
        assert resumen["errors"] == 0

        art_db = test_db.query(Article).filter_by(id=id_original).one()
        assert art_db.name == "Coca-Cola 1L"
        assert art_db.cost == Decimal("14.00")
        assert art_db.stock == Decimal("8.000")
        # codigo y codigo_barras NO se actualizan (siguen los originales)
        assert art_db.code == "ART-0001"
        assert art_db.barcode == EAN_VALIDO

    def test_06_importar_id_inexistente_crea_nuevo(self, test_db):
        """
        T16 | RF-016 | Hecho cuando:
        Si id no está presente o no existe, crea un artículo nuevo.
        """
        assert CsvArticleService is not None, "ServicioCsvArticulos no está implementado"

        contenido = _csv([
            "9999;ART-2001;;Jugo de Naranja;;9.00;14.00;15.000;5.000;unidad;;true",
        ])

        resumen = CsvArticleService.importar_csv(test_db, contenido)

        assert resumen["created"] == 1
        assert resumen["updated"] == 0
        art = test_db.query(Article).filter_by(code="ART-2001").one()
        assert art.name == "Jugo de Naranja"

    def test_07_importar_fila_vacia_error(self, test_db):
        """
        T16 | RF-016 | Hecho cuando:
        Filas vacías se cuentan como errores.
        """
        assert CsvArticleService is not None, "ServicioCsvArticulos no está implementado"

        contenido = _csv([
            ";ART-3001;;Coca-Cola 600ml;;12.50;18.00;5.000;10.000;unidad;;true",
            "",
            ";;;Agua Mineral;;8.00;12.00;0.000;0.000;unidad;;true",
        ])

        resumen = CsvArticleService.importar_csv(test_db, contenido)

        assert resumen["total_rows"] == 3
        assert resumen["created"] == 2
        assert resumen["errors"] == 1
        assert len(resumen["error_details"]) == 1
        assert "vacía" in resumen["error_details"][0]["error"]

    def test_08_importar_columnas_faltantes_error(self, test_db):
        """
        T16 | RF-016 | Hecho cuando:
        Filas con columnas faltantes (menos de 12 columnas) se cuentan como errores.
        """
        assert CsvArticleService is not None, "ServicioCsvArticulos no está implementado"

        contenido = _csv([
            ";ART-4001;Coca-Cola 600ml;12.50;18.00;unidad;true",  # 7 columnas
            ";ART-4002;;Papas Fritas;;12.00;18.00;3.000;1.000;paquete;;true",
        ])

        resumen = CsvArticleService.importar_csv(test_db, contenido)

        assert resumen["total_rows"] == 2
        assert resumen["created"] == 1
        assert resumen["errors"] == 1
        assert "columnas" in resumen["error_details"][0]["error"].lower()

    def test_09_importar_codigo_duplicado_error(self, test_db):
        """
        T16 | RF-016 | Hecho cuando:
        Si codigo o codigo_barras ya pertenecen a otro artículo, la fila se
        salta como error.
        """
        assert CsvArticleService is not None, "ServicioCsvArticulos no está implementado"

        test_db.add(self._articulo(code="ART-0001", barcode=EAN_VALIDO))
        test_db.commit()

        contenido = _csv([
            ";ART-0001;;Otro Producto;;5.00;8.00;1.000;0.000;unidad;;true",
            f";ART-5001;{EAN_VALIDO};Otro Producto 2;;5.00;8.00;1.000;0.000;unidad;;true",
        ])

        resumen = CsvArticleService.importar_csv(test_db, contenido)

        assert resumen["total_rows"] == 2
        assert resumen["created"] == 0
        assert resumen["errors"] == 2
        errors = [d["error"] for d in resumen["error_details"]]
        assert any("ART-0001" in e and "ya está en uso" in e for e in errors)
        assert any(EAN_VALIDO in e and "ya está en uso" in e for e in errors)

    def test_10_importar_codigo_barras_invalido_error(self, test_db):
        """
        T16 | RF-016 | Hecho cuando:
        Si codigo_barras se proporciona y no es EAN-13 válido, error de fila.
        """
        assert CsvArticleService is not None, "ServicioCsvArticulos no está implementado"

        contenido = _csv([
            ";ART-6001;12345;Producto Inválido;;5.00;8.00;1.000;0.000;unidad;;true",
            ";ART-6002;4006381333930;Verificador Malo;;5.00;8.00;1.000;0.000;unidad;;true",
        ])

        resumen = CsvArticleService.importar_csv(test_db, contenido)

        assert resumen["total_rows"] == 2
        assert resumen["errors"] == 2
        assert all("EAN-13" in d["error"] for d in resumen["error_details"])

    def test_11_importar_valores_invalidos_error(self, test_db):
        """
        T16 | RF-016 | Hecho cuando:
        Valores inválidos (costo negativo, decimales de más, activo no booleano,
        costo no numérico) se cuentan como errores de fila.
        """
        assert CsvArticleService is not None, "ServicioCsvArticulos no está implementado"

        contenido = _csv([
            ";ART-7001;;Costo Negativo;;-1.00;8.00;1.000;0.000;unidad;;true",
            ";ART-7002;;Decimales Demasiado;;1.001;8.00;1.000;0.000;unidad;;true",
            ";ART-7003;;Activo Raro;;1.00;8.00;1.000;0.000;unidad;;quizas",
            ";ART-7004;;No Numerico;;abc;8.00;1.000;0.000;unidad;;true",
        ])

        resumen = CsvArticleService.importar_csv(test_db, contenido)

        assert resumen["total_rows"] == 4
        assert resumen["created"] == 0
        assert resumen["errors"] == 4
        # Las filas de error deben identificar la fila del archivo (header = fila 1)
        filas = [d["row"] for d in resumen["error_details"]]
        assert filas == [2, 3, 4, 5]

    def test_12_importar_decimal_con_coma(self, test_db):
        """
        T16 | RF-016 | Hecho cuando:
        La importación acepta decimales con coma (formato español): "12,50" -> 12.50.
        """
        assert CsvArticleService is not None, "ServicioCsvArticulos no está implementado"

        contenido = _csv([
            ";ART-8001;;Producto Coma;;12,50;18,00;5,000;10,000;unidad;;true",
        ])

        resumen = CsvArticleService.importar_csv(test_db, contenido)

        assert resumen["created"] == 1
        art = test_db.query(Article).filter_by(code="ART-8001").one()
        assert art.cost == Decimal("12.50")
        assert art.stock == Decimal("5.000")


@pytest.fixture
def auth_tokens_fase6(test_db):
    """Crea roles, usuario admin y usuario vendedor, y genera tokens de sesión."""
    from backend.app.models import User, Role
    from backend.app.services.auth import AuthService

    rol_admin = Role(nombre="admin", descripcion="Administrador")
    rol_vendedor = Role(nombre="vendedor", descripcion="Vendedor")
    test_db.add_all([rol_admin, rol_vendedor])
    test_db.flush()

    admin = User(
        correo="admin_csv@test.com",
        hash_clave=AuthService.hash_clave("admin123"),
        rol_id=rol_admin.id,
        activo=True
    )
    vendedor = User(
        correo="vendedor_csv@test.com",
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


class TestT17EndpointsCsv:
    """T17 — Endpoints de exportación/importación CSV (RF-016)"""

    def test_01_exportar_csv_admin(self, test_db, client, auth_tokens_fase6):
        """
        T17 | RF-016 | Hecho cuando:
        GET /api/v1/articles/export-csv con admin devuelve el CSV con header.
        """
        test_db.add(Article(
            code="ART-9001",
            name="Coca-Cola 600ml",
            cost=Decimal("12.50"),
            price=Decimal("18.00"),
            stock=Decimal("5.000"),
            minimum_stock=Decimal("10.000"),
            unit_of_measure="unidad",
            active=True
        ))
        test_db.commit()
        headers = {"Authorization": f"Bearer {auth_tokens_fase6['admin_token']}"}

        res = client.get("/api/v1/articles/export-csv", headers=headers)

        assert res.status_code == 200
        assert "text/csv" in res.headers["content-type"]
        texto = res.content.decode("utf-8")
        filas = list(csv.reader(io.StringIO(texto), delimiter=";"))
        assert filas[0] == HEADER_EXPORT
        assert len(filas) == 2
        assert filas[1][1] == "ART-9001"

    def test_02_exportar_csv_vendedor_403(self, test_db, client, auth_tokens_fase6):
        """
        T17 | RF-016 | Hecho cuando:
        GET /api/v1/articles/export-csv con vendedor retorna 403.
        """
        headers = {"Authorization": f"Bearer {auth_tokens_fase6['vendedor_token']}"}

        res = client.get("/api/v1/articles/export-csv", headers=headers)

        assert res.status_code == 403

    def test_03_exportar_csv_sin_token_401(self, test_db, client, auth_tokens_fase6):
        """
        T17 | RF-016 | Hecho cuando:
        GET /api/v1/articles/export-csv sin token retorna 401.
        """
        res = client.get("/api/v1/articles/export-csv")

        assert res.status_code == 401

    def test_04_importar_csv_admin(self, test_db, client, auth_tokens_fase6):
        """
        T17 | RF-016 | Hecho cuando:
        POST /api/v1/articles/import-csv con admin (multipart/form-data)
        retorna el resumen y crea los artículos.
        """
        headers = {"Authorization": f"Bearer {auth_tokens_fase6['admin_token']}"}
        contenido = _csv([
            ";ART-9500;;Producto Importado;;10.00;15.00;3.000;1.000;unidad;;true",
        ]).encode("utf-8")

        res = client.post(
            "/api/v1/articles/import-csv",
            files={"archivo": ("articulos.csv", contenido, "text/csv")},
            headers=headers
        )

        assert res.status_code == 200
        data = res.json()
        assert data["total_rows"] == 1
        assert data["created"] == 1
        assert data["updated"] == 0
        assert data["errors"] == 0
        assert "error_details" in data

        art = test_db.query(Article).filter_by(code="ART-9500").one()
        assert art.name == "Producto Importado"

    def test_05_importar_csv_vendedor_403(self, test_db, client, auth_tokens_fase6):
        """
        T17 | RF-016 | Hecho cuando:
        POST /api/v1/articles/import-csv con vendedor retorna 403.
        """
        headers = {"Authorization": f"Bearer {auth_tokens_fase6['vendedor_token']}"}
        contenido = _csv([]).encode("utf-8")

        res = client.post(
            "/api/v1/articles/import-csv",
            files={"archivo": ("articulos.csv", contenido, "text/csv")},
            headers=headers
        )

        assert res.status_code == 403

    def test_06_importar_csv_sin_token_401(self, test_db, client, auth_tokens_fase6):
        """
        T17 | RF-016 | Hecho cuando:
        POST /api/v1/articles/import-csv sin token retorna 401.
        """
        contenido = _csv([]).encode("utf-8")

        res = client.post(
            "/api/v1/articles/import-csv",
            files={"archivo": ("articulos.csv", contenido, "text/csv")},
        )

        assert res.status_code == 401
