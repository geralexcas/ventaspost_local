# Spec 002: Gestión de Artículos e Inventario

## Descripción
Sistema de gestión de artículos con inventario en tiempo real, valoración a **promedio ponderado**, control de stock mínimo y alertas de productos por agotarse. Incluye soporte para **códigos de barras EAN-13** opcional y exportación/importación CSV para el catálogo de productos.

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
- **Endpoint**: `POST /api/v1/articulos` (crear)
- **Endpoint**: `GET /api/v1/articulos` (listar con paginación)
- **Endpoint**: `GET /api/v1/articulos/{id}` (obtener por ID)
- **Endpoint**: `PUT /api/v1/articulos/{id}` (actualizar)
- **Endpoint**: `DELETE /api/v1/articulos/{id}` (eliminar)

**Campos del artículo:**
| Campo | Tipo | Requerido | Descripción |
|-------|------|-----------|-------------|
| `id` | INTEGER | No | Primary Key, autoincremental |
| `codigo` | TEXT | No | Código interno único (ej: ART-001). Autogenerado si no se proporciona |
| `codigo_barras` | TEXT | No | Código de barras EAN-13 (13 dígitos). Único, opcional |
| `nombre` | TEXT | **Sí** | Nombre del artículo (máx 200 caracteres) |
| `descripcion` | TEXT | No | Descripción opcional (máx 500 caracteres) |
| `costo` | DECIMAL(15,2) | **Sí** | Costo de compra (valor monetario, >= 0) |
| `precio` | DECIMAL(15,2) | **Sí** | Precio de venta (valor monetario, >= 0) |
| `stock` | DECIMAL(15,3) | No | Stock actual (default: 0.000). Usar DECIMAL para permitir unidades fraccionarias |
| `stock_minimo` | DECIMAL(15,3) | No | Stock mínimo para alertas (default: 0.000) |
| `unidad_medida` | TEXT | **Sí** | Unidad de medida (ej: "unidad", "kg", "litro", "caja") |
| `categoria` | TEXT | No | Categoría del artículo (ej: "Bebidas", "Electrónicos") |
| `activo` | BOOLEAN | No | Si el artículo está activo (default: true) |
| `fecha_creacion` | DATETIME | No | Fecha de creación (automático) |
| `fecha_actualiza` | DATETIME | No | Fecha de última actualización |

**Validaciones:**
- `nombre`: No vacío, máximo 200 caracteres
- `costo`: >= 0, máximo 2 decimales
- `precio`: >= 0, máximo 2 decimales
- `stock`: >= 0, máximo 3 decimales (para unidades fraccionarias)
- `stock_minimo`: >= 0, máximo 3 decimales
- `unidad_medida`: No vacío, máximo 20 caracteres
- `codigo_barras`: Si se proporciona, debe ser válido EAN-13 (13 dígitos, último es dígito verificador)

**Response (200 OK)**:
```json
{
  "id": 1,
  "codigo": "ART-001",
  "codigo_barras": "7501000000013",
  "nombre": "Coca-Cola 600ml",
  "descripcion": "Refresco de cola",
  "costo": 12.50,
  "precio": 18.00,
  "stock": 50.000,
  "stock_minimo": 10.000,
  "unidad_medida": "unidad",
  "categoria": "Bebidas",
  "activo": true,
  "fecha_creacion": "2024-12-31T10:00:00Z",
  "fecha_actualiza": "2024-12-31T10:00:00Z"
}
```

---

### RF-011: Búsqueda y Filtrado de Artículos
- **Endpoint**: `GET /api/v1/articulos`
- **Parámetros de consulta opcionales:**
  - `nombre`: Búsqueda por nombre (LIKE, case-insensitive)
  - `codigo`: Búsqueda exacta por código interno
  - `codigo_barras`: Búsqueda exacta por código de barras
  - `categoria`: Filtrar por categoría
  - `activo`: Filtrar por estado (true/false)
  - `stock_min`: Filtrar artículos con stock >= X
  - `stock_max`: Filtrar artículos con stock <= X
  - `page`: Número de página (default: 1)
  - `per_page`: Elementos por página (default: 50, máximo: 100)

**Response (200 OK):**
```json
{
  "articulos": [
    {
      "id": 1,
      "codigo": "ART-001",
      "codigo_barras": "7501000000013",
      "nombre": "Coca-Cola 600ml",
      "costo": 12.50,
      "precio": 18.00,
      "stock": 50.000,
      "stock_minimo": 10.000,
      "unidad_medida": "unidad"
    }
  ],
  "total": 100,
  "page": 1,
  "per_page": 50,
  "total_pages": 2
}
```

---

### RF-012: Valoración de Inventario (Promedio Ponderado)
**Concepto**: El costo promedio de un artículo se recalcula cada vez que se recibe una nueva compra, usando la fórmula:

```
Nuevo costo promedio = (Costo actual * Stock actual + Costo nuevo * Cantidad nueva) / (Stock actual + Cantidad nueva)
```

**Endpoint**: `POST /api/v1/articulos/{id}/ajustar-inventario`
- **Request Body:**
  ```json
  {
    "costo_compra": 13.00,  // Costo de la nueva compra
    "cantidad": 20.000       // Cantidad recibida
  }
  ```

**Lógica:**
1. Obtener el artículo actual (costo, stock)
2. Calcular nuevo costo promedio usando la fórmula
3. Actualizar `costo` y `stock` del artículo
4. Registrar el movimiento en tabla `movimientos_inventario` (ver RF-014)

**Response (200 OK):**
```json
{
  "articulo_id": 1,
  "costo_anterior": 12.50,
  "stock_anterior": 50.000,
  "costo_nuevo": 12.70,
  "stock_nuevo": 70.000,
  "costo_total": 889.00
}
```

**Restricciones:**
- `costo_compra` debe ser >= 0
- `cantidad` debe ser > 0
- Solo usuarios con rol `admin` pueden ajustar inventario

---

### RF-013: Alertas de Stock Mínimo
- **Endpoint**: `GET /api/v1/articulos/alertas-stock`
- **Descripción**: Lista artículos con `stock <= stock_minimo` y `activo = true`
- **Filtros opcionales:**
  - `categoria`: Filtrar por categoría
  - `page`, `per_page`: Paginación

**Response (200 OK):**
```json
{
  "alertas": [
    {
      "id": 1,
      "codigo": "ART-001",
      "nombre": "Coca-Cola 600ml",
      "stock": 5.000,
      "stock_minimo": 10.000,
      "unidad_medida": "unidad"
    }
  ],
  "total": 5
}
```

**Comportamiento:**
- Se puede llamar desde el frontend para mostrar alertas al usuario
- Opcional: Mostrar alerta visual en el menú cuando hay artículos por agotarse

---

### RF-014: Registro de Movimientos de Inventario
**Tabla**: `movimientos_inventario`

**Campos:**
| Campo | Tipo | Descripción |
|-------|------|-------------|
| `id` | INTEGER | Primary Key, autoincremental |
| `articulo_id` | INTEGER | Foreign Key → articulos.id |
| `tipo` | TEXT | "entrada", "salida", "ajuste" |
| `cantidad` | DECIMAL(15,3) | Cantidad movida (positivo para entrada, negativo para salida) |
| `costo_unitario` | DECIMAL(15,2) | Costo por unidad en el momento del movimiento |
| `stock_anterior` | DECIMAL(15,3) | Stock antes del movimiento |
| `stock_nuevo` | DECIMAL(15,3) | Stock después del movimiento |
| `usuario_id` | INTEGER | Foreign Key → usuarios.id (quién registró) |
| `fecha` | DATETIME | Fecha del movimiento (automático, UTC) |
| `referencia` | TEXT | Referencia opcional (ej: "Compra #001", "Venta #001") |

**Índices:**
- `INDEX(articulo_id)`
- `INDEX(usuario_id)`
- `INDEX(fecha)`
- `INDEX(tipo)`

**Endpoints:**
- `GET /api/v1/articulos/{id}/movimientos`: Historial de movimientos de un artículo
- `GET /api/v1/movimientos-inventario`: Lista todos los movimientos (con filtros)

---

### RF-015: Código de Barras EAN-13
**Validación:**
- Longitud exacta: 13 dígitos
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

**Endpoints:**
- `POST /api/v1/articulos/generar-codigo-barras`: Genera un código EAN-13 aleatorio
- `GET /api/v1/articulos/buscar-por-barras/{codigo_barras}`: Buscar artículo por código de barras

---

### RF-016: Exportación/Importación CSV

**Exportación:**
- **Endpoint**: `GET /api/v1/articulos/exportar-csv`
- **Formato**: CSV en español, separador `;`, encoding UTF-8
- **Campos**: id,codigo,codigo_barras,nombre,descripcion,costo,precio,stock,stock_minimo,unidad_medida,categoria,activo
- **Header**: Sí, primera línea con nombres de campos

**Importación:**
- **Endpoint**: `POST /api/v1/articulos/importar-csv`
- **Request**: Archivo CSV en formato multipart/form-data
- **Formato esperado**: Misma estructura que exportación
- **Comportamiento:**
  - Si `id` está presente y existe, **actualiza** el artículo
  - Si `id` no está presente o no existe, **crea** nuevo artículo
  - Si `codigo` o `codigo_barras` ya existen (y no es actualización), **salta** la fila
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
- **Endpoint**: `GET /api/v1/articulos/estadisticas`
- **Response (200 OK):**
```json
{
  "total_articulos": 150,
  "total_activos": 140,
  "total_inactivos": 10,
  "valor_inventario": 25000.50,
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
| `INVENTARIO_DECIMAL_PLACES` | Decimales para stock | integer | 3 | No |

---

## Estructura de la Base de Datos

### Diagrama ER
```
┌─────────────────────────────────────────┐
│             articulos                  │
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
│         movimientos_inventario           │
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

#### articulos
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

#### movimientos_inventario
| Columna | Tipo | Nulo | Default | Descripción |
|---------|------|------|---------|-------------|
| `id` | INTEGER | NO | - | Primary Key, autoincremental |
| `articulo_id` | INTEGER | NO | - | Foreign Key → articulos.id |
| `tipo` | TEXT | NO | - | Tipo: "entrada", "salida", "ajuste" |
| `cantidad` | DECIMAL(15,3) | NO | - | Cantidad (positivo/negativo) |
| `costo_unitario` | DECIMAL(15,2) | NO | - | Costo por unidad |
| `stock_anterior` | DECIMAL(15,3) | NO | - | Stock antes del movimiento |
| `stock_nuevo` | DECIMAL(15,3) | NO | - | Stock después del movimiento |
| `usuario_id` | INTEGER | NO | - | Foreign Key → usuarios.id |
| `fecha` | DATETIME | NO | `CURRENT_TIMESTAMP` | Fecha del movimiento |
| `referencia` | TEXT | YES | NULL | Referencia opcional |

---

## Endpoints de la API

### Artículos
| Método | Ruta | Descripción | Requiere Auth | Rol requerido |
|--------|------|-------------|---------------|---------------|
| GET | `/api/v1/articulos` | Listar artículos (paginado) | Sí | admin, vendedor |
| GET | `/api/v1/articulos/{id}` | Obtener artículo por ID | Sí | admin, vendedor |
| POST | `/api/v1/articulos` | Crear artículo | Sí | admin |
| PUT | `/api/v1/articulos/{id}` | Actualizar artículo | Sí | admin |
| DELETE | `/api/v1/articulos/{id}` | Eliminar artículo | Sí | admin |
| GET | `/api/v1/articulos/buscar-por-barras/{codigo_barras}` | Buscar por código de barras | Sí | admin, vendedor |
| GET | `/api/v1/articulos/alertas-stock` | Artículos con stock bajo | Sí | admin, vendedor |
| GET | `/api/v1/articulos/estadisticas` | Estadísticas de inventario | Sí | admin, vendedor |
| POST | `/api/v1/articulos/{id}/ajustar-inventario` | Ajustar inventario (entrada) | Sí | admin |
| GET | `/api/v1/articulos/exportar-csv` | Exportar CSV | Sí | admin |
| POST | `/api/v1/articulos/importar-csv` | Importar CSV | Sí | admin |

### Movimientos de Inventario
| Método | Ruta | Descripción | Requiere Auth | Rol requerido |
|--------|------|-------------|---------------|---------------|
| GET | `/api/v1/articulos/{id}/movimientos` | Historial de un artículo | Sí | admin, vendedor |
| GET | `/api/v1/movimientos-inventario` | Lista todos los movimientos | Sí | admin |

### Código de Barras
| Método | Ruta | Descripción | Requiere Auth | Rol requerido |
|--------|------|-------------|---------------|---------------|
| POST | `/api/v1/articulos/generar-codigo-barras` | Generar EAN-13 aleatorio | Sí | admin |

---

## Reglas de Negocio

1. **Código único**: No pueden existir dos artículos con el mismo `codigo` o `codigo_barras`
2. **Costo positivo**: `costo` y `precio` siempre >= 0
3. **Stock no negativo**: `stock` y `stock_minimo` siempre >= 0
4. **EAN-13 válido**: Si se proporciona `codigo_barras`, debe ser válido según algoritmo EAN-13
5. **Promedio ponderado**: El costo promedio se recalcula automáticamente en cada ajuste de inventario
6. **Movimientos**: Cada cambio de stock genera un registro en `movimientos_inventario`
7. **Eliminación**: Un artículo **no puede ser eliminado** si tiene movimientos de inventario registrados (para preservar historial). En su lugar, se marca como `activo = false`
8. **Actualización de código**: No se permite cambiar `codigo` o `codigo_barras` de un artículo existente (para preservar referencias)
9. **Unidad de medida**: Valores permitidos: "unidad", "kg", "g", "litro", "ml", "caja", "paquete", o cualquier string de hasta 20 caracteres

---

## Dependencias

- **Backend**: FastAPI, SQLAlchemy, **Decimal**
- **Base de datos**: SQLite con SQLAlchemy ORM
- **Validación**: Pydantic
- **Tests**: pytest, httpx
- **CSV**: Python estándar (csv module)
- **Depende de**: Spec 001 (Autenticación y Gestión de Usuarios)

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
- [ ] CRUD de artículos funciona correctamente
- [ ] Validaciones de campos funcionan (nombre, costo, precio, stock)
- [ ] Código interno se autogenera si no se proporciona
- [ ] EAN-13 se valida correctamente
- [ ] No se permiten códigos duplicados

### Inventario
- [ ] Costo promedio ponderado se calcula correctamente
- [ ] Stock se actualiza correctamente en ajustes de inventario
- [ ] Movimientos de inventario se registran correctamente
- [ ] Historial de movimientos es accesible

### Alertas
- [ ] Alertas de stock mínimo funcionan
- [ ] Se pueden filtrar alertas por categoría

### CSV
- [ ] Exportación CSV funciona con formato correcto
- [ ] Importación CSV crea/actualiza artículos correctamente
- [ ] Importación maneja errores correctamente

### Código de Barras
- [ ] Validación de EAN-13 funciona
- [ ] Búsqueda por código de barras funciona
- [ ] Generación de EAN-13 funciona

### Tests
- [ ] Tests unitarios cubren todos los casos de uso
- [ ] Tests de integración cubren flujos completos
- [ ] `pytest -q` pasa sin errores
