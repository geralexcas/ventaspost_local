# Spec 002: Gestión de Artículos e Inventario

**Versión**: 1.2 (convención de nombres en inglés)

## Descripción
Sistema de gestión de artículos con inventario en tiempo real, valoración a **promedio ponderado**, control de stock mínimo y alertas de productos por agotarse. Incluye soporte para **códigos de barras EAN-13** opcional y exportación/importación CSV para el catálogo de productos.

---

## Convención de nombres (versión 1.2)

**Decisión**: toda la API y la base de datos de esta spec usan nombres en inglés. Esta sección es la fuente de verdad del mapeo. Donde el cuerpo de la spec use el nombre en español, prevalece el nombre de esta tabla.

**Excepción**: el formato CSV conserva sus encabezados en español (`codigo;nombre;...`), porque la constitución (punto 3) exige exportaciones CSV en español para Excel.

**Columnas de `articles`** (antes `articulos`):
| Antes | Ahora |
|-------|-------|
| `codigo` | `code` |
| `codigo_barras` | `barcode` |
| `nombre` | `name` |
| `descripcion` | `description` |
| `costo` | `cost` |
| `precio` | `price` |
| `stock` | `stock` |
| `stock_minimo` | `minimum_stock` |
| `unidad_medida` | `unit_of_measure` |
| `categoria` | `category` |
| `activo` | `active` |
| `fecha_creacion` | `created_at` |
| `fecha_actualiza` | `updated_at` |

**Columnas de `inventory_movements`** (antes `movimientos_inventario`):
| Antes | Ahora |
|-------|-------|
| `articulo_id` | `article_id` |
| `tipo` | `type` |
| `cantidad` | `quantity` |
| `costo_unitario` | `unit_cost` |
| `stock_anterior` | `previous_stock` |
| `stock_nuevo` | `new_stock` |
| `usuario_id` | `user_id` |
| `fecha` | `date` |
| `referencia` | `reference` |

**Parámetros de consulta**:
| Antes | Ahora |
|-------|-------|
| `pagina` | `page` |
| `por_pagina` | `per_page` |
| `nombre`, `codigo`, `codigo_barras`, `categoria`, `activo`, `stock_minimo`, `stock_maximo` | `name`, `code`, `barcode`, `category`, `active`, `minimum_stock`, `maximum_stock` |
| `articulo_id`, `tipo`, `usuario_id` | `article_id`, `type`, `user_id` |
| `fecha_inicio`, `fecha_fin` | `date_from`, `date_to` |

**Campos de respuesta (JSON)**:
| Antes | Ahora |
|-------|-------|
| `articulos` | `articles` |
| `movimientos` | `movements` |
| `alertas` | `alerts` |
| `total_paginas` | `total_pages` |
| `total_articulos` | `total_articles` |
| `total_activos` | `total_active` |
| `total_inactivos` | `total_inactive` |
| `valor_inventario` | `inventory_value` |
| `articulos_agotados` | `out_of_stock_articles` |
| `articulos_bajo_stock` | `low_stock_articles` |
| `categoria_con_mas_articulos` | `top_category` |
| `categoria` (dentro de `top_category`) | `category` |
| `cantidad` (dentro de `top_category`) | `quantity` |
| `costo_anterior`, `costo_nuevo`, `costo_total` | `previous_cost`, `new_cost`, `total_cost` |
| `mensaje` | `message` |
| `tipo_eliminacion` | `deletion_type` |
| `codigo_barras` (respuesta de generación) | `barcode` |
| `total_filas`, `procesadas`, `creadas`, `actualizadas`, `errores`, `detalles_errores` | `total_rows`, `processed`, `created`, `updated`, `errors`, `error_details` |
| `fila` (dentro de `error_details`) | `row` |

**Se mantienen igual**: `id`, `stock`, `total`, `error`, `articulo` en mensajes de texto.

**Mensajes de error y textos de interfaz**: siguen en español.

**Migración**: `004_rename_articles_columns_to_english` renombra las columnas de `articles` e `inventory_movements`. Las bases existentes conservan sus datos.

---

## Contexto
Esta spec depende de la **Spec 001: Autenticación y Gestión de Usuarios** (completada).
El sistema de inventario es el **núcleo del negocio** y debe permitir:
- Registrar todos los productos que se compran y venden
- Llevar control exacto del stock disponible
- Calcular el valor del inventario usando **promedio ponderado**
- Alertar cuando un producto está por agotarse
- Opcionalmente, usar códigos de barras EAN-13 para identificación rápida

---

## Requisitos Funcionales

### RF-010: CRUD de Artículos
- **Endpoint**: `POST /api/v1/articles` (crear)
- **Endpoint**: `GET /api/v1/articles` (listar con paginación)
- **Endpoint**: `GET /api/v1/articles/{id}` (obtener por ID)
- **Endpoint**: `PUT /api/v1/articles/{id}` (actualizar)
- **Endpoint**: `DELETE /api/v1/articles/{id}` (eliminar)

**Campos del artículo:**
| Campo | Tipo | Requerido | Descripción |
|-------|------|-----------|-------------|
| `id` | INTEGER | No | Primary Key, autoincremental |
| `codigo` | TEXT | No | Código interno único (ej: ART-001). Autogenerado si no se proporciona, formato `ART-` + número secuencial de 4 dígitos |
| `codigo_barras` | TEXT | No | Código de barras EAN-13 (13 dígitos, string). Único, opcional |
| `nombre` | TEXT | **Sí** | Nombre del artículo (máx 200 caracteres) |
| `descripcion` | TEXT | No | Descripción opcional (máx 500 caracteres) |
| `costo` | DECIMAL(15,2) | **Sí** | Costo de compra (valor monetario, >= 0, máximo 2 decimales) |
| `precio` | DECIMAL(15,2) | **Sí** | Precio de venta (valor monetario, >= 0, máximo 2 decimales) |
| `stock` | DECIMAL(15,3) | No | Stock actual (default: 0.000). Usar DECIMAL para permitir unidades fraccionarias |
| `stock_minimo` | DECIMAL(15,3) | No | Stock mínimo para alertas (default: 0.000) |
| `unidad_medida` | TEXT | **Sí** | Unidad de medida (string libre, máx 20 caracteres, ej: "unidad", "kg", "litro", "caja") |
| `categoria` | TEXT | No | Categoría del artículo (ej: "Bebidas", "Electrónicos") |
| `activo` | BOOLEAN | No | Si el artículo está activo (default: true) |
| `fecha_creacion` | DATETIME | No | Fecha de creación (automático, UTC, ISO 8601 con Z) |
| `fecha_actualiza` | DATETIME | No | Fecha de última actualización (UTC, ISO 8601 con Z). Se actualiza automáticamente en cada PUT y ajuste de inventario |

**Validaciones:**
- `nombre`: No vacío, máximo 200 caracteres
- `costo`: >= 0, exactamente 2 decimales (error 422 si supera 2 decimales)
- `precio`: >= 0, exactamente 2 decimales (error 422 si supera 2 decimales)
- `stock`: >= 0, exactamente 3 decimales (error 422 si supera 3 decimales)
- `stock_minimo`: >= 0, exactamente 3 decimales (error 422 si supera 3 decimales)
- `unidad_medida`: No vacío, máximo 20 caracteres
- `codigo_barras`: Si se proporciona, debe ser string de 13 dígitos válido EAN-13 (último es dígito verificador)
- `codigo`: Inmutable tras la creación; no se puede modificar mediante PUT
- `codigo_barras`: Inmutable tras la creación; no se puede modificar mediante PUT
- `id`: Inmutable

**Campos inmutables (PUT):** `id`, `codigo`, `codigo_barras` no pueden modificarse en un artículo existente. Intentarlo devuelve error 409.

**Response (200 OK)**:
```json
{
  "id": 1,
  "codigo": "ART-0001",
  "codigo_barras": "7501000000013",
  "nombre": "Coca-Cola 600ml",
  "descripcion": "Refresco de cola",
  "costo": "12.50",
  "precio": "18.00",
  "stock": "50.000",
  "stock_minimo": "10.000",
  "unidad_medida": "unidad",
  "categoria": "Bebidas",
  "activo": true,
  "fecha_creacion": "2024-12-31T10:00:00Z",
  "fecha_actualiza": "2024-12-31T10:00:00Z"
}
```

**Códigos de error:**
- `404`: artículo no encontrado
- `409`: conflicto (código/código de barras duplicado, campo inmutable modificado, artículo con movimientos al eliminar)
- `422`: validación fallida (detalles en cuerpo)

---

### RF-011: Búsqueda y Filtrado de Artículos
- **Endpoint**: `GET /api/v1/articles`
- **Parámetros de consulta opcionales:**
  - `nombre`: Búsqueda por nombre (LIKE case-insensitive usando LOWER, coincidencia parcial)
  - `codigo`: Búsqueda exacta por código interno
  - `codigo_barras`: Búsqueda exacta por código de barras
  - `categoria`: Filtrar por categoría
  - `activo`: Filtrar por estado (true/false)
  - `stock_minimo`: Filtrar artículos con stock >= X
  - `stock_maximo`: Filtrar artículos con stock <= X
  - `pagina`: Número de página (default: 1)
  - `por_pagina`: Elementos por página (default: 50, máximo: 100)

**Response (200 OK):**
```json
{
  "articulos": [
    {
      "id": 1,
      "codigo": "ART-0001",
      "codigo_barras": "7501000000013",
      "nombre": "Coca-Cola 600ml",
      "costo": "12.50",
      "precio": "18.00",
      "stock": "50.000",
      "stock_minimo": "10.000",
      "unidad_medida": "unidad"
    }
  ],
  "total": 100,
  "pagina": 1,
  "por_pagina": 50,
  "total_paginas": 2
}
```

---

### RF-012: Valoración de Inventario (Promedio Ponderado)
**Concepto**: El costo promedio de un artículo se recalcula cada vez que se recibe una nueva compra, usando la fórmula:

```
Nuevo costo promedio = (Costo actual * Stock actual + Costo nuevo * Cantidad nueva) / (Stock actual + Cantidad nueva)
```

**Endpoint**: `POST /api/v1/articles/{id}/adjust-inventory`
- **Request Body:**
  ```json
  {
    "costo_compra": "13.00",  // Costo de la nueva compra (string, 2 decimales)
    "cantidad": "20.000"       // Cantidad recibida (string, 3 decimales, > 0)
  }
  ```

**Lógica:**
1. Obtener el artículo actual (costo, stock) dentro de una transacción con bloqueo sobre el artículo (evita condición de carrera en ajustes concurrentes)
2. Calcular nuevo costo promedio usando la fórmula
3. Redondear el resultado final a **2 decimales** (precisión monetaria)
4. Actualizar `costo` y `stock` del artículo
5. Actualizar `fecha_actualiza` del artículo
6. Registrar el movimiento en tabla `inventory_movements` (ver RF-014) con `tipo = "entrada"`, `cantidad` positivo, `costo_unitario = costo_compra`

**Ejemplo de cálculo:**
- `stock_actual = 50.000`, `costo_actual = 12.50`
- `cantidad_nueva = 20.000`, `costo_nuevo = 13.00`
- `total_anterior = 50.000 * 12.50 = 625.00`
- `total_nuevo = 20.000 * 13.00 = 260.00`
- `total_final = 625.00 + 260.00 = 885.00`
- `stock_final = 50.000 + 20.000 = 70.000`
- `nuevo_costo_promedio = 885.00 / 70.000 = 12.642857... → 12.64` (redondeo a 2 decimales)
- `costo_total = 70.000 * 12.64 = 884.80`

**Response (200 OK):**
```json
{
  "articulo_id": 1,
  "costo_anterior": "12.50",
  "stock_anterior": "50.000",
  "costo_nuevo": "12.64",
  "stock_nuevo": "70.000",
  "costo_total": "884.80"
}
```

**Restricciones:**
- `costo_compra` debe ser >= 0
- `cantidad` debe ser > 0
- Solo usuarios con rol `admin` pueden ajustar inventario
- Si `stock_actual = 0`, el nuevo costo promedio es `costo_compra` (primera entrada)
- Los ajustes de inventario solo se permiten sobre artículos con `activo = true` (error 409 si está inactivo)
- Cada ajuste genera un movimiento de tipo `entrada` con `cantidad` positivo

---

### RF-013: Alertas de Stock Mínimo
- **Endpoint**: `GET /api/v1/articles/stock-alerts`
- **Descripción**: Lista artículos con `stock <= stock_minimo` y `activo = true`
- **Nota**: si `stock = 0` y `stock_minimo = 0`, la condición `0 <= 0` se cumple y el artículo aparece en alertas
- **Filtros opcionales:**
  - `categoria`: Filtrar por categoría
  - `pagina`, `por_pagina`: Paginación

**Response (200 OK):**
```json
{
  "alertas": [
    {
      "id": 1,
      "codigo": "ART-0001",
      "nombre": "Coca-Cola 600ml",
      "stock": "5.000",
      "stock_minimo": "10.000",
      "unidad_medida": "unidad"
    }
  ],
  "total": 5
}
```

**Comportamiento:**
- Se puede llamar desde el frontend para mostrar alertas al usuario
- Opcional: Mostrar alerta visual en el menú cuando hay artículos por agotarse
- Si no hay alertas, devuelve `"alertas": []` y `"total": 0`

---

### RF-014: Registro de Movimientos de Inventario
**Tabla**: `inventory_movements`

**Campos:**
| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | INTEGER | Primary Key, autoincremental |
| `articulo_id` | INTEGER | Foreign Key → articles.id |
| `tipo` | TEXT | "entrada", "salida", "ajuste" |
| `cantidad` | DECIMAL(15,3) | Cantidad movida (siempre positivo; la dirección la da `tipo`: entrada/salida incrementan/decrementan el stock) |
| `costo_unitario` | DECIMAL(15,2) | Costo por unidad en el momento del movimiento |
| `stock_anterior` | DECIMAL(15,3) | Stock antes del movimiento |
| `stock_nuevo` | DECIMAL(15,3) | Stock después del movimiento |
| `usuario_id` | INTEGER | Foreign Key → users.id (quién registró) |
| `fecha` | DATETIME | Fecha del movimiento (automático, UTC) |
| `referencia` | TEXT | Referencia opcional (ej: "Compra #001", "Venta #001") |

**Índices:**
- `INDEX(articulo_id)`
- `INDEX(usuario_id)`
- `INDEX(fecha)`
- `INDEX(tipo)`

**Endpoints:**
- `GET /api/v1/articles/{id}/movements`: Historial de movimientos de un artículo
- `GET /api/v1/inventory-movements`: Lista todos los movimientos (con filtros)

---

### RF-015: Código de Barras EAN-13
**Validación:**
- Debe ser un **string** de longitud exacta: 13 dígitos (preserva ceros a la izquierda; no se acepta como número numérico)
- Dígito verificador válido (algoritmo EAN-13)
- No duplicado (único en la tabla)

**Funciones de utilidad:**
```python
# Validar EAN-13
def validar_ean13(codigo: str) -> bool:
    if len(codigo) != 13 or not codigo.isdigit():
        return False
    # Calcular dígito verificador
    suma = 0
    for i, digito in enumerate(codigo[:12]):
        multiplicador = 3 if (i + 1) % 2 == 0 else 1
        suma += int(digito) * multiplicador
    verificador = (10 - (suma % 10)) % 10
    return verificador == int(codigo[12])

# Generar dígito verificador para primeros 12 dígitos
def generar_verificador_ean13(prefix: str) -> str:
    if len(prefix) != 12 or not prefix.isdigit():
        raise ValueError("Prefix debe ser 12 dígitos")
    suma = 0
    for i, digito in enumerate(prefix):
        multiplicador = 3 if (i + 1) % 2 == 0 else 1
        suma += int(digito) * multiplicador
    verificador = (10 - (suma % 10)) % 10
    return prefix + str(verificador)
```

**Generación de código EAN-13 aleatorio (`POST /api/v1/articles/generate-barcode`):**
- Se genera un prefix aleatorio de 12 dígitos
- Se calcula el dígito verificador
- Si el código resultante ya existe en la tabla, se reintenta con un nuevo prefix (máximo 10 intentos; si falla, error 422)

---

### RF-016: Exportación/Importación CSV

**Exportación:**
- **Endpoint**: `GET /api/v1/articles/export-csv`
- **Formato**: CSV en español, separador `;`, encoding UTF-8
- **Campos**: id,codigo,codigo_barras,nombre,descripcion,costo,precio,stock,stock_minimo,unidad_medida,categoria,activo
- **Header**: Sí, primera línea con nombres de campos

**Importación:**
- **Endpoint**: `POST /api/v1/articles/import-csv`
- **Request**: Archivo CSV en formato multipart/form-data
- **Formato esperado**: Misma estructura que exportación
- **Comportamiento:**
  - Filas vacías o con columnas faltantes se cuentan como errores
  - Si `id` está presente y existe, **actualiza** el artículo (solo campos mutables: `nombre`, `descripcion`, `costo`, `precio`, `stock`, `stock_minimo`, `unidad_medida`, `categoria`, `activo`; `codigo` y `codigo_barras` no se actualizan)
  - Si `id` no está presente o no existe, **crea** nuevo artículo
  - Si `codigo` o `codigo_barras` ya pertenecen a otro artículo (y no es actualización del mismo), **salta** la fila como error
  - Si `codigo_barras` se proporciona y no es EAN-13 válido, error de fila
  - Retorna resumen: total filas, procesadas, creadas, actualizadas, errores

**Response (200 OK):**
```json
{
  "total_filas": 100,
  "procesadas": 95,
  "creadas": 80,
  "actualizadas": 15,
  "errores": 5,
  "detalles_errores": [
    {"fila": 10, "error": "codigo_barras duplicado: 7501000000013"},
    {"fila": 25, "error": "costo debe ser >= 0"}
  ]
}
```

---

### RF-017: Estadísticas de Inventario
- **Endpoint**: `GET /api/v1/articles/statistics`
- **Fórmulas:**
  - `valor_inventario`: suma de `stock * costo` sobre todos los artículos activos (monto en 2 decimales)
  - `articulos_agotados`: artículos activos con `stock = 0`
  - `articulos_bajo_stock`: artículos activos con `0 < stock <= stock_minimo`
  - `categoria_con_mas_articulos`: categoría con más artículos activos; ante empate, se devuelve la primera alfabéticamente; si no hay artículos activos, `"categoria": null, "cantidad": 0`
- **Response (200 OK):**
```json
{
  "total_articulos": 150,
  "total_activos": 140,
  "total_inactivos": 10,
  "valor_inventario": "25000.50",
  "articulos_agotados": 5,
  "articulos_bajo_stock": 12,
  "categoria_con_mas_articulos": {
    "categoria": "Bebidas",
    "cantidad": 45
  }
}
```

---

## Requisitos No Funcionales

### NF-001: Desempeño
- Listado de artículos con paginación debe responder en < 200ms para 1000 artículos
- Búsqueda por código/código de barras debe ser O(1) o O(log n)

### NF-002: Precisión
- Todos los cálculos monetarios usan `Decimal` (no `float`)
- Costo promedio ponderado se calcula con precisión de 2 decimales
- Stock se maneja con precisión de 3 decimales

### NF-003: Seguridad
- Validación estricta de EAN-13 (no se aceptan otros formatos)
- No se permite stock negativo
- Costos y precios nunca negativos

---

## Variables de Entorno

| Variable | Descripción | Tipo | Valor por defecto | Requerido |
|----------|-------------|------|-------------------|-----------|
| `INVENTARIO_DECIMAL_PLACES` | Decimales para stock (solo afecta a campos de stock; montos siempre 2 decimales) | integer | 3 | No |
| `VENTASPOS_DB_PATH` | Ruta del archivo SQLite. Windows: `%APPDATA%\VentasPOS\ventaspos.db`; Linux: `~/.local/share/VentasPOS/ventaspos.db` | string | (ver descripción) | No |
| `VENTASPOS_MIGRATIONS_DIR` | Carpeta de migraciones versionadas | string | `backend/app/migrations` | No |

---

## Estructura de la Base de Datos

### Diagrama ER
```
┌─────────────────────────────────────────┐
│             articles                   │
├─────────────────────────────────────────┤
│ PK id: INTEGER                           │
│    codigo: TEXT (UNIQUE)                │
│    codigo_barras: TEXT (UNIQUE)         │
│    nombre: TEXT                         │
│    descripcion: TEXT                    │
│    costo: DECIMAL(15,2)                 │
│    precio: DECIMAL(15,2)                │
│    stock: DECIMAL(15,3)                 │
│    stock_minimo: DECIMAL(15,3)          │
│    unidad_medida: TEXT                   │
│    categoria: TEXT                       │
│    activo: BOOLEAN                      │
│    fecha_creacion: DATETIME             │
│    fecha_actualiza: DATETIME            │
└─────────────────────────────────────────┘
       │
       │ 1
       ▼ *
┌─────────────────────────────────────────┐
│         inventory_movements              │
├─────────────────────────────────────────┤
│ PK id: INTEGER                           │
│ FK articulo_id: INTEGER                 │
│    tipo: TEXT (entrada/salida/ajuste)   │
│    cantidad: DECIMAL(15,3)              │
│    costo_unitario: DECIMAL(15,2)        │
│    stock_anterior: DECIMAL(15,3)         │
│    stock_nuevo: DECIMAL(15,3)           │
│ FK usuario_id: INTEGER                 │
│    fecha: DATETIME                      │
│    referencia: TEXT                     │
└─────────────────────────────────────────┘
```

### Tablas

#### articles
| Columna | Tipo | Nulo | Default | Descripción |
|---------|------|------|---------|-------------|
| `id` | INTEGER | NO | - | Primary Key, autoincremental |
| `codigo` | TEXT | NO | - | Código interno único (ej: ART-001) |
| `codigo_barras` | TEXT | YES | NULL | Código de barras EAN-13 (único) |
| `nombre` | TEXT | NO | - | Nombre del artículo |
| `descripcion` | TEXT | YES | NULL | Descripción opcional |
| `costo` | DECIMAL(15,2) | NO | - | Costo de compra |
| `precio` | DECIMAL(15,2) | NO | - | Precio de venta |
| `stock` | DECIMAL(15,3) | NO | 0.000 | Stock actual |
| `stock_minimo` | DECIMAL(15,3) | NO | 0.000 | Stock mínimo para alertas |
| `unidad_medida` | TEXT | NO | - | Unidad de medida |
| `categoria` | TEXT | YES | NULL | Categoría del artículo |
| `activo` | BOOLEAN | NO | true | Si el artículo está activo |
| `fecha_creacion` | DATETIME | NO | `CURRENT_TIMESTAMP` | Fecha de creación |
| `fecha_actualiza` | DATETIME | YES | NULL | Fecha de última actualización |

**Índices:**
- `UNIQUE(codigo)`
- `UNIQUE(codigo_barras)`
- `INDEX(nombre)`
- `INDEX(categoria)`
- `INDEX(activo)`

#### inventory_movements
| Columna | Tipo | Nulo | Default | Descripción |
|---------|------|------|---------|-------------|
| `id` | INTEGER | NO | - | Primary Key, autoincremental |
| `articulo_id` | INTEGER | NO | - | Foreign Key → articles.id |
| `tipo` | TEXT | NO | - | Tipo: "entrada", "salida", "ajuste" |
| `cantidad` | DECIMAL(15,3) | NO | - | Cantidad (positivo/negativo) |
| `costo_unitario` | DECIMAL(15,2) | NO | - | Costo por unidad |
| `stock_anterior` | DECIMAL(15,3) | NO | - | Stock antes del movimiento |
| `stock_nuevo` | DECIMAL(15,3) | NO | - | Stock después del movimiento |
| `usuario_id` | INTEGER | NO | - | Foreign Key → users.id |
| `fecha` | DATETIME | NO | `CURRENT_TIMESTAMP` | Fecha del movimiento |
| `referencia` | TEXT | YES | NULL | Referencia opcional |

---

## Endpoints de la API

### Artículos
| Método | Ruta | Descripción | Requiere Auth | Rol requerido |
|--------|------|-------------|---------------|---------------|
| GET | `/api/v1/articles` | Listar artículos (paginado) | Sí | admin, vendedor |
| GET | `/api/v1/articles/{id}` | Obtener artículo por ID | Sí | admin, vendedor |
| POST | `/api/v1/articles` | Crear artículo | Sí | admin |
| PUT | `/api/v1/articles/{id}` | Actualizar artículo | Sí | admin |
| DELETE | `/api/v1/articles/{id}` | Eliminar artículo | Sí | admin |
| GET | `/api/v1/articles/search-by-barcode/{codigo_barras}` | Buscar por código de barras | Sí | admin, vendedor |
| GET | `/api/v1/articles/stock-alerts` | Artículos con stock bajo | Sí | admin, vendedor |
| GET | `/api/v1/articles/statistics` | Estadísticas de inventario | Sí | admin, vendedor |
| POST | `/api/v1/articles/{id}/adjust-inventory` | Ajustar inventario (entrada) | Sí | admin |
| GET | `/api/v1/articles/export-csv` | Exportar CSV | Sí | admin |
| POST | `/api/v1/articles/import-csv` | Importar CSV | Sí | admin |

### Movimientos de Inventario
| Método | Ruta | Descripción | Requiere Auth | Rol requerido |
|--------|------|-------------|---------------|---------------|
| GET | `/api/v1/articles/{id}/movements` | Historial de un artículo | Sí | admin, vendedor |
| GET | `/api/v1/inventory-movements` | Lista todos los movimientos | Sí | admin |

### Código de Barras
| Método | Ruta | Descripción | Requiere Auth | Rol requerido |
|--------|------|-------------|---------------|---------------|
| POST | `/api/v1/articles/generate-barcode` | Generar EAN-13 aleatorio | Sí | admin |

---

## Reglas de Negocio

1. **Código único**: No pueden existir dos artículos con el mismo `codigo` o `codigo_barras`
2. **Costo positivo**: `costo` y `precio` siempre >= 0, exactamente 2 decimales
3. **Stock no negativo**: `stock` y `stock_minimo` siempre >= 0, exactamente 3 decimales
4. **EAN-13 válido**: Si se proporciona `codigo_barras`, debe ser string de 13 dígitos válido según algoritmo EAN-13
5. **Promedio ponderado**: El costo promedio se recalcula en cada ajuste de inventario; el resultado se redondea a 2 decimales
6. **Movimientos**: Cada cambio de stock genera un registro en `inventory_movements` con `cantidad` siempre positivo y `tipo` indicando la dirección (`entrada`, `salida`, `ajuste`)
7. **Eliminación**: Un artículo con movimientos de inventario registrados **no puede eliminarse físicamente**; se marca como `activo = false`. Un artículo sin movimientos puede eliminarse físicamente
8. **Actualización de código**: No se permite cambiar `codigo` o `codigo_barras` de un artículo existente (campos inmutables)
9. **Unidad de medida**: String libre de hasta 20 caracteres (ejemplos: "unidad", "kg", "g", "litro", "ml", "caja", "paquete")
10. **Salida de stock**: Una salida o ajuste negativo no puede dejar el stock por debajo de 0 (error 422)
11. **Artículo inactivo**: No se permiten movimientos de inventario ni ajustes sobre artículos con `activo = false` (error 409)
12. **Fechas UTC**: Todas las fechas se manejan en UTC y se devuelven en formato ISO 8601 con sufijo `Z`

---

## Dependencias

- **Backend**: FastAPI, SQLAlchemy, **Decimal** (Pydantic viene incluido con FastAPI; no se añade como dependencia nueva)
- **Base de datos**: SQLite con SQLAlchemy ORM
- **Validación**: Pydantic (proporcionado por FastAPI)
- **Tests**: pytest, httpx
- **CSV**: Python estándar (csv module)
- **Depende de**: Spec 001 (Autenticación y Gestión de Usuarios)

---
## Arquitectura y Capas

**Capa de servicios (regla de negocio):** Toda regla de negocio (cálculo de promedio ponderado, validaciones, secuencias de código, redondeos) vive en `backend/app/services/` y se expone por endpoints de FastAPI. La UI Flet es una capa delgada de presentación que solo consume la API.

**Persistencia:** SQLite con migraciones versionadas en `backend/app/migrations`. El archivo de base de datos vive en `%APPDATA%\VentasPOS\ventaspos.db` (Windows) o `~/.local/share/VentasPOS/ventaspos.db` (Linux), configurable mediante `VENTASPOS_DB_PATH`.

---

## Notas de Implementación

1. **Decimal**: Usar `from decimal import Decimal` para todos los cálculos monetarios y de stock
   ```python
   from decimal import Decimal, getcontext
   getcontext().prec = 20  # Precisión suficiente
   
   # Ejemplo de cálculo de promedio ponderado
   stock_actual = Decimal('50.000')
   costo_actual = Decimal('12.50')
   cantidad_nueva = Decimal('20.000')
   costo_nuevo = Decimal('13.00')
   
   total_anterior = stock_actual * costo_actual
   total_nuevo = cantidad_nueva * costo_nuevo
   total_final = total_anterior + total_nuevo
   stock_final = stock_actual + cantidad_nueva
   nuevo_costo_promedio = total_final / stock_final
   ```

2. **EAN-13**: Implementar validación y generación como se muestra en RF-015

3. **Movimientos de inventario**: Registrar automáticamente en cada operación que cambie el stock

4. **Búsqueda**: Usar `LIKE` para búsqueda por nombre, `=` para búsqueda exacta por código/código de barras

5. **CSV**: Usar `csv` module de Python estándar, encoding UTF-8, separador `;`

---

## Criterios de Aceptación

### Artículos
- [x] CRUD de artículos funciona correctamente
- [x] Validaciones de campos funcionan (nombre, costo, precio, stock)
- [x] Código interno se autogenera si no se proporciona
- [x] EAN-13 se valida correctamente
- [x] No se permiten códigos duplicados

### Inventario
- [x] Costo promedio ponderado se calcula correctamente
- [x] Stock se actualiza correctamente en ajustes de inventario
- [x] Movimientos de inventario se registran correctamente
- [x] Historial de movimientos es accesible
- [ ] Desde el listado de artículos, el administrador puede abrir el ajuste del artículo seleccionado mediante la acción "Ajustar"

### Alertas
- [x] Alertas de stock mínimo funcionan
- [x] Se pueden filtrar alertas por categoría

### CSV
- [x] Exportación CSV funciona con formato correcto
- [x] Importación CSV crea/actualiza artículos correctamente
- [x] Importación maneja errores correctamente

### Código de Barras
- [x] Validación de EAN-13 funciona
- [x] Búsqueda por código de barras funciona
- [x] Generación de EAN-13 funciona

### Tests
- [x] Tests unitarios cubren todos los casos de uso en `backend/tests/`
- [x] Tests de integración cubren flujos completos en `backend/tests/`
- [x] Pruebas de integración de UI en `frontend/tests/` corriendo con `pytest -q frontend/tests`
- [x] `pytest -q` pasa sin errores
- [x] `pytest -q frontend/tests` pasa sin errores
