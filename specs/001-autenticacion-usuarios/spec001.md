# Spec 001: Autenticación y Gestión de Usuarios

## Descripción
Sistema de autenticación local con roles `admin` y `vendedor`. Implementa login por correo/clave, gestión de usuarios, tokens de sesión con expiración (UUID en BD), y siembra inicial del usuario administrador. Diseñado para **desarrollo local en un solo dispositivo** (no se permiten múltiples sesiones simultáneas por usuario).

---

## Requisitos Funcionales

### RF-001: Login local
- **Endpoint**: `POST /api/v1/login`
- **Request**: `{"correo": string, "clave": string}`
- **Response (200 OK)**: `{"token": string, "token_expira": datetime, "usuario": {"id": int, "correo": string, "rol": string, "activo": boolean}}`
- **Error 401**: Credenciales inválidas (usuario no existe o clave incorrecta)
- **Error 403**: Usuario inactivo
- **Error 422**: Validación fallida (correo con formato inválido o clave que no cumple la política de RF-009)

### RF-002: Roles de usuario
- **admin**: Acceso total (CRUD usuarios, artículos, compras, ventas, inventario, reportes)
- **vendedor**: Solo ventas (recibos) y consulta de inventario (lectura)
- **Restricción**: Siempre debe existir al menos **un usuario con rol `admin`** en el sistema

### RF-003: Hash de contraseñas
- Nunca se guardan en claro
- Usar `bcrypt` con salt
- Cost factor configurable (default: 12)

### RF-004: Token de sesión
- **Implementación**: UUID aleatorio almacenado en tabla `session_tokens` de SQLite
- **Expiración**: 8 horas (configurable vía `.env`)
- **Almacenamiento**: Tabla `session_tokens` en SQLite
- **Middleware**: Verificar token en todos los endpoints protegidos
- **Política de sesiones**: **Solo un token activo por usuario** (al hacer login, se invalida el token anterior del mismo usuario)
- **Formato de token**: String UUID4 (36 caracteres)

### RF-005: Creación del administrador inicial
- **No hay siembra automática.** Se elimina la creación de `admin` desde `backend/app/db.py`, incluido el valor por defecto `admin123`
- El primer administrador se crea con el script `scripts/create_admin.py` (Spec 004), que pide correo y clave por consola
- Las variables `ADMIN_CORREO` y `ADMIN_CLAVE` se eliminan de `.env.example`
- Motivo: la base de datos aún no contiene datos importantes, y las credenciales por defecto suponen un riesgo de seguridad

### RF-006: Gestión de usuarios (solo admin)
- **Listar usuarios**: `GET /api/v1/users` → Devuelve lista de usuarios con paginación (opcional)
- **Obtener usuario**: `GET /api/v1/users/{id}` → Devuelve datos de un usuario específico
- **Crear usuario**: `POST /api/v1/users` (solo admin)
- **Actualizar usuario**: `PUT /api/v1/users/{id}` (solo admin)
  - **Campos actualizables**: `correo`, `rol`, `activo`
  - **Restricción**: Un admin **no puede cambiar su propio rol** a `vendedor` si es el único admin
- **Eliminar usuario**: `DELETE /api/v1/users/{id}` (solo admin)
  - **Restricción**: **No se puede eliminar el último usuario con rol `admin`**
  - **Restricción**: Un usuario **no puede eliminarse a sí mismo**

### RF-007: Logout
- **Endpoint**: `POST /api/v1/logout`
- Invalida el token actual
- No requiere body

### RF-008: Datos del usuario autenticado
- **Endpoint**: `GET /api/v1/me`
- **Response**: Datos del usuario (id, correo, rol, activo, fecha_creacion)

### RF-009: Validaciones
- **Correo**: Formato válido según regex `^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$`
- **Clave**: Política única para creación, restablecimiento y login:
  - Longitud entre **8 y 16 caracteres**
  - Al menos **una letra mayúscula** ASCII (`A-Z`)
  - Al menos **un dígito** (`0-9`)
  - Al menos **un carácter especial** de `string.punctuation`
  - **Sin espacios**
  - Se valida en `backend/app/services/users.py`; las rutas solo la invocan
- **Rol**: Solo valores `admin` o `vendedor` (validación estricta)

> **Nota de migración**: al aplicar la política al login, las cuentas creadas con claves anteriores (por ejemplo `admin123`) no pueden iniciar sesión. Deben restablecerse con `scripts/create_admin.py --restablecer` (Spec 004).

---

## Variables de Entorno (`.env`)

| Variable | Descripción | Tipo | Valor por defecto | Requerido |
|----------|-------------|------|-------------------|-----------|
| `TOKEN_EXPIRACION_HORAS` | Horas de validez del token | integer | `8` | No |
| `BCRYPT_ROUNDS` | Cost factor para bcrypt | integer | `12` | No |

> **Nota**: `ADMIN_CORREO` y `ADMIN_CLAVE` se eliminaron (RF-005). El administrador inicial se crea con `scripts/create_admin.py` (Spec 004).

---

## Estructura de la Base de Datos (SQLite)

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
│    fecha_creacion: │
│      DATETIME      │
│    fecha_actualiza:│
│      DATETIME      │
└───────────────────┘
       │
       ▼
┌───────────────────────────┐
│   session_tokens         │
├───────────────────────────┤
│ PK id: INTEGER            │
│ FK usuario_id: INTEGER    │
│    token: TEXT (UNIQUE)   │
│    expira: DATETIME       │
│    ip_cliente: TEXT       │
│    user_agent: TEXT       │
│    activo: BOOLEAN        │
└───────────────────────────┘
```

### Tablas

#### 1. `roles`
| Columna | Tipo | Nulo | Default | Descripción |
|---------|------|------|---------|-------------|
| `id` | INTEGER | NO | - | Primary Key, autoincremental |
| `nombre` | TEXT | NO | - | Nombre único: `admin` o `vendedor` |
| `descripcion` | TEXT | NO | - | Descripción del rol |

**Datos iniciales** (siembra):
```sql
INSERT INTO roles (id, nombre, descripcion) VALUES
  (1, 'admin', 'Administrador del sistema - acceso total'),
  (2, 'vendedor', 'Vendedor - solo ventas e inventario lectura');
```

#### 2. `users`
| Columna | Tipo | Nulo | Default | Descripción |
|---------|------|------|---------|-------------|
| `id` | INTEGER | NO | - | Primary Key, autoincremental |
| `correo` | TEXT | NO | - | Correo electrónico único |
| `hash_clave` | TEXT | NO | - | Hash de la contraseña (bcrypt) |
| `rol_id` | INTEGER | NO | - | Foreign Key → roles.id |
| `activo` | BOOLEAN | NO | 1 | `1` = activo, `0` = inactivo |
| `fecha_creacion` | DATETIME | NO | `CURRENT_TIMESTAMP` | Fecha de creación |
| `fecha_actualiza` | DATETIME | YES | NULL | Fecha de última actualización |

**Índices**:
- `UNIQUE(correo)` - Correo único
- `INDEX(rol_id)` - Para consultas por rol

**Restricciones de negocio**:
- Siempre debe existir al menos un usuario con `rol_id = 1` (admin)
- Un usuario con `rol_id = 1` no puede ser desactivado si es el único admin

#### 3. `session_tokens`
| Columna | Tipo | Nulo | Default | Descripción |
|---------|------|------|---------|-------------|
| `id` | INTEGER | NO | - | Primary Key, autoincremental |
| `usuario_id` | INTEGER | NO | - | Foreign Key → users.id |
| `token` | TEXT | NO | - | Token de sesión único (UUID4) |
| `expira` | DATETIME | NO | - | Fecha de expiración del token (UTC) |
| `ip_cliente` | TEXT | YES | NULL | IP del cliente (opcional) |
| `user_agent` | TEXT | YES | NULL | User-Agent del cliente (opcional) |
| `activo` | BOOLEAN | NO | 1 | `1` = válido, `0` = invalidado |

**Índices**:
- `UNIQUE(token)` - Token único
- `INDEX(usuario_id)` - Para consultas por usuario
- `INDEX(expira)` - Para limpieza de tokens expirados

**Restricciones de negocio**:
- **Solo un token activo por usuario**: Al insertar un nuevo token para un usuario, se invalidan todos sus tokens anteriores

---

## Endpoints de la API

### Autenticación
| Método | Ruta | Descripción | Requiere Auth | Rol requerido |
|--------|------|-------------|---------------|---------------|
| POST | `/api/v1/login` | Login con correo/clave | No | - |
| POST | `/api/v1/logout` | Cerrar sesión (invalidar token actual) | Sí | cualquier |
| GET | `/api/v1/me` | Datos del usuario autenticado | Sí | cualquier |

### Gestión de Usuarios (solo admin)
| Método | Ruta | Descripción | Requiere Auth | Rol requerido |
|--------|------|-------------|---------------|---------------|
| GET | `/api/v1/users` | Listar todos los usuarios | Sí | admin |
| GET | `/api/v1/users/{id}` | Obtener usuario por ID | Sí | admin |
| POST | `/api/v1/users` | Crear nuevo usuario | Sí | admin |
| PUT | `/api/v1/users/{id}` | Actualizar usuario | Sí | admin |
| DELETE | `/api/v1/users/{id}` | Eliminar usuario | Sí | admin |

---

## Contratos de los Endpoints

### POST /api/v1/login
**Request Body:**
```json
{
  "correo": "admin@local",
  "clave": "admin123"
}
```

**Response (200 OK):**
```json
{
  "token": "550e8400-e29b-41d4-a716-446655440000",
  "token_expira": "2024-12-31T23:59:59Z",
  "usuario": {
    "id": 1,
    "correo": "admin@local",
    "rol": "admin",
    "activo": true
  }
}
```

**Response (401 Unauthorized):**
```json
{
  "error": "Credenciales inválidas"
}
```

**Response (403 Forbidden):**
```json
{
  "error": "Usuario inactivo"
}
```

**Response (422 Unprocessable Entity):**
```json
{
  "error": "Validación fallida",
  "detalles": [
    {"campo": "correo", "mensaje": "Formato de correo inválido. Debe ser ejemplo@dominio.com"},
    {"campo": "clave", "mensaje": "La clave debe tener entre 8 y 100 caracteres"}
  ]
}
```

---

### POST /api/v1/users (Crear usuario)
**Request Body:**
```json
{
  "correo": "vendedor1@local",
  "clave": "vendedor123",
  "rol": "vendedor"
}
```

**Response (201 Created):**
```json
{
  "id": 2,
  "correo": "vendedor1@local",
  "rol": "vendedor",
  "activo": true,
  "fecha_creacion": "2024-12-31T10:00:00Z"
}
```

**Response (400 Bad Request):**
```json
{
  "error": "No se puede crear usuario con rol 'admin' si no eres el único admin"
}
```

**Response (409 Conflict):**
```json
{
  "error": "Correo ya registrado"
}
```

**Response (422 Unprocessable Entity):**
```json
{
  "error": "Validación fallida",
  "detalles": [
    {"campo": "rol", "mensaje": "Rol debe ser 'admin' o 'vendedor'"}
  ]
}
```

---

### GET /api/v1/users (Listar usuarios)
**Response (200 OK):**
```json
{
  "usuarios": [
    {
      "id": 1,
      "correo": "admin@local",
      "rol": "admin",
      "activo": true,
      "fecha_creacion": "2024-12-31T10:00:00Z"
    }
  ],
  "total": 1
}
```

---

### PUT /api/v1/users/{id} (Actualizar usuario)
**Request Body:**
```json
{
  "correo": "nuevo_correo@vendedor.com",
  "rol": "vendedor",
  "activo": true
}
```

**Response (200 OK):**
```json
{
  "id": 2,
  "correo": "nuevo_correo@vendedor.com",
  "rol": "vendedor",
  "activo": true,
  "fecha_creacion": "2024-12-31T10:00:00Z",
  "fecha_actualiza": "2024-12-31T12:00:00Z"
}
```

**Response (400 Bad Request):**
```json
{
  "error": "No puedes cambiar tu propio rol a vendedor si eres el único admin"
}
```

**Response (409 Conflict):**
```json
{
  "error": "El correo nuevo_correo@vendedor.com ya está en uso"
}
```

---

### DELETE /api/v1/users/{id}
**Response (200 OK):**
```json
{
  "mensaje": "Usuario eliminado correctamente"
}
```

**Response (400 Bad Request):**
```json
{
  "error": "No puedes eliminarte a ti mismo"
}
```

**Response (400 Bad Request):**
```json
{
  "error": "No se puede eliminar el último usuario admin"
}
```

---

## Reglas de Negocio

1. **Unicidad de correo**: No pueden existir dos usuarios con el mismo correo (validación con `UNIQUE(correo)`)
2. **Contraseñas**: Mínimo 8 caracteres, máximo 100 caracteres
3. **Token**: 
   - Se genera un **nuevo token UUID** en cada login
   - **Todos los tokens anteriores del usuario se invalidan automáticamente** (solo 1 sesión por usuario)
   - Los tokens expirados o invalidados no permiten acceso
   - Los tokens se manejan en **UTC**
4. **Eliminación**: 
   - Un usuario **no puede eliminarse a sí mismo**
   - **No se puede eliminar el último usuario con rol `admin`**
5. **Siembra inicial**: 
   - Se crea admin **solo si no existe ningún usuario con rol `admin`** (independientemente de otros usuarios)
   - Ejecutable idempotente
6. **Rol por defecto**: Los nuevos usuarios pueden tener rol `admin` o `vendedor` (validado estrictamente)
7. **Campos sensibles**: `hash_clave` **nunca** se devuelve en las respuestas de la API
8. **Actualización de rol**: 
   - Un admin **no puede cambiar su propio rol** a `vendedor` si es el único admin en el sistema
   - Un admin **no puede desactivar** el último usuario admin
9. **Formato de correo**: Debe cumplir con regex `^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$`
10. **Zona horaria**: Todas las fechas y horarios se manejan en **UTC** y se devuelven en formato ISO 8601 con `Z` (ej: `2024-12-31T23:59:59Z`)

---

## Dependencias

- **Backend**: FastAPI, SQLAlchemy, **bcrypt**
- **Base de datos**: SQLite con SQLAlchemy ORM
- **Validación**: Pydantic
- **Tests**: pytest, httpx

---

## Notas de Implementación

1. **BCRYPT**: Usar la librería `bcrypt` para hashing de contraseñas
   ```python
   import bcrypt
   hash_clave = bcrypt.hashpw(clave.encode(), bcrypt.gensalt(rounds=12)).decode()
   ```

2. **Token UUID**: Generar token con `uuid.uuid4()`
   ```python
   import uuid
   token = str(uuid.uuid4())  # Ej: "550e8400-e29b-41d4-a716-446655440000"
   ```

3. **Middleware**: Verificar token en cada request a endpoints protegidos
   - Buscar token en header `Authorization: Bearer <token>`
   - Validar existencia, expiración (UTC) y que esté activo
   - Si el token es inválido o expirado, devolver 401 con mensaje descriptivo

4. **Siembra inicial**: Ejecutar en el startup de FastAPI
   - Verificar si existe algún usuario con `rol_id = 1` (admin)
   - Si no existe, crear admin con credenciales de `.env`
   - Usar bcrypt para hashing de la clave

5. **Invalidación de tokens al login**: 
   - Antes de crear un nuevo token para un usuario, ejecutar:
   ```sql
   UPDATE session_tokens SET activo = 0 WHERE usuario_id = ?
   ```

6. **Validación de correo**: Usar regex en backend para validar formato

7. **Manejo de errores**: Todos los errores deben devolver JSON con estructura:
   ```json
   {
     "error": "Mensaje descriptivo en español",
     "detalles": [...]  // Opcional, para validaciones
   }
   ```

8. **Restricción de último admin**: Antes de eliminar o actualizar un admin, verificar:
   ```python
   admin_count = db.query(Usuario).filter(Usuario.rol_id == 1).count()
   if admin_count <= 1 and usuario_a_modificar.rol_id == 1:
       raise HTTPException(status_code=400, detail="No se puede eliminar/desactivar el último admin")
   ```

---

## Criterios de Aceptación

### Login
- [ ] Login exitoso con credenciales válidas devuelve token UUID, fecha de expiración y datos del usuario
- [ ] Login fallido con credenciales inválidas devuelve 401
- [ ] Login con usuario inactivo devuelve 403
- [ ] Login con correo inválido devuelve 422 con detalles
- [ ] Login con clave corta (<8) o larga (>100) devuelve 422 con detalles
- [ ] Al hacer login, se invalida el token anterior del usuario (solo 1 sesión activa)

### Tokens
- [ ] Token expirado después de 8 horas (configurable) no permite acceso
- [ ] Token invalidado manualmente (logout) no permite acceso
- [ ] Token UUID tiene formato válido (36 caracteres)
- [ ] Token se almacena con expiración en UTC

### Gestión de usuarios (admin)
- [ ] Usuario admin puede listar todos los usuarios
- [ ] Usuario admin puede crear nuevos usuarios con rol `admin` o `vendedor`
- [ ] Usuario admin puede actualizar correo, rol y estado `activo` de otros usuarios
- [ ] Usuario admin puede eliminar otros usuarios (excepto a sí mismo)
- [ ] Usuario vendedor **NO** puede acceder a endpoints de gestión de usuarios (403)

### Restricciones de admin
- [ ] No se puede crear un usuario con rol `admin` si no eres admin
- [ ] Un admin **no puede cambiar su propio rol** a `vendedor` si es el único admin
- [ ] **No se puede eliminar el último usuario admin**
- [ ] Un usuario **no puede eliminarse a sí mismo**

### Endpoints
- [ ] Endpoint `/me` devuelve datos del usuario autenticado
- [ ] Endpoint `/logout` invalida el token actual
- [ ] Todos los endpoints protegidos requieren token válido en header `Authorization: Bearer <token>`

### Siembra inicial
- [ ] Siembra inicial crea admin solo si no existe ningún usuario con rol `admin`
- [ ] Todas las contraseñas se guardan hasheadas con bcrypt
- [ ] No se pueden crear usuarios con correo duplicado

### Validaciones
- [ ] Validaciones de formato de correo funcionan
- [ ] Validaciones de longitud de clave funcionan
- [ ] Validación de rol (solo `admin` o `vendedor`) funciona

### Tests
- [ ] Tests unitarios cubren todos los casos de uso
- [ ] Tests de integración cubren flujos completos
- [ ] `pytest -q` pasa sin errores
