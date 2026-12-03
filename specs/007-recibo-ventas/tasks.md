# Tareas - Spec 007: Recibo de ventas, cobros y saldos de clientes

**Spec**: [spec007.md](./spec007.md) · **Plan**: [plan.md](./plan.md) · **Versión**: 1.2

Leyenda: `[x]` completada · `[ ]` pendiente.

Requisito previo: enmienda al punto 12 de la constitución (2026-11-25), ya registrada.

---

## Fase 1: Esquema
- [x] **T1** Tests de migración 009: tablas nuevas (incluidas `customer_refunds` y `cash_movements`), columnas `taxable`, `saldo_pendiente`, `descuento`, y `limite_credito` en `Numeric`. — RF-071, RF-072, RF-074, RF-077
- [x] **T2** Crear `009_sales_receipts.py` con creación de tablas, columnas nuevas y conversión de `limite_credito`; idempotente. — RF-070, RF-071, RF-072, RF-075, RF-077
- [x] **T3** Implementar `down()` que revierte la migración sin perder datos de artículos ni clientes. — RF-075
- [x] **T4** Modelos `CompanySetting`, `SalesReceipt`, `SalesReceiptLine`, `SalesReceiptPayment`, `CustomerPayment` (sin `receipt_id`), `PaymentApplication`, `CustomerRefund` y `CashMovement`; campos nuevos en `Article` y `Cliente`. — RF-071, RF-072, RF-075, RF-077
- [x] **T5** Restricción `saldo_pendiente >= 0` a nivel de modelo y de servicio. — invariante, D-12
- [x] **T6** Registrar migración y modelos en `migrations/__init__.py` y `models/__init__.py`. — RF-070

## Fase 2: Configuración de IVA
- [x] **T7** Tests: la tasa por defecto es 0.19; solo admin la modifica; rango 0 a 1; vendedor recibe 403. — RF-070, RF-078
- [x] **T8** Implementar `services/tax.py` con lectura y cambio de la tasa. — RF-070
- [x] **T9** Rutas `GET` y `PUT /api/v1/settings/tax-rate` con permiso de admin. — RF-070, RF-078
- [x] **T10** Test: cambiar la tasa no altera líneas de recibos ya emitidos. — RF-070

## Fase 3: Recibo
- [x] **T11** Tests de cálculo: IVA sobre el subtotal gravado descontado, con un único redondeo; exento sin IVA; `Decimal`. — RF-072
- [x] **T12** Tests de descuento: reparto proporcional entre gravadas y exentas; la suma de partes es exactamente el descuento (céntimos a la última línea); descuento mayor que el subtotal → 422. — RF-072, D-10
- [x] **T13** Implementar cálculo de totales (bruto, descuento, base gravada, exento, IVA, total) en `services/sales.py`. — RF-072
- [x] **T14** Tests de validación: recibo sin cliente → 422; cliente inexistente → 422; recibo sin líneas → 422; cantidad cero o negativa → 422; fracciones solo en no rastreables; cantidad no entera en rastreable → 422. — RF-072
- [x] **T15** Implementar validaciones de cabecera y líneas en `services/sales.py`. — RF-072
- [x] **T16** Tests de numeración: correlativa sin huecos; un recibo anulado conserva su número; un fallo no consume número. — RF-072, D-9
- [x] **T17** Implementar numeración correlativa dentro de la transacción (contador en `company_settings`). — RF-072, R-3
- [x] **T18** Tests de búsqueda: EAN-13 y código/nombre; artículo inactivo no se añade a recibos nuevos (422). — RF-073
- [x] **T19** Implementar búsqueda reutilizando `BarcodeService`. — RF-073

## Fase 4: Cobros y saldo
- [x] **T20** Tests de cobros: cobro cero → 422; efectivo + plástico no supera el total; el crédito es el resto; recibo 100 % a crédito. — RF-074
- [x] **T21** Implementar validación de cobros en `services/sales.py`. — RF-074
- [x] **T22** Tests de límite de crédito: `limite_credito = 0` → crédito 422; crédito que supera el saldo disponible → 422. — RF-074, D-11
- [x] **T23** Implementar `services/customer_balance.py` con validación de límite y actualización de `saldo_pendiente`. — RF-074, R-5
- [x] **T24** Tests de abonos: reduce el saldo global; abono cero → 422; abono mayor al saldo → 422; el abono no modifica recibos ni inventario. — RF-075
- [x] **T24b** Tests de FIFO: un abono se reparte entre recibos por antigüedad; ningún recibo recibe más de su pendiente; cada reparto queda en `payment_applications`. — RF-075, R-8
- [x] **T25** Implementar abonos con reparto FIFO (R-8) y consulta de saldo (`POST /clientes/{id}/abonos`, `GET /clientes/{id}/saldo`). Permiso admin y vendedor. — RF-075, RF-078

## Fase 5: Inventario y seriales
- [x] **T26** Tests: emitir recibo genera movimientos `salida`; seriales de rastreables pasan a `sold`. — RF-076
- [x] **T27** Test: seriales enviados distintos de la cantidad → 422; serial no `in_stock` → 409. — RF-076, RF-072
- [x] **T28** Test: stock insuficiente → 409 sin recibo, sin movimientos y sin seriales modificados. — RF-076
- [x] **T29** Test de concurrencia: dos ventas por la última unidad; una confirma y la otra recibe 409. — RF-076
- [x] **T30** Implementar descuento de stock vía `InventoryService` con `UPDATE ... WHERE stock >= :cantidad` (sin `FOR UPDATE`), y marcado de seriales. — RF-076
- [x] **T31** Test de rollback: un fallo a mitad de la emisión no deja recibo, cobros, movimientos, seriales ni número consumido. — RF-076

## Fase 6: Anulación y caja mínima
- [x] **T32** Tests: anular repone stock (`entrada`) con la cantidad de cada línea; devuelve seriales a `in_stock`; reduce el saldo; no se puede anular dos veces (409). — RF-077
- [x] **T33** Tests de devolución: al anular, lo abonado al recibo (`payment_applications`) se devuelve en efectivo vía `customer_refunds` y `cash_movements`; el saldo baja solo en `credito − abonado`; todo en la misma transacción. — RF-077, D-12, D-13, D-14
- [x] **T34** Test: anular nunca deja saldo negativo; suma de `payment_applications` de un recibo nunca supera su crédito (invariantes). — D-12
- [x] **T35** Test: admin y vendedor pueden anular; un recibo anulado no se vuelve a anular. — RF-077, RF-078
- [x] **T36** Implementar `services/cash.py` (registro mínimo de `cash_movements`) y la devolución de lo abonado en la anulación (`customer_balance.py`). — RF-077
- [x] **T37** Implementar `POST /api/v1/sales/{id}/cancel` con la reversión completa. — RF-077
- [x] **T38** Test de conciliación: `saldo_pendiente` = créditos emitidos − abonos + ajustes de anulación, acotado a cero. — R-5
- [x] **T39** Tests: un artículo con líneas en recibos emitidos no puede eliminarse ni inactivarse (409), pero sí editarse (enmienda a spec 002); un cliente con recibos o saldo no puede eliminarse, solo inactivarse (409). — RF-073
- [x] **T40** Test: cambiar `taxable` no altera recibos emitidos ni sus anulaciones. — RF-071
- [x] **T40b** Implementar la regla de inactivación/eliminación de artículos y clientes en `services/articles.py` y `services/clientes.py` (enmienda a la spec 002 y regla de clientes). — RF-073

## Fase 7: API y permisos
- [x] **T41** Esquemas de petición y respuesta en `schemas/sales.py`; importes como cadenas decimales. — RF-072
- [x] **T42** Rutas `POST` y `GET /api/v1/sales`, `GET /api/v1/sales/{id}`, con filtros por fecha, cliente y estado. — RF-072, RF-079
- [x] **T43** Test de permisos y errores: orden 422, 403, 404, 409. — RF-078
- [x] **T44** Permiso de `taxable` para admin y vendedor; alta de artículos y gestión de proveedores solo admin (403 para vendedor). — RF-071, RF-078

## Fase 8: Frontend
- [x] **T45** Tests de UI: pantalla de venta envía datos y muestra el total que devuelve el backend, sin calcular; campo de descuento del recibo. — RF-079
- [x] **T46** Implementar `frontend/views/sales.py` (búsqueda, cliente, descuento, cobros). — RF-079
- [x] **T47** Implementar `frontend/views/receipts.py` (listado, filtros, anulación). — RF-079
- [x] **T48** Implementar `frontend/views/customer_balance.py` (abonos y saldo). — RF-079
- [x] **T49** Métodos en `ApiClient`, botones en el menú y rutas en `frontend/main.py`. — RF-079

## Fase 9: Cierre
- [x] **T50** Ejecutar `pytest -q` completo (backend y `frontend/tests`) y confirmar que pasa.
- [x] **T51** Marcar criterios de aceptación en `spec007.md` y actualizar `specs/ACTIVE.md`.
