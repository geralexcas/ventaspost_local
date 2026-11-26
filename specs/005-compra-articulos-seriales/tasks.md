# Tareas - Spec 005: Alta de artículo con compra y números de serie

**Spec**: [spec005.md](./spec005.md) · **Plan**: [plan.md](./plan.md)

Leyenda: ✅ completada · ⬜ pendiente.

---

## FASE 1: Modelos y migración
- ✅ **T1** Crear migración `008_article_purchase_and_serials.py` (columnas `supplier_id`, `serial_tracked`; tabla `serial_numbers`; índice único parcial). — RF-020, RF-021 *(tests: `backend/tests/test_fase1_compra_seriales.py::TestT1*`)*
- ✅ **T2** Crear modelo `SerialNumber` en `backend/app/models/serial_number.py` y registrarlo en `models/__init__.py`. — RF-021 *(tests: `TestT2ModeloSerialNumber`)*
- ✅ **T3** Añadir `supplier_id` y `serial_tracked` al modelo `Article`, con relación a `Proveedor` (tabla `suppliers`). — RF-020 *(tests: `TestT3ArticleConCompra`)*
- ✅ **T4** Ejecutar migraciones y verificar en SQLite. — RF-020, RF-021 *(tests: `TestT4VerificacionSQLite`)*

> Nota de implementación: el plan dice `Supplier`; la clase existente es `Proveedor` (tabla `suppliers`), y se mantiene. Las pruebas de `down()` y de datos previos están en el mismo archivo de tests.

## FASE 2: Servicios
- ✅ **T5** Implementar `serial_numbers.py`: normalizar, validar duplicados (petición y base), alta por lote. — RF-021 *(tests: `backend/tests/unit/test_fase2_servicios_compra_seriales.py::TestT5*`)*
- ✅ **T6** Implementar retiro de serial `in_stock` con movimiento `ajuste` y reducción de stock. — RF-021 *(tests: `TestT6RetiroSerial`)*
- ✅ **T7** Extender `ArticleService` con `crear_articulo_con_compra` para aplicar la compra y registrar seriales, en una sola transacción. — RF-020, RF-022 *(tests: `TestT7AltaConCompra`, `TestT7Transaccion`)*
- ✅ **T8** Validar `supplier_id` existente (422) y `purchase_quantity` entera cuando hay rastreo. — RF-020, RF-021 *(tests: `TestT8ValidacionesAlta`)*

> Notas de implementación:
> - `InventoryService.ajustar_inventario` hace commit por sí mismo, así que la fórmula de promedio ponderado se extrajo a `calcular_costo_promedio` (`services/inventory.py`). Así el alta con compra y el ajuste usan la misma fórmula sin duplicarla (RF-022) y el endpoint existente no cambia de comportamiento.
> - `ArticleService.crear_articulo` ahora delega en `_agregar_articulo` (sin commit). El alta con compra confirma una sola vez.
> - Los seriales en la petición duplicados devuelven 422; un serial ya `in_stock` en otro registro devuelve 409.

## FASE 3: API
- ✅ **T9** Extender esquemas `ArticleCreate` con los campos nuevos. — RF-020 *(tests: `backend/tests/test_fase3_compra_seriales_api.py::TestT9AltaConCompraApi`)*
- ✅ **T10** Crear router `backend/app/routes/serial_numbers.py` con `GET`, `POST` y `DELETE`. — RF-021 *(tests: `TestT10EndpointsSeriales`)*
- ✅ **T11** Registrar el router en `main.py`. — RF-021 *(tests: `TestT11RouterRegistrado`)*

> Notas de implementación:
> - `POST /articles` ahora llama a `crear_articulo_con_compra`, así que la compra, el proveedor y los seriales se aplican en la misma transacción.
> - Al revisar la API apareció un hueco real del servicio: un artículo rastreable con compra y sin seriales se aceptaba en silencio. Se corrigió: ahora devuelve 422.
> - `POST /articles/{id}/serials` exige que el artículo tenga `serial_tracked = true` (422 si no) y registra una entrada por la cantidad añadida.

## FASE 4: Tests backend
- ✅ **T12** Test: alta con compra genera movimiento `entrada` y costo promedio correcto. — RF-020, RF-022 *(tests: `backend/tests/test_fase4_compra_seriales_backend.py::TestT12CostoPromedio`)*
- ✅ **T13** Test: alta sin compra equivale al comportamiento de la spec 002. — RF-020 *(tests: `TestT13SinCompra`)*
- ✅ **T14** Test: `supplier_id` inexistente → 422; proveedor válido → 201. — RF-020 *(tests: `TestT14Proveedor`)*
- ✅ **T15** Test: rastreo exige un serial por unidad; faltantes o sobrantes → 422. — RF-021 *(tests: `TestT15UnSerialPorUnidad`)*
- ✅ **T16** Test: seriales duplicados en la petición y en la base → 409/422. — RF-021 *(tests: `TestT16Duplicados`)*
- ✅ **T17** Test: retiro de serial `in_stock` genera `ajuste`; `sold`/`removed` → 409. — RF-021 *(tests: `TestT17Retiro`)*
- ✅ **T18** Test: rollback. Un fallo en seriales no deja artículo ni movimiento. — RF-020 *(tests: `TestT18Rollback`)*
- ✅ **T19** Test: permisos (vendedor no puede dar de alta ni retirar seriales). — RF-021 *(tests: `TestT19Permisos`)*

> Notas de verificación: se comprobó que los tests de promedio ponderado y de rollback fallan cuando se rompe la fórmula o se sustituye el rollback por un commit; no son tests vacíos.

## FASE 5: Frontend
- ✅ **T20** Formulario de alta: cantidad, costo, dropdown de proveedor, checkbox de serie y campo multilínea de seriales. — RF-020 *(tests: `frontend/tests/test_fase5_compra_seriales_ui.py::TestT20FormularioAlta`)*
- ✅ **T21** Métodos en `ApiClient` para los campos nuevos y endpoints de seriales. — RF-021 *(tests: `TestT21ApiClienteCompraSeriales`)*
- ✅ **T22** Tests de UI con `pytest -q frontend/tests`. — Constitución 7 *(tests: `TestT22EnvioYValidacionUI`, `TestParseoDeSeriales`)*

## FASE 6: Cierre
- ✅ **T23** Ejecutar `pytest -q` completo y confirmar que pasa.
- ✅ **T24** Marcar criterios de aceptación en `spec005.md` y actualizar `specs/ACTIVE.md`.
