"""
Servicio para códigos de barras EAN-13.
RF-015: Código de Barras EAN-13
Constitución: Punto 5 - Lógica de negocio en servicios.
"""

import random
from typing import Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend.app.models import Article

INTENTOS_MAXIMOS = 10


class BarcodeService:
    """Lógica de negocio para validación, generación y búsqueda por EAN-13."""

    @staticmethod
    def validar_ean13(code) -> bool:
        """
        Valida si un código de barras es un EAN-13 válido (13 dígitos con dígito
        verificador correcto). El código debe ser un string (preserva ceros a la
        izquierda; no se acepta como número).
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

    @staticmethod
    def generar_verificador_ean13(prefix: str) -> str:
        """
        Genera el dígito verificador para un prefix de 12 dígitos y retorna el
        código EAN-13 completo (13 dígitos).
        RF-015: genera dígito verificador.
        """
        if not isinstance(prefix, str) or len(prefix) != 12 or not prefix.isdigit():
            raise ValueError("Prefix debe ser 12 dígitos")
        suma = 0
        for i, digito in enumerate(prefix):
            multiplicador = 3 if (i + 1) % 2 == 0 else 1
            suma += int(digito) * multiplicador
        verificador = (10 - (suma % 10)) % 10
        return prefix + str(verificador)

    @staticmethod
    def _generar_prefix_aleatorio() -> str:
        """
        Genera un prefix aleatorio de 12 dígitos.
        Método separado para permitir su reemplazo (mock) en tests.
        """
        return "".join(str(random.randint(0, 9)) for _ in range(12))

    @classmethod
    def generar_codigo_barras_aleatorio(cls, db: Session) -> str:
        """
        Genera un código EAN-13 aleatorio único en la tabla articulos.
        RF-015: POST /api/v1/articles/generate-barcode.
        Reintenta con un nuevo prefix ante colisión (máximo 10 intentos;
        lanza error 422 si los agota).
        """
        for _ in range(INTENTOS_MAXIMOS):
            prefix = cls._generar_prefix_aleatorio()
            code = cls.generar_verificador_ean13(prefix)

            existe = db.query(Article).filter(
                Article.barcode == code
            ).first()
            if existe is None:
                return code

        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"No se pudo generar un código de barras único tras {INTENTOS_MAXIMOS} intentos"
        )

    @staticmethod
    def buscar_por_barras(db: Session, barcode: str) -> Article:
        """
        Busca un artículo por código de barras EAN-13.
        RF-015: GET /api/v1/articles/search-by-barcode/{codigo_barras}.
        Lanza 422 si el código no es EAN-13 válido y 404 si no existe.
        """
        if not BarcodeService.validar_ean13(barcode):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="codigo_barras debe ser un código EAN-13 válido de 13 dígitos"
            )

        article = db.query(Article).filter(
            Article.barcode == barcode
        ).first()

        if not article:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No existe un artículo con código de barras {barcode}"
            )

        return article
