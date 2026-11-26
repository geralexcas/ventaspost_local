# Tareas Detalladas - Spec 003: Proveedores y Clientes

> **Objetivo**: Implementar la gestión de proveedores y clientes en tareas de **<30 minutos** ordenadas por dependencia.
> **Total estimado**: ~7.5 días | **Tareas**: ~45

---
## 📌 Leyenda
- ✅ **Checkbox**: Marcar al completar
- 🕒 **Tiempo**: <30 minutos por tarea
- 📋 **RF**: Requisitos funcionales cubiertos
- 🎯 **Hecho cuando**: Criterio de aceptación verificable
- ➡️ **Dependencia**: Tarea(s) que deben completarse antes

---
## 🗃️ FASE 1: Modelos y Migraciones *(~2 horas)*

### Modelos de Base de Datos

- [x] Crear modelo `Proveedor` en `backend/app/models/proveedor.py`
  **🕒**: 20 min | **📋**: RF-010 | **🎯 Hecho cuando**: Tabla `proveedores` con campos `id`, `nombre`, `contacto`, `telefono`, `email`, `direccion`, `condiciones_pago`, `activo`, `fecha_creacion` (nombre único)
  **➡️**: `backend/app/models/__init__.py` existe

- [x] Crear modelo `Cliente` en `backend/app/models/cliente.py`
  **🕒**: 20 min | **📋**: RF-011 | **🎯 Hecho cuando**: Tabla `clientes` con campos `id`, `nombre`, `contacto`, `telefono`, `email`, `direccion`, `limite_credito`, `activo`, `fecha_creacion`
  **➡️**: Modelo `Proveedor` existe

- [x] Definir relaciones SQLAlchemy en modelos
  **🕒**: 15 min | **📋**: RF-013 | **🎯 Hecho cuando**: `Proveedor.articulos` y `Cliente.ventas` funcionan
  **➡️**: Todos los modelos existen

### Migraciones

- [x] Crear migración `005_create_proveedores.py` en `backend/app/migrations/`
  **🕒**: 20 min | **📋**: RF-010 | **🎯 Hecho cuando**: Script de migración para `proveedores` existe
  **➡️**: Modelo `Proveedor` existe

- [x] Crear migración `006_create_clientes.py` en `backend/app/migrations/`
  **🕒**: 20 min | **📋**: RF-011 | **🎯 Hecho cuando**: Script de migración para `clientes` existe
  **➡️**: Migración `005_create_proveedores.py` existe

- [x] Ejecutar migraciones pendientes
  **🕒**: 10 min | **📋**: RF-010, RF-011 | **🎯 Hecho cuando**: Tablas `proveedores` y `clientes` existen en SQLite
  **➡️**: Todas las migraciones creadas

---
## ⚙️ FASE 2: Servicios Backend *(~3 horas)*

### Servicio de Proveedores

- [x] Crear `backend/app/services/__init__.py` (si no existe)
  **🕒**: 5 min | **📋**: - | **🎯 Hecho cuando**: Archivo vacío existe
  **➡️**: Modelos existen

- [x] Implementar CRUD de proveedores en `backend/app/services/proveedores.py`
  **🕒**: 30 min | **📋**: RF-010 | **🎯 Hecho cuando**: `listar_proveedores()`, `crear_proveedor()`, `obtener_proveedor()`, `actualizar_proveedor()`, `eliminar_proveedor()` funcionan
  **➡️**: `backend/app/services/__init__.py` existe

- [x] Implementar validaciones de proveedor
  **🕒**: 15 min | **📋**: RF-010, RF-012 | **🎯 Hecho cuando**: Validación de nombre único, email formato, campos obligatorios
  **➡️**: `crear_proveedor()` implementado

### Servicio de Clientes

- [x] Implementar CRUD de clientes en `backend/app/services/clientes.py`
  **🕒**: 30 min | **📋**: RF-011 | **🎯 Hecho cuando**: `listar_clientes()`, `crear_cliente()`, `obtener_cliente()`, `actualizar_cliente()`, `eliminar_cliente()` funcionan
  **➡️**: `listar_proveedores()` implementado

- [x] Implementar validaciones de cliente
  **🕒**: 15 min | **📋**: RF-011, RF-012 | **🎯 Hecho cuando**: Validación de nombre único, email formato, límite de crédito positivo
  **➡️**: `crear_cliente()` implementado

---
## 🌐 FASE 3: API Backend *(~2 horas)*

### Router de Proveedores

- [x] Crear router de proveedores en `backend/app/routes/proveedores.py`
  **🕒**: 10 min | **📋**: RF-010 | **🎯 Hecho cuando**: Router con prefix `/api/v1` y tag `proveedores` existe
  **➡️**: Servicios implementados

- [x] Implementar endpoints CRUD de proveedores
  **🕒**: 20 min | **📋**: RF-010 | **🎯 Hecho cuando**: `POST /api/v1/proveedores`, `GET /api/v1/proveedores`, `GET /api/v1/proveedores/{id}`, `PUT /api/v1/proveedores/{id}`, `DELETE /api/v1/proveedores/{id}` existen
  **➡️**: Router de proveedores existe

### Router de Clientes

- [x] Crear router de clientes en `backend/app/routes/clientes.py`
  **🕒**: 10 min | **📋**: RF-011 | **🎯 Hecho cuando**: Router con prefix `/api/v1` y tag `clientes` existe
  **➡️**: Servicios implementados

- [x] Implementar endpoints CRUD de clientes
  **🕒**: 20 min | **📋**: RF-011 | **🎯 Hecho cuando**: `POST /api/v1/clientes`, `GET /api/v1/clientes`, `GET /api/v1/clientes/{id}`, `PUT /api/v1/clientes/{id}`, `DELETE /api/v1/clientes/{id}` existen
  **➡️**: Router de clientes existe

---
## 🧪 FASE 4: Tests Backend *(~2 horas)*

### Tests de Proveedores

- [x] Test: Crear proveedor como admin (201)
  **🕒**: 15 min | **📋**: RF-010 | **🎯 Hecho cuando**: POST `/api/v1/proveedores` con datos válidos devuelve proveedor creado

- [x] Test: Listar proveedores como admin (200)
  **🕒**: 10 min | **📋**: RF-010 | **🎯 Hecho cuando**: GET `/api/v1/proveedores` con token admin devuelve lista de proveedores

- [x] Test: Obtener proveedor por ID (200/404)
  **🕒**: 10 min | **📋**: RF-010 | **🎯 Hecho cuando**: GET `/api/v1/proveedores/{id}` devuelve proveedor o 404

- [x] Test: Actualizar proveedor como admin (200)
  **🕒**: 15 min | **📋**: RF-010 | **🎯 Hecho cuando**: PUT `/api/v1/proveedores/{id}` con datos válidos actualiza proveedor

- [x] Test: Eliminar proveedor como admin (200/400)
  **🕒**: 15 min | **📋**: RF-010 | **🎯 Hecho cuando**: DELETE `/api/v1/proveedores/{id}` elimina si no tiene artículos, sino devuelve 400

- [x] Test: Vendedor NO puede gestionar proveedores (403)
  **🕒**: 10 min | **📋**: RF-010 | **🎯 Hecho cuando**: GET/PUT/DELETE con token vendedor devuelve 403

### Tests de Clientes

- [x] Test: Crear cliente como admin (201)
  **🕒**: 15 min | **📋**: RF-011 | **🎯 Hecho cuando**: POST `/api/v1/clientes` con datos válidos devuelve cliente creado

- [x] Test: Listar clientes como admin/vendedor (200)
  **🕒**: 10 min | **📋**: RF-011 | **🎯 Hecho cuando**: GET `/api/v1/clientes` con token admin/vendedor devuelve lista de clientes

- [x] Test: Obtener cliente por ID (200/404)
  **🕒**: 10 min | **📋**: RF-011 | **🎯 Hecho cuando**: GET `/api/v1/clientes/{id}` devuelve cliente o 404

- [x] Test: Actualizar cliente como admin (200)
  **🕒**: 15 min | **📋**: RF-011 | **🎯 Hecho cuando**: PUT `/api/v1/clientes/{id}` con datos válidos actualiza cliente

- [x] Test: Eliminar cliente como admin (200/400)
  **🕒**: 15 min | **📋**: RF-011 | **🎯 Hecho cuando**: DELETE `/api/v1/clientes/{id}` elimina cliente

- [x] Test: Vendedor puede ver clientes pero no gestionar (403/200)
  **🕒**: 10 min | **📋**: RF-011 | **🎯 Hecho cuando**: GET funciona, POST/PUT/DELETE devuelve 403

### Tests de Búsqueda y Filtros

- [x] Test: Buscar proveedores por nombre (200)
  **🕒**: 10 min | **📋**: RF-012 | **🎯 Hecho cuando**: GET `/api/v1/proveedores?nombre=...` devuelve resultados filtrados

- [x] Test: Buscar clientes por nombre (200)
  **🕒**: 10 min | **📋**: RF-012 | **🎯 Hecho cuando**: GET `/api/v1/clientes?nombre=...` devuelve resultados filtrados

- [x] Test: Filtrar clientes por estado activo (200)
  **🕒**: 10 min | **📋**: RF-012 | **🎯 Hecho cuando**: GET `/api/v1/clientes?activo=true` devuelve solo clientes activos

---
## 🖥️ FASE 5: Frontend *(~3 horas)*

### Servicios API Frontend

- [x] Crear servicios API para proveedores y clientes
  **🕒**: 20 min | **📋**: RF-010, RF-011 | **🎯 Hecho cuando**: Clase `ApiClient` con métodos `proveedores` y `clientes` existe

### Vistas Frontend

- [x] Crear vistas para gestión de proveedores
  **🕒**: 30 min | **📋**: RF-010 | **🎯 Hecho cuando**: Formulario crear, tabla listado, botones editar/eliminar

- [x] Crear vistas para gestión de clientes
  **🕒**: 30 min | **📋**: RF-011 | **🎯 Hecho cuando**: Formulario crear, tabla listado, botones editar/eliminar

---
## 🎯 Resumen

| **Fase** | **Tareas** | **Tiempo Estimado** | **RF Cubiertas** |
|----------|------------|---------------------|------------------|
| Fase 1: Modelos y Migraciones | 6 | ~2 horas | RF-010, RF-011, RF-013 |
| Fase 2: Servicios | 6 | ~3 horas | RF-010, RF-011, RF-012 |
| Fase 3: API Backend | 6 | ~2 horas | RF-010, RF-011, RF-012, RF-013 |
| Fase 4: Tests Backend | 10 | ~2 horas | RF-010 a RF-013 |
| Fase 5: Frontend | 6 | ~3 horas | RF-010, RF-011, RF-012 |
| **Total** | **34 tareas** | **~12 horas** | **RF-010 a RF-013** |

---
## ✅ Checklist de Validación Final

- [ ] **Backend**: `pytest -q` pasa sin errores
- [ ] **Endpoints**: CRUD proveedores y clientes funcionan
- [ ] **Validaciones**: Formato de email, RFC, nombre único
- [ ] **Permisos**: Admin puede gestionar ambos, vendedor solo lecturas
- [ ] **Integridad**: No se puede eliminar proveedor con artículos
- [ ] **Tests**: Todos los casos de uso cubiertos
- [ ] **Integración**: Backend funciona correctamente