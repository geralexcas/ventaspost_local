# Plan de Implementación - Spec 001: Autenticación y Gestión de Usuarios

## 📌 Metadatos
- **Spec**: 001-autenticacion-usuarios
- **Versión**: 1.1 (Corregida)
- **Estado**: Listo para implementación
- **Dependencias**: FastAPI, SQLAlchemy, bcrypt, pytest, httpx

---

## 🎯 Objetivo
Implementar el sistema de autenticación completo con login local, gestión de usuarios, roles (admin/vendedor) y tokens de sesión para la aplicación VentasPOS Local, cumpliendo estrictamente con la constitución y los requisitos funcionales definidos en `spec001.md`.

---

## 📦 Módulos y Estructura

### Backend (`backend/app/`)

#### 1. **Modelos de Datos** *(RF-001, RF-002, RF-003, RF-004)*
**Ubicación**: `backend/app/models/`
**Responsabilidad**: Definir la estructura de la base de datos y relaciones

| Módulo | Archivo | RF Relacionadas | Descripción |
|--------|--------|-----------------|-------------|
| **Rol** | `role.py` | RF-002 | Define roles `admin` y `vendedor` |
| **Usuario** | `user.py` | RF-001, RF-002, RF-003, RF-009 | Define usuarios con correo, hash_clave, rol_id |
| **TokenSesion** | `session_token.py` | RF-004 | Almacena tokens UUID con expiración |

**Decisiones**:
- ✅ **Usar SQLAlchemy ORM** (constitución: Punto 3)
- ✅ **Nombres de tablas en minúsculas** (convenio SQL)
- ✅ **Claves foráneas explícitas** (integridad referencial)

---

#### 2. **Servicios** *(RF-001, RF-003, RF-004, RF-005, RF-006, RF-007, RF-008, RF-009)*
**Ubicación**: `backend/app/services/`
**Responsabilidad**: Lógica de negocio (constitución: Punto 5)

| Módulo | Archivo | RF Relacionadas | Descripción |
|--------|--------|-----------------|-------------|
| **Autenticación** | `auth.py` | RF-001, RF-003, RF-004, RF-007, RF-008 | Hash, verificación de clave, generación/invalidación de tokens |
| **Usuarios** | `users.py` | RF-002, RF-006, RF-009 | CRUD de usuarios, validaciones |

**Decisiones**:
- ✅ **bcrypt para hashing** (constitución: Punto 12 + enmienda)
  - **Alternativa descartada**: `hashlib` (menos seguro para contraseñas)
  - **Justificación**: bcrypt es el estándar de industria para almacenamiento seguro de contraseñas
- ✅ **UUID4 para tokens** (RF-004)
  - **Alternativa descartada**: JWT con `python-jose`
  - **Justificación**: Simplicidad, no requiere dependencia adicional, fácil invalidación
- ✅ **Solo 1 token activo por usuario** (RF-004)
  - **Alternativa descartada**: Múltiples tokens (para múltiples dispositivos)
  - **Justificación**: Aplicación local para un solo dispositivo (requisito de negocio)

---

#### 3. **Rutas (API)** *(Todas las RF)*
**Ubicación**: `backend/app/routes/`
**Responsabilidad**: Endpoints HTTP (FastAPI)

| Módulo | Archivo | RF Relacionadas | Endpoints |
|--------|--------|-----------------|-----------|
| **Autenticación** | `auth.py` | RF-001, RF-004, RF-007, RF-008 | `POST /api/v1/login`, `POST /api/v1/logout`, `GET /api/v1/me` |
| **Usuarios** | `users.py` | RF-002, RF-005, RF-006, RF-009 | `GET /api/v1/users`, `GET /api/v1/users/{id}`, `POST /api/v1/users`, `PUT /api/v1/users/{id}`, `DELETE /api/v1/users/{id}` |

**Decisiones**:
- ✅ **Endpoints en inglés** (constitución: Punto 6 - "identificadores en español" se aplica a mensajes de usuario, no a rutas técnicas)
  - **Alternativa descartada**: Endpoints en español (`/iniciar-sesion`)
  - **Justificación**: Convención REST internacional, las rutas son direcciones técnicas
- ✅ **Prefijo `/api/v1/`** para versionado
- ✅ **Headers**: `Authorization: Bearer <token>` para autenticación

---

#### 4. **Base de Datos** *(RF-001, RF-002, RF-003, RF-004, RF-005)*
**Ubicación**: `backend/app/db.py`
**Responsabilidad**: Conexión a SQLite, migraciones, siembra inicial

| Componente | RF Relacionadas | Descripción |
|------------|-----------------|-------------|
| **Conexión SQLite** | Todas | Configuración de sesión SQLAlchemy |
| **Migraciones** | Todas | Scripts versionados en `backend/app/migrations/` (constitución: Punto 3) |
| **Siembra inicial** | RF-005 | Crear roles y usuario admin si no existe |

**Decisiones**:
- ✅ **SQLite con SQLAlchemy ORM** (constitución: Punto 3)
- ✅ **Ubicación BD**: `%APPDATA%\VentasPOS` (Windows) / `~/.local/share/VentasPOS` (Linux) (constitución: Punto 3)
- ✅ **Migraciones versionadas** con scripts idempotentes
- ✅ **Siembra solo si no hay admin** (RF-005: corregido)

---

#### 5. **Aplicación Principal** *(Todas las RF)*
**Ubicación**: `backend/app/main.py`
**Responsabilidad**: Configuración de FastAPI, middleware, startup

| Componente | RF Relacionadas | Descripción |
|------------|-----------------|-------------|
| **Configuración FastAPI** | Todas | Crear app, incluir routers |
| **Middleware de autenticación** | RF-004, RF-008 | Validar token en endpoints protegidos |
| **Startup** | RF-005 | Ejecutar siembra inicial al iniciar |
| **Health check** | - | `GET /api/v1/health` para monitoreo |

**Decisiones**:
- ✅ **Middleware global** para validación de tokens
- ✅ **CORS** configurado para desarrollo (solo si es necesario)
- ✅ **Puerto**: Configurable vía `.env` (default: 8000)

---

### Frontend (`frontend/`)

#### 1. **Servicios de API** *(RF-001, RF-004, RF-006, RF-007, RF-008)*
**Ubicación**: `frontend/services/`
**Responsabilidad**: Cliente HTTP para consumir la API

| Módulo | Archivo | RF Relacionadas | Descripción |
|--------|--------|-----------------|-------------|
| **API Cliente** | `api_client.py` | RF-001, RF-004, RF-007, RF-008 | Métodos para login, logout, me, gestión de usuarios |

**Decisiones**:
- ✅ **httpx** para requests asíncronos
- ✅ **Manejo de errores centralizado** (traducir errores HTTP a mensajes de usuario)
- ✅ **Base URL** configurable vía `.env` (default: `http://127.0.0.1:8000`)

---

#### 2. **Vistas** *(RF-001, RF-004, RF-006, RF-007, RF-008)*
**Ubicación**: `frontend/views/`
**Responsabilidad**: Interfaz de usuario (Flet)

| Módulo | Archivo | RF Relacionadas | Descripción |
|--------|--------|-----------------|-------------|
| **Login** | `login.py` | RF-001, RF-004, RF-008 | Formulario de login con validación |
| **Menú Principal** | `menu.py` | RF-008 | Vista principal con opciones según rol |
| **Gestión de Usuarios** | `users.py` | RF-002, RF-006 | CRUD de usuarios (solo admin) |

**Decisiones**:
- ✅ **Mensajes en español** (constitución: Punto 6)
- ✅ **Navegación basada en rutas** (`/login`, `/menu`, `/usuarios`)
- ✅ **Validación de formulario** antes de enviar a API
- ✅ **Feedback visual** para errores y éxito

---

#### 3. **Aplicación Principal** *(Todas las RF)*
**Ubicación**: `frontend/main.py`
**Responsabilidad**: Configuración de Flet, navegación

| Componente | RF Relacionadas | Descripción |
|------------|-----------------|-------------|
| **Configuración Flet** | Todas | Configurar tema, página |
| **Navegación** | Todas | Manejar rutas entre vistas |
| **Sesión** | RF-004, RF-008 | Almacenar token y usuario en sesión |

**Decisiones**:
- ✅ **Tema claro/oscuro** configurable
- ✅ **Redirección automática** a `/login` si no hay token
- ✅ **Protección de rutas** (solo admin puede acceder a `/usuarios`)

---

## 🗃️ Modelo de Datos

### Diagrama ER
```
┌───────────────────┐       ┌───────────────────┐
│      usuarios      │       │      roles        │
├───────────────────┤       ├───────────────────┤
│ PK id: INTEGER     │       │ PK id: INTEGER     │
│    correo: TEXT    │       │    nombre: TEXT    │
│    hash_clave: TEXT│       │    descripcion:TEXT│
│ FK rol_id: INTEGER │◄──────┤                   │
│    activo: BOOLEAN │       └───────────────────┘
│    fecha_creacion: │               │
│      DATETIME      │               │
│    fecha_actualiza:│               │
│      DATETIME      │               ▼
└───────────────────┘        ┌───────────────────────────┐
       │                         │   session_tokens         │
       │                         ├───────────────────────────┤
       └─────────────────────────┤ PK id: INTEGER            │
                                 │ FK usuario_id: INTEGER    │
                                 │    token: TEXT (UNIQUE)   │
                                 │    expira: DATETIME       │
                                 │    ip_cliente: TEXT       │
                                 │    user_agent: TEXT       │
                                 │    activo: BOOLEAN        │
                                 └───────────────────────────┘
```

---

### Tablas

#### 1. `roles` *(RF-002)*
| Columna | Tipo | Nulo | Default | Descripción | RF |
|---------|------|------|---------|-------------|----|
| `id` | INTEGER | NO | - | Primary Key | RF-002 |
| `nombre` | TEXT | NO | - | `admin` o `vendedor` | RF-002 |
| `descripcion` | TEXT | NO | - | Descripción del rol | RF-002 |

**Datos iniciales** (RF-005):
```sql
INSERT INTO roles (id, nombre, descripcion) VALUES
  (1, 'admin', 'Administrador del sistema - acceso total'),
  (2, 'vendedor', 'Vendedor - solo ventas e inventario lectura');
```

---

#### 2. `users` *(RF-001, RF-002, RF-003, RF-006, RF-009)*
| Columna | Tipo | Nulo | Default | Descripción | RF |
|---------|------|------|---------|-------------|----|
| `id` | INTEGER | NO | - | Primary Key | RF-001 |
| `correo` | TEXT | NO | - | Correo único | RF-009 |
| `hash_clave` | TEXT | NO | - | Hash bcrypt | RF-003 |
| `rol_id` | INTEGER | NO | - | FK a roles.id | RF-002 |
| `activo` | BOOLEAN | NO | 1 | Estado del usuario | RF-006 |
| `fecha_creacion` | DATETIME | NO | NOW | Fecha de creación | RF-001 |
| `fecha_actualiza` | DATETIME | YES | NULL | Última actualización | RF-006 |

**Índices**:
- `UNIQUE(correo)` (RF-009)
- `INDEX(rol_id)`

---

#### 3. `session_tokens` *(RF-004, RF-007)*
| Columna | Tipo | Nulo | Default | Descripción | RF |
|---------|------|------|---------|-------------|----|
| `id` | INTEGER | NO | - | Primary Key | RF-004 |
| `usuario_id` | INTEGER | NO | - | FK a users.id | RF-004 |
| `token` | TEXT | NO | - | UUID4 único | RF-004 |
| `expira` | DATETIME | NO | - | Fecha expiración (UTC) | RF-004 |
| `ip_cliente` | TEXT | YES | NULL | IP del cliente | RF-004 |
| `user_agent` | TEXT | YES | NULL | User-Agent | RF-004 |
| `activo` | BOOLEAN | NO | 1 | Token válido | RF-004 |

**Índices**:
- `UNIQUE(token)`
- `INDEX(usuario_id)`
- `INDEX(expira)` (para limpieza)

---

## ⚙️ Decisiones de Diseño Justificadas

### 1. **Hashing: bcrypt vs hashlib** *(RF-003)*
- **Decisión**: ✅ **bcrypt**
- **Alternativa descartada**: hashlib (PBKDF2, SHA-256)
- **Justificación**:
  - bcrypt es el **estándar de industria** para almacenamiento seguro de contraseñas
  - Incluye **salt automático** y es resistente a ataques de rainbow table
  - El **cost factor** es configurable (default: 12)
  - Aunque requiere enmendar la constitución, es una dependencia mínima y crítica para seguridad
- **Impacto**: Requiere añadir `bcrypt` al stack (ya hecho en constitution.md)

---

### 2. **Tokens: JWT vs UUID en BD** *(RF-004)*
- **Decisión**: ✅ **UUID almacenado en BD**
- **Alternativa descartada**: Token JWT con firma
- **Justificación**:
  - **Simplicidad**: No requiere librería adicional (`python-jose`)
  - **Invalidación fácil**: Solo actualizar `activo=0` en BD
  - **Seguridad**: UUID4 es suficiente para tokens de sesión
  - **Alta disponibilidad**: No depende de secreto JWT
- **Impacto**:
  - No se necesita `JWT_SECRET` ni `JWT_ALGORITHM`
  - Tokens son más largos (36 caracteres) pero suficientes
  - Se debe limpiar periódicamente tokens expirados

---

### 3. **Endpoints: Español vs Inglés** *(Constitución Punto 6)*
- **Decisión**: ✅ **Endpoints en inglés**
- **Alternativa descartada**: Endpoints en español (`/iniciar-sesion`)
- **Justificación**:
  - La constitución dice: "**identificadores y mensajes de usuario** en español"
  - Las **rutas de API son identificadores técnicos**, no mensajes de usuario
  - Convención REST internacional usa inglés
  - Los **mensajes de error y respuestas** SÍ estarán en español
- **Impacto**: 
  - Endpoints: `/api/v1/login`, `/api/v1/logout`, `/api/v1/me`
  - Mensajes: `{"error": "Credenciales inválidas"}`

---

### 4. **Sesiones: Múltiples vs Única** *(RF-004)*
- **Decisión**: ✅ **Solo 1 token activo por usuario**
- **Alternativa descartada**: Múltiples tokens (para múltiples dispositivos)
- **Justificación**:
  - **Contexto del proyecto**: "aplicación de escritorio local para un solo dispositivo"
  - **Simplicidad**: Menos complejidad en gestión de tokens
  - **Seguridad**: Reduce superficie de ataque (si se roba un token, invalidar todos es fácil)
- **Impacto**:
  - Al hacer login, se invalidan **todos** los tokens anteriores del usuario
  - No se permite login concurrentes desde diferentes dispositivos

---

### 5. **Siembra: Sin usuarios vs Sin admin** *(RF-005)*
- **Decisión**: ✅ **Crear admin si no hay admin** (independientemente de otros usuarios)
- **Alternativa descartada**: Crear admin solo si no hay usuarios
- **Justificación**:
  - Evita quedarse **sin admin** si existen usuarios pero ninguno tiene ese rol
  - Más robusto para escenarios de migración o error
- **Impacto**:
  - Query: `SELECT COUNT(*) FROM users WHERE rol_id = 1`
  - Si count == 0, crear admin desde `.env`

---

### 6. **Errores: 401 vs 403** *(RF-001)*
- **Decisión**: ✅ **403 Forbidden** para usuario inactivo
- **Alternativa descartada**: 401 Unauthorized para todos los errores de autenticación
- **Justificación**:
  - **401 Unauthorized**: Credenciales inválidas (usuario no existe o clave incorrecta)
  - **403 Forbidden**: Acceso denegado (usuario existe pero está inactivo)
  - **Semántica HTTP correcta**: Diferenciar entre autenticación y autorización
- **Impacto**:
  - Client debe manejar ambos códigos
  - Mensajes de usuario más precisos

---

### 7. **Admin: Protección del último** *(RF-002, RF-006)*
- **Decisión**: ✅ **No se puede eliminar/desactivar el último admin**
- **Alternativa descartada**: Permitir eliminación sin restricciones
- **Justificación**:
  - Garantiza que **siempre haya al menos un admin** para gestionar el sistema
  - Evita situaciones de bloqueo (sin admin, no se pueden crear más admins)
- **Impacto**:
  - Validación en `DELETE /usuarios/{id}`: Contar admins antes de eliminar
  - Validación en `PUT /usuarios/{id}`: No permitir desactivar último admin

---

### 8. **Zona horaria: UTC vs Local** *(RF-004)*
- **Decisión**: ✅ **UTC**
- **Alternativa descartada**: Hora local del servidor
- **Justificación**:
  - **Consistencia**: Evita problemas con servidores en diferentes zonas horarias
  - **Estándar**: La mayoría de APIs usan UTC
  - **Simplicidad**: No requiere configuración de timezone
- **Impacto**:
  - Todas las fechas en BD y respuestas están en UTC
  - Formato: ISO 8601 con `Z` (ej: `2024-12-31T23:59:59Z`)

---

## 🧪 Estrategia de Tests

### 1. **Backend Tests** *(Constitución Punto 7)*
**Ubicación**: `backend/tests/`
**Framework**: pytest + httpx
**Cobertura**: 100% de RFs

| Tipo | Archivo | RF Cubiertas | Descripción |
|------|---------|---------------|-------------|
| **Unittest** | `test_autenticacion.py` | RF-001, RF-003, RF-004, RF-007, RF-008 | Tests de servicios de autenticación |
| **Integración** | `test_autenticacion_api.py` | RF-001, RF-004, RF-007, RF-008 | Tests de endpoints de autenticación |
| **Unittest** | `test_usuarios.py` | RF-002, RF-006, RF-009 | Tests de servicios de usuarios |
| **Integración** | `test_usuarios_api.py` | RF-002, RF-005, RF-006, RF-009 | Tests de endpoints de usuarios |
| **Fixtures** | `conftest.py` | Todas | Setup/teardown de BD, siembra inicial |

---

### 2. **Estrategia de Testing**

#### **Backend**
- **Fixture de BD**: Crear tablas, sembrar datos de prueba, limpiar después de cada test
- **Cliente de prueba**: `TestClient` de FastAPI para endpoints
- **Casos de prueba**:
  - ✅ **Happy path**: Login exitoso, CRUD de usuarios
  - ✅ **Errores**: Credenciales inválidas, usuario inactivo, validaciones
  - ✅ **Edge cases**: Token expirado, último admin, correo duplicado
  - ✅ **Concurrencia**: Login simultáneo (si aplica)
  - ✅ **Seguridad**: Tokens no reutilizables, hash no reversible

#### **Backend: Tests por RF**

| **RF** | **Archivo** | **Tests a Implementar** |
|--------|------------|------------------------|
| **RF-001** | `test_autenticacion_api.py` | ✅ Login exitoso (200) <br> ✅ Credenciales inválidas (401) <br> ✅ Usuario inactivo (403) <br> ✅ Correo inválido (422) <br> ✅ Clave corta/larga (422) |
| **RF-002** | `test_usuarios_api.py` | ✅ Admin accede a endpoints de usuarios (200) <br> ✅ Vendedor NO accede (403) |
| **RF-003** | `test_autenticacion.py` | ✅ Contraseña se guarda hasheada <br> ✅ Hash no es reversible <br> ✅ Mismo hash para misma clave |
| **RF-004** | `test_autenticacion_api.py` | ✅ Token UUID válido (36 chars) <br> ✅ Token expira después de X horas <br> ✅ Token invalidado tras logout <br> ✅ Solo 1 token activo por usuario |
| **RF-005** | `test_autenticacion.py` | ✅ Admin creado si no hay admin <br> ✅ Admin NO creado si ya hay admin <br> ✅ Siembra idempotente (no duplica) |
| **RF-006** | `test_usuarios_api.py` | ✅ Listar usuarios (admin) <br> ✅ Crear usuario (admin) <br> ✅ Actualizar usuario (admin) <br> ✅ Eliminar usuario (admin) <br> ✅ No eliminarse a sí mismo <br> ✅ No eliminar último admin |
| **RF-007** | `test_autenticacion_api.py` | ✅ Logout invalida token <br> ✅ Token invalidado no funciona |
| **RF-008** | `test_autenticacion_api.py` | ✅ `/me` devuelve datos del usuario <br> ✅ `/me` sin token (401) |
| **RF-009** | `test_autenticacion.py`, `test_usuarios_api.py` | ✅ Correo único (409 Conflict) <br> ✅ Clave 8-100 caracteres <br> ✅ Rol solo admin/vendedor |

---

#### **Frontend** *(Constitución Punto 7)*
**Framework**: `pytest -q frontend/tests`
**Ubicación**: `frontend/tests/`

| Tipo | Archivo | Descripción |
|------|---------|-------------|
| **Integración** | `test_navegacion.py` | Navegación entre vistas |
| **Integración** | `test_login.py` | Flujo de login <br> ✅ Login exitoso → redirige a `/menu` <br> ✅ Login fallido → muestra error <br> ✅ Validación de formulario |
| **Integración** | `test_usuarios.py` | Gestión de usuarios (solo admin) <br> ✅ Crear usuario <br> ✅ Listar usuarios <br> ✅ Vendedor NO ve opción de usuarios |
| **Integración** | `test_menu.py` | Menú principal <br> ✅ Admin ve todas las opciones <br> ✅ Vendedor ve solo ventas/inventario |

---

### 3. **Ejecución de Tests** *(Constitución Punto 7)*

**Backend**:
```bash
# Ejecutar todos los tests de backend
pytest -q backend/tests/

# Ejecutar tests específicos
pytest -q backend/tests/test_autenticacion_api.py
```

**Frontend**:
```bash
# Ejecutar tests de integración de UI
pytest -q frontend/tests
```

**Criterio de aceptación**:
- ✅ **Todos los tests deben pasar** antes de considerar la spec completada
- ✅ **Cobertura de RFs**: 100% (todos los requisitos funcionales tienen tests)

---

### 4. **Setup de Tests**

**Fixture `test_client` (ejemplo)**:
```python
# backend/tests/conftest.py
import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.db import Base, engine
from backend.app.models.role import Rol
from backend.app.models.user import Usuario
import bcrypt

@pytest.fixture(scope="module")
def test_client():
    # Crear tablas
    Base.metadata.create_all(bind=engine)
    
    client = TestClient(app)
    
    # Siembra inicial para tests
    db = SessionLocal()
    db.add_all([
        Rol(nombre="admin", descripcion="Admin"),
        Rol(nombre="vendedor", descripcion="Vendedor")
    ])
    db.commit()
    
    # Crear usuario admin para tests
    hash_clave = bcrypt.hashpw(b"test123", bcrypt.gensalt())
    rol_admin = db.query(Rol).filter(Rol.nombre == "admin").first()
    db.add(Usuario(
        correo="admin@test.com",
        hash_clave=hash_clave.decode(),
        rol_id=rol_admin.id,
        activo=True
    ))
    db.commit()
    db.close()
    
    yield client
    
    # Cleanup
    Base.metadata.drop_all(bind=engine)
```

---

## 📊 Resumen de Cobertura

| **RF** | **Backend** | **Frontend** | **Total** |
|--------|-------------|--------------|-----------|
| RF-001 | ✅ 5 tests | ✅ 3 tests | 8 |
| RF-002 | ✅ 2 tests | ✅ 2 tests | 4 |
| RF-003 | ✅ 3 tests | - | 3 |
| RF-004 | ✅ 4 tests | ✅ 2 tests | 6 |
| RF-005 | ✅ 3 tests | - | 3 |
| RF-006 | ✅ 6 tests | ✅ 2 tests | 8 |
| RF-007 | ✅ 2 tests | ✅ 1 test | 3 |
| RF-008 | ✅ 2 tests | ✅ 1 test | 3 |
| RF-009 | ✅ 4 tests | ✅ 2 tests | 6 |
| **Total** | **29 tests** | **11 tests** | **40 tests** |

---

## 🎯 Mapeo RF → Implementación

### **RF-001: Login local**
| **Parte** | **Ubicación** | **RF Cubierta** |
|-----------|--------------|-----------------|
| Modelo Usuario | `backend/app/models/user.py` | ✅ Correo, hash_clave |
| Servicio Autenticación | `backend/app/services/auth.py` | ✅ Verificar credenciales |
| Endpoint Login | `backend/app/routes/auth.py` | ✅ POST /api/v1/login |
| Validación | `backend/app/services/auth.py` | ✅ Correo formato, clave longitud |
| Vista Login | `frontend/views/login.py` | ✅ Formulario de login |
| Cliente API | `frontend/services/api_client.py` | ✅ Método login |
| Tests | `backend/tests/test_autenticacion_api.py` | ✅ Todos los casos |

---

### **RF-002: Roles de usuario**
| **Parte** | **Ubicación** | **RF Cubierta** |
|-----------|--------------|-----------------|
| Modelo Rol | `backend/app/models/role.py` | ✅ admin, vendedor |
| Siembra inicial | `backend/app/db.py` | ✅ Crear roles |
| Middleware | `backend/app/routes/users.py` | ✅ Verificar rol admin |
| Vista Menú | `frontend/views/menu.py` | ✅ Opciones según rol |
| Tests | `backend/tests/test_usuarios_api.py` | ✅ Permisos |

---

### **RF-003: Hash de contraseñas**
| **Parte** | **Ubicación** | **RF Cubierta** |
|-----------|--------------|-----------------|
| Modelo Usuario | `backend/app/models/user.py` | ✅ Campo hash_clave |
| Servicio Autenticación | `backend/app/services/auth.py` | ✅ hash_clave, verificar_clave |
| Dependencia | `requirements.txt` | ✅ bcrypt |
| Tests | `backend/tests/test_autenticacion.py` | ✅ Hash seguro |

---

### **RF-004: Token de sesión**
| **Parte** | **Ubicación** | **RF Cubierta** |
|-----------|--------------|-----------------|
| Modelo TokenSesion | `backend/app/models/session_token.py` | ✅ Tabla session_tokens |
| Servicio Autenticación | `backend/app/services/auth.py` | ✅ generar_token, validar_token, invalidar_token |
| Middleware | `backend/app/routes/auth.py` | ✅ get_usuario_actual |
| Endpoint Logout | `backend/app/routes/auth.py` | ✅ POST /api/v1/logout |
| Endpoint Me | `backend/app/routes/auth.py` | ✅ GET /api/v1/me |
| Tests | `backend/tests/test_autenticacion_api.py` | ✅ Token válido/inválido |

---

### **RF-005: Siembra inicial**
| **Parte** | **Ubicación** | **RF Cubierta** |
|-----------|--------------|-----------------|
| Siembra BD | `backend/app/db.py` | ✅ inicializar_bd() |
| Startup FastAPI | `backend/app/main.py` | ✅ Evento startup |
| Variables .env | `.env` | ✅ ADMIN_CORREO, ADMIN_CLAVE |
| Tests | `backend/tests/test_autenticacion.py` | ✅ Siembra idempotente |

---

### **RF-006: Gestión de usuarios (solo admin)**
| **Parte** | **Ubicación** | **RF Cubierta** |
|-----------|--------------|-----------------|
| Modelo Usuario | `backend/app/models/user.py` | ✅ Todos los campos |
| Servicio Usuarios | `backend/app/services/users.py` | ✅ CRUD |
| Router Usuarios | `backend/app/routes/users.py` | ✅ Endpoints CRUD |
| Middleware Admin | `backend/app/routes/users.py` | ✅ verificar_admin |
| Vista Usuarios | `frontend/views/users.py` | ✅ Tabla, formulario |
| Tests | `backend/tests/test_usuarios_api.py` | ✅ Todos los casos |

---

### **RF-007: Logout**
| **Parte** | **Ubicación** | **RF Cubierta** |
|-----------|--------------|-----------------|
| Servicio Autenticación | `backend/app/services/auth.py` | ✅ invalidar_token |
| Endpoint Logout | `backend/app/routes/auth.py` | ✅ POST /api/v1/logout |
| Vista Login | `frontend/views/login.py` | ✅ Botón logout |
| Cliente API | `frontend/services/api_client.py` | ✅ Método logout |
| Tests | `backend/tests/test_autenticacion_api.py` | ✅ Token invalidado |

---

### **RF-008: Datos del usuario autenticado**
| **Parte** | **Ubicación** | **RF Cubierta** |
|-----------|--------------|-----------------|
| Middleware | `backend/app/routes/auth.py` | ✅ get_usuario_actual |
| Endpoint Me | `backend/app/routes/auth.py` | ✅ GET /api/v1/me |
| Vista Menú | `frontend/views/menu.py` | ✅ Mostrar datos usuario |
| Tests | `backend/tests/test_autenticacion_api.py` | ✅ Datos correctos |

---

### **RF-009: Validaciones**
| **Parte** | **Ubicación** | **RF Cubierta** |
|-----------|--------------|-----------------|
| Servicio Autenticación | `backend/app/services/auth.py` | ✅ Validar correo/clave |
| Servicio Usuarios | `backend/app/services/users.py` | ✅ Validar rol, correo único |
| Endpoints | `backend/app/routes/` | ✅ Devolver 422 con detalles |
| Vista Login | `frontend/views/login.py` | ✅ Validación cliente |
| Tests | `backend/tests/` | ✅ Todos los casos |

---

## 📅 Cronograma de Implementación

| **Fase** | **Duración** | **Tareas** | **RF Cubiertas** |
|----------|-------------|------------|-----------------|
| **Fase 1: Base de Datos** | 2 días | Modelos, migraciones, siembra | RF-001, RF-002, RF-003, RF-004, RF-005 |
| **Fase 2: Servicios Backend** | 3 días | autenticacion.py, usuarios.py | Todas |
| **Fase 3: API Backend** | 2 días | Rutas, middleware, main.py | Todas |
| **Fase 4: Tests Backend** | 2 días | pytest, fixtures, casos de prueba | Todas |
| **Fase 5: Frontend** | 3 días | Servicios API, vistas | RF-001, RF-004, RF-006, RF-007, RF-008 |
| **Fase 6: Tests Frontend** | 1 día | pytest -q frontend/tests | RF-001, RF-004, RF-006, RF-007, RF-008 |
| **Total** | **13 días** | - | - |

---

## 🎯 Checklist de Validación

### **Backend**
- [ ] `pytest -q` pasa sin errores
- [ ] Todos los endpoints funcionan según contrato
- [ ] Tokens funcionan (generación, validación, expiración, invalidación)
- [ ] Siembra inicial crea admin correctamente
- [ ] Validaciones funcionan (correo, clave, rol)
- [ ] Permisos se respetan (solo admin gestiona usuarios)
- [ ] No se puede eliminar el último admin

### **Frontend**
- [ ] `pytest -q frontend/tests` pasa sin errores
- [ ] Flujo de login funciona
- [ ] Gestión de usuarios funciona (solo admin)
- [ ] Navegación entre vistas funciona
- [ ] Mensajes de error en español

### **Integración**
- [ ] Backend + Frontend comunicados correctamente
- [ ] Tokens se manejan correctamente en el cliente
- [ ] No hay errores de consola

---

## 📚 Documentación de Referencia
- **Constitución**: `docs/constitution.md` (Puntos 1-12)
- **Spec**: `specs/001-autenticacion-usuarios/spec001.md` (RF-001 a RF-009)
- **Guía**: `docs/guia.md` (Arquitectura, mapas de la app)
