"""
Esquemas Pydantic para Movimientos de Inventario y Ajustes.
RF-012: Valoración de Inventario (Promedio Ponderado)
RF-014: Registro de Movimientos de Inventario
"""

from decimal import Decimal
from datetime import datetime, timezone
from typing import Optional, List, Union
from pydantic import BaseModel, Field, field_validator, ConfigDict
from backend.app.schemas.articles import validar_decimal_limite


class InventoryAdjustmentRequest(BaseModel):
    """
    Request para ajustar inventario (nueva compra / entrada).
    RF-012: POST /api/v1/articles/{id}/adjust-inventory
    """
    serials: List[str] = Field(default_factory=list)
    purchase_cost: Decimal = Field(..., description="Costo de la nueva compra (>= 0, máx 2 decimales)")
    quantity: Decimal = Field(..., description="Cantidad recibida (> 0, máx 3 decimales)")

    @field_validator("purchase_cost")
    def validar_costo_compra(cls, v: Decimal) -> Decimal:
        return validar_decimal_limite(v, 2, "purchase_cost")

    @field_validator("quantity")
    def validar_cantidad(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("cantidad debe ser mayor a 0")
        return validar_decimal_limite(v, 3, "quantity")


class InventoryAdjustmentResponse(BaseModel):
    """
    Respuesta tras ajustar inventario.
    RF-012: Response (200 OK)
    """
    article_id: int
    previous_cost: str
    previous_stock: str
    new_cost: str
    new_stock: str
    total_cost: str

    model_config = ConfigDict(from_attributes=True)

    @field_validator("previous_cost", "new_cost", "total_cost", mode="before")
    def formatear_moneda(cls, v: Union[Decimal, float, str, int]) -> str:
        return f"{Decimal(str(v)):.2f}"

    @field_validator("previous_stock", "new_stock", mode="before")
    def formatear_stock(cls, v: Union[Decimal, float, str, int]) -> str:
        return f"{Decimal(str(v)):.3f}"


class MovementResponse(BaseModel):
    """
    Esquema para un movimiento de inventario.
    RF-014: GET /api/v1/articles/{id}/movements
    """
    id: int
    article_id: int
    type: str
    quantity: str
    unit_cost: str
    previous_stock: str
    new_stock: str
    user_id: int
    date: str
    reference: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

    @field_validator("unit_cost", mode="before")
    def formatear_moneda(cls, v: Union[Decimal, float, str, int]) -> str:
        return f"{Decimal(str(v)):.2f}"

    @field_validator("quantity", "previous_stock", "new_stock", mode="before")
    def formatear_stock(cls, v: Union[Decimal, float, str, int]) -> str:
        return f"{Decimal(str(v)):.3f}"

    @field_validator("date", mode="before")
    def formatear_fecha(cls, v: Union[datetime, str]) -> str:
        if isinstance(v, datetime):
            if v.tzinfo is None:
                return v.strftime("%Y-%m-%dT%H:%M:%SZ")
            return v.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return v


class MovementListResponse(BaseModel):
    """
    Esquema para listado de movimientos de inventario.
    RF-014: GET /api/v1/inventory-movements
    """
    movements: List[MovementResponse]
    total: int
    page: int
    per_page: int
    total_pages: int
