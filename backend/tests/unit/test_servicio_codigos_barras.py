"""
T20 — Tests unitarios del servicio de códigos de barras (RF-015).
backend/tests/unit/test_servicio_codigos_barras.py
"""

import pytest
from decimal import Decimal
from unittest.mock import patch
from fastapi import HTTPException

from backend.app.models import Article
from backend.app.services.barcodes import BarcodeService

EAN_VALIDO = "4006381333931"      # EAN-13 real válido
EAN_INVALIDO = "4006381333930"    # verificador incorrecto


class TestServicioCodigosBarras:
    """ServicioCodigosBarras: validación, verificador y generación."""

    def test_validar_ean13_acepta_y_rechaza(self, test_db):
        """validar_ean13: True para válido, False para inválidos."""
        assert BarcodeService.validar_ean13(EAN_VALIDO) is True
        assert BarcodeService.validar_ean13("0001234567895") is True  # ceros izquierda

        assert BarcodeService.validar_ean13(EAN_INVALIDO) is False
        assert BarcodeService.validar_ean13("12345") is False          # corta
        assert BarcodeService.validar_ean13("12345678901234") is False # larga
        assert BarcodeService.validar_ean13("abcdefghijklm") is False # no numérica
        assert BarcodeService.validar_ean13(None) is False            # no string

    def test_generar_verificador_ean13(self):
        """generar_verificador_ean13 retorna el código completo correcto."""
        assert BarcodeService.generar_verificador_ean13("400638133393") == EAN_VALIDO
        assert BarcodeService.generar_verificador_ean13("000123456789") == "0001234567895"

    def test_generar_verificador_prefix_invalido(self):
        """generar_verificador_ean13 lanza ValueError con prefix inválido."""
        with pytest.raises(ValueError):
            BarcodeService.generar_verificador_ean13("123")
        with pytest.raises(ValueError):
            BarcodeService.generar_verificador_ean13("abcdefghijklm")

    def test_generacion_aleatoria_valida_y_unica(self, test_db):
        """Generación aleatoria: 13 dígitos, EAN-13 válido, sin colisiones."""
        codigos = set()
        for _ in range(15):
            code = BarcodeService.generar_codigo_barras_aleatorio(test_db)
            assert len(code) == 13
            assert BarcodeService.validar_ean13(code) is True
            codigos.add(code)

        assert len(codigos) == 15

    def test_generacion_reintenta_ante_colision(self, test_db):
        """Si el código ya existe en la tabla, reintenta con nuevo prefix."""
        test_db.add(Article(
            code="CB-1", name="Existente", active=True,
            barcode=EAN_VALIDO,
            cost=Decimal("1.00"), price=Decimal("2.00"),
            stock=Decimal("0.000"), minimum_stock=Decimal("0.000"),
            unit_of_measure="unidad"
        ))
        test_db.commit()

        prefijos = iter(["400638133393", "123456789012"])
        with patch.object(BarcodeService, "_generar_prefix_aleatorio",
                          side_effect=lambda: next(prefijos)):
            resultado = BarcodeService.generar_codigo_barras_aleatorio(test_db)

        assert resultado == "1234567890128"
        assert resultado != EAN_VALIDO

    def test_generacion_error_422_si_agota_intentos(self, test_db):
        """Con colisión permanente en 10 intentos, lanza error 422."""
        test_db.add(Article(
            code="CB-2", name="Duplicado", active=True,
            barcode=EAN_VALIDO,
            cost=Decimal("1.00"), price=Decimal("2.00"),
            stock=Decimal("0.000"), minimum_stock=Decimal("0.000"),
            unit_of_measure="unidad"
        ))
        test_db.commit()

        with patch.object(BarcodeService, "_generar_prefix_aleatorio",
                          side_effect=lambda: "400638133393"):
            with pytest.raises(HTTPException) as exc:
                BarcodeService.generar_codigo_barras_aleatorio(test_db)

        assert exc.value.status_code == 422

    def test_buscar_por_barras_encontrado_y_errores(self, test_db):
        """buscar_por_barras: artículo encontrado, 404 si no existe, 422 si inválido."""
        art = Article(code="CB-3", name="Buscado", active=True,
                       barcode=EAN_VALIDO,
                       cost=Decimal("1.00"), price=Decimal("2.00"),
                       stock=Decimal("0.000"), minimum_stock=Decimal("0.000"),
                       unit_of_measure="unidad")
        test_db.add(art)
        test_db.commit()

        assert BarcodeService.buscar_por_barras(test_db, EAN_VALIDO).id == art.id

        with pytest.raises(HTTPException) as exc_404:
            BarcodeService.buscar_por_barras(test_db, "0001234567895")
        assert exc_404.value.status_code == 404

        with pytest.raises(HTTPException) as exc_422:
            BarcodeService.buscar_por_barras(test_db, EAN_INVALIDO)
        assert exc_422.value.status_code == 422
