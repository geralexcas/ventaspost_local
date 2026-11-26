# Plan de Implementación — Spec 002: Gestión de Artículos e Inventario

**Spec**: `specs/002-gestion-articulos-inventario/spec002.md`  
**Constitución**: `docs/constitution.md`  
**Estado**: listo para implementar  
**Depende de**: Spec 001 (Autenticación y Gestión de Usuarios, completada)

---

## 1. Visión general

Implementar el módulo de artículos e inventario como núcleo del negocio: CRUD de artículos, búsqueda y filtrado, valoración a promedio ponderado, alertas de stock mínimo, registro de movimientos, códigos de barras EAN-13, exportación/importación CSV y estadísticas. Toda la lógica de negocio reside en `backend/app/services/` (Constitución Punto 5) y se expone por endpoints FastAPI. La UI Flet es capa delgada de presentación.

---

## 2. Módulos del backend

| Módulo | Ruta | Responsabilidad | RF cubiertos |
|--------|------|-----------------|--------------|
| Servicio de artículos | `backend/app/services/articles.py` | CRUD, validaciones, código autogenerado, campos inmutables, soft-delete vs hard-delete | RF-010 |
| Servicio de inventario | `backend/app/services/inventory.py` | Ajuste de inventario, promedio ponderado con bloqueo transaccional, registro de movimientos | RF-012, RF-014 |
| Servicio de alertas | `backend/app/services/alerts.py` | Consulta de artículos con `stock <= stock_minimo` y `activo = true` | RF-013 |
| Servicio de códigos de barras | `backend/app/services/barcodes.py` | Validación EAN-13, generación de dígito verificador, generación aleatorio con reintento | RF-015 |
| Servicio de CSV | `backend/app/services/csv_articles.py` | Exportación e importación CSV (separador `;`, UTF-8), resumen de errores por fila | RF-016 |
| Servicio de estadísticas | `backend/app/services/statistics.py` | Cálculo de valor de inventario, agotados, bajo stock, categoría con más artículos | RF-017 |
| Modelos SQLAlchemy | `backend/app/models/articles.py`, `inventory_movements.py` | Definición de tablas `articles` y `inventory_movements` | RF-010, RF-014 |
| Esquemas Pydantic | `backend/app/schemas/articles.py`, `movements.py` | Validación de request/response, Decimal como string en JSON | RF-010, RF-012, RF-016 |
| Rutas/endpoints | `backend/app/routes/articles.py` | Endpoints FastAPI con dependencias de auth y roles | RF-010 a RF-017 |
| Migraciones | `backend/app/migrations/` | Migraciones versionadas para `articles` y `inventory_movements` | Constitución Punto 3 |

**Excluido del scope de esta spec**: endpoint de salida de stock por venta (pertenece a la spec de ventas). Aquí solo se registran movimientos tipo `salida`/`ajuste` cuando otros módulos los invoquen.

---

## 3. Modelo de datos

### Tabla `articles`

| Columna | Tipo | Nulo | Default | Descripción |
|---------|------|------|---------|-------------|
| `id` | INTEGER | NO | autoincremental | PK |
| `codigo` | TEXT | NO | — | Código interno único, formato `ART-0001` |
| `codigo_barras` | TEXT | SÍ | NULL | EAN-13 string (13 dígitos), único |
| `nombre` | TEXT | NO | — | Máx 200 caracteres |
| `descripcion` | TEXT | SÍ | NULL | Máx 500 caracteres |
| `costo` | DECIMAL(15,2) | NO | — | Costo de compra, >= 0, 2 decimales |
| `precio` | DECIMAL(15,2) | NO | — | Precio de venta, >= 0, 2 decimales |
| `stock` | DECIMAL(15,3) | NO | 0.000 | Stock actual, >= 0, 3 decimales |
| `stock_minimo` | DECIMAL(15,3) | NO | 0.000 | Umbral de alerta, >= 0, 3 decimales |
| `unidad_medida` | TEXT | NO | — | Máx 20 caracteres |
| `categoria` | TEXT | SÍ | NULL | Categoría del artículo |
| `activo` | BOOLEAN | NO | true | Artículo visible/usable |
| `fecha_creacion` | DATETIME | NO | CURRENT_TIMESTAMP | UTC |
| `fecha_actualiza` | DATETIME | SÍ | NULL | UTC, se actualiza en PUT y ajuste |

**Índices**: `UNIQUE(codigo)`, `UNIQUE(codigo_barras)`, `INDEX(nombre)`, `INDEX(categoria)`, `INDEX(activo)`

### Tabla `inventory_movements`

| Columna | Tipo | Nulo | Default | Descripción |
|---------|------|------|---------|-------------|
| `id` | INTEGER | NO | autoincremental | PK |
| `articulo_id` | INTEGER | NO | — | FK → `articles.id` |
| `tipo` | TEXT | NO | — | `entrada`, `salida`, `ajuste` |
| `cantidad` | DECIMAL(15,3) | NO | — | Siempre positivo; dirección dada por `tipo` |
| `costo_unitario` | DECIMAL(15,2) | NO | — | Costo por unidad en el momento |
| `stock_anterior` | DECIMAL(15,3) | NO | — | Stock antes del movimiento |
| `stock_nuevo` | DECIMAL(15,3) | NO | — | Stock después del movimiento |
| `usuario_id` | INTEGER | NO | — | FK → `users.id` (Spec 001) |
| `fecha` | DATETIME | NO | CURRENT_TIMESTAMP | UTC |
| `referencia` | TEXT | SÍ | NULL | Ej: "Compra #001" |

**Índices**: `INDEX(articulo_id)`, `INDEX(usuario_id)`, `INDEX(fecha)`, `INDEX(tipo)`

**Relación**: `articles` 1:N `inventory_movements`.

---

## 4. Decisiones de diseño (justificadas con alternativa descartada)

### D-001: Lógica de negocio en `backend/app/services/`
- **Decisión**: Toda regla (promedio ponderado, validaciones, secuencias, redondeos) vive en servicios; endpoints solo orquestan.
- **Alternativa descartada**: Lógica dentro de los endpoints o en la UI Flet.
- **Justificación**: Constitución Punto 5. La UI es capa delgada; los endpoints son finos adaptadores.

### D-002: `Decimal` para montos y stock; números como string en JSON
- **Decisión**: `costo`, `precio`, `costo_unitario` como `Decimal` (2 decimales); `stock`, `stock_minimo`, `cantidad` como `Decimal` (3 decimales); en JSON se serializan como string para preservar precisión y ceros.
- **Alternativa descartada**: `float` en Python y número JSON nativo.
- **Justificación**: Constitución Punto 8 (montos exactos, nunca `float`). NF-002 (precisión 2/3 decimales).

### D-003: `cantidad` siempre positivo, dirección dada por `tipo`
- **Decisión**: `cantidad` es siempre >= 0; `tipo` (`entrada`/`salida`/`ajuste`) define si se suma o resta.
- **Alternativa descartada**: `cantidad` con signo (positivo entrada, negativo salida).
- **Justificación**: Evita doble negación y ambigüedad en el signo cuando `tipo = ajuste`. Más claro para auditoría.

### D-004: Soft-delete por defecto si hay movimientos; hard-delete solo si no hay movimientos
- **Decisión**: Artículo con movimientos → `activo = false` (no borrado físico). Artículo sin movimientos → borrado físico permitido.
- **Alternativa descartada**: Soft-delete siempre (nunca borrar físicamente).
- **Justificación**: RF-010 / regla de negocio 7. Permite limpieza de artículos nunca usados sin perder historial de los usados.

### D-005: `codigo` y `codigo_barras` inmutables tras la creación
- **Decisión**: PUT no permite modificar `codigo` ni `codigo_barras` (error 409).
- **Alternativa descartada**: Permitir cambio con cascada de referencias.
- **Justificación**: Regla de negocio 8. Estos campos se referencian en documentos externos (facturas, recibos); cambiarlos rompe integridad histórica.

### D-006: EAN-13 como string, no número
- **Decisión**: `codigo_barras` validado y almacenado como string de 13 dígitos.
- **Alternativa descartada`: Número entero.
- **Justificación**: Preserva ceros a la izquierda; EAN-13 es un identificador, no una cantidad matemática. Constitución Punto 10.

### D-007: Bloqueo transaccional en ajuste de inventario
- **Decisión**: `SELECT FOR UPDATE` sobre el artículo dentro de transacción al calcular promedio ponderado.
- **Alternativa descartada**: Cálculo sin bloqueo (último escribe gana).
- **Justificación**: Evita condición de carrera en ajustes concurrentes sobre el mismo artículo.

### D-008: Redondeo del promedio ponderado a 2 decimales solo al final
- **Decisión**: Redondear `nuevo_costo_promedio` a 2 decimales tras la división final; no redondear intermedios.
- **Alternativa descartada`: Redondear cada parcial (`total_anterior`, `total_nuevo`).
- **Justificación**: NF-002 y Constitución Punto 8. Redondear intermedios introduce error acumulativo.

### D-009: Pydantic provisto por FastAPI (no dependencia nueva)
- **Decisión**: Usar Pydantic ya incluido en FastAPI para validación de esquemas.
- **Alternativa descartada`: Añadir `pydantic` como dependencia explícita en requirements.
- **Justificación**: Constitución Punto 1 (ninguna dependencia de negocio nueva sin enmienda). Pydantic es transitorio de FastAPI.

### D-010: SQLite en `%APPDATA%\VentasPOS` / `~/.local/share/VentasPOS`
- **Decisión**: Ruta del archivo BD según SO; configurable por `VENTASPOS_DB_PATH`.
- **Alternativa descartada`: Ruta relativa al proyecto o directorio de instalación.
- **Justificación**: Constitución Punto 3 y Punto 9 (Windows primero, rutas según runtime).

### D-011: Migraciones versionadas en `backend/app/migrations/`
- **Decisión**: Carpeta de migraciones versiónadas para esquema de BD.
- **Alternativa descartada`: `create_all()` de SQLAlchemy sin migraciones.
- **Justificación**: Constitución Punto 3 (migraciones versionadas).

### D-012: CSV con separador `;`, UTF-8, header
- **Decisión**: Exportación/importación CSV en español, separador `;`, encoding UTF-8.
- **Alternativa descartada`: Separador `,` (estándar RFC 4180) o sin header.
- **Justificación**: Constitución Punto 3 (CSV en español, separador `;`). Compatible con Excel en locale español.

### D-013: Roles y autorización por endpoint
- **Decisión**: CRUD y ajustes solo `admin`; lectura y alertas `admin` y `vendedor`; movimientos listado solo `admin`.
- **Alternativa descartada`: Todos los endpoints para ambos roles.
- **Justificación**: Constitución Punto 12 (roles `admin` todo, `vendedor` ventas e inventario de lectura).

### D-014: Fechas UTC ISO 8601 con sufijo `Z`
- **Decisión**: Todas las fechas en UTC, serializadas con `Z`.
- **Alternativa descartada`: Hora local del servidor o sin zona horaria.
- **Justificación**: Evita ambigüedad horaria; consistente con Spec 001 (cambio 16 de CHANGES-001).

---

## 5. Estrategia de tests

Constitución Punto 7: sin tests no hay cambio. `pytest -q` y `pytest -q frontend/tests` deben pasar al cerrar.

### 5.1 Tests unitarios (`backend/tests/unit/`)
| Módulo probado | Qué se valida | RF |
|----------------|---------------|-----|
| `servicios/articulos.py` | CRUD, código autogenerado, campos inmutables, validaciones (nombre, costo, precio, stock, stock_minimo, unidad_medida, EAN-13), soft/hard delete | RF-010 |
| `servicios/inventario.py` | Promedio ponderado (ejemplo 12.64), redondeo a 2 decimales, `stock_actual=0`, bloqueo transaccional simulado, artículo inactivo rechaza ajuste | RF-012 |
| `servicios/alertas.py` | `stock <= stock_minimo` y `activo=true`, caso `stock=0` y `stock_minimo=0`, filtro por categoría, paginación | RF-013 |
| `servicios/codigos_barras.py` | `validar_ean13` (válido, inválido, longitud errónea, no dígitos), `generar_verificador_ean13`, generación aleatorio con colisión y reintento | RF-015 |
| `servicios/csv_articulos.py` | Exportación (separador `;`, UTF-8, header), importación (crear, actualizar, saltar duplicado, error de fila, `id` inexistente → crear) | RF-016 |
| `servicios/statistics.py` | `valor_inventario`, agotados, bajo stock, categoría con más, empate alfabético, catálogo vacío | RF-017 |

### 5.2 Tests de integración (`backend/tests/integration/`)
| Flujo | Endpoints involucrados | RF |
|-------|------------------------|-----|
| Crear → listar paginado → obtener por ID → actualizar → eliminar (sin movimientos) | POST/GET/PUT/DELETE `/api/v1/articles` | RF-010 |
| Crear con `codigo_barras` duplicado → error 409 | POST `/api/v1/articles` | RF-010, RF-015 |
| Ajuste de inventario → verificar costo y stock actualizados + movimiento registrado | POST `/adjust-inventory`, GET `/movimientos` | RF-012, RF-014 |
| Búsqueda por nombre/código/código de barras/filtros | GET `/api/v1/articles` con query params | RF-011 |
| Alertas de stock mínimo | GET `/stock-alerts` | RF-013 |
| Generar EAN-13 y buscar por barras | POST `/generate-barcode`, GET `/search-by-barcode/{codigo}` | RF-015 |
| Exportar e importar CSV (ida y vuelta) | GET `/export-csv`, POST `/import-csv` | RF-016 |
| Estadísticas en catálogo con y sin artículos | GET `/statistics` | RF-017 |
| Autorización: vendedor no puede crear/ajustar/eliminar | POST/PUT/DELETE con token vendedor → 403 | Constitución Punto 12 |

### 5.3 Pruebas de integración de UI (`frontend/tests/`)
- Pantalla de listado de artículos con paginación y filtros.
- Pantalla de creación/edición de artículo con validaciones.
- Pantalla de ajuste de inventario.
- Panel de alertas de stock mínimo.
- Ejecutar con `pytest -q frontend/tests`.

### 5.4 Criterio de finalización
- `pytest -q` pasa sin errores.
- `pytest -q frontend/tests` pasa sin errores.
- Cobertura: todos los RF tienen al menos un test de integración y los servicios críticos (inventario, CSV, EAN-13) tests unitarios.

---

## 6. Orden de implementación sugerido

1. Modelos SQLAlchemy (`articles`, `inventory_movements`) + migraciones.
2. Esquemas Pydantic (request/response con Decimal como string).
3. Servicio de artículos (CRUD, código autogenerado, inmutables, delete).
4. Endpoints CRUD de artículos.
5. Servicio de inventario (ajuste, promedio ponderado, bloqueo) + endpoint.
6. Servicio de movimientos + endpoints de historial.
7. Servicio de alertas + endpoint.
8. Servicio de códigos de barras + endpoints validación/generación/búsqueda.
9. Servicio de CSV + endpoints exportar/importar.
10. Servicio de estadísticas + endpoint.
11. Tests unitarios e integración backend.
12. Pantallas Flet + tests de UI.
13. `pytest -q` y `pytest -q frontend/tests`.

---

## 7. Riesgos abiertos (sin resolver en esta spec)

- No hay endpoint de salida de stock por venta; pertenece a la spec de ventas. Cuando se implemente, deberá registrar movimiento tipo `salida` y validar stock >= 0 (regla 10).
- La generación automática de `codigo` (`ART-0001` secuencial) depende de definir el mecanismo de secuencia (contador en tabla, MAX+1, etc.) a detalle en implementación.
- El `costo_total` en respuesta de ajuste se calcula como `stock_nuevo * costo_nuevo` tras redondeo; puede diferir centavos de `total_final` sin redondear (884.80 vs 885.00 en el ejemplo). Esto es aceptado por redondeo a 2 decimales.
