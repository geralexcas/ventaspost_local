# Plan de Implementación - Spec 007: Recibo de ventas, cobros y saldos de clientes

**Spec**: [spec007.md](./spec007.md)
**Versión**: 1.2
**Dependencias**: Specs 002, 003, 005 (completadas)

---

## Módulos

### Backend
| Módulo | Archivo | Responsabilidad |
|--------|---------|-----------------|
| Migración | `backend/app/migrations/009_sales_receipts.py` | Crea `company_settings`, `sales_receipts`, `sales_receipt_lines`, `sales_receipt_payments`, `customer_payments` (sin `receipt_id`), `payment_applications`, `customer_refunds` y `cash_movements`. Añade `taxable` a `articles`, `saldo_pendiente` a `clientes` y migra `limite_credito` a `Numeric(15,2)`. Incluye `down()`. |
| Modelos | `backend/app/models/company_setting.py`, `sales_receipt.py`, `customer_payment.py`, `payment_application.py`, `customer_refund.py`, `cash_movement.py` | Modelos SQLAlchemy de las nuevas tablas. |
| Modelos (cambio) | `backend/app/models/articles.py` | Campo `taxable`. |
| Modelos (cambio) | `backend/app/models/cliente.py` | Campo `saldo_pendiente`; `limite_credito` pasa a `Numeric`. |
| Servicio | `backend/app/services/tax.py` | Tasa de IVA: lectura y cambio (admin). |
| Servicio | `backend/app/services/sales.py` | Creación de recibo: cálculo de totales, líneas, cobros, numeración, orquestación en transacción. Anulación. |
| Servicio | `backend/app/services/customer_balance.py` | Saldo pendiente, abonos con reparto FIFO (`payment_applications`), validación de límite de crédito y devolución de lo abonado al anular. |
| Servicio | `backend/app/services/cash.py` | Registro mínimo de `cash_movements` (entrada y salida). Sin cierre ni arqueo (pendiente). |
| Servicio (reutilizado) | `backend/app/services/inventory.py` | `InventoryService` para movimientos `salida` y `entrada`. |
| Servicio (reutilizado) | `backend/app/services/serial_numbers.py` | Marcar seriales `sold` y devolverlos a `in_stock`. |
| Servicio (reutilizado) | `backend/app/services/barcodes.py` | Búsqueda de artículo por EAN-13. |
| Esquemas | `backend/app/schemas/sales.py` | Peticiones y respuestas de recibos, cobros, abonos y saldos. |
| Rutas | `backend/app/routes/sales.py` | `POST /api/v1/sales`, `GET /api/v1/sales`, `GET /api/v1/sales/{id}`, `POST /api/v1/sales/{id}/cancel`. |
| Rutas | `backend/app/routes/customer_balance.py` | `POST /api/v1/clientes/{id}/abonos`, `GET /api/v1/clientes/{id}/saldo`. |
| Rutas | `backend/app/routes/company_settings.py` | `GET` y `PUT /api/v1/settings/tax-rate` (PUT solo admin). |
| Registro | `backend/app/main.py`, `backend/app/migrations/__init__.py`, `backend/app/models/__init__.py` | Registrar rutas, migración y modelos. |

### Frontend
| Módulo | Archivo | Responsabilidad |
|--------|---------|-----------------|
| Vista | `frontend/views/sales.py` | Pantalla de venta: búsqueda o escaneo, cliente, cobros, total. |
| Vista | `frontend/views/receipts.py` | Listado de recibos con filtros y anulación. |
| Vista | `frontend/views/customer_balance.py` | Abonos y saldo por cliente. |
| Cliente API | `frontend/services/api_client.py` | Métodos de recibos, abonos, saldos y tasa de IVA. |
| Menú | `frontend/views/menu.py` | Botones de Ventas, Recibos y Saldos de clientes. |
| Rutas | `frontend/main.py` | Rutas `/ventas`, `/recibos`, `/saldos`. |

---

## Decisiones técnicas

- **R-1 — Transacción única**: la emisión del recibo se hace en una sola transacción SQLAlchemy. Si cualquier paso falla (stock, seriales, saldo), se hace rollback completo. Mismo patrón que la spec 005 (T18).
- **R-2 — Stock sin tocar `stock` directamente**: todo cambio de stock pasa por `InventoryService` (D-5).
- **R-3 — Numeración sin huecos y sin reutilización**: el número correlativo se asigna dentro de la transacción, leyendo y actualizando el contador en `company_settings` (`clave = 'ultimo_numero_recibo'`) con un `UPDATE` que incrementa el valor en la misma transacción. Si la transacción falla, el contador no avanza (rollback). Un recibo anulado conserva su número (D-9). SQLite serializa las escrituras, así que no se usa `SELECT ... FOR UPDATE`.
- **R-4 — Decimal en toda la cadena**: los importes se leen de `Numeric` como `Decimal`. La UI recibe cadenas y no calcula nada (constitución 5 y 8).
- **R-5 — Saldo como agregado, nunca negativo**: `clientes.saldo_pendiente` es un valor mantenido por el servicio (no recalculado en cada consulta) y tiene restricción `>= 0`. Cada operación que lo modifica lo hace en la misma transacción que el recibo, abono o anulación. Test de conciliación: `saldo_pendiente` = suma de créditos de recibos emitidos − suma de `payment_applications` + ajustes de anulación.
- **R-6 — Migración de `limite_credito`**: de `Float` a `Numeric(15,2)` con la misma conversión de datos. Se hace dentro de la migración 009, con respaldo previo (spec 006, RF-060).
- **R-7 — Anulación con devolución de lo abonado**: `abonado_al_recibo` = suma de `payment_applications` del recibo. Se devuelve ese importe en efectivo (`customer_refunds` + `cash_movements` de salida) y el saldo baja en `credito − abonado_al_recibo`, en la misma transacción (RF-077).
- **R-8 — Reparto FIFO de abonos**: al registrar un abono, se recorren los recibos `emitido` del cliente por `id` ascendente y se asigna `min(pendiente_del_recibo, importe_restante)` a cada uno, guardando una fila en `payment_applications` por recibo tocado. Va en la misma transacción que el abono.

---

## Orden de implementación (fases)

1. **Fase 1 — Esquema**: migración 009, modelos, `taxable`, `saldo_pendiente`, `limite_credito` a `Numeric`.
2. **Fase 2 — Configuración de IVA**: `company_settings`, servicio `tax.py`, endpoints con permiso de admin.
3. **Fase 3 — Recibo**: cálculo de totales (`sales.py`), líneas, numeración, validación de cliente obligatorio y stock.
4. **Fase 4 — Cobros y saldo**: validación de cobros, límite de crédito (con `limite_credito = 0` sin crédito), `customer_balance.py`, abonos con reparto FIFO (R-8).
5. **Fase 5 — Inventario y seriales**: salida por `InventoryService`, seriales a `sold`, transacción completa.
6. **Fase 6 — Anulación**: reversión de stock, seriales y saldo; devolución de lo abonado al recibo (`customer_refunds`, `cash_movements`).
7. **Fase 7 — API y permisos**: rutas, esquemas, errores (422, 403, 404, 409).
8. **Fase 8 — Frontend**: pantalla de venta, recibos, saldos, menú y rutas.
9. **Fase 9 — Cierre**: `pytest -q` completo (backend y frontend) y criterios.

Cada fase se escribe con tests antes del código (constitución 7).

---

## Riesgos

| Riesgo | Mitigación |
|--------|-----------|
| Saldo desincronizado por un fallo parcial | R-1 y R-5, con test de conciliación. |
| Migración de `limite_credito` pierde datos | Respaldo previo (RF-060) y test de conversión. |
| Numeración con huecos o reutilizada | R-3 (contador en transacción, sin reutilizar al anular). Se valida con test. |
| Vendedor ajusta la tasa de IVA | Permiso solo admin (RF-078), con test 403. |
| Confusión entre IVA por artículo y por recibo | Cada línea guarda su tasa y su IVA (RF-072). |
