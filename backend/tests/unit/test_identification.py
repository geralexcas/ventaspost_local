"""
Pruebas unitarias para las reglas de identificación (spec 003).
RF-018, RN-5, RN-13.
"""

import pytest

from backend.app.services.identification import (
    normalize_identification,
    validate_number,
    validate_combination,
    compute_nit_check_digit,
)


# ── T1: Normalizar identificación ──────────────────────────────────────────


@pytest.mark.parametrize(
    "value, id_type, expected",
    [
        (None, "CC", None),
        ("", "CC", None),
        ("  ", "CC", None),
        (" 123456 ", "CC", "123456"),
        ("ab12c", "PA", "AB12C"),
        ("  AbC  ", "PA", "ABC"),
    ],
)
def test_normalize_identification(value, id_type, expected):
    assert normalize_identification(value, id_type) == expected


# ── T2: Validar longitud y dígitos de CC, CE y NIT ─────────────────────────


@pytest.mark.parametrize(
    "id_type, number, expected",
    [
        ("CC", "123456", True),
        ("CC", "1234567890", True),
        ("CC", "12345", False),
        ("CC", "12345678901", False),
        ("CC", "12345a", False),
        ("CE", "123456", True),
        ("CE", "1234567890", True),
        ("CE", "12345", False),
        ("CE", "12345678901", False),
        ("NIT", "900123456", True),
        ("NIT", "123456", True),
        ("NIT", "12345", False),
        ("NIT", "12345678901", False),
        ("NIT", "12345a", False),
    ],
)
def test_validate_number(id_type, number, expected):
    assert validate_number(id_type, number) == expected


# ── T3: Validar pasaporte (PA) ─────────────────────────────────────────────


@pytest.mark.parametrize(
    "id_type, number, expected",
    [
        ("PA", "AB123", True),
        ("PA", "ABC1234567", True),
        ("PA", "AB12", False),
        ("PA", "A" * 21, False),
        ("PA", "AÑ123", False),
        ("PA", "AB-123", False),
    ],
)
def test_validate_pa(id_type, number, expected):
    assert validate_number(id_type, number) == expected


# ── T4: Rechazar separadores y símbolos en todos los tipos ─────────────────


@pytest.mark.parametrize(
    "id_type, number, expected",
    [
        ("CC", "900.123.456", False),
        ("CC", "900-123-456", False),
        ("CC", "900 123 456", False),
        ("NIT", "900.123.456-8", False),
        ("NIT", "900-123-456-8", False),
        ("NIT", "900 123 456", False),
        ("PA", "AB.12", False),
        ("PA", "AB-12", False),
        ("CE", "900.123.456", False),
    ],
)
def test_reject_separators(id_type, number, expected):
    assert validate_number(id_type, number) == expected


# ── T5: Calcular el dígito de verificación del NIT ───────────────────────


@pytest.mark.parametrize(
    "nit, expected_dv",
    [
        ("900123456", 8),
        ("890321567", 0),  # residuo 0 → DV 0
        ("900517231", 1),  # residuo 1 → DV 1
        ("900524002", 9),
        ("811026552", 9),
        ("890925108", 6),
        ("800197384", 0),
        ("899999034", 1),
    ],
)
def test_compute_nit_check_digit(nit, expected_dv):
    assert compute_nit_check_digit(nit) == expected_dv


# ── T6: Validar la combinación de tipo, número y dígito ───────────────────


@pytest.mark.parametrize(
    "id_type, number, digit, expected",
    [
        ("NIT", "900123456", 8, True),
        ("NIT", "900123456", 7, False),
        ("NIT", "900123456", None, False),
        ("CC", "1234567", 8, False),
        ("None", None, 8, False),
    ],
)
def test_validate_combination(id_type, number, digit, expected):
    assert validate_combination(id_type, number, digit) == expected