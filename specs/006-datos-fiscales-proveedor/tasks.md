# Tareas - Spec 006: Datos fiscales y bancarios del proveedor

**Spec**: [spec006.md](./spec006.md) · **Plan**: [plan.md](./plan.md) · **Versión**: 1.1

Leyenda: `[x]` completada · `[ ]` pendiente.

---

## Fase 1: Migración y respaldo
- [x] **T1** Crear helper de respaldo que copia la base a `ventaspos.db.bak-<fecha>` y aborta si falla. — RF-060
- [x] **T2** Crear `007_rename_proveedores_to_suppliers.py` con renombrado de tabla, eliminación de índices antiguos y creación de índices nuevos (idempotente). — RF-060
- [x] **T3** Agregar a la migración las columnas `nit`, `nit_normalizado` y `cuenta_bancaria`, y el índice único parcial `idx_suppliers_nit`. — RF-061, RF-064
- [x] **T4** Implementar `down()` que revierte el renombrado y los índices (ver R-2 del plan). — RF-060
- [x] **T5** Registrar la migración en `backend/app/migrations/__init__.py` y ejecutar el respaldo antes de aplicarla. — RF-060

> Nota: T6 (modelo `suppliers`) se adelantó junto con T5 por decisión del usuario, porque T5 no cierra con la suite en verde sin ella. Ver Fase 2, T6.

## Fase 2: Modelo y servicio
- [x] **T6** Cambiar `__tablename__` a `suppliers` y añadir `nit`, `nit_normalizado`, `cuenta_bancaria` al modelo; columnas existentes sin cambio. — RF-060, RF-061 *(adelantada con T5)*
- [x] **T7** Implementar normalización y validación de `nit` (espacios, solo dígitos y guion, 5 a 20 dígitos). — RF-061 *(tests: `backend/tests/unit/test_servicio_proveedores_fiscal.py::TestT7Nit`)*
- [x] **T8** Implementar normalización y validación de `cuenta_bancaria` (quitar espacios y guiones, alfanumérico, 8 a 34, mayúsculas). — RF-061 *(tests: `TestT8CuentaBancaria`)*
- [x] **T9** Unicidad de `nit` por `nit_normalizado` en el servicio y captura de `IntegrityError` → 409. — RF-061, RF-064 *(tests: `TestT9UnicidadNit`)*
- [x] **T10** PUT: cadena vacía borra el valor; campo omitido conserva el valor. — RF-062 *(tests: `TestT10Actualizacion`)*
- [x] **T11** Filtro `nit` exacto sobre la forma normalizada; `nombre` sigue parcial. — RF-062 *(tests: `TestT11Filtros`)*

## Fase 3: API
- [x] **T12** Añadir `nit` y `cuenta_bancaria` a los esquemas de petición y respuesta, manteniendo campos en español. — RF-062 *(tests: `backend/tests/test_api_proveedores_fiscal.py::TestT12Esquemas`)*
- [x] **T13** Añadir parámetro de filtro `nit` al listado. — RF-062 *(tests: `TestT13FiltroNit`)*
- [x] **T14** Verificar que los errores siguen el orden: formato 422, luego unicidad 409, luego 404 y 403. — RF-062 *(tests: `TestT14Errores`)*

## Fase 4: Tests backend
- [x] **T15** Test migración: base con datos conserva filas y valores, sin renombrar columnas. — RF-060 *(tests: `test_migracion_007_suppliers.py::TestT2Renombrado`, `TestT4Reversion`)*
- [x] **T16** Test migración: idempotencia. — RF-060 *(tests: `test_es_idempotente`)*
- [x] **T17** Test migración: `down()` revierte el renombrado. — RF-060 *(tests: `TestT4Reversion`)*
- [x] **T18** Test respaldo: se crea el `.bak`; si la copia falla, la migración no se aplica. — RF-060 *(tests: `TestT1Respaldo`, `test_fase4_proveedores_fiscal.py::TestT18MigracionConSuppliersExistente`)*
- [x] **T19** Test `nit`: formato válido/inválido (422), espacios internos (422), normalización, cadena vacía a `NULL`. — RF-061 *(tests: `TestT7Nit`)*
- [x] **T20** Test `nit` duplicado: 409, incluido el caso de formato distinto con mismos dígitos (`12-345` vs `12345`). — RF-061 *(tests: `TestT9UnicidadNit`)*
- [x] **T21** Test `cuenta_bancaria`: IBAN con letras aceptado, caracteres inválidos (422), longitud 7 y 35 (422), guardado en mayúsculas. — RF-061 *(tests: `TestT8CuentaBancaria`)*
- [x] **T22** Test PUT con cadena vacía borra; PUT sin campo conserva. — RF-062 *(tests: `TestT10Actualizacion`)*
- [x] **T23** Test filtros: `nit` exacto, `nombre` parcial. — RF-062 *(tests: `TestT11Filtros`, `test_api_proveedores_fiscal.py::TestT13FiltroNit`)*
- [x] **T24** Test permisos: vendedor recibe 403 en todos los endpoints de proveedores. — RF-062 *(tests: `test_fase4_proveedores_fiscal.py::TestT24PermisosCompletos`)*
- [x] **T25** Test concurrencia simulada: `IntegrityError` del índice se convierte en 409 aunque la validación previa se salte. — RF-064 *(tests: `TestT9UnicidadNit::test_conflicto_de_base_de_datos_se_devuelve_como_409`)*
- [x] **T26** Actualizar `backend/tests/test_proveedores.py` a los nuevos campos. — RF-062 *(sin cambios necesarios: ese archivo ya usa los nombres en español vigentes; verificado)*

## Fase 5: Frontend
- [x] **T27** Añadir campos `nit` y `cuenta_bancaria` al formulario y a la tabla de `frontend/views/proveedores.py`. — RF-063 *(tests: `frontend/tests/test_fase6_proveedor_fiscal_ui.py::TestT27CamposEnFormulario`)*
- [x] **T28** Actualizar `frontend/services/api_client.py` (crear, actualizar y filtro `nit`). — RF-063 *(tests: `TestT28ApiClienteNitCuenta`)*
- [x] **T29** Tests de UI en `frontend/tests/` para envío y visualización de los campos nuevos. — RF-063 *(tests: `TestT29VisualizacionYEnvio`)*

## Fase 6: Cierre
- [x] **T30** Buscar referencias a `proveedores` como nombre de tabla en código y migraciones posteriores, y corregirlas. — R-1 *(revisado: no quedan referencias activas. Las restantes son historia de migraciones 005 y 007 o rutas HTTP, que se mantienen.)*
- [x] **T31** Ejecutar `pytest -q` completo y confirmar que pasa. *(459 pruebas en verde, más 4 de respaldo en arranque)*
- [x] **T32** Marcar criterios en `spec006.md` y actualizar `specs/ACTIVE.md`.

> Nota de cierre: durante la verificación se detectó que el respaldo `.bak-<fecha>` existía como helper pero no se usaba en el arranque. Se conectó en `inicializar_bd` mediante `aplicar_migraciones_con_respaldo` (tests en `backend/tests/test_fase6_respaldo_arranque.py`). Además se corrigió un error de flet (`ft.EDIT` → `ft.Icons.EDIT`) en la vista de proveedores.
