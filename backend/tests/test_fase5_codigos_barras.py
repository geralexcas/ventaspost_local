"""
Tests para Fase 5: Códigos de Barras EAN-13 (Spec 002: Gestión de Artículos e Inventario).
Cubre T14 y T15:
- T14: Servicio de códigos de barras (validación, verificador, aleatorio con reintento)
- T15: Endpoints POST /generate-barcode y GET /search-by-barcode/{codigo_barras}
"""

import pytest
from decimal import Decimal
from unittest.mock import patch

from backend.app.models import Article

# Intentar importar servicio de códigos de barras (fallará en TDD RED inicial)
try:
    from backend.app.services.barcodes import BarcodeService
except ImportError:
    BarcodeService = None

# EAN-13 válido conocido: 4006381333931
EAN_VALIDO = "4006381333931"
PREFIX_VALIDO = "400638133393"  # primeros 12 dígitos de EAN_VALIDO


class TestT14ServicioCodigosBarras:
    """T14 — Servicio de códigos de barras EAN-13 (RF-015)"""

    def test_01_validar_ean13_codigo_valido(self):
        """
        T14 | RF-015 | Hecho cuando:
        validar_ean13 retorna True para un EAN-13 válido de 13 dígitos.
        """
        assert BarcodeService is not None, "ServicioCodigosBarras no está implementado"

        assert BarcodeService.validar_ean13(EAN_VALIDO) is True

    def test_02_validar_ean13_casos_invalidos(self):
        """
        T14 | RF-015 | Hecho cuando:
        validar_ean13 retorna False para: longitud incorrecta, caracteres no
        numéricos y dígito verificador inválido.
        """
        assert BarcodeService is not None, "ServicioCodigosBarras no está implementado"

        # Longitud incorrecta (12 dígitos)
        assert BarcodeService.validar_ean13(EAN_VALIDO[:12]) is False
        # Longitud incorrecta (14 dígitos)
        assert BarcodeService.validar_ean13(EAN_VALIDO + "1") is False
        # Caracteres no numéricos
        assert BarcodeService.validar_ean13("400638133393A") is False
        # Dígito verificador incorrecto
        assert BarcodeService.validar_ean13("4006381333930") is False
        # String vacío
        assert BarcodeService.validar_ean13("") is False
        # No es string
        assert BarcodeService.validar_ean13(None) is False

    def test_03_validar_ean13_preserva_ceros_izquierda(self):
        """
        T14 | RF-015 | Hecho cuando:
        Se valida correctamente un EAN-13 que inicia con cero (string, no número).
        Prefix "000123456789": calcular verificador.
        0*1+0*3+0*1+1*3+2*1+3*3+4*1+5*3+6*1+7*3+8*1+9*3 = 0+0+0+3+2+9+4+15+6+21+8+27 = 95
        verificador = (10 - 5) % 10 = 5 -> "0001234567895"
        """
        assert BarcodeService is not None, "ServicioCodigosBarras no está implementado"

        assert BarcodeService.validar_ean13("0001234567895") is True
        assert BarcodeService.validar_ean13("0001234567890") is False

    def test_04_generar_verificador_ean13(self):
        """
        T14 | RF-015 | Hecho cuando:
        generar_verificador_ean13 calcula el dígito verificador correcto
        para un prefix de 12 dígitos y retorna el código completo.
        """
        assert BarcodeService is not None, "ServicioCodigosBarras no está implementado"

        resultado = BarcodeService.generar_verificador_ean13(PREFIX_VALIDO)
        assert resultado == EAN_VALIDO
        assert len(resultado) == 13

        resultado2 = BarcodeService.generar_verificador_ean13("000123456789")
        assert resultado2 == "0001234567895"

    def test_05_generar_verificador_prefix_invalido(self):
        """
        T14 | RF-015 | Hecho cuando:
        generar_verificador_ean13 lanza ValueError si el prefix no tiene
        exactamente 12 dígitos numéricos.
        """
        assert BarcodeService is not None, "ServicioCodigosBarras no está implementado"

        with pytest.raises(ValueError):
            BarcodeService.generar_verificador_ean13("123")  # muy corto

        with pytest.raises(ValueError):
            BarcodeService.generar_verificador_ean13(PREFIX_VALIDO + "1")  # 13 dígitos

        with pytest.raises(ValueError):
            BarcodeService.generar_verificador_ean13("40063813339a")  # no numérico

    def test_06_generacion_aleatoria_valida_y_unica(self, test_db):
        """
        T14 | RF-015 | Hecho cuando:
        La generación aleatoria produce EAN-13 válidos de 13 dígitos y
        distintos entre llamadas (sin colisión en BD vacía).
        """
        assert BarcodeService is not None, "ServicioCodigosBarras no está implementado"

        codigos = set()
        for _ in range(20):
            code = BarcodeService.generar_codigo_barras_aleatorio(test_db)
            assert len(code) == 13
            assert code.isdigit()
            assert BarcodeService.validar_ean13(code) is True
            codigos.add(code)

        assert len(codigos) == 20  # todos únicos

    def test_07_generacion_reintenta_ante_colision(self, test_db):
        """
        T14 | RF-015 | Hecho cuando:
        Si el código generado ya existe en la tabla, se reintenta con un nuevo
        prefix (no devuelve el código duplicado).
        """
        assert BarcodeService is not None, "ServicioCodigosBarras no está implementado"

        art = Article(
            code="ART-CB-001",
            name="Coca-Cola 600ml",
            barcode=EAN_VALIDO,
            cost=Decimal("12.50"),
            price=Decimal("18.00"),
            stock=Decimal("5.000"),
            minimum_stock=Decimal("0.000"),
            unit_of_measure="unidad",
            active=True
        )
        test_db.add(art)
        test_db.commit()

        # Forzar que el primer intento colisione con el código existente
        # y el segundo sea distinto.
        prefijos = iter([PREFIX_VALIDO, "123456789012"])
        with patch.object(
            BarcodeService,
            "_generar_prefix_aleatorio",
            side_effect=lambda: next(prefijos)
        ):
            resultado = BarcodeService.generar_codigo_barras_aleatorio(test_db)

        assert resultado != EAN_VALIDO
        assert resultado == "1234567890128"

    def test_08_generacion_error_422_si_agota_intentos(self, test_db):
        """
        T14 | RF-015 | Hecho cuando:
        Si tras el máximo de 10 intentos todos colisionan, lanza error 422.
        """
        assert BarcodeService is not None, "ServicioCodigosBarras no está implementado"
        from fastapi import HTTPException

        art = Article(
            code="ART-CB-002",
            name="Papas Fritas",
            barcode=EAN_VALIDO,
            cost=Decimal("12.00"),
            price=Decimal("18.00"),
            stock=Decimal("3.000"),
            minimum_stock=Decimal("0.000"),
            unit_of_measure="paquete",
            active=True
        )
        test_db.add(art)
        test_db.commit()

        # Todos los intentos generan el mismo prefix (colisión permanente)
        with patch.object(
            BarcodeService,
            "_generar_prefix_aleatorio",
            side_effect=lambda: PREFIX_VALIDO
        ):
            with pytest.raises(HTTPException) as exc_info:
                BarcodeService.generar_codigo_barras_aleatorio(test_db)

        assert exc_info.value.status_code == 422

    def test_09_buscar_por_barras_encontrado(self, test_db):
        """
        T14 | RF-015 | Hecho cuando:
        buscar_por_barras retorna el artículo cuyo codigo_barras coincide.
        """
        assert BarcodeService is not None, "ServicioCodigosBarras no está implementado"

        art = Article(
            code="ART-CB-003",
            name="Agua Mineral 1L",
            barcode=EAN_VALIDO,
            cost=Decimal("8.00"),
            price=Decimal("12.00"),
            stock=Decimal("10.000"),
            minimum_stock=Decimal("0.000"),
            unit_of_measure="unidad",
            active=True
        )
        test_db.add(art)
        test_db.commit()

        resultado = BarcodeService.buscar_por_barras(test_db, EAN_VALIDO)
        assert resultado.id == art.id
        assert resultado.code == "ART-CB-003"

    def test_10_buscar_por_barras_no_encontrado(self, test_db):
        """
        T14 | RF-015 | Hecho cuando:
        buscar_por_barras lanza 404 si ningún artículo tiene ese código.
        """
        assert BarcodeService is not None, "ServicioCodigosBarras no está implementado"
        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc_info:
            BarcodeService.buscar_por_barras(test_db, EAN_VALIDO)

        assert exc_info.value.status_code == 404

    def test_11_buscar_por_barras_ean_invalido_422(self, test_db):
        """
        T14 | RF-015 | Hecho cuando:
        buscar_por_barras lanza 422 si el código no es un EAN-13 válido.
        """
        assert BarcodeService is not None, "ServicioCodigosBarras no está implementado"
        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc_info:
            BarcodeService.buscar_por_barras(test_db, "4006381333930")

        assert exc_info.value.status_code == 422


@pytest.fixture
def auth_tokens_fase5(test_db):
    """Crea roles, usuario admin y usuario vendedor, y genera tokens de sesión."""
    from backend.app.models import User, Role
    from backend.app.services.auth import AuthService

    rol_admin = Role(nombre="admin", descripcion="Administrador")
    rol_vendedor = Role(nombre="vendedor", descripcion="Vendedor")
    test_db.add_all([rol_admin, rol_vendedor])
    test_db.flush()

    admin = User(
        correo="admin_cb@test.com",
        hash_clave=AuthService.hash_clave("admin123"),
        rol_id=rol_admin.id,
        activo=True
    )
    vendedor = User(
        correo="vendedor_cb@test.com",
        hash_clave=AuthService.hash_clave("vendedor123"),
        rol_id=rol_vendedor.id,
        activo=True
    )
    test_db.add_all([admin, vendedor])
    test_db.commit()

    token_admin = AuthService.generar_token(test_db, admin.id)
    token_vendedor = AuthService.generar_token(test_db, vendedor.id)

    return {
        "admin_token": token_admin,
        "vendedor_token": token_vendedor,
        "admin_id": admin.id,
        "vendedor_id": vendedor.id
    }


class TestT15EndpointsCodigosBarras:
    """T15 — Endpoints de códigos de barras (RF-015)"""

    def _crear_articulo(self, test_db):
        art = Article(
            code="ART-CB-EP1",
            name="Coca-Cola 600ml",
            barcode=EAN_VALIDO,
            cost=Decimal("12.50"),
            price=Decimal("18.00"),
            stock=Decimal("5.000"),
            minimum_stock=Decimal("0.000"),
            unit_of_measure="unidad",
            category="Bebidas",
            active=True
        )
        test_db.add(art)
        test_db.commit()
        return art

    def test_01_generar_codigo_barras_admin(self, test_db, client, auth_tokens_fase5):
        """
        T15 | RF-015 | Hecho cuando:
        POST /api/v1/articles/generate-barcode con admin retorna un
        EAN-13 válido de 13 dígitos.
        """
        headers = {"Authorization": f"Bearer {auth_tokens_fase5['admin_token']}"}

        res = client.post("/api/v1/articles/generate-barcode", headers=headers)

        assert res.status_code == 200
        data = res.json()
        assert "barcode" in data
        code = data["barcode"]
        assert len(code) == 13
        assert code.isdigit()
        assert BarcodeService.validar_ean13(code) is True

    def test_02_generar_codigo_barras_vendedor_403(self, test_db, client, auth_tokens_fase5):
        """
        T15 | RF-015 | Hecho cuando:
        POST /api/v1/articles/generate-barcode con vendedor retorna 403.
        """
        headers = {"Authorization": f"Bearer {auth_tokens_fase5['vendedor_token']}"}

        res = client.post("/api/v1/articles/generate-barcode", headers=headers)

        assert res.status_code == 403

    def test_03_generar_codigo_barras_sin_token_401(self, test_db, client, auth_tokens_fase5):
        """
        T15 | RF-015 | Hecho cuando:
        POST /api/v1/articles/generate-barcode sin token retorna 401.
        """
        res = client.post("/api/v1/articles/generate-barcode")

        assert res.status_code == 401

    def test_04_buscar_por_barras_encontrado(self, test_db, client, auth_tokens_fase5):
        """
        T15 | RF-015 | Hecho cuando:
        GET /api/v1/articles/search-by-barcode/{codigo_barras} retorna el
        artículo correspondiente (200).
        """
        art = self._crear_articulo(test_db)
        headers = {"Authorization": f"Bearer {auth_tokens_fase5['admin_token']}"}

        res = client.get(f"/api/v1/articles/search-by-barcode/{EAN_VALIDO}", headers=headers)

        assert res.status_code == 200
        data = res.json()
        assert data["id"] == art.id
        assert data["code"] == "ART-CB-EP1"
        assert data["barcode"] == EAN_VALIDO
        assert data["stock"] == "5.000"

    def test_05_buscar_por_barras_ean_invalido_422(self, test_db, client, auth_tokens_fase5):
        """
        T15 | RF-015 | Hecho cuando:
        GET /api/v1/articles/search-by-barcode/{codigo_barras} con código no
        EAN-13 válido retorna 422.
        """
        headers = {"Authorization": f"Bearer {auth_tokens_fase5['admin_token']}"}

        res = client.get("/api/v1/articles/search-by-barcode/4006381333930", headers=headers)

        assert res.status_code == 422

    def test_06_buscar_por_barras_no_encontrado_404(self, test_db, client, auth_tokens_fase5):
        """
        T15 | RF-015 | Hecho cuando:
        GET /api/v1/articles/search-by-barcode/{codigo_barras} con EAN-13
        válido inexistente retorna 404.
        """
        headers = {"Authorization": f"Bearer {auth_tokens_fase5['admin_token']}"}

        res = client.get("/api/v1/articles/search-by-barcode/0001234567895", headers=headers)

        assert res.status_code == 404

    def test_07_buscar_por_barras_accesible_por_vendedor(self, test_db, client, auth_tokens_fase5):
        """
        T15 | RF-015 | Hecho cuando:
        GET /api/v1/articles/search-by-barcode/{codigo_barras} es accesible
        por vendedor (200).
        """
        self._crear_articulo(test_db)
        headers = {"Authorization": f"Bearer {auth_tokens_fase5['vendedor_token']}"}

        res = client.get(f"/api/v1/articles/search-by-barcode/{EAN_VALIDO}", headers=headers)

        assert res.status_code == 200

    def test_08_buscar_por_barras_sin_token_401(self, test_db, client, auth_tokens_fase5):
        """
        T15 | RF-015 | Hecho cuando:
        GET /api/v1/articles/search-by-barcode/{codigo_barras} sin token
        retorna 401.
        """
        self._crear_articulo(test_db)

        res = client.get(f"/api/v1/articles/search-by-barcode/{EAN_VALIDO}")

        assert res.status_code == 401
