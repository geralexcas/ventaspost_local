# Tareas de Implementación — Spec 002: Gestión de Artículos e Inventario

Cada tarea toma **menos de 30 min**. Están ordenadas por dependencia. Marcar con `[x]` al completar.

---

## Fase 1: Modelo y persistencia

- [x] **T1 — Crear modelo SQLAlchemy `articles`**
  - Depende de: —
  - RF: RF-010
  - Hecho cuando: `backend/app/models/articles.py` define la tabla con todas las columnas, tipos, defaults e índices del plan (incl. `UNIQUE(codigo)`, `UNIQUE(codigo_barras)`, `INDEX(nombre)`, `INDEX(categoria)`, `INDEX(activo)`).

- [x] **T2 — Crear modelo SQLAlchemy `inventory_movements`**
  - Depende de: T1
  - RF: RF-014
  - Hecho cuando: `backend/app/models/inventory_movements.py` define la tabla con FK a `articles.id` y `users.id`, campos `tipo`, `cantidad`, `costo_unitario`, `stock_anterior`, `stock_nuevo`, `fecha`, `referencia` e índices.

- [x] **T3 — Crear migración versión 1 para `articles` y `inventory_movements`**
  - Depende de: T1, T2
  - RF: Constitución Punto 3
  - Hecho cuando: `backend/app/migrations/` tiene la migración que crea ambas tablas y aplica sin errores sobre SQLite vacío.

- [x] **T4 — Crear esquemas Pydantic de request/response para artículos**
  - Depende de: T1
  - RF: RF-010
  - Hecho cuando: `backend/app/schemas/articles.py` tiene esquemas de entrada/salida con `Decimal` serializado como string y validaciones de longitud (nombre ≤200, unidad_medida ≤20) y decimales (costo/precio 2, stock 3).

---

## Fase 2: CRUD de artículos

- [x] **T5 — Implementar crear y listar paginado en servicio de artículos**
  - Depende de: T1, T4
  - RF: RF-010, RF-011
  - Hecho cuando: `backend/app/services/articles.py` tiene `crear_articulo` (autogenera `codigo` si falta, valida duplicados) y `listar_articulos` con paginación y filtros (`nombre`, `codigo`, `codigo_barras`, `categoria`, `activo`, `stock_minimo`, `stock_maximo`, `pagina`, `por_pagina`).

- [x] **T6 — Implementar obtener por ID y actualizar en servicio de artículos**
  - Depende de: T5
  - RF: RF-010
  - Hecho cuando: el servicio tiene `obtener_articulo` (404 si no existe) y `actualizar_articulo` que rechaza cambios en `id`, `codigo`, `codigo_barras` con error 409 y actualiza `fecha_actualiza`.

- [x] **T7 — Implementar eliminar con regla soft/hard delete en servicio de artículos**
  - Depende de: T6
  - RF: RF-010
  - Hecho cuando: `eliminar_articulo` borra físicamente si no hay movimientos y marca `activo=false` (409 si se intenta borrado físico con movimientos).

- [x] **T8 — Implementar endpoints CRUD de artículos**
  - Depende de: T5, T6, T7, auth de Spec 001
  - RF: RF-010, RF-011
  - Hecho cuando: `backend/app/routes/articles.py` expone POST/GET/GET/{id}/PUT/DELETE con auth y roles (solo admin para escritura), y devuelve 404/409/422 según corresponda.

---

## Fase 3: Inventario y movimientos

- [x] **T9 — Implementar servicio de inventario (ajuste, promedio ponderado, bloqueo)**
  - Depende de: T1, T2
  - RF: RF-012, RF-014
  - Hecho cuando: `backend/app/services/inventory.py` calcula el promedio ponderado con redondeo final a 2 decimales, usa `SELECT FOR UPDATE` dentro de transacción, rechaza artículo inactivo (409), y registra movimiento tipo `entrada` con `cantidad` positivo.

- [x] **T10 — Implementar endpoint de ajuste de inventario y movimientos**
  - Depende de: T9, T8
  - RF: RF-012, RF-014
  - Hecho cuando: POST `/articles/{id}/adjust-inventory` y GET `/articles/{id}/movements` funcionan con auth admin y devuelven el contrato de response del spec (incl. `costo_total`).

- [x] **T11 — Implementar endpoint de listado general de movimientos**
  - Depende de: T9
  - RF: RF-014
  - Hecho cuando: GET `/movimientos-inventario` lista todos los movimientos con filtros y requiere rol admin.

---

## Fase 4: Alertas de stock mínimo

- [x] **T12 — Implementar servicio de alertas de stock mínimo**
  - Depende de: T1
  - RF: RF-013
  - Hecho cuando: `backend/app/services/alerts.py` consulta artículos con `stock <= stock_minimo` y `activo=true`, soporta filtro por categoría y paginación, y devuelve `[]` / `0` cuando no hay alertas.

- [x] **T13 — Implementar endpoint de alertas**
  - Depende de: T12
  - RF: RF-013
  - Hecho cuando: GET `/articles/stock-alerts` devuelve la lista de alertas con `total`, accesible por admin y vendedor.

---

## Fase 5: Códigos de barras EAN-13

- [x] **T14 — Implementar servicio de códigos de barras (validación, verificador, aleatorio con reintento)**
  - Depende de: T1
  - RF: RF-015
  - Hecho cuando: `backend/app/services/barcodes.py` tiene `validar_ean13`, `generar_verificador_ean13` y generación aleatorio de 12 dígitos + verificador con hasta 10 reintentos ante colisión (error 422 si agota).

- [x] **T15 — Implementar endpoints de códigos de barras**
  - Depende de: T14
  - RF: RF-015
  - Hecho cuando: POST `/articles/generate-barcode` y GET `/articles/search-by-barcode/{codigo_barras}` funcionan con validación EAN-13 y auth admin.

---

## Fase 6: Exportación/importación CSV

- [x] **T16 — Implementar servicio de CSV (exportar/importar)**
  - Depende de: T4
  - RF: RF-016
  - Hecho cuando: `backend/app/services/csv_articles.py` exporta CSV (separador `;`, UTF-8, header) e importa manejando filas vacías, columnas faltantes, duplicados de `codigo`/`codigo_barras`, actualiza solo campos mutables y retorna resumen con `detalles_errores`.

- [x] **T17 — Implementar endpoints de CSV**
  - Depende de: T16
  - RF: RF-016
  - Hecho cuando: GET `/articles/export-csv` y POST `/articles/import-csv` devuelven el formato y resumen especificados en el spec, con auth admin.

---

## Fase 7: Estadísticas de inventario

- [x] **T18 — Implementar servicio de estadísticas de inventario**
  - Depende de: T1
  - RF: RF-017
  - Hecho cuando: `backend/app/services/statistics.py` calcula `valor_inventario` (`Σ stock × costo`), `articulos_agotados` (`stock=0`), `articulos_bajo_stock` (`0 < stock <= stock_minimo`) y `categoria_con_mas_articulos` (empate alfabético, vacío → `null`/`0`).

- [x] **T19 — Implementar endpoint de estadísticas**
  - Depende de: T18
  - RF: RF-017
  - Hecho cuando: GET `/articles/statistics` devuelve el contrato de response del spec con montos en string.

---

## Fase 8: Tests backend

- [x] **T20 — Escribir tests unitarios de servicios (artículos, inventario, alertas, códigos, CSV, estadísticas)**
  - Depende de: T5, T6, T7, T9, T12, T14, T16, T18
  - RF: RF-010 a RF-017
  - Hecho cuando: `backend/tests/unit/` tiene tests para cada servicio y `pytest -q` de unitarios pasa.

- [x] **T21 — Escribir tests de integración de API (CRUD, ajuste, alertas, códigos, CSV, estadísticas, auth/roles)**
  - Depende de: T8, T10, T11, T13, T15, T17, T19
  - RF: RF-010 a RF-017
  - Hecho cuando: `backend/tests/integration/` cubre flujos completos (incluido que vendedor no puede crear/ajustar/eliminar) y `pytest -q` pasa sin errores.

---

## Fase 9: UI Flet y pruebas de integración

- [x] **T22 — Implementar pantallas Flet de artículos, ajuste de inventario y alertas**
  - Depende de: T8, T10, T13
  - RF: RF-010, RF-012, RF-013
  - Hecho cuando: el frontend tiene pantallas que consumen los endpoints de artículos, ajuste e alertas.

- [x] **T23 — Escribir pruebas de integración de UI con pytest (mocks)**
  - Depende de: T22
  - RF: Constitución Punto 7
  - Hecho cuando: `frontend/tests/` existe y `pytest -q frontend/tests` pasa sin errores.

- [x] **T24 — Ejecutar `pytest -q` y `pytest -q frontend/tests` y corregir fallos**
  - Depende de: T21, T23
  - RF: Constitución Punto 7
  - Hecho cuando: ambos comandos pasan sin errores.

---

## Criterio de finalización de la spec

Todas las tareas marcadas `[x]` y `pytest -q` + `pytest -q frontend/tests` pasando.
