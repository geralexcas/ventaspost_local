# Spec 007: Recibo de ventas, cobros y saldos de clientes

**Versión**: 1.2

## Descripción
Permite emitir recibos de venta con artículos, aplicar un descuento por recibo, cobrar en efectivo, plástico o crédito, y llevar el saldo pendiente de cada cliente con sus abonos posteriores. Descuenta el inventario por el servicio de inventario y, para artículos rastreables, retira los seriales vendidos. Un recibo puede anularse con reversión de stock y de saldo. Los abonos se aplican a los recibos por orden de antigüedad (FIFO); al anular, lo abonado a ese recibo se devuelve en efectivo y se registra en caja.

Dependencias:
- Spec 002 - Gestión de Artículos e Inventario (completada): `InventoryService` y movimiento `salida`.
- Spec 003 - Proveedores y Clientes (completada): tabla `clientes` con `limite_credito`.
- Spec 005 - Compra de artículos y números de serie (completada): estado `sold` de `serial_numbers`, reservado para esta spec.
- Spec 006 - Datos fiscales (completada): sin dependencia directa.
- Constitución, puntos 3 (CSV), 4 (spec antes que código), 5 (lógica en servicios), 7 (tests), 8 (montos con `Decimal`), 11 (IVA configurable) y 12 (roles, con enmienda del 2026-11-25).

Estado: **completada** (2026-11-28, 751 pruebas en verde; ver `specs/ACTIVE.md`). Requiere la enmienda al punto 12 de la constitución (2026-11-25), ya registrada.

Fuera de alcance: caja mínima (módulo de caja, cierre y arqueo). Ver "Pendientes fuera de esta spec".

---

## Decisiones de diseño

| # | Decisión | Motivo |
|---|----------|--------|
| D-1 | El IVA es **por artículo**: cada artículo es gravado (`taxable = true`) o exento. | Hay artículos exentos (respuesta del usuario). |
| D-2 | La tasa de IVA (19 %) vive en `company_settings`, editable solo por admin. | Constitución 11: tasa configurable, no fija en código. |
| D-3 | El **cliente es obligatorio** en todo recibo. | Respuesta del usuario. Permite saldos y trazabilidad. |
| D-4 | Las ventas a crédito suman al **saldo global** del cliente. Los abonos lo reducen y se aplican a recibos por **FIFO** (`payment_applications`). | Respuesta del usuario: saldo global; FIFO para trazabilidad por recibo (v1.2). |
| D-5 | El **stock se descuenta por `InventoryService`** (movimiento `salida`), nunca tocando `stock` directamente. | Historial de movimientos completo. |
| D-6 | Los artículos rastreables se venden por **serial**: el serial pasa a `sold`. | Respuesta del usuario. Estado reservado en la spec 005. |
| D-7 | **Admin y vendedor** pueden anular recibos. | Respuesta del usuario. |
| D-8 | Todos los importes se calculan en backend con `Decimal` y se redondean a 2 decimales. | Constitución 8. |
| D-9 | **Numeración correlativa sin huecos.** Los recibos anulados conservan su número; nunca se reutiliza. | Respuesta del usuario (corrige la v1.0). |
| D-10 | **Descuento por recibo** (no por línea). Se reparte entre líneas gravadas y exentas de forma **proporcional** a su importe. | Respuesta del usuario. |
| D-11 | `limite_credito = 0` significa **sin crédito**: el cliente no puede comprar a crédito. | Respuesta del usuario. |
| D-12 | El **saldo nunca es negativo**. Al anular, lo abonado al recibo se **devuelve en efectivo** y el saldo baja solo en lo que seguía pendiente de ese recibo. | Respuesta del usuario (opción a, v1.2). |
| D-13 | Las devoluciones en efectivo viven en una tabla propia, `customer_refunds`, separada de los abonos. | Respuesta del usuario. |
| D-14 | Caja mínima: la devolución en efectivo genera un movimiento de caja (`cash_movements`) dentro de esta spec. El módulo de caja completo queda pendiente. | Respuesta del usuario. |

---

## Requisitos Funcionales

### RF-070: Configuración de IVA
- Tabla `company_settings` con clave `tasa_iva` (valor por defecto `0.19`).
- Solo el **admin** puede cambiar la tasa, en un rango entre `0` y `1`.
- Un cambio de tasa **no altera recibos ya emitidos**: cada línea guarda la tasa aplicada en su momento.
- Constitución 11: los recibos no son documentos fiscales; la tasa es configurable.

### RF-071: Impuesto por artículo
- El modelo `Article` añade el campo `taxable` (booleano, por defecto `true`).
- `taxable = false` marca el artículo como **exento**.
- Cambiar `taxable` es un permiso de **admin y vendedor** (enmienda 2026-11-25). Alta de artículos sigue siendo solo admin.
- Cada línea de recibo guarda una copia de `taxable` y de la tasa en el momento de la venta. Cambiar `taxable` después no altera recibos emitidos ni sus anulaciones.

### RF-072: Recibo de venta
- Un recibo pertenece a **un cliente** (obligatorio, D-3), lo emite un usuario vendedor y tiene **al menos una línea**. Un recibo sin líneas devuelve 422.
- Cada línea contiene: artículo, cantidad, precio unitario tomado del artículo en el momento de la venta, `taxable` y tasa vigentes, importe bruto de la línea, parte del descuento y total de la línea.
- **Cantidades**: deben ser mayores que cero. Para artículos no rastreables se admiten hasta tres decimales (coherente con `stock Numeric(15,3)`). Cantidad cero o negativa devuelve 422.
- Para artículos con `serial_tracked = true`, la cantidad debe ser entera y coincidir con el número de seriales enviados (un serial por unidad, RF-021 de la spec 005).
- **Descuento** (D-10): campo `descuento` en el recibo, importe en `Decimal`, mayor o igual a cero y no superior al subtotal bruto. Se reparte entre líneas gravadas y exentas de forma proporcional a su importe bruto. Cada línea guarda su parte.
- **Cálculo** (backend, `Decimal`):
  - `subtotal_bruto` = suma de importes brutos de líneas.
  - `descuento` = importe del descuento del recibo.
  - `base_gravada` = suma de importes de líneas gravadas, **después** de descontar su parte proporcional.
  - `subtotal_exento` = suma de importes de líneas exentas, **después** de descontar su parte proporcional.
  - `iva` = `base_gravada × tasa`, **un único redondeo a 2 decimales sobre el subtotal gravado** (D-8). No se redondea por línea.
  - `total` = `base_gravada + subtotal_exento + iva`.
- **Reparto proporcional y redondeo de la parte del descuento**: el reparto por línea se redondea a 2 decimales; la diferencia de céntimos se asigna a la **última línea por `id`** (orden de inserción), para que la suma de partes sea exactamente `descuento`.
- **Numeración** (D-9): cada recibo recibe un número correlativo sin huecos (`R-000001`, …). El número se asigna dentro de la transacción de creación y **no se libera al anular**.
- Estado del recibo: `emitido` o `anulado`.

### RF-073: Búsqueda de artículos en el recibo
- Un artículo se añade por **código de barras EAN-13** (reutiliza `BarcodeService`) o por código/nombre.
- Un artículo **inactivo no puede añadirse a un recibo nuevo** (422). Esta restricción no aplica a la anulación de recibos ya emitidos, que siempre repone stock.
- **Artículos con ventas** (enmienda a la spec 002, v1.2): un artículo con líneas en recibos `emitido` no puede eliminarse ni inactivarse (409). Sí puede editarse. Esta regla se añade a `services/articles.py` y modifica el comportamiento de inactivar de la spec 002.
- **Clientes con ventas o saldo** (v1.2): un cliente con recibos `emitido` o con `saldo_pendiente > 0` no puede eliminarse (409); solo puede inactivarse. Un cliente sin recibos ni saldo puede eliminarse.

### RF-074: Cobros y límite de crédito
- Cada recibo se paga con uno o varios **cobros** de tipo `efectivo`, `plastico` o `credito`.
- **Reglas de cobro**:
  - Los importes de cobro deben ser mayores que cero. Un cobro de cero se rechaza (422).
  - La suma de cobros `efectivo` + `plastico` no puede superar el total del recibo.
  - El cobro `credito` = total − (efectivo + plastico). Un recibo sin cobros inmediatos queda **100 % a crédito**.
  - Un recibo con crédito requiere que el cliente tenga `limite_credito > 0` (D-11). Si `limite_credito = 0`, el crédito se rechaza con 422.
  - El crédito del recibo no puede superar el **saldo disponible**: `limite_credito − saldo_pendiente_actual`. Si lo supera, 422.
- Un recibo con crédito suma ese importe al `saldo_pendiente` del cliente.
- Un cobro de tipo `efectivo` o `plastico` queda registrado en el recibo y **no** genera saldo.

### RF-075: Abonos y saldo de cliente
- Un **abono** reduce el `saldo_pendiente` **global** del cliente (D-4). Tiene importe mayor que cero, forma de pago (`efectivo` o `plastico`), fecha y usuario. No se asigna a un recibo concreto.
- El abono no puede superar el saldo pendiente del cliente (422).
- **Aplicación FIFO**: el abono se reparte entre los recibos `emitido` del cliente con crédito pendiente, en orden de emisión (el más antiguo primero). Cada reparto se guarda en `payment_applications` (abono, recibo, importe). Ningún recibo recibe más de su crédito pendiente.
- Consulta de **saldo** por cliente: saldo pendiente actual y listado de recibos emitidos con importe a crédito.
- Un abono **no modifica** recibos emitidos ni el inventario.
- Permisos: **admin y vendedor** (enmienda 2026-11-25).

### RF-076: Descuento de inventario
- Al emitir el recibo, cada línea genera un movimiento de tipo `salida` vía `InventoryService` (D-5).
- Para artículos rastreables, los seriales vendidos pasan de `in_stock` a `sold` (D-6). Un serial no `in_stock` rechaza la línea con 409.
- **Stock insuficiente**: si una línea supera el stock disponible, el recibo se rechaza con 409 y no queda nada a medias.
- **Concurrencia**: el descuento de stock es un `UPDATE articles SET stock = stock − :cantidad WHERE id = :id AND stock >= :cantidad`. Si no afecta a ninguna fila, es stock insuficiente y el recibo se rechaza con 409. SQLite serializa las escrituras, así que no se usa `SELECT ... FOR UPDATE`. Si dos ventas compiten por la última unidad, la primera en confirmar gana y la segunda recibe 409.
- Todo el proceso (recibo, líneas, cobros, saldo, movimientos, seriales y numeración) ocurre **en una sola transacción**. Un fallo deshace todo, incluido el número de recibo, que no se consume.

### RF-077: Anulación
- **Admin y vendedor** pueden anular un recibo `emitido` (D-7).
- Anular:
  - Cambia el estado a `anulado`. El recibo no se borra y **conserva su número** (D-9).
  - Repone el stock con movimientos de tipo `entrada` vía `InventoryService`, usando la cantidad de cada línea.
  - Devuelve los seriales vendidos de `sold` a `in_stock`.
- **Devolución en efectivo de lo abonado** (D-12, v1.2):
  - `abonado_al_recibo` = suma de `payment_applications` del recibo.
  - `pendiente_del_recibo` = crédito del recibo − `abonado_al_recibo`.
  - Si `abonado_al_recibo > 0`, se devuelve ese importe en efectivo: un registro en `customer_refunds` y un movimiento de caja de tipo `salida` en `cash_movements` (D-13, D-14), en la misma transacción.
  - El saldo del cliente baja en `pendiente_del_recibo` (lo que aún se debía de ese recibo). Nunca baja por debajo de cero.
  - Así, el saldo no queda negativo: lo devuelto es dinero ya cobrado, y el saldo solo baja en lo que seguía pendiente.
- Un recibo ya anulado no puede volver a anularse (409).
- Anular un recibo cuyo artículo está inactivo está permitido (repone stock).

### RF-078: Permisos
- **Admin**: todo, incluida la tasa de IVA, el alta de artículos y la gestión de proveedores.
- **Vendedor** (enmienda 2026-11-25): crear recibos, consultar recibos, registrar abonos, consultar saldos, anular recibos, cambiar `taxable` de artículos y consultar inventario.
- **Vendedor sin acceso** (403): tasa de IVA, alta de artículos, gestión de proveedores y ajustes de inventario.
- Constitución 12.

### RF-079: Interfaz
- Pantalla de venta (capa delgada, punto 5): búsqueda o escaneo de artículos, selección de cliente, descuento del recibo, cobros y total.
- Listado de recibos con filtro por fecha, cliente y estado.
- Pantalla de abonos y saldo por cliente.
- La UI no calcula importes: muestra lo que devuelve el backend.

### RF-080: Exportación (constitución 3)
- La constitución exige exportaciones CSV en español (UTF-8, separador `;`).
- Esta spec **no** incluye la exportación de recibos. Queda como **deuda explícita** registrada en "Pendientes", con una spec propia obligatoria antes de la versión de producción.

---

## Modelo de datos (resumen)

| Tabla | Campos clave |
|-------|--------------|
| `company_settings` | `clave` (PK), `valor` |
| `sales_receipts` | `id`, `numero` (único, no reutilizable), `customer_id`, `user_id`, `status` (`emitido`/`anulado`), `subtotal_bruto`, `descuento`, `base_gravada`, `subtotal_exento`, `iva`, `total`, `fecha` |
| `sales_receipt_lines` | `id`, `receipt_id`, `article_id`, `quantity`, `unit_price`, `taxable`, `tax_rate`, `importe_bruto`, `parte_descuento`, `iva`, `line_total` |
| `sales_receipt_payments` | `id`, `receipt_id`, `tipo` (`efectivo`/`plastico`/`credito`), `amount`, `fecha` |
| `customer_payments` (abonos) | `id`, `customer_id`, `amount`, `forma` (`efectivo`/`plastico`), `user_id`, `fecha` (sin `receipt_id`: abono al saldo global, D-4) |
| `payment_applications` (FIFO) | `id`, `payment_id`, `receipt_id`, `amount`, `fecha`. Reparto de cada abono entre recibos. |
| `customer_refunds` (devoluciones) | `id`, `customer_id`, `receipt_id`, `amount`, `user_id`, `fecha`, `motivo` |
| `cash_movements` (caja mínima) | `id`, `tipo` (`entrada`/`salida`), `amount`, `origen` (`abono`/`devolucion`), `referencia_id`, `user_id`, `fecha` |
| `clientes` | sin cambio de columnas; se añade `saldo_pendiente` (`Numeric(15,2)`, default 0, nunca negativo) |
| `articles` | añade `taxable` (booleano, default `true`) |

Los importes usan `Numeric(15, 2)` y se manipulan como `Decimal` (D-8). **Nota**: `clientes.limite_credito` es hoy `Float`; se migra a `Numeric(15, 2)` en esta spec para cumplir la constitución 8. La conversión de valores existentes se define en el plan (migración 009).

---

## Invariantes
- `clientes.saldo_pendiente >= 0` siempre.
- `saldo_pendiente` = suma de créditos de recibos `emitido` − suma de abonos aplicados + ajustes de anulación; nunca negativo (RF-077).
- Para cada recibo, la suma de sus `payment_applications` nunca supera su crédito.
- Lo abonado a un recibo anulado se devuelve en efectivo; no queda como saldo.
- Un número de recibo existe una sola vez, aunque el recibo esté anulado.
- Suma de partes de descuento por línea = `descuento` del recibo.

---

## Criterios de Aceptación
- [x] El IVA se calcula sobre el subtotal gravado ya descontado, con un único redondeo, usando la tasa de `company_settings` (RF-072).
- [x] Un artículo exento no genera IVA ni en su línea ni en el total (RF-071, RF-072).
- [x] Un recibo sin cliente o sin líneas devuelve 422 (RF-072, D-3).
- [x] Cantidad cero o negativa, y cobro cero, devuelven 422 (RF-072, RF-074).
- [x] El descuento se reparte proporcionalmente y la suma de partes es exactamente el descuento (RF-072).
- [x] Un recibo se paga con combinación de efectivo, plástico y crédito; la suma de cobros inmediatos no supera el total (RF-074).
- [x] Crédito con `limite_credito = 0` devuelve 422 (RF-074, D-11).
- [x] Una venta a crédito no supera el saldo disponible del cliente (422) (RF-074).
- [x] Un abono reduce el saldo global; no puede superar el saldo pendiente (422) (RF-075).
- [x] Emitir un recibo genera movimientos `salida` y, para rastreables, marca los seriales como `sold` (RF-076).
- [x] Stock insuficiente rechaza el recibo con 409 y no deja nada a medias (RF-076).
- [x] Dos ventas por la última unidad: solo una se confirma; la otra recibe 409 (RF-076).
- [x] Un fallo a mitad de la emisión no deja recibo, cobros, movimientos, seriales ni número consumido (RF-076).
- [x] Anular repone stock, devuelve seriales a `in_stock` y reduce el saldo; no se puede anular dos veces (409) (RF-077).
- [x] Anular nunca deja el saldo negativo: lo abonado al recibo se devuelve en efectivo, queda en `customer_refunds` y en `cash_movements`, y el saldo baja solo en lo pendiente del recibo (RF-077, D-12).
- [x] Un abono se reparte por FIFO entre recibos pendientes y se guarda en `payment_applications` (RF-075).
- [x] Un recibo anulado conserva su número y no se reutiliza (RF-072, D-9).
- [x] Admin y vendedor pueden anular; el vendedor no puede cambiar la tasa de IVA ni dar de alta artículos (403) (RF-078).
- [x] Un artículo con líneas en recibos emitidos no puede eliminarse ni inactivarse (409) (RF-073).
- [x] Un cliente con recibos o saldo no puede eliminarse; solo inactivarse (409) (RF-073).
- [x] Cambiar `taxable` después de vender no altera recibos ya emitidos ni sus anulaciones (RF-071).
- [x] `pytest -q` pasa sin errores, incluidos los tests de frontend (constitución 7).

---

## Pendientes fuera de esta spec
- **Caja mínima completa** (módulo de caja, cierre y arqueo): spec propia futura. En esta spec solo existe `cash_movements` como registro de entradas y salidas de efectivo de abonos y devoluciones.
- **Exportación CSV de recibos** (constitución 3): deuda explícita, con spec propia antes de producción (RF-080).
- Impresión del recibo.
- Devoluciones parciales (solo anulación completa).
- Descuentos por línea (D-10 lo excluye en esta versión).
- Moneda extranjera y propinas.
- Vencimiento y antigüedad de saldos (no definidos en esta versión).
- Discrepancia de la spec 002 (columnas en inglés), ya registrada en la spec 006.
