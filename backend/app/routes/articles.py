"""
Endpoints para CRUD de Artículos.
RF-010: CRUD de Artículos
RF-011: Búsqueda y Filtrado de Artículos
Constitución: Punto 5 - Lógica fuera de la interfaz.
Constitución: Punto 12 - Roles admin (todo) y vendedor (lectura).
"""

from decimal import Decimal
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status, UploadFile, File
from fastapi.responses import Response
from sqlalchemy.orm import Session

from backend.app.db import get_db
from backend.app.models import User
from backend.app.services.articles import ArticleService
from backend.app.services.inventory import InventoryService
from backend.app.services.alerts import AlertService
from backend.app.services.barcodes import BarcodeService
from backend.app.services.csv_articles import CsvArticleService
from backend.app.services.statistics import StatisticsService
from backend.app.routes.auth import get_usuario_actual
from backend.app.routes.users import verificar_admin
from backend.app.schemas.articles import (
    ArticleCreate,
    ArticleUpdate,
    ArticleResponse,
    ArticleListResponse,
    StockAlertListResponse,
    InventoryStatistics
)
from backend.app.schemas.movements import (
    InventoryAdjustmentRequest,
    InventoryAdjustmentResponse,
    MovementListResponse
)

router = APIRouter(prefix="/api/v1/articles", tags=["articles"])


@router.post(
    "",
    response_model=ArticleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear un nuevo artículo"
)
def crear_articulo(
    articulo_in: ArticleCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(verificar_admin)
):
    """
    Crea un nuevo artículo (sólo administradores).
    RF-010: POST /api/v1/articles.
    Spec 005, RF-020: admite compra inicial, proveedor y seriales en una sola transacción.
    """
    article = ArticleService.crear_articulo_con_compra(
        db,
        datos=articulo_in.model_dump(),
        usuario_id=admin.id,
    )
    return article


@router.get(
    "",
    response_model=ArticleListResponse,
    summary="Listar artículos con paginación y filtros"
)
def listar_articulos(
    name: Optional[str] = None,
    name_prefix: Optional[str] = None,
    code: Optional[str] = None,
    barcode: Optional[str] = None,
    category: Optional[str] = None,
    active: Optional[bool] = None,
    minimum_stock: Optional[Decimal] = None,
    maximum_stock: Optional[Decimal] = None,
    page: int = Query(1, ge=1, description="Número de página"),
    per_page: int = Query(50, ge=1, le=100, description="Elementos por página"),
    db: Session = Depends(get_db),
    usuario: User = Depends(get_usuario_actual)
):
    """
    Lista artículos del catálogo con filtros y paginación.
    Accesible por admin y vendedor.
    RF-011: GET /api/v1/articles.
    """
    return ArticleService.listar_articulos(
        db=db,
        name=name,
        name_prefix=name_prefix,
        code=code,
        barcode=barcode,
        category=category,
        active=active,
        minimum_stock=minimum_stock,
        maximum_stock=maximum_stock,
        page=page,
        per_page=per_page
    )


@router.get(
    "/stock-alerts",
    response_model=StockAlertListResponse,
    summary="Alertas de artículos con stock bajo"
)
def listar_alertas_stock(
    category: Optional[str] = None,
    page: int = Query(1, ge=1, description="Número de página"),
    per_page: int = Query(50, ge=1, le=100, description="Elementos por página"),
    db: Session = Depends(get_db),
    usuario: User = Depends(get_usuario_actual)
):
    """
    Lista artículos activos con stock <= stock_minimo (alertas de reposición).
    Accesible por admin y vendedor.
    RF-013: GET /api/v1/articles/stock-alerts.
    Si stock = 0 y stock_minimo = 0, la condición 0 <= 0 se cumple y el artículo
    aparece en las alertas. Si no hay alertas, devuelve "alertas": [] y "total": 0.
    """
    return AlertService.consultar_alertas_stock(
        db=db,
        category=category,
        page=page,
        per_page=per_page
    )


@router.post(
    "/generate-barcode",
    summary="Generar código de barras EAN-13 aleatorio"
)
def generar_codigo_barras(
    db: Session = Depends(get_db),
    admin: User = Depends(verificar_admin)
):
    """
    Genera un código de barras EAN-13 aleatorio y único en el catálogo.
    Reintenta ante colisión (máximo 10 intentos; error 422 si agota).
    Sólo administradores.
    RF-015: POST /api/v1/articles/generate-barcode.
    """
    code = BarcodeService.generar_codigo_barras_aleatorio(db)
    return {"barcode": code}


@router.get(
    "/search-by-barcode/{barcode}",
    response_model=ArticleResponse,
    summary="Buscar artículo por código de barras"
)
def buscar_por_barras(
    barcode: str,
    db: Session = Depends(get_db),
    usuario: User = Depends(get_usuario_actual)
):
    """
    Busca un artículo por su código de barras EAN-13.
    Accesible por admin y vendedor. Error 422 si el código no es EAN-13 válido,
    404 si no existe un artículo con ese código.
    RF-015: GET /api/v1/articles/search-by-barcode/{barcode}.
    """
    return BarcodeService.buscar_por_barras(db, barcode)


@router.get(
    "/export-csv",
    summary="Exportar catálogo de artículos a CSV"
)
def exportar_csv(
    db: Session = Depends(get_db),
    admin: User = Depends(verificar_admin)
):
    """
    Exporta el catálogo completo de artículos a CSV
    (separador ';', UTF-8, con header). Sólo administradores.
    RF-016: GET /api/v1/articles/export-csv.
    """
    contenido = CsvArticleService.exportar_csv(db)
    return Response(
        content=contenido,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="articulos.csv"'}
    )


@router.post(
    "/import-csv",
    summary="Importar catálogo de artículos desde CSV"
)
def importar_csv(
    archivo: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: User = Depends(verificar_admin)
):
    """
    Importa artículos desde un archivo CSV (multipart/form-data)
    (separador ';', UTF-8, con header). Sólo administradores.
    RF-016: POST /api/v1/articles/import-csv.
    Retorna resumen con total_filas, procesadas, creadas, actualizadas,
    errores y detalles_errores.
    """
    contenido = archivo.file.read().decode("utf-8-sig")
    return CsvArticleService.importar_csv(db, contenido)


@router.get(
    "/statistics",
    response_model=InventoryStatistics,
    summary="Estadísticas de inventario"
)
def obtener_estadisticas(
    db: Session = Depends(get_db),
    usuario: User = Depends(get_usuario_actual)
):
    """
    Calcula estadísticas del inventario: valor_inventario (stock * costo de
    artículos activos), artículos agotados (stock = 0), artículos bajo stock
    (0 < stock <= stock_minimo) y categoría con más artículos activos.
    Accesible por admin y vendedor.
    RF-017: GET /api/v1/articles/statistics.
    """
    return StatisticsService.calcular_estadisticas(db)


@router.get(
    "/{id}",
    response_model=ArticleResponse,
    summary="Obtener un artículo por ID"
)
def obtener_articulo(
    id: int,
    db: Session = Depends(get_db),
    usuario: User = Depends(get_usuario_actual)
):
    """
    Obtiene los detalles de un artículo por su ID.
    Accesible por admin y vendedor.
    RF-010: GET /api/v1/articles/{id}.
    """
    return ArticleService.obtener_articulo(db, id)


@router.put(
    "/{id}",
    response_model=ArticleResponse,
    summary="Actualizar un artículo existente"
)
def actualizar_articulo(
    id: int,
    articulo_in: ArticleUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(verificar_admin)
):
    """
    Actualiza campos mutables de un artículo (sólo administradores).
    RF-010: PUT /api/v1/articles/{id}.
    Rechaza modificación de id, codigo o codigo_barras con error 409.
    """
    return ArticleService.actualizar_articulo(db, id, articulo_in)


@router.delete(
    "/{id}",
    summary="Eliminar un artículo"
)
def eliminar_articulo(
    id: int,
    forzar_fisico: bool = Query(False, description="Forzar borrado físico"),
    db: Session = Depends(get_db),
    admin: User = Depends(verificar_admin)
):
    """
    Elimina un artículo (sólo administradores).
    - Borrado físico si no tiene movimientos.
    - Desactivación lógica (activo=False) si tiene movimientos.
    - Error 409 si se intenta borrado físico de artículo con movimientos.
    RF-010: DELETE /api/v1/articles/{id}.
    """
    return ArticleService.eliminar_articulo(db, id, forzar_fisico=forzar_fisico)


@router.post(
    "/{id}/adjust-inventory",
    response_model=InventoryAdjustmentResponse,
    summary="Ajustar inventario (entrada/compra) con promedio ponderado"
)
def ajustar_inventario(
    id: int,
    ajuste_in: InventoryAdjustmentRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(verificar_admin)
):
    """
    Ajusta inventario de un artículo y recalcula costo promedio ponderado.
    RF-012: POST /api/v1/articles/{id}/adjust-inventory.
    Solo administradores.
    """
    return InventoryService.ajustar_inventario(
        db=db,
        article_id=id,
        ajuste_in=ajuste_in,
        user_id=admin.id
    )


@router.get(
    "/{id}/movements",
    response_model=MovementListResponse,
    summary="Historial de movimientos de un artículo"
)
def listar_movimientos_articulo(
    id: int,
    page: int = Query(1, ge=1, description="Número de página"),
    per_page: int = Query(50, ge=1, le=100, description="Elementos por página"),
    db: Session = Depends(get_db),
    usuario: User = Depends(get_usuario_actual)
):
    """
    Lista el historial de movimientos de un artículo específico.
    RF-014: GET /api/v1/articles/{id}/movements.
    Accesible por admin y vendedor.
    """
    return InventoryService.listar_movimientos_articulo(
        db=db,
        article_id=id,
        page=page,
        per_page=per_page
    )


@router.put(
    "/{id}/taxable",
    response_model=ArticleResponse,
    summary="Cambiar el indicador de IVA de un artículo"
)
def cambiar_taxable_articulo(
    id: int,
    datos: dict,
    db: Session = Depends(get_db),
    usuario: User = Depends(get_usuario_actual),
):
    """
    Cambia `taxable` (gravado o exento). Admin y vendedor (Spec 007, RF-071, RF-078).
    No altera recibos emitidos: cada línea guarda su propio indicador.
    """
    if "taxable" not in datos or not isinstance(datos["taxable"], bool):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="El campo 'taxable' debe ser booleano")
    articulo = ArticleService.obtener_articulo(db, id)
    articulo.taxable = datos["taxable"]
    db.commit()
    db.refresh(articulo)
    return articulo
