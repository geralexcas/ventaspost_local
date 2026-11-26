"""
Tests de API de la Spec 006, Fase 3: NIT y cuenta bancaria en /api/v1/proveedores.
T12 a T14. RF-062.
"""
import pytest


RUTA = "/api/v1/proveedores"


def _payload(nombre="Proveedor Fiscal", **extra):
    base = {"nombre": nombre, "contacto": "Ana", "telefono": "5551234",
            "email": "ana@prov.com", "direccion": "Calle 1", "condiciones_pago": "30 dias"}
    base.update(extra)
    return base


# ---------- T12: esquemas de petición y respuesta ----------

class TestT12Esquemas:
    def test_crear_con_nit_y_cuenta_devuelve_campos(self, client, headers_admin):
        r = client.post(RUTA, headers=headers_admin,
                        json=_payload(nit="12-345678-9", cuenta_bancaria="ES91 2100 0418 4502 0005 1332"))
        assert r.status_code == 201
        datos = r.json()
        assert datos["nit"] == "12-345678-9"
        assert datos["cuenta_bancaria"] == "ES9121000418450200051332"

    def test_respuesta_mantiene_campos_en_espanol(self, client, headers_admin):
        r = client.post(RUTA, headers=headers_admin, json=_payload())
        datos = r.json()
        for campo in ["nombre", "contacto", "telefono", "email", "direccion",
                      "condiciones_pago", "activo", "fecha_creacion", "nit", "cuenta_bancaria"]:
            assert campo in datos

    def test_nit_y_cuenta_son_opcionales(self, client, headers_admin):
        r = client.post(RUTA, headers=headers_admin, json=_payload(nombre="Sin fiscales"))
        assert r.status_code == 201
        assert r.json()["nit"] is None
        assert r.json()["cuenta_bancaria"] is None

    def test_get_devuelve_nit_y_cuenta(self, client, headers_admin):
        creado = client.post(RUTA, headers=headers_admin,
                             json=_payload(nit="11111111", cuenta_bancaria="12345678")).json()
        r = client.get(f"{RUTA}/{creado['id']}", headers=headers_admin)
        assert r.json()["nit"] == "11111111"
        assert r.json()["cuenta_bancaria"] == "12345678"

    def test_put_con_cadena_vacia_borra_nit(self, client, headers_admin):
        creado = client.post(RUTA, headers=headers_admin, json=_payload(nit="11111111")).json()
        r = client.put(f"{RUTA}/{creado['id']}", headers=headers_admin, json={"nit": ""})
        assert r.status_code == 200
        assert r.json()["nit"] is None

    def test_put_sin_campo_conserva_nit(self, client, headers_admin):
        creado = client.post(RUTA, headers=headers_admin, json=_payload(nit="11111111")).json()
        r = client.put(f"{RUTA}/{creado['id']}", headers=headers_admin, json={"contacto": "Otro"})
        assert r.json()["nit"] == "11111111"

    def test_listado_incluye_nit_y_cuenta(self, client, headers_admin):
        client.post(RUTA, headers=headers_admin, json=_payload(nit="22222222", cuenta_bancaria="12345678"))
        r = client.get(RUTA, headers=headers_admin)
        proveedor = r.json()["proveedores"][0]
        assert proveedor["nit"] == "22222222"
        assert proveedor["cuenta_bancaria"] == "12345678"


# ---------- T13: filtro nit ----------

class TestT13FiltroNit:
    def test_filtra_por_nit_exacto(self, client, headers_admin):
        client.post(RUTA, headers=headers_admin, json=_payload(nombre="A", nit="12-345678"))
        client.post(RUTA, headers=headers_admin, json=_payload(nombre="B", nit="99999999"))
        r = client.get(f"{RUTA}?nit=12345678", headers=headers_admin)
        nombres = [p["nombre"] for p in r.json()["proveedores"]]
        assert nombres == ["A"]

    def test_filtro_nit_no_devuelve_parciales(self, client, headers_admin):
        client.post(RUTA, headers=headers_admin, json=_payload(nombre="A", nit="12345678"))
        r = client.get(f"{RUTA}?nit=1234", headers=headers_admin)
        assert r.status_code == 200
        assert r.json()["proveedores"] == []

    def test_filtro_nombre_sigue_funcionando(self, client, headers_admin):
        client.post(RUTA, headers=headers_admin, json=_payload(nombre="Distribuidora Norte"))
        r = client.get(f"{RUTA}?nombre=norte", headers=headers_admin)
        assert len(r.json()["proveedores"]) == 1


# ---------- T14: orden y códigos de error ----------

class TestT14Errores:
    def test_nit_invalido_en_crear_es_422(self, client, headers_admin):
        r = client.post(RUTA, headers=headers_admin, json=_payload(nit="12 34"))
        assert r.status_code == 422

    def test_cuenta_invalida_en_crear_es_422(self, client, headers_admin):
        r = client.post(RUTA, headers=headers_admin, json=_payload(cuenta_bancaria="12#34567"))
        assert r.status_code == 422

    def test_nit_duplicado_es_409(self, client, headers_admin):
        client.post(RUTA, headers=headers_admin, json=_payload(nombre="A", nit="12345678"))
        r = client.post(RUTA, headers=headers_admin, json=_payload(nombre="B", nit="12-345-678"))
        assert r.status_code == 409

    def test_formato_invalido_gana_sobre_duplicado(self, client, headers_admin):
        """Orden RF-062: formato (422) se valida antes que unicidad (409)."""
        client.post(RUTA, headers=headers_admin, json=_payload(nombre="A", nit="12345678"))
        r = client.post(RUTA, headers=headers_admin, json=_payload(nombre="B", nit="1234"))
        assert r.status_code == 422

    def test_proveedor_inexistente_es_404(self, client, headers_admin):
        r = client.put(f"{RUTA}/999999", headers=headers_admin, json={"nit": "12345678"})
        assert r.status_code == 404

    def test_vendedor_recibe_403_en_listado(self, client, headers_vendedor):
        assert client.get(RUTA, headers=headers_vendedor).status_code == 403

    def test_vendedor_recibe_403_al_crear(self, client, headers_vendedor):
        assert client.post(RUTA, headers=headers_vendedor, json=_payload()).status_code == 403
