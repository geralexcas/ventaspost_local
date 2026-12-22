"""
Servicio para la gestión y CRUD de Artículos.
RF-010: CRUD de Artículos
RF-011: Búsqueda y Filtrado de Artículos
Constitución: Punto 5 - Lógica de negocio en servicios.
"""

from decimal import Decimal
from datetime import datetime, timezone
from typing import Optional, Dict, Any, Union
import re
from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException, status

from backend.app.models import Article, InventoryMovement, Proveedor
from backend.app.models.sales_receipt import SalesReceipt, SalesReceiptLine
from backend.app.schemas.articles import ArticleCreate, ArticleUpdate
from backend.app.services.inventory import calcular_costo_promedio
from backend.app.services.serial_numbers import dar_de_alta_seriales


class ArticleService:
    """Lógica de negocio para artículos e inventario."""

    @staticmethod
    def autogenerar_codigo(db: Session) -> str:
        """
        Autogenera el siguiente código secuencial con formato 'ART-XXXX' (4 dígitos).
        Ejemplo: ART-0001, ART-0002.
        RF-010: Formato ART- + número secuencial de 4 dígitos.
        """
        codigos = db.query(Article.code).filter(Article.code.like("ART-%")).all()
        max_num = 0
        for (code,) in codigos:
            match = re.match(r"^ART-(\d+)$", code)
            if match:
                num = int(match.group(1))
                if num > max_num:
                    max_num = num

        nuevo_num = max_num + 1
        return f"ART-{nuevo_num:04d}"

    @classmethod
    def crear_articulo(cls, db: Session, articulo_in: Union[ArticleCreate, Dict[str, Any]]) -> Article:
        """
        Crea un nuevo artículo validando código interno y código de barras únicos.
        RF-010: POST /api/v1/articles.
        """
        articulo = cls._agregar_articulo(db, articulo_in)
        db.commit()
        db.refresh(articulo)
        return articulo

    @classmethod
    def _agregar_articulo(cls, db: Session, articulo_in: Union[ArticleCreate, Dict[str, Any]]) -> Article:
        """
        Valida y agrega un artículo a la sesión SIN confirmar.
        Lo usa crear_articulo y el alta con compra para compartir una sola transacción.
        """
        if isinstance(articulo_in, dict):
            articulo_in = ArticleCreate(**articulo_in)

        code = articulo_in.code
        if not code or not code.strip():
            code = cls.autogenerar_codigo(db)
        else:
            code = code.strip()

        # Verificar unicidad de código
        existente_codigo = db.query(Article).filter(Article.code == code).first()
        if existente_codigo:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"El código '{code}' ya está en uso"
            )

        # Verificar unicidad de código de barras si se proporciona
        barcode = articulo_in.barcode
        if barcode:
            existente_barras = db.query(Article).filter(Article.barcode == barcode).first()
            if existente_barras:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"El código de barras '{barcode}' ya está en uso"
                )

        nuevo_articulo = Article(
            code=code,
            barcode=barcode,
            name=articulo_in.name,
            description=articulo_in.description,
            cost=articulo_in.cost,
            price=articulo_in.price,
            stock=articulo_in.stock,
            minimum_stock=articulo_in.minimum_stock,
            unit_of_measure=articulo_in.unit_of_measure,
            category=articulo_in.category,
            active=articulo_in.active,
            taxable=articulo_in.taxable
        )

        db.add(nuevo_articulo)
        db.flush()
        return nuevo_articulo

    @classmethod
    def crear_articulo_con_compra(cls, db: Session, datos: Dict[str, Any], usuario_id: int) -> Article:
        """
        Alta de artículo con compra opcional y seriales, en una sola transacción (Spec 005).
        RF-020: si purchase_quantity > 0 genera movimiento entrada con costo promedio (RF-022);
        si serial_tracked, registra un serial por unidad (RF-021).
        Si falla cualquier paso, no queda nada a medias (rollback).
        """
        datos = dict(datos)
        supplier_id = datos.get("supplier_id")
        if supplier_id is not None:
            if db.query(Proveedor).filter(Proveedor.id == supplier_id).first() is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail=f"El proveedor con ID {supplier_id} no existe",
                )

        compra_qty = Decimal(str(datos.pop("purchase_quantity", None) or "0"))
        compra_costo = datos.pop("purchase_cost", None)
        seriales_in = datos.pop("serial_numbers", None) or []
        rastreado = bool(datos.get("serial_tracked", False))

        if rastreado and compra_qty > 0 and compra_qty != compra_qty.to_integral_value():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="La cantidad comprada de artículos con número de serie debe ser entera",
            )

        if compra_qty > 0 and compra_costo is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="purchase_cost es obligatorio cuando hay compra",
            )

        if compra_qty > 0:
            datos["stock"] = Decimal("0")

        try:
            articulo_in = ArticleCreate(**{k: v for k, v in datos.items() if k in ArticleCreate.model_fields})
            articulo = cls._agregar_articulo(db, articulo_in)
            articulo.supplier_id = supplier_id
            articulo.serial_tracked = rastreado

            if compra_qty > 0:
                costo_compra = Decimal(str(compra_costo))
                articulo.cost = calcular_costo_promedio(
                    Decimal("0"), Decimal("0"), compra_qty, costo_compra
                )
                articulo.stock = compra_qty.quantize(Decimal("0.001"))
                db.add(InventoryMovement(
                    article_id=articulo.id,
                    type="entrada",
                    quantity=compra_qty,
                    unit_cost=costo_compra,
                    previous_stock=Decimal("0"),
                    new_stock=articulo.stock,
                    user_id=usuario_id,
                    date=datetime.now(timezone.utc),
                    reference="Alta de artículo",
                ))

            if rastreado and compra_qty > 0:
                if not seriales_in:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                        detail="Los artículos con número de serie requieren un serial por unidad comprada",
                    )
                if len(seriales_in) != int(compra_qty):
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                        detail="La cantidad de números de serie debe coincidir con la cantidad comprada",
                    )
                dar_de_alta_seriales(db, articulo.id, seriales_in)

            db.commit()
            db.refresh(articulo)
            return articulo
        except Exception:
            db.rollback()
            raise

    @staticmethod
    def listar_articulos(
        db: Session,
        name: Optional[str] = None,
        name_prefix: Optional[str] = None,
        code: Optional[str] = None,
        barcode: Optional[str] = None,
        category: Optional[str] = None,
        active: Optional[bool] = None,
        minimum_stock: Optional[Decimal] = None,
        maximum_stock: Optional[Decimal] = None,
        page: int = 1,
        per_page: int = 50
    ) -> Dict[str, Any]:
        """
        Lista artículos con paginación y filtros opcionales.
        RF-011: GET /api/v1/articles.
        """
        query = db.query(Article)

        if name:
            query = query.filter(func.lower(Article.name).contains(name.strip().lower()))

        if name_prefix:
            query = query.filter(
                func.lower(Article.name).startswith(name_prefix.strip().lower())
            )

        if code:
            query = query.filter(Article.code == code.strip())

        if barcode:
            query = query.filter(Article.barcode == barcode.strip())

        if category:
            query = query.filter(Article.category == category.strip())

        if active is not None:
            query = query.filter(Article.active == active)

        if minimum_stock is not None:
            query = query.filter(Article.stock >= Decimal(str(minimum_stock)))

        if maximum_stock is not None:
            query = query.filter(Article.stock <= Decimal(str(maximum_stock)))

        total = query.count()

        page = max(1, page)
        per_page = min(100, max(1, per_page))
        offset = (page - 1) * per_page

        articles = query.order_by(Article.id.asc()).offset(offset).limit(per_page).all()
        total_pages = (total + per_page - 1) // per_page if total > 0 else 0

        return {
            "articles": articles,
            "total": total,
            "page": page,
            "per_page": per_page,
            "total_pages": total_pages
        }

    @staticmethod
    def obtener_articulo(db: Session, id: int) -> Article:
        """
        Obtiene un artículo por su identificador primario.
        RF-010: GET /api/v1/articles/{id}.
        """
        article = db.query(Article).filter(Article.id == id).first()
        if not article:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Artículo con ID {id} no encontrado"
            )
        return article

    @classmethod
    def actualizar_articulo(
        cls,
        db: Session,
        id: int,
        articulo_in: Union[ArticleUpdate, Dict[str, Any]]
    ) -> Article:
        """
        Actualiza los campos permitidos de un artículo.
        RF-010: PUT /api/v1/articles/{id}.
        Rechaza intentos de modificar 'id', 'codigo' o 'codigo_barras' con 409 Conflict.
        """
        article = cls.obtener_articulo(db, id)

        if isinstance(articulo_in, dict):
            data = articulo_in
        else:
            data = articulo_in.model_dump(exclude_unset=True)

        # Validar inmutabilidad de campos
        if "id" in data and data["id"] is not None and data["id"] != article.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El campo 'id' es inmutable y no puede modificarse"
            )

        if "code" in data and data["code"] is not None and data["code"] != article.code:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El campo 'codigo' es inmutable y no puede modificarse"
            )

        if "barcode" in data and data["barcode"] is not None and data["barcode"] != article.barcode:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El campo 'codigo_barras' es inmutable y no puede modificarse"
            )

        if data.get("active") is False and article.active and cls._tiene_ventas(db, id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El artículo tiene ventas registradas y no puede inactivarse"
            )

        # Actualizar campos mutables
        campos_mutables = [
            "name", "description", "cost", "price", "stock",
            "minimum_stock", "unit_of_measure", "category", "active"
        ]
        modificado = False
        for campo in campos_mutables:
            if campo in data and data[campo] is not None:
                setattr(article, campo, data[campo])
                modificado = True

        if modificado:
            article.updated_at = datetime.now(timezone.utc)
            db.commit()
            db.refresh(article)

        return article

    @staticmethod
    def _tiene_ventas(db: Session, article_id: int) -> bool:
        """True si el artículo aparece en alguna línea de recibo emitido (Spec 007, RF-073)."""
        return db.query(SalesReceiptLine).join(
            SalesReceipt, SalesReceipt.id == SalesReceiptLine.receipt_id
        ).filter(
            SalesReceiptLine.article_id == article_id,
            SalesReceipt.status == "emitido",
        ).first() is not None

    @classmethod
    def eliminar_articulo(cls, db: Session, id: int, forzar_fisico: bool = False) -> Dict[str, Any]:
        """
        Elimina un artículo aplicando regla soft/hard delete:
        - Si no tiene movimientos: borrado físico.
        - Si tiene movimientos y forzar_fisico=True: error 409.
        - Si tiene movimientos y forzar_fisico=False: soft-delete (activo=False).
        RF-010 / Decisión D-004.
        """
        article = cls.obtener_articulo(db, id)

        if cls._tiene_ventas(db, id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El artículo tiene ventas registradas y no puede eliminarse ni inactivarse"
            )

        tiene_movimientos = db.query(InventoryMovement).filter(
            InventoryMovement.article_id == id
        ).count() > 0

        if tiene_movimientos:
            if forzar_fisico:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="No se puede eliminar físicamente un artículo con movimientos de inventario registrados"
                )
            article.active = False
            article.updated_at = datetime.now(timezone.utc)
            db.commit()
            return {
                "message": "Artículo desactivado correctamente",
                "id": id,
                "deletion_type": "logica"
            }
        else:
            db.delete(article)
            db.commit()
            return {
                "message": "Artículo eliminado físicamente",
                "id": id,
                "deletion_type": "fisica"
            }
