"""
Esquemas Pydantic para el módulo de Artículos.
RF-010: CRUD de Artículos
NF-002: Precisión (Decimal para montos y stock, serializados como string en JSON)
"""

from decimal import Decimal
from datetime import datetime, timezone
from typing import Optional, List, Union
from pydantic import BaseModel, Field, field_validator, ConfigDict


def validar_ean13(code: str) -> bool:
    """
    Valida si un código de barras es un EAN-13 válido (13 dígitos con dígito verificador).
    RF-015: Algoritmo EAN-13.
    """
    if not isinstance(code, str) or len(code) != 13 or not code.isdigit():
        return False
    suma = 0
    for i, digito in enumerate(code[:12]):
        multiplicador = 3 if (i + 1) % 2 == 0 else 1
        suma += int(digito) * multiplicador
    verificador = (10 - (suma % 10)) % 10
    return verificador == int(code[12])


def validar_decimal_limite(v: Optional[Decimal], max_decimales: int, nombre_campo: str) -> Optional[Decimal]:
    """Valida que un Decimal sea no negativo y no exceda el número de decimales permitido."""
    if v is None:
        return None
    if v < 0:
        raise ValueError(f"{nombre_campo} no puede ser negativo")
    sign, digits, exponent = v.as_tuple()
    if exponent < -max_decimales:
        raise ValueError(f"{nombre_campo} supera el máximo de {max_decimales} decimales")
    return v


class ArticleBase(BaseModel):
    """Campos base comunes para artículos."""
    name: str = Field(..., min_length=1, max_length=200, description="Nombre del artículo")
    description: Optional[str] = Field(None, max_length=500, description="Descripción opcional")
    unit_of_measure: str = Field(..., min_length=1, max_length=20, description="Unidad de medida")
    category: Optional[str] = Field(None, max_length=100, description="Categoría")
    active: bool = Field(True, description="Si el artículo está activo")

    @field_validator("name")
    def validar_nombre_no_vacio(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("El nombre no puede estar vacío")
        return v.strip()

    @field_validator("unit_of_measure")
    def validar_unidad_medida_no_vacia(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("La unidad de medida no puede estar vacía")
        return v.strip()


class ArticleCreate(ArticleBase):
    """
    Esquema para crear un artículo nuevo.
    RF-010: POST /api/v1/articles
    Spec 005, RF-020 y RF-021: compra opcional, proveedor opcional y seriales.
    """
    code: Optional[str] = Field(None, max_length=50, description="Código interno único (autogenerado si es None)")
    barcode: Optional[str] = Field(None, description="Código de barras EAN-13 (13 dígitos string)")
    cost: Decimal = Field(..., description="Costo de compra (máx 2 decimales, >= 0)")
    price: Decimal = Field(..., description="Precio de venta (máx 2 decimales, >= 0)")
    stock: Decimal = Field(Decimal("0.000"), description="Stock actual (máx 3 decimales, >= 0)")
    minimum_stock: Decimal = Field(Decimal("0.000"), description="Stock mínimo para alertas (máx 3 decimales, >= 0)")
    purchase_quantity: Optional[Decimal] = Field(None, description="Cantidad comprada (>= 0). Si > 0 genera entrada")
    purchase_cost: Optional[Decimal] = Field(None, description="Costo unitario de la compra (requerido si hay compra)")
    supplier_id: Optional[int] = Field(None, description="Proveedor (suppliers.id), opcional")
    serial_tracked: bool = Field(False, description="Rastreo por número de serie")
    serial_numbers: Optional[List[str]] = Field(None, description="Seriales de las unidades compradas")
    taxable: bool = Field(True, description="Gravado con IVA (por defecto True)")

    @field_validator("purchase_quantity")
    def validar_cantidad_compra(cls, v: Optional[Decimal]) -> Optional[Decimal]:
        if v is None:
            return None
        return validar_decimal_limite(v, 3, "purchase_quantity")

    @field_validator("purchase_cost")
    def validar_costo_compra(cls, v: Optional[Decimal]) -> Optional[Decimal]:
        if v is None:
            return None
        return validar_decimal_limite(v, 2, "purchase_cost")

    @field_validator("cost")
    def validar_costo(cls, v: Decimal) -> Decimal:
        return validar_decimal_limite(v, 2, "cost")

    @field_validator("price")
    def validar_precio(cls, v: Decimal) -> Decimal:
        return validar_decimal_limite(v, 2, "price")

    @field_validator("stock")
    def validar_stock(cls, v: Decimal) -> Decimal:
        return validar_decimal_limite(v, 3, "stock")

    @field_validator("minimum_stock")
    def validar_stock_minimo(cls, v: Decimal) -> Decimal:
        return validar_decimal_limite(v, 3, "minimum_stock")

    @field_validator("barcode")
    def validar_codigo_barras(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v != "":
            if not validar_ean13(v):
                raise ValueError("codigo_barras debe ser un código EAN-13 válido de 13 dígitos")
            return v
        return None


class ArticleUpdate(BaseModel):
    """
    Esquema para actualizar un artículo existente.
    RF-010: PUT /api/v1/articles/{id}
    Nota: id, codigo y codigo_barras son inmutables.
    """
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=500)
    cost: Optional[Decimal] = None
    price: Optional[Decimal] = None
    stock: Optional[Decimal] = None
    minimum_stock: Optional[Decimal] = None
    unit_of_measure: Optional[str] = Field(None, min_length=1, max_length=20)
    category: Optional[str] = Field(None, max_length=100)
    active: Optional[bool] = None

    # Opcionales para detectar intentos de modificación indebida (error 409)
    id: Optional[int] = None
    code: Optional[str] = None
    barcode: Optional[str] = None

    @field_validator("name")
    def validar_nombre_actualizar(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            if not v.strip():
                raise ValueError("El nombre no puede estar vacío")
            return v.strip()
        return None

    @field_validator("unit_of_measure")
    def validar_unidad_medida_actualizar(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            if not v.strip():
                raise ValueError("La unidad de medida no puede estar vacía")
            return v.strip()
        return None

    @field_validator("cost")
    def validar_costo_actualizar(cls, v: Optional[Decimal]) -> Optional[Decimal]:
        return validar_decimal_limite(v, 2, "cost")

    @field_validator("price")
    def validar_precio_actualizar(cls, v: Optional[Decimal]) -> Optional[Decimal]:
        return validar_decimal_limite(v, 2, "price")

    @field_validator("stock")
    def validar_stock_actualizar(cls, v: Optional[Decimal]) -> Optional[Decimal]:
        return validar_decimal_limite(v, 3, "stock")

    @field_validator("minimum_stock")
    def validar_stock_minimo_actualizar(cls, v: Optional[Decimal]) -> Optional[Decimal]:
        return validar_decimal_limite(v, 3, "minimum_stock")


class ArticleResponse(BaseModel):
    """
    Esquema de respuesta de un artículo.
    RF-010: Formato de respuesta JSON con Decimal serializado a string.
    """
    id: int
    code: str
    barcode: Optional[str] = None
    name: str
    description: Optional[str] = None
    cost: str
    price: str
    stock: str
    minimum_stock: str
    unit_of_measure: str
    category: Optional[str] = None
    active: bool
    taxable: bool = True
    serial_tracked: bool = False
    created_at: str
    updated_at: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

    @field_validator("cost", "price", mode="before")
    def formatear_moneda(cls, v: Union[Decimal, float, str, int]) -> str:
        if v is not None:
            return f"{Decimal(str(v)):.2f}"
        return "0.00"

    @field_validator("stock", "minimum_stock", mode="before")
    def formatear_stock(cls, v: Union[Decimal, float, str, int]) -> str:
        if v is not None:
            return f"{Decimal(str(v)):.3f}"
        return "0.000"

    @field_validator("created_at", "updated_at", mode="before")
    def formatear_fecha(cls, v: Optional[Union[datetime, str]]) -> Optional[str]:
        if isinstance(v, datetime):
            if v.tzinfo is None:
                return v.strftime("%Y-%m-%dT%H:%M:%SZ")
            return v.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return v


class ArticleListResponse(BaseModel):
    """
    Esquema para listado paginado de artículos.
    RF-011: GET /api/v1/articles
    """
    articles: List[ArticleResponse]
    total: int
    page: int
    per_page: int
    total_pages: int


class StockAlert(BaseModel):
    """
    Esquema de una alerta de stock mínimo.
    RF-013: Artículo activo con stock <= stock_minimo.
    """
    id: int
    code: str
    name: str
    stock: str
    minimum_stock: str
    unit_of_measure: str


class StockAlertListResponse(BaseModel):
    """
    Esquema para el listado de alertas de stock mínimo.
    RF-013: GET /api/v1/articles/stock-alerts
    Si no hay alertas: alertas = [] y total = 0.
    """
    alerts: List[StockAlert]
    total: int


class TopCategory(BaseModel):
    """
    Categoría con más artículos activos.
    RF-017: ante empate se devuelve la primera alfabéticamente;
    sin artículos activos con categoría -> {"categoria": null, "cantidad": 0}.
    """
    category: Optional[str] = None
    quantity: int = 0


class InventoryStatistics(BaseModel):
    """
    Esquema de estadísticas de inventario.
    RF-017: GET /api/v1/articles/statistics
    valor_inventario serializado como string con 2 decimales (NF-002).
    """
    total_articles: int
    total_active: int
    total_inactive: int
    inventory_value: str
    out_of_stock_articles: int
    low_stock_articles: int
    top_category: TopCategory


# Alias en inglés para compatibilidad
ArticuloCreate = ArticleCreate
ArticuloUpdate = ArticleUpdate
ArticuloResponse = ArticleResponse
ArticuloListResponse = ArticleListResponse
