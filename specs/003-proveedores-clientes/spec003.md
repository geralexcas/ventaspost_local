# Spec 003: Proveedores y Clientes

**Versión**: 1.0 (cerrada)

> Nota: los campos fiscales y bancarios del proveedor (`nit`, `bank_account`) y el renombrado a inglés de la tabla `proveedores` se especifican en la **spec 006**. Esta spec conserva el alcance original.

## Descripción
Gestión de proveedores y clientes del negocio, incluyendo CRUD completo, relaciones con artículos y controle de crédito. Soporte para códigos de barras EAN-13 y cálculos de valoración de inventario.

## Alcance
- Modelo `Proveedor` con campos: nombre, contacto, teléfono, email, dirección, condiciones de pago, fecha_creación
- Modelo `Cliente` con campos: nombre, contacto, teléfono, email, dirección, límite de crédito, activo, fecha_creación
- Relaciones: un cliente puede tener muchas ventas, un proveedor puede proveer muchos artículos
- Validaciones: RFC/CURP opcionales, formato de correo, CNPJ/CPF para brasileños
- Búsqueda y filtrado por nombre, estado activo/inactivo

## Requisitos Funcionales

### RF-010: Gestión de Proveedores
- **Endpoint**: `POST /api/v1/proveedores` - Crear proveedor (solo admin)
- **Endpoint**: `GET /api/v1/proveedores` - Listar proveedores (solo admin)
- **Endpoint**: `GET /api/v1/proveedores/{id}` - Obtener proveedor por ID (solo admin)
- **Endpoint**: `PUT /api/v1/proveedores/{id}` - Actualizar proveedor (solo admin)
- **Endpoint**: `DELETE /api/v1/proveedores/{id}` - Eliminar proveedor (solo admin)
- Restricción: No se puede eliminar un proveedor que tenga artículos asociados

### RF-011: Gestión de Clientes
- **Endpoint**: `POST /api/v1/clientes` - Crear cliente (solo admin)
- **Endpoint**: `GET /api/v1/clientes` - Listar clientes (solo admin y vendedor)
- **Endpoint**: `GET /api/v1/clientes/{id}` - Obtener cliente por ID (solo admin y vendedor)
- **Endpoint**: `PUT /api/v1/clientes/{id}` - Actualizar cliente (solo admin)
- **Endpoint**: `DELETE /api/v1/clientes/{id}` - Eliminar cliente (solo admin)
- Restricción: No se puede desactivar el último cliente activo

### RF-012: Búsqueda y Filtros
- Buscar proveedores por nombre o RFC
- Buscar clientes por nombre o RFC
- Filtrar clientes por estado activo/inactivo

### RF-013: Integración con Inventario
- Un proveedor puede tener muchos artículos
- Un cliente puede estar asociado a muchas ventas
- Validación de existencia de proveedor al crear artículo

## Variables de Entorno
| Variable | Descripción | Tipo | Valor por defecto | Requerido |
|----------|-------------|------|-------------------|-----------|
| `PROVEEDOR_CORREO_DEFAULT` | Correo por defecto para notificaciones | string | `sistema@ventaspos.local` | No |
| `LIMITE_CREDITO_DEFAULT` | Límite de crédito por defecto para nuevos clientes | float | `0.0` | No |

## Endpoints de la API

### Proveedores (solo admin)
| Método | Ruta | Descripción | Rol |
|--------|------|-------------|-----|
| POST | `/api/v1/proveedores` | Crear nuevo proveedor | admin |
| GET | `/api/v1/proveedores` | Listar todos los proveedores | admin |
| GET | `/api/v1/proveedores/{id}` | Obtener proveedor por ID | admin |
| PUT | `/api/v1/proveedores/{id}` | Actualizar proveedor | admin |
| DELETE | `/api/v1/proveedores/{id}` | Eliminar proveedor | admin |

### Clientes
| Método | Ruta | Descripción | Rol |
|--------|------|-------------|-----|
| POST | `/api/v1/clientes` | Crear nuevo cliente | admin |
| GET | `/api/v1/clientes` | Listar todos los clientes | admin, vendedor |
| GET | `/api/v1/clientes/{id}` | Obtener cliente por ID | admin, vendedor |
| PUT | `/api/v1/clientes/{id}` | Actualizar cliente | admin |
| DELETE | `/api/v1/clientes/{id}` | Eliminar cliente | admin |

## Criterios de Aceptación
- [x] Modelos Proveedor y Cliente creados con todos los campos requeridos
- [x] Migraciones aplicadas correctamente
- [x] Endpoints CRUD funcional para proveedores (solo admin)
- [x] Endpoints CRUD funcional para clientes (admin y vendedor)
- [x] Validaciones de formato de correo funcionan
- [x] No se puede eliminar proveedor con artículos asociados
- [x] Tests cubren todos los casos de uso
- [x] `pytest -q` pasa sin errores