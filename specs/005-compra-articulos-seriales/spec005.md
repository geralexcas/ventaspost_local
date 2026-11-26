# Spec 005: Alta de artículo con compra y números de serie

**Versión**: 1.0

## Descripción
Permite registrar un artículo indicando la cantidad comprada, el costo de compra y, opcionalmente, el proveedor. La cantidad comprada genera un movimiento de entrada y recalcula el costo promedio ponderado. Los artículos que se rastrean por número de serie registran un serial por cada unidad.

Dependencias:
- Spec 002 - Gestión de Artículos e Inventario (completada): reutiliza `InventoryService` y el movimiento `entrada`.
- Spec 003 - Proveedores y Clientes (en implementación): el proveedor (`suppliers`) es opcional en el alta.

Estado: **completada** (2026-11-25, `pytest -q` en verde: 574 pruebas).

---

## Decisiones de diseño

| Tema | Decisión |
|------|----------|
| Número de serie | Un registro por unidad. Una compra de N unidades de un artículo rastreable exige N seriales. |
| Cantidad comprada | Genera un movimiento `entrada` y recalcula el costo promedio ponderado (fórmula RF-012 de la spec 002). |
| Proveedor | Opcional. Campo `supplier_id` nullable. |
| Rastreo por serie | Opcional por artículo (checkbox `serial_tracked`). Los artículos sin rastreo no requieren seriales. |
| Ingreso de seriales | Lista de texto, un serial por línea o separado por comas. Compatible con escáner (el escáner funciona como teclado). |
| Eliminación de serial | Solo si está `in_stock`. Genera un movimiento `ajuste` por la unidad retirada. |

---

## Requisitos Funcionales

### RF-020: Alta de artículo con compra
- **Endpoint**: `POST /api/v1/articles` (extiende el existente de la spec 002).
- **Campos nuevos en la petición** (opcionales):
  | Campo | Tipo | Descripción |
  |-------|------|-------------|
  | `purchase_quantity` | DECIMAL(15,3) | Cantidad comprada. Si es `> 0`, genera movimiento de entrada. Default `0`. |
  | `purchase_cost` | DECIMAL(15,2) | Costo unitario de la compra. Requerido si `purchase_quantity > 0`. |
  | `supplier_id` | INTEGER | Proveedor (`suppliers.id`). Opcional. Si se envía, debe existir (422 si no). |
  | `serial_tracked` | BOOLEAN | Si el artículo se rastrea por número de serie. Default `false`. |
  | `serial_numbers` | LIST[TEXT] | Seriales de las unidades compradas. Obligatorio si `serial_tracked = true` y `purchase_quantity > 0`. |

- **Lógica**:
  1. Crear el artículo (validaciones de spec 002).
  2. Si `purchase_quantity > 0`, aplicar la entrada con `InventoryService` (movimiento `entrada`, `reference = "Alta de artículo"`), que recalcula el costo promedio ponderado.
  3. Si `serial_tracked = true`, registrar un serial por unidad.
  4. Todo ocurre en una única transacción: si falla un paso, no se crea nada.

- **Stock inicial**: en el alta, `stock` se ignora cuando `purchase_quantity` se usa; el stock inicial es `purchase_quantity`. Si se envían ambos, prevalece la compra.

### RF-021: Números de serie
- **Tabla**: `serial_numbers`.
- **Validaciones**:
  - Cada serial: texto de 1 a 100 caracteres, sin espacios al inicio o final (se recortan).
  - Sin duplicados dentro de la misma petición.
  - Único globalmente entre seriales en `in_stock` (no puede existir otro serial activo igual, aunque sea de otro artículo).
  - Cantidad de seriales igual a `purchase_quantity` (422 si no coincide).
  - `purchase_quantity` debe ser entero cuando `serial_tracked = true` (422 si tiene decimales).
- **Estados**: `in_stock` (en inventario), `sold` (vendido; reservado para la spec de ventas), `removed` (retirado por ajuste).

- **Endpoints**:
  - `GET /api/v1/articles/{id}/serials` — Lista seriales de un artículo (filtro `status`). Admin y vendedor.
  - `POST /api/v1/articles/{id}/serials` — Agrega seriales a un artículo rastreable (requiere movimiento de entrada). Solo admin.
  - `DELETE /api/v1/serials/{serial_id}` — Retira un serial `in_stock`. Genera movimiento `ajuste` de cantidad 1 y reduce el stock en 1. Solo admin.

### RF-022: Cálculo de costo
- El costo promedio ponderado se calcula con la misma fórmula y redondeo de la spec 002 (RF-012), reutilizando `InventoryService`. No se duplica la lógica.

---

## Modelo de Datos

### Cambios en `articles`
| Columna | Tipo | Nulo | Default | Descripción |
|---------|------|------|---------|-------------|
| `supplier_id` | INTEGER | YES | NULL | FK → `suppliers.id` |
| `serial_tracked` | BOOLEAN | NO | 0 | Rastreo por número de serie |

### Tabla `serial_numbers`
| Columna | Tipo | Nulo | Default | Descripción |
|---------|------|------|---------|-------------|
| `id` | INTEGER | NO | - | PK autoincremental |
| `article_id` | INTEGER | NO | - | FK → `articles.id` |
| `serial` | TEXT | NO | - | Número de serie |
| `status` | TEXT | NO | `in_stock` | `in_stock`, `sold`, `removed` |
| `created_at` | DATETIME | NO | `CURRENT_TIMESTAMP` | Fecha de registro |

**Índices**:
- `UNIQUE(serial)` parcial: solo para `status = 'in_stock'` (SQLite: índice único parcial).
- `INDEX(article_id)`
- `INDEX(status)`

---

## Reglas de Negocio
1. Un artículo con `serial_tracked = true` no puede tener stock sin seriales asociados (el stock y los seriales `in_stock` deben coincidir).
2. Cambiar `serial_tracked` de `true` a `false` no está permitido si el artículo tiene seriales `in_stock` (409).
3. El proveedor es opcional; si se elimina un proveedor con artículos, la spec 003 lo impide (RF-010).
4. Todos los montos usan `Decimal`; el costo se redondea a 2 decimales (constitución, punto 8).
5. La entrada por compra solo aplica a artículos activos (spec 002, regla 11).

---

## Criterios de Aceptación
- [x] Alta de artículo con `purchase_quantity` genera movimiento `entrada` y recalcula costo promedio
- [x] Alta sin `purchase_quantity` se comporta igual que la spec 002
- [x] `supplier_id` opcional; si se envía un proveedor inexistente devuelve 422
- [x] Artículo con `serial_tracked = true` exige un serial por unidad comprada
- [x] Seriales duplicados dentro de la petición o activos en otro artículo devuelven 409/422
- [x] Un serial `in_stock` se puede retirar con movimiento `ajuste`; uno `sold` o `removed` no
- [x] La operación es transaccional: un error no deja artículo ni movimientos a medias
- [x] `pytest -q` pasa sin errores
