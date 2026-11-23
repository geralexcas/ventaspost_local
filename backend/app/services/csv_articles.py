"""
Servicio para exportación/importación CSV de artículos.
RF-016: Exportación/Importación CSV
Constitución: Punto 5 - Lógica de negocio en servicios.
Constitución: Punto 8 - Montos y stocks con Decimal (costo/precio 2 decimales,
stock/stock_minimo 3 decimales).
"""

import csv
import io
from decimal import Decimal, InvalidOperation
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from pydantic import ValidationError
from sqlalchemy.orm import Session

from backend.app.models import Article
from backend.app.services.articles import ArticleService
from backend.app.services.barcodes import BarcodeService

# Columnas del CSV (orden del spec RF-016). Encabezados en español: constitución, punto 3.
# Mapeo de cada encabezado al atributo del modelo.
COLUMNAS_CSV = [
    "id", "codigo", "codigo_barras", "nombre", "descripcion",
    "costo", "precio", "stock", "stock_minimo", "unidad_medida",
    "categoria", "activo"
]

# Valores booleanos aceptados en la importación
VALORES_VERDADEROS = {"true", "1", "si", "sí", "verdadero", "yes"}
VALORES_FALSOS = {"false", "0", "no", "falso"}


class CsvArticleService:
    """Lógica de negocio para exportar e importar el catálogo en CSV."""

    @staticmethod
    def exportar_csv(db: Session) -> str:
        """
        Exporta todos los artículos a CSV (separador ';', UTF-8, con header).
        RF-016: GET /api/v1/articles/export-csv.
        """
        buffer = io.StringIO()
        writer = csv.writer(buffer, delimiter=";")
        writer.writerow(COLUMNAS_CSV)

        articles = db.query(Article).order_by(Article.id.asc()).all()
        for art in articles:
            writer.writerow([
                art.id,
                art.code,
                art.barcode or "",
                art.name,
                art.description or "",
                f"{Decimal(str(art.cost)):.2f}",
                f"{Decimal(str(art.price)):.2f}",
                f"{Decimal(str(art.stock)):.3f}",
                f"{Decimal(str(art.minimum_stock)):.3f}",
                art.unit_of_measure,
                art.category or "",
                "true" if art.active else "false"
            ])

        return buffer.getvalue()

    @staticmethod
    def _parsear_decimal(
        celda: str,
        campo: str,
        max_decimales: int,
        por_defecto: Optional[Decimal] = None
    ) -> Optional[Decimal]:
        """
        Convierte una celda a Decimal (>= 0, máx. decimales). Acepta coma
        como separador decimal (formato español). Si la celda está vacía y
        hay valor por defecto, lo retorna.
        """
        texto = (celda or "").strip()
        if not texto:
            if por_defecto is not None:
                return por_defecto
            raise ValueError(f"{campo} faltante")
        try:
            valor = Decimal(texto.replace(",", "."))
        except InvalidOperation:
            raise ValueError(f"{campo} no es un número válido")
        if valor < 0:
            raise ValueError(f"{campo} debe ser >= 0")
        sign, digits, exponent = valor.as_tuple()
        if exponent < -max_decimales:
            raise ValueError(f"{campo} supera el máximo de {max_decimales} decimales")
        return valor

    @staticmethod
    def _parsear_bool(celda: str, campo: str = "activo", por_defecto: bool = True) -> bool:
        """Convierte una celda a booleano aceptando variantes en español/inglés."""
        texto = (celda or "").strip().lower()
        if not texto:
            return por_defecto
        if texto in VALORES_VERDADEROS:
            return True
        if texto in VALORES_FALSOS:
            return False
        raise ValueError(f"{campo} no es un valor booleano válido")

    @staticmethod
    def _verificar_duplicados(
        db: Session,
        code: Optional[str],
        barcode: Optional[str],
        excluir_id: Optional[int] = None
    ) -> None:
        """
        Verifica que codigo y codigo_barras no pertenezcan a otro artículo
        (distinto de excluir_id). Lanza ValueError si hay duplicado.
        """
        if code:
            query = db.query(Article).filter(Article.code == code)
            if excluir_id is not None:
                query = query.filter(Article.id != excluir_id)
            if query.first():
                raise ValueError(f"El código '{code}' ya está en uso")

        if barcode:
            query = db.query(Article).filter(Article.barcode == barcode)
            if excluir_id is not None:
                query = query.filter(Article.id != excluir_id)
            if query.first():
                raise ValueError(f"El código de barras '{barcode}' ya está en uso")

    @classmethod
    def importar_csv(cls, db: Session, contenido: str) -> Dict[str, Any]:
        """
        Importa artículos desde contenido CSV (separador ';', con header).
        RF-016: POST /api/v1/articles/import-csv.
        - Filas vacías o con columnas faltantes se cuentan como errores.
        - Si id está presente y existe: actualiza solo campos mutables
          (codigo y codigo_barras no se actualizan).
        - Si id no está presente o no existe: crea un artículo nuevo.
        - codigo/codigo_barras duplicados de otro artículo: error de fila.
        - codigo_barras no EAN-13 válido: error de fila.
        La numeración de 'fila' en detalles_errores corresponde a la línea del
        archivo (header = fila 1, primera fila de datos = fila 2).
        """
        reader = csv.reader(io.StringIO(contenido), delimiter=";")
        filas = list(reader)

        total_rows = max(0, len(filas) - 1)  # sin contar el header
        created = 0
        updated = 0
        errors = 0
        error_details: List[Dict[str, Any]] = []

        for num_fila, row in enumerate(filas[1:], start=2):
            try:
                operacion = cls._procesar_fila(db, row)
            except (ValueError, ValidationError) as exc:
                errors += 1
                error_details.append({"row": num_fila, "error": str(exc)})
                continue

            # Contar según el tipo de operación realizado
            if operacion == "actualizado":
                updated += 1
            else:
                created += 1

        return {
            "total_rows": total_rows,
            "processed": created + updated,
            "created": created,
            "updated": updated,
            "errors": errors,
            "error_details": error_details
        }

    @classmethod
    def _procesar_fila(cls, db: Session, row: List[str]) -> str:
        """
        Procesa una fila de datos: crea o actualiza un artículo.
        Retorna "actualizado" o "creado" según la operación realizada.
        """
        # Fila vacía (sin celdas o todas en blanco)
        if not row or all((celda or "").strip() == "" for celda in row):
            raise ValueError("Fila vacía")

        if len(row) != len(COLUMNAS_CSV):
            raise ValueError(
                f"Columnas faltantes: se esperaban {len(COLUMNAS_CSV)}, "
                f"se encontraron {len(row)}"
            )

        (
            id_celda, codigo_celda, barras_celda, nombre_celda, desc_celda,
            costo_celda, precio_celda, stock_celda, stock_min_celda,
            unidad_celda, categoria_celda, activo_celda
        ) = row

        # Código interno y de barras
        code = (codigo_celda or "").strip() or None
        barcode = (barras_celda or "").strip() or None

        # Validar EAN-13 si se proporciona codigo_barras
        if barcode and not BarcodeService.validar_ean13(barcode):
            raise ValueError(
                f"codigo_barras debe ser un código EAN-13 válido de 13 dígitos: {barcode}"
            )

        # ID presente y existente -> actualización de campos mutables
        id_texto = (id_celda or "").strip()
        if id_texto:
            if not id_texto.isdigit():
                raise ValueError("id no es un número válido")
            article = db.query(Article).filter(Article.id == int(id_texto)).first()

            if article is not None:
                cls._verificar_duplicados(db, code, barcode, excluir_id=article.id)

                if (nombre_celda or "").strip():
                    article.name = nombre_celda.strip()
                if (desc_celda or "").strip():
                    article.description = desc_celda.strip()
                cost = cls._parsear_decimal(costo_celda, "costo", 2, por_defecto=None) \
                    if (costo_celda or "").strip() else None
                if cost is not None:
                    article.cost = cost
                price = cls._parsear_decimal(precio_celda, "precio", 2, por_defecto=None) \
                    if (precio_celda or "").strip() else None
                if price is not None:
                    article.price = price
                stock = cls._parsear_decimal(stock_celda, "stock", 3, por_defecto=None) \
                    if (stock_celda or "").strip() else None
                if stock is not None:
                    article.stock = stock
                minimum_stock = cls._parsear_decimal(stock_min_celda, "stock_minimo", 3, por_defecto=None) \
                    if (stock_min_celda or "").strip() else None
                if minimum_stock is not None:
                    article.minimum_stock = minimum_stock
                if (unidad_celda or "").strip():
                    article.unit_of_measure = unidad_celda.strip()
                if (categoria_celda or "").strip():
                    article.category = categoria_celda.strip()
                if (activo_celda or "").strip():
                    article.active = cls._parsear_bool(activo_celda)

                article.updated_at = datetime.now(timezone.utc)
                db.commit()
                return "actualizado"

        # Creación de artículo nuevo (id ausente, no numérico o inexistente)
        cls._verificar_duplicados(db, code, barcode)

        name = (nombre_celda or "").strip()
        if not name:
            raise ValueError("nombre faltante")
        unidad = (unidad_celda or "").strip()
        if not unidad:
            raise ValueError("unidad_medida faltante")

        datos = {
            "code": code,
            "barcode": barcode,
            "name": name,
            "description": (desc_celda or "").strip() or None,
            "cost": cls._parsear_decimal(costo_celda, "costo", 2),
            "price": cls._parsear_decimal(precio_celda, "precio", 2),
            "stock": cls._parsear_decimal(stock_celda, "stock", 3, por_defecto=Decimal("0.000")),
            "minimum_stock": cls._parsear_decimal(
                stock_min_celda, "stock_minimo", 3, por_defecto=Decimal("0.000")
            ),
            "unit_of_measure": unidad,
            "category": (categoria_celda or "").strip() or None,
            "active": cls._parsear_bool(activo_celda)
        }

        ArticleService.crear_articulo(db, datos)
        return "creado"
