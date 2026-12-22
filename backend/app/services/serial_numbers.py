"""
Servicio de números de serie para la Spec 005.
RF-021: validación, alta por lote y retiro de seriales.
Constitución: Punto 5 - Lógica de negocio en servicios.
"""

from typing import Iterable, List

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.models import Article, InventoryMovement, SerialNumber


def normalizar_seriales(seriales: Iterable[str]) -> List[str]:
    """
    Recorta espacios y valida la lista de seriales de una petición.
    Cada serial: 1 a 100 caracteres. Sin duplicados dentro de la petición.

    Raises:
        HTTPException 422: serial vacío, demasiado largo o duplicado en la petición.
    """
    normalizados: List[str] = []
    for bruto in seriales:
        serial = (bruto or "").strip()
        if not serial:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Los números de serie no pueden estar vacíos",
            )
        if len(serial) > 100:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Cada número de serie admite como máximo 100 caracteres",
            )
        normalizados.append(serial)

    if len(set(normalizados)) != len(normalizados):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Hay números de serie repetidos en la petición",
        )
    return normalizados


def dar_de_alta_seriales(db: Session, article_id: int, seriales: Iterable[str]) -> List[SerialNumber]:
    """
    Registra un serial `in_stock` por cada elemento para el artículo indicado.
    No confirma la transacción: la confirma quien llama (RF-020, transacción única).

    Raises:
        HTTPException 409: algún serial ya está `in_stock` en otro registro.
    """
    lista = normalizar_seriales(seriales)

    if lista:
        en_uso = (
            db.query(SerialNumber.serial)
            .filter(SerialNumber.serial.in_(lista), SerialNumber.status == "in_stock")
            .all()
        )
        if en_uso:
            serial = en_uso[0][0]
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"El número de serie '{serial}' ya está en inventario",
            )

    registros = [SerialNumber(article_id=article_id, serial=s, status="in_stock") for s in lista]
    db.add_all(registros)
    db.flush()
    return registros


def retirar_serial(db: Session, serial_id: int, usuario_id: int) -> SerialNumber:
    """
    Retira un serial `in_stock`: lo marca `removed`, registra un movimiento `ajuste`
    de cantidad 1 y reduce el stock del artículo en 1. Solo `in_stock` puede retirarse.

    Raises:
        HTTPException 404: el serial no existe.
        HTTPException 409: el serial no está `in_stock`.
    """
    from datetime import datetime, timezone
    from decimal import Decimal

    serial = db.query(SerialNumber).filter(SerialNumber.id == serial_id).first()
    if serial is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Número de serie con ID {serial_id} no encontrado",
        )
    if serial.status != "in_stock":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Solo se pueden retirar números de serie en inventario (estado actual: {serial.status})",
        )

    articulo = db.query(Article).filter(Article.id == serial.article_id).with_for_update().first()
    stock_previo = Decimal(str(articulo.stock))
    stock_nuevo = stock_previo - Decimal("1")

    movimiento = InventoryMovement(
        article_id=articulo.id,
        type="ajuste",
        quantity=Decimal("1"),
        unit_cost=Decimal(str(articulo.cost)),
        previous_stock=stock_previo,
        new_stock=stock_nuevo,
        user_id=usuario_id,
        date=datetime.now(timezone.utc),
        reference=f"Retiro de serial {serial.serial}",
    )
    db.add(movimiento)

    serial.status = "removed"
    articulo.stock = stock_nuevo
    articulo.updated_at = datetime.now(timezone.utc)
    db.flush()
    return serial
