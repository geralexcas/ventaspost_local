"""
Esquemas de petición y respuesta de recibos de venta, cobros y abonos.
Spec 007, RF-072, RF-074, RF-075. Importes como cadenas decimales (constitución 8).
"""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class SaleLineIn(BaseModel):
    article_id: int
    quantity: str = Field(..., description="Cantidad como cadena decimal")
    serials: Optional[List[str]] = Field(None, description="Seriales vendidos (artículos rastreables)")


class PaymentIn(BaseModel):
    type: str = Field(..., description="efectivo o plastico")
    amount: str = Field(..., description="Importe como cadena decimal")


class SaleCreate(BaseModel):
    customer_id: int
    lines: List[SaleLineIn] = Field(..., min_length=1)
    discount: str = Field("0.00", description="Descuento del recibo como cadena decimal")
    payments: List[PaymentIn] = Field(default_factory=list)


class SaleLineOut(BaseModel):
    article_id: int
    quantity: str
    unit_price: str
    taxable: bool
    tax_rate: str
    gross_amount: str
    discount_share: str
    tax: str
    line_total: str


class PaymentOut(BaseModel):
    type: str
    amount: str


class SaleOut(BaseModel):
    id: int
    number: str
    status: str
    customer_id: int
    user_id: int
    date: Optional[str] = None
    subtotal_gross: str
    discount: str
    taxable_base: str
    exempt_subtotal: str
    tax: str
    total: str
    lines: List[SaleLineOut] = []
    payments: List[PaymentOut] = []


class SaleListOut(BaseModel):
    sales: List[SaleOut]


class PaymentRequest(BaseModel):
    amount: str = Field(..., description="Importe del abono como cadena decimal")
    method: str = Field(..., description="efectivo o plastico")


class PaymentOutResponse(BaseModel):
    id: int
    customer_id: int
    amount: str
    method: str
    date: Optional[str] = None


class BalanceReceiptOut(BaseModel):
    receipt_id: int
    number: str
    credit: str
    pending: str


class BalanceOut(BaseModel):
    customer_id: int
    balance: str
    receipts: List[BalanceReceiptOut] = []
