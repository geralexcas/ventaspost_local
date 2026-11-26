# Plan de Implementación - Spec 003: Proveedores y Clientes

## 📌 Metadatos
- **Spec**: 003-proveedores-clientes
- **Versión**: 1.0 (Propuesta)
- **Estado**: Pendiente de inicio
- **Dependencias**: FastAPI, SQLAlchemy, pytest, httpx

---

## 🎯 Objetivo
Implementar la gestión de proveedores y clientes para la aplicación VentasPOS Local, extendiendo el sistema de autenticación y gestión de usuarios de la Spec 001. Los proveedores y clientes son entidades maestras que se relacionan con artículos y ventas respectivamente.

---

## 📦 Módulos y Estructura

### Backend (`backend/app/`)
#### 1. **Modelos de Datos** *(RF-010, RF-011, RF-012, RF-013)*
**Ubicación**: `backend/app/models/`
**Responsabilidad**: Definir la estructura de la base de datos para proveedores y clientes

| Módulo | Archivo | RF Relacionadas | Descripción |
|--------|--------|-----------------|-------------|
| **Proveedor** | `proveedor.py` | RF-010, RF-013 | Define proveedores con nombre, contacto, condiciones de pago |
| **Cliente** | `cliente.py` | RF-011, RF-012, RF-013 | Define clientes con nombre, contacto, límite de crédito |

**Decisiones**:
- ✅ **Usar SQLAlchemy ORM** (constitución: Punto 3)
- ✅ **Nombres de tablas en minúsculas** (convenio SQL)
- ✅ **Claves foráneas explícitas** (integridad referencial)
- ✅ **Mismo patrón que Role/User** para consistencia

---

#### 2. **Migraciones** *(RF-010, RF-011, RF-012, RF-013)*
**Ubicación**: `backend/app/migrations/`
**Responsabilidad**: Scripts versionados para crear tablas de proveedores y clientes

| Módulo | Archivo | RF Relacionadas | Descripción |
|--------|---------|-----------------|-------------|
| **Migración proveedor** | `005_create_proveedores.py` | RF-010 | Tabla proveedores con campos completos |
| **Migración cliente** | `006_create_clientes.py` | RF-011 | Tabla clientes con campos completos |

**Decisiones**:
- ✅ **Siguiente número en la secuencia de migraciones** (después de 004)
- ✅ **Scripts idempotentes** con `IF NOT EXISTS` donde sea posible
- ✅ **Mismo estilo que migraciones 001-004**

---

#### 3. **Servicios** *(RF-010, RF-011, RF-012)*
**Ubicación**: `backend/app/services/`
**Responsabilidad**: Lógica de negocio para proveedores y clientes

| Módulo | Archivo | RF Relacionadas | Descripción |
|--------|---------|-----------------|-------------|
| **Proveedor** | `proveedores.py` | RF-010, RF-012 | CRUD, validaciones, búsquedas |
| **Cliente** | `clientes.py` | RF-011, RF-012 | CRUD, validaciones, búsquedas |

**Decisiones**:
- ✅ **Mismo patrón que servicios de auth/users**
- ✅ **Validaciones centralizadas** (email, RFC, CNPJ/CPF)
- ✅ **Métodos de búsqueda** por nombre y otros campos

---

#### 4. **Rutas (API)** *(Todas las RF)*
**Ubicación**: `backend/app/routes/`
**Responsabilidad**: Endpoints HTTP (FastAPI)

| Módulo | Archivo | RF Relacionadas | Endpoints |
|--------|---------|-----------------|-----------|
| **Proveedores** | `proveedores.py` | RF-010, RF-012 | `POST`, `GET`, `GET/{id}`, `PUT`, `DELETE` |
| **Clientes** | `clientes.py` | RF-011, RF-012 | `POST`, `GET`, `GET/{id}`, `PUT`, `DELETE` |

**Decisiones**:
- ✅ **Prefijo `/api/v1/`** para versionado
- ✅ **Mismo patrón que rutas de usuarios**
- ✅ **Permisos de rol**: admin para ambos, vendedor solo lecturas de clientes

---

#### 5. **Aplicación Principal** *(Todas las RF)*
**Ubicación**: `backend/app/main.py`
**Responsabilidad**: Configuración de FastAPI, middleware, startup

| Componente | RF Relacionadas | Descripción |
|------------|-----------------|-------------|
| **Routers incluídos** | Todas | Incluir routers de proveedores y clientes |
| **Health check** | - | Mantener endpoint existente |

**Decisiones**:
- ✅ **Incluir routers** en el evento startup o configuración principal
- ✅ **Mantenimiento de compatibilidad** con versión 1.0.0

---

## 🗃️ Modelo de Datos

### Tabla `proveedores`
| Columna | Tipo | Nulo | Default | Descripción | RF |
|---------|------|------|---------|-------------|----|
| `id` | INTEGER | NO | - | Primary Key, autoincremental | RF-010 |
| `nombre` | TEXT | NO | - | Nombre del proveedor | RF-010 |
| `contacto` | TEXT | YES | NULL | Persona de contacto | RF-010 |
| `telefono` | TEXT | YES | NULL | Teléfono del proveedor | RF-010 |
| `email` | TEXT | YES | NULL | Correo electrónico del proveedor | RF-012 |
| `direccion` | TEXT | YES | NULL | Dirección del proveedor | RF-010 |
| `condiciones_pago` | TEXT | YES | NULL | Plazos de pago (ej: "30 dias") | RF-010 |
| `activo` | BOOLEAN | NO | 1 | Estado del proveedor | RF-010 |
| `fecha_creacion` | DATETIME | NO | NOW | Fecha de creación | RF-010 |

**Índices**:
- `UNIQUE(nombre)` - Nombre único del proveedor
- `INDEX(activo)` - Para consultas por proveedores activos

### Tabla `clientes`
| Columna | Tipo | Nulo | Default | Descripción | RF |
|---------|------|------|---------|-------------|----|
| `id` | INTEGER | NO | - | Primary Key, autoincremental | RF-011 |
| `nombre` | TEXT | NO | - | Nombre del cliente | RF-011 |
| `contacto` | TEXT | YES | NULL | Persona de contacto | RF-011 |
| `telefono` | TEXT | YES | NULL | Teléfono del cliente | RF-011 |
| `email` | TEXT | YES | NULL | Correo electrónico del cliente | RF-012 |
| `direccion` | TEXT | YES | NULL | Dirección del cliente | RF-011 |
| `limite_credito` | REAL | YES | 0.0 | Límite de crédito del cliente | RF-011 |
| `activo` | BOOLEAN | NO | 1 | Estado del cliente | RF-011 |
| `fecha_creacion` | DATETIME | NO | NOW | Fecha de creación | RF-011 |

**Índices**:
- `UNIQUE(email)` - Correo electrónico único (opcional, RF-012)
- `INDEX(activo)` - Para consultas por clientes activos
- `INDEX(limite_credito)` - Para filtrar por límite de crédito

**Relaciones**:
- FK a none (tabla independiente)
- Un cliente puede tener muchas ventas (relación futura con movimientos)

---

## 🧪 Estrategia de Tests

### Backend Tests
**Ubicación**: `backend/tests/`
**Nuevos tests a implementar**:
- `test_proveedores_api.py` - Tests de endpoints de proveedores (solo admin)
- `test_clientes_api.py` - Tests de endpoints de clientes (admin y vendedor)
- `test_proveedor_modelo.py` - Tests unitaris del modelo Proveedor
- `test_cliente_modelo.py` - Tests unitaris del modelo Cliente

### Estrategia de Testing por RF
| **RF** | **Tests a Implementar** |
|--------|------------------------|
| **RF-010** | Tests CRUD proveedores, validaciones, no eliminar con artículos |
| **RF-011** | Tests CRUD clientes, validaciones, permisos por rol |
| **RF-012** | Tests búsqueda y filtros por nombre, estado, RFC |
| **RF-013** | Tests integración con artículos y ventas |

### Frontend Tests *(pending spec definición)*
**Framework**: `pytest -q frontend/tests`
**Ubicación**: `frontend/tests/`

---

## 🗂️ Cronograma de Implementación
| **Fase** | **Duración** | **Tareas** | **RF Cubiertas** |
|----------|-------------|------------|-----------------|
| **Fase 1: Modelos y Migraciones** | 1 día | Modelos Proveedor/Cliente, migraciones 005/006 | RF-010, RF-011 |
| **Fase 2: Servicios Backend** | 2 días | Servicios proveedores y clientes | RF-010, RF-011, RF-012 |
| **Fase 3: API Backend** | 1 día | Rutas, middleware, contratos | RF-010, RF-011, RF-012, RF-013 |
| **Fase 4: Tests Backend** | 1 día | pytest, fixtures, casos de prueba | RF-010 a RF-013 |
| **Fase 5: Frontend** | 2 días | Servicios API, vistas | RF-010, RF-011, RF-012 |
| **Fase 6: Tests Frontend** | 0.5 día | pytest -q frontend/tests | RF-010, RF-011, RF-012 |
| **Total** | **~7.5 días** | - | - |

---

## 🎯 Checklist de Validación
### Backend
- [ ] `pytest -q` pasa sin errores
- [ ] Todos los endpoints CRUD funcionan según contrato
- [ ] Validaciones de formato de email y RFC funcionan
- [ ] Permisos se respetan (admin total, vendedor solo lectura)
- [ ] No se puede eliminar proveedor con artículos asociados
- [ ] Migraciones aplicadas correctamente sobre BD existente

### Integración
- [ ] Backend nuevos endpoints responden correctamente
- [ ] Siembra inicial no se ve afectada
- [ ] No hay conflictos con migraciones existentes