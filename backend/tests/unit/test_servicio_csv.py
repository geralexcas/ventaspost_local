"""
T20 — Tests unitarios del servicio de CSV (RF-016).
backend/tests/unit/test_servicio_csv.py
"""

import csv
import io
import pytest
from decimal import Decimal

from backend.app.models import Article
from backend.app.services.csv_articles import CsvArticleService

HEADER = [
    "id", "codigo", "codigo_barras", "nombre", "descripcion",
    "costo", "precio", "stock", "stock_minimo", "unidad_medida",
    "categoria", "activo"
]


def _csv(filas) -> str:
    lineas = [";".join(HEADER)]
    lineas.extend(filas)
    return "\n".join(lineas) + "\n"


class TestServicioCsv:
    """ServicioCsvArticulos: exportar e importar el catálogo."""

    def test_exportar_formato_completo(self, test_db):
        """Exporta header del spec, separador ';' y decimales correctos."""
        test_db.add(Article(
            code="CSV1", name="Café Ñoño", barcode="4006381333931",
            description="Tostado", category="Bebidas",
            cost=Decimal("12.50"), price=Decimal("18.00"),
            stock=Decimal("3.250"), minimum_stock=Decimal("1.000"),
            unit_of_measure="kg", active=False
        ))
        test_db.commit()

        contenido = CsvArticleService.exportar_csv(test_db)
        filas = list(csv.reader(io.StringIO(contenido), delimiter=";"))

        assert filas[0] == HEADER
        row = dict(zip(HEADER, filas[1]))
        assert row["codigo"] == "CSV1"
        assert row["nombre"] == "Café Ñoño"
        assert row["descripcion"] == "Tostado"
        assert row["costo"] == "12.50"
        assert row["precio"] == "18.00"
        assert row["stock"] == "3.250"
        assert row["stock_minimo"] == "1.000"
        assert row["activo"] == "false"

    def test_exportar_catalogo_vacio_solo_header(self, test_db):
        """Catálogo vacío: solo la línea de header."""
        filas = list(csv.reader(
            io.StringIO(CsvArticleService.exportar_csv(test_db)), delimiter=";"
        ))
        assert filas == [HEADER]

    def test_importar_crea_actualiza_y_errores(self, test_db):
        """Resumen combina creadas, actualizadas y errores por fila."""
        art = Article(code="CSV2", name="Original", active=True,
                       cost=Decimal("10.00"), price=Decimal("15.00"),
                       stock=Decimal("5.000"), minimum_stock=Decimal("1.000"),
                       unit_of_measure="unidad")
        test_db.add(art)
        test_db.commit()

        contenido = _csv([
            f"{art.id};CSV2;;Nombre Actualizado;;11.00;16.00;;1.500;;;false",
            ";CSV3;;Producto Nuevo;;5.00;8.00;2.000;1.000;unidad;;true",
            "",
            ";;celda;sobrante;extra;1;1;1;1;x;y;true;13",
        ])

        resumen = CsvArticleService.importar_csv(test_db, contenido)

        assert resumen["total_rows"] == 4
        assert resumen["created"] == 1
        assert resumen["updated"] == 1
        assert resumen["errors"] == 2
        assert resumen["processed"] == 2
        assert len(resumen["error_details"]) == 2

        art_db = test_db.query(Article).filter_by(id=art.id).one()
        assert art_db.name == "Nombre Actualizado"
        assert art_db.cost == Decimal("11.00")
        assert art_db.minimum_stock == Decimal("1.500")
        assert art_db.active is False

        nuevo = test_db.query(Article).filter_by(code="CSV3").one()
        assert nuevo.name == "Producto Nuevo"

    def test_importar_valores_invalidos_y_ean13(self, test_db):
        """Errores por costo negativo, booleano inválido y EAN-13 inválido."""
        contenido = _csv([
            ";CSV-A;;Costo Negativo;;-5.00;8.00;1.000;0.000;unidad;;true",
            ";CSV-B;;Activo Raro;;1.00;8.00;1.000;0.000;unidad;;tal vez",
            ";CSV-C;;Barras Malas;;1.00;8.00;1.000;0.000;unidad;;true",
        ])
        # La fila C lleva codigo_barras inválido en la columna 3 (index 2)
        contenido = contenido.replace(
            ";CSV-C;;Barras Malas;;1.00;8.00;1.000;0.000;unidad;;true",
            ";CSV-C;12345;Barras Malas;;1.00;8.00;1.000;0.000;unidad;;true"
        )

        resumen = CsvArticleService.importar_csv(test_db, contenido)

        assert resumen["errors"] == 3
        assert test_db.query(Article).filter(
            Article.code.like("CSV-%")
        ).count() == 0

    def test_importar_codigo_duplicado_error(self, test_db):
        """codigo que ya pertenece a otro artículo: error de fila."""
        test_db.add(Article(code="CSV-DUP", name="Duplicado", active=True,
                             cost=Decimal("1.00"), price=Decimal("2.00"),
                             stock=Decimal("0.000"), minimum_stock=Decimal("0.000"),
                             unit_of_measure="unidad"))
        test_db.commit()

        resumen = CsvArticleService.importar_csv(test_db, _csv([
            ";CSV-DUP;;Otro Producto;;1.00;2.00;1.000;0.000;unidad;;true",
        ]))

        assert resumen["created"] == 0
        assert resumen["errors"] == 1
        assert "ya está en uso" in resumen["error_details"][0]["error"]
