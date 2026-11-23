"""
Reglas puras de identificación para catálogos de proveedores y clientes.
RF-018: Reglas de identificación.
RN-5: Normalización.
RN-13: Dígito de verificación del NIT.
D-10, D-11, D-12: Convenios de formato.
"""

import re
from typing import Optional


# ── normalize_identification ────────────────────────────────────────────────


def normalize_identification(value: Optional[str], id_type: str) -> Optional[str]:
    """
    Normaliza un valor de identificación.

    - None, cadena vacía o solo espacios → None.
    - type PA (pasaporte) → pasa a mayúsculas.
    - Elimina espacios externos y comprime espacios internos.
    """
    if value is None or value.strip() == "":
        return None

    value = value.strip()

    if id_type == "PA":
        return value.upper()

    # Para los demás tipos, quitar todos los espacios
    return value.replace(" ", "")


# ── validate_number ─────────────────────────────────────────────────────────


def validate_number(id_type: str, number: Optional[str]) -> bool:
    """
    Valida que un número de identificación tenga la longitud y formato
    correctos según su tipo.

    - CC, CE: solo dígitos, entre 6 y 10 caracteres.
    - NIT: solo dígitos, entre 6 y 10 dígitos (el dígito verificación
      se valida por separado con validate_combination).
    - PA: letras A-Z y dígitos 0-9, en mayúsculas, entre 5 y 20.
    """
    if number is None:
        return False

    if id_type in ("CC", "CE"):
        return number.isdigit() and 6 <= len(number) <= 10

    if id_type == "NIT":
        return number.isdigit() and 6 <= len(number) <= 10

    if id_type == "PA":
        # letras A-Z y dígitos 0-9, mayúsculas, entre 5 y 20
        return bool(
            re.fullmatch(r"^[A-Z0-9]{5,20}$", number) is not None
        )

    return False


# ── compute_nit_check_digit ─────────────────────────────────────────────────


_PESOS = [3, 7, 13, 17, 19, 23, 29, 37, 41, 43, 47, 53, 59, 67, 71]


def compute_nit_check_digit(nit: str) -> int:
    """
    Calcula el dígito de verificación del NIT según el algoritmo DIAN (D-11).

    Pesos de derecha a izquierda: 3, 7, 13, 17, 19, 23, 29, 37, 41, 43, 47,
    53, 59, 67, 71.

    - Si el residuo de la división módulo 11 es 0 o 1, el dígito verifica
      tal cual (0 o 1).
    - En cualquier otro caso, el dígito es 11 − residuo.

    El algoritmo usa los primeros N pesos de la lista, donde N es la cantidad
    de dígitos del NIT, aplicados de derecha a izquierda.
    """
    pesos_a_usar = _PESOS[: len(nit)]  # los primeros N pesos para N dígitos

    total = 0
    # Procesar de derecha a izquierda: el dígito más a la derecha usa el
    # primer peso, el siguiente usa el segundo peso, etc.
    for i, digito in enumerate(reversed(nit)):
        total += int(digito) * pesos_a_usar[i]

    residuo = total % 11
    if residuo == 0 or residuo == 1:
        return residuo  # 0 o 1
    return 11 - residuo


# ── validate_combination ─────────────────────────────────────────────────────


def validate_combination(
    id_type: Optional[str], number: Optional[str], digit: Optional[int]
) -> bool:
    """
    Valida la combinación de tipo de identificación, número y dígito de
    verificación.

    - Si el tipo es NIT: el número debe ser válido (validate_number) y el
      dígito debe coincidir con compute_nit_check_digit.
    - Si el tipo no es NIT (CC, CE, PA): el dígito debe ser None.
    - Si el número es None: debe tener tipo y dígito None.
    """
    if number is None:
        return id_type is None and digit is None

    if digit is None:
        # Para tipos no-NIT, está bien que el dígito sea None
        if id_type in ("CC", "CE", "PA"):
            return validate_number(id_type, number)
        return False

    # Tipo NIT: el dígito debe coincidir con el calculado
    if id_type == "NIT":
        if not validate_number("NIT", number):
            return False
        return compute_nit_check_digit(number) == digit

    # Tipos no-NIT con dígito especificado: inválido
    return False