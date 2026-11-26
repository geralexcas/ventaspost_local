# Tareas Detalladas - Spec 001: Autenticación y Gestión de Usuarios

> **Objetivo**: Implementar el sistema de autenticación en tareas de **<30 minutos** ordenadas por dependencia.
> **Total estimado**: ~13 días (26-30 horas efectivas) | **Tareas**: 68

---

## 📌 Leyenda
- ✅ **Checkbox**: Marcar al completar
- 🕒 **Tiempo**: <30 minutos por tarea
- 📋 **RF**: Requisitos funcionales cubiertos
- 🎯 **Hecho cuando**: Criterio de aceptación verificable
- ➡️ **Dependencia**: Tarea(s) que deben completarse antes

---

## 🏗️ FASE 0: Preparación del Entorno *(~1.5 horas)*

### Backend - Configuración Inicial

- [x] Crear estructura de directorios backend
  **🕒**: 15 min | **📋**: - | **🎯 Hecho cuando**: Existen `backend/app/models/`, `backend/app/services/`, `backend/app/routes/`, `backend/tests/`
  **➡️**: Ninguna

- [x] Verificar/crear `backend/app/__init__.py`
  **🕒**: 5 min | **📋**: - | **🎯 Hecho cuando**: Archivo vacío existe
  **➡️**: Estructura de directorios

- [x] Verificar dependencias en `requirements.txt` o `pyproject.toml`
  **🕒**: 10 min | **📋**: - | **🎯 Hecho cuando**: Incluye `fastapi`, `uvicorn`, `sqlalchemy`, `bcrypt`, `pytest`, `httpx`
  **➡️**: Estructura de directorios

- [x] Crear/verificar `.env.example` con variables de la spec
  **🕒**: 15 min | **📋**: RF-004, RF-005 | **🎯 Hecho cuando**: Contiene `ADMIN_CORREO`, `ADMIN_CLAVE`, `TOKEN_EXPIRACION_HORAS`, `BCRYPT_ROUNDS`
  **➡️**: Estructura de directorios

- [x] Crear/verificar `backend/app/db.py` con conexión SQLite
  **🕒**: 15 min | **📋**: RF-001, RF-002, RF-003, RF-004, RF-005 | **🎯 Hecho cuando**: Existe función `get_db()` que devuelve sesión SQLAlchemy
  **➡️**: Dependencias instaladas

---

## 🗃️ FASE 1: Modelos de Base de Datos *(~2 horas)*

### Tablas y Relaciones

- [x] Crear `backend/app/models/__init__.py`
  **🕒**: 5 min | **📋**: - | **🎯 Hecho cuando**: Archivo vacío existe
  **➡️**: `backend/app/db.py` existe

- [x] Crear modelo `Role` en `backend/app/models/role.py`
  **🕒**: 15 min | **📋**: RF-002 | **🎯 Hecho cuando**: Tabla `roles` con campos `id`, `nombre`, `descripcion` (nombre único)
  **➡️**: `backend/app/models/__init__.py` existe

- [x] Crear modelo `User` en `backend/app/models/user.py`
  **🕒**: 15 min | **📋**: RF-001, RF-002, RF-003, RF-009 | **🎯 Hecho cuando**: Tabla `users` con campos `id`, `correo`, `hash_clave`, `rol_id`, `activo`, `fecha_creacion`, `fecha_actualiza`
  **➡️**: Modelo `Role` existe

- [x] Crear modelo `SessionToken` en `backend/app/models/session_token.py`
  **🕒**: 15 min | **📋**: RF-004 | **🎯 Hecho cuando**: Tabla `session_tokens` con campos `id`, `usuario_id`, `token`, `expira`, `ip_cliente`, `user_agent`, `activo`
  **➡️**: Modelo `User` existe

- [x] Definir relaciones SQLAlchemy en modelos
  **🕒**: 15 min | **📋**: RF-002, RF-004 | **🎯 Hecho cuando**: `User.rol` y `SessionToken.usuario` funcionan
  **➡️**: Todos los modelos existen

### Migraciones

- [x] Crear sistema de migraciones (Alembic o scripts)
  **🕒**: 20 min | **📋**: - | **🎯 Hecho cuando**: Existe `backend/app/migrations/` con script para crear tablas
  **➡️**: Todos los modelos existen

- [x] Crear migración para tabla `roles`
  **🕒**: 15 min | **📋**: RF-002 | **🎯 Hecho cuando**: Script de migración para `roles` existe en `backend/app/migrations/`
  **➡️**: Sistema de migraciones funciona

- [x] Crear migración para tabla `users`
  **🕒**: 15 min | **📋**: RF-001, RF-002, RF-003, RF-009 | **🎯 Hecho cuando**: Script de migración para `users` existe
  **➡️**: Migración de `roles` existe

- [x] Crear migración para tabla `session_tokens`
  **🕒**: 15 min | **📋**: RF-004 | **🎯 Hecho cuando**: Script de migración para `session_tokens` existe
  **➡️**: Migración de `users` existe

- [x] Ejecutar migraciones
  **🕒**: 10 min | **📋**: RF-001, RF-002, RF-003, RF-004 | **🎯 Hecho cuando**: Tablas `roles`, `users`, `session_tokens` existen en SQLite
  **➡️**: Todas las migraciones creadas

### Siembra Inicial

- [x] Implementar función `inicializar_bd()` en `backend/app/db.py`
  **🕒**: 20 min | **📋**: RF-002, RF-005 | **🎯 Hecho cuando**: Sembra roles (admin, vendedor) y usuario admin si no existe admin
  **➡️**: Migraciones ejecutadas

- [x] Llamar `inicializar_bd()` en startup de FastAPI
  **🕒**: 10 min | **📋**: RF-005 | **🎯 Hecho cuando**: `inicializar_bd()` se ejecuta al iniciar la app
  **➡️**: `inicializar_bd()` implementada

- [x] Verificar siembra inicial
  **🕒**: 10 min | **📋**: RF-005 | **🎯 Hecho cuando**: `SELECT * FROM roles` devuelve 2 filas y `SELECT * FROM users` devuelve 1 fila (admin)
  **➡️**: Startup configurado

---

## ⚙️ FASE 2: Servicios Backend *(~3 horas)*

### Servicio de Autenticación

- [x] Crear `backend/app/services/__init__.py`
  **🕒**: 5 min | **📋**: - | **🎯 Hecho cuando**: Archivo vacío existe
  **➡️**: Modelos existen

- [x] Implementar `hash_clave(clave: str) -> str` en `auth.py`
  **🕒**: 15 min | **📋**: RF-003 | **🎯 Hecho cuando**: Retorna hash bcrypt de la clave
  **➡️**: `backend/app/services/__init__.py` existe

- [x] Implementar `verificar_clave(clave: str, hash_almacenado: str) -> bool`
  **🕒**: 15 min | **📋**: RF-001, RF-003 | **🎯 Hecho cuando**: Retorna True si la clave coincide con el hash
  **➡️**: `hash_clave()` implementado

- [x] Implementar `generar_token(usuario_id: int, ip: str, user_agent: str) -> str`
  **🕒**: 20 min | **📋**: RF-004 | **🎯 Hecho cuando**: Crea token UUID, lo guarda en BD, invalida tokens anteriores del usuario, retorna token
  **➡️**: `verificar_clave()` implementado

- [x] Implementar `validar_token(token: str) -> Optional[Usuario]`
  **🕒**: 15 min | **📋**: RF-004, RF-008 | **🎯 Hecho cuando**: Retorna usuario si token es válido y no expirado, None en caso contrario
  **➡️**: `generar_token()` implementado

- [x] Implementar `invalidar_token(token: str) -> bool`
  **🕒**: 10 min | **📋**: RF-004, RF-007 | **🎯 Hecho cuando**: Marca token como inactivo en BD, retorna True
  **➡️**: `validar_token()` implementado

- [x] Implementar `limpiar_tokens_expirados()` (opcional)
  **🕒**: 15 min | **📋**: RF-004 | **🎯 Hecho cuando**: Elimina tokens con `expira < NOW()`
  **➡️**: `invalidar_token()` implementado

### Servicio de Usuarios

- [x] Crear `backend/app/services/users.py`
  **🕒**: 5 min | **📋**: - | **🎯 Hecho cuando**: Archivo vacío existe
  **➡️**: Servicio de autenticación implementado

- [x] Implementar `listar_usuarios() -> List[dict]`
  **🕒**: 15 min | **📋**: RF-002, RF-006 | **🎯 Hecho cuando**: Retorna lista de usuarios con id, correo, rol, activo, fecha_creacion
  **➡️**: `backend/app/services/users.py` existe

- [x] Implementar `obtener_usuario(usuario_id: int) -> Optional[dict]`
  **🕒**: 10 min | **📋**: RF-006 | **🎯 Hecho cuando**: Retorna usuario por ID o None
  **➡️**: `listar_usuarios()` implementado

- [x] Implementar `crear_usuario(correo: str, clave: str, rol_nombre: str) -> dict`
  **🕒**: 20 min | **📋**: RF-002, RF-006, RF-009 | **🎯 Hecho cuando**: Valida correo único y rol, hashea clave, crea usuario, retorna datos
  **➡️**: `obtener_usuario()` implementado

- [x] Implementar `actualizar_usuario(usuario_id: int, correo: str, rol: str, activo: bool, usuario_actual_id: int) -> dict`
  **🕒**: 25 min | **📋**: RF-006, RF-009 | **🎯 Hecho cuando**: Valida correo único, rol válido, no permite cambiar rol de último admin, actualiza usuario
  **➡️**: `crear_usuario()` implementado

- [x] Implementar `eliminar_usuario(usuario_id: int, usuario_actual_id: int) -> bool`
  **🕒**: 15 min | **📋**: RF-006 | **🎯 Hecho cuando**: Valida que no es último admin y no se elimina a sí mismo, elimina usuario
  **➡️**: `actualizar_usuario()` implementado

- [x] Implementar `contar_admins() -> int`
  **🕒**: 10 min | **📋**: RF-002, RF-006 | **🎯 Hecho cuando**: Retorna cantidad de usuarios con rol admin
  **➡️**: `eliminar_usuario()` implementado

---

## 🌐 FASE 3: API Backend *(~2 horas)*

### Router de Autenticación

- [x] Crear `backend/app/routes/__init__.py`
  **🕒**: 5 min | **📋**: - | **🎯 Hecho cuando**: Archivo vacío existe
  **➡️**: Servicios implementados

- [x] Crear router de autenticación en `backend/app/routes/auth.py`
  **🕒**: 15 min | **📋**: RF-001, RF-004, RF-007, RF-008 | **🎯 Hecho cuando**: Router con prefix `/api/v1` y tag `autenticacion` existe
  **➡️**: `backend/app/routes/__init__.py` existe

- [x] Implementar dependencia `get_usuario_actual(request) -> Usuario`
  **🕒**: 15 min | **📋**: RF-004, RF-008 | **🎯 Hecho cuando**: Extrae token de header, valida con `AuthService.validar_token`, lanza 401 si inválido
  **➡️**: Router de autenticación existe

- [x] Implementar `POST /api/v1/login`
  **🕒**: 20 min | **📋**: RF-001 | **🎯 Hecho cuando**: Valida correo/clave, genera token, retorna token + usuario (200/401/403/422)
  **➡️**: `get_usuario_actual()` implementado

- [x] Implementar `POST /api/v1/logout`
  **🕒**: 10 min | **📋**: RF-004, RF-007 | **🎯 Hecho cuando**: Invalida token actual, retorna mensaje de éxito
  **➡️**: `POST /api/v1/login` implementado

- [x] Implementar `GET /api/v1/me`
  **🕒**: 10 min | **📋**: RF-008 | **🎯 Hecho cuando**: Retorna datos del usuario autenticado (id, correo, rol, activo, fecha_creacion)
  **➡️**: `POST /api/v1/logout` implementado

### Router de Usuarios

- [x] Crear router de usuarios en `backend/app/routes/users.py`
  **🕒**: 10 min | **📋**: RF-002, RF-005, RF-006 | **🎯 Hecho cuando**: Router con prefix `/api/v1` y tag `users` existe
  **➡️**: Router de autenticación implementado

- [x] Implementar dependencia `verificar_admin(usuario) -> Usuario`
  **🕒**: 10 min | **📋**: RF-002, RF-006 | **🎯 Hecho cuando**: Verifica rol admin, lanza 403 si no es admin
  **➡️**: Router de usuarios existe

- [x] Implementar `GET /api/v1/users`
  **🕒**: 15 min | **📋**: RF-002, RF-006 | **🎯 Hecho cuando**: Lista todos los usuarios (solo admin), retorna 200 con lista
  **➡️**: `verificar_admin()` implementado

- [x] Implementar `GET /api/v1/users/{id}`
  **🕒**: 10 min | **📋**: RF-006 | **🎯 Hecho cuando**: Retorna usuario por ID (solo admin), 200/404
  **➡️**: `GET /api/v1/users` implementado

- [x] Implementar `POST /api/v1/users`
  **🕒**: 20 min | **📋**: RF-002, RF-006, RF-009 | **🎯 Hecho cuando**: Crea usuario (solo admin), valida rol y correo, retorna 201/400/409/422
  **➡️**: `GET /api/v1/users/{id}` implementado

- [x] Implementar `PUT /api/v1/users/{id}`
  **🕒**: 20 min | **📋**: RF-002, RF-006, RF-009 | **🎯 Hecho cuando**: Actualiza usuario (solo admin), valida correo único y rol, 200/400/404/409
  **➡️**: `POST /api/v1/users` implementado

- [x] Implementar `DELETE /api/v1/users/{id}`
  **🕒**: 15 min | **📋**: RF-002, RF-006 | **🎯 Hecho cuando**: Elimina usuario (solo admin), valida no es último admin ni a sí mismo, 200/400/404
  **➡️**: `PUT /api/v1/users/{id}` implementado

### Configuración Principal

- [x] Incluir routers en `backend/app/main.py`
  **🕒**: 10 min | **📋**: Todas | **🎯 Hecho cuando**: `app.include_router(router_autenticacion)` y `app.include_router(router_usuarios)` existen
  **➡️**: Todos los routers implementados

- [x] Configurar evento startup para siembra inicial
  **🕒**: 10 min | **📋**: RF-005 | **🎯 Hecho cuando**: `@app.on_event("startup")` llamando a `inicializar_bd()` existe
  **➡️**: Routers incluidos

- [x] Añadir endpoint health check `GET /api/v1/health`
  **🕒**: 5 min | **📋**: - | **🎯 Hecho cuando**: Retorna `{"status": "ok", "version": "1.0.0"}`
  **➡️**: Evento startup configurado

- [x] Configurar CORS para desarrollo
  **🕒**: 10 min | **📋**: - | **🎯 Hecho cuando**: CORS permite `http://localhost:*` en desarrollo
  **➡️**: Health check implementado

- [x] Probar API con `uvicorn backend.app.main:app --reload`
  **🕒**: 15 min | **📋**: Todas | **🎯 Hecho cuando**: `GET /api/v1/health` devuelve 200, `POST /api/v1/login` funciona
  **➡️**: CORS configurado

---

## 🖥️ FASE 4: Frontend *(~3 horas)*

### Estructura Base

- [x] Crear `frontend/__init__.py`
  **🕒**: 5 min | **📋**: - | **🎯 Hecho cuando**: Archivo vacío existe
  **➡️**: Backend funciona

- [x] Crear directorios `frontend/views/`, `frontend/services/`
  **🕒**: 5 min | **📋**: - | **🎯 Hecho cuando**: Directorios existen
  **➡️**: `frontend/__init__.py` existe

- [x] Crear `frontend/views/__init__.py` y `frontend/services/__init__.py`
  **🕒**: 5 min | **📋**: - | **🎯 Hecho cuando**: Archivos vacíos existen
  **➡️**: Directorios creados

### Servicio de API

 - [x] Crear `frontend/services/api_client.py`
  **🕒**: 10 min | **📋**: RF-001, RF-004, RF-006, RF-007, RF-008 | **🎯 Hecho cuando**: Clase `ApiClient` con BASE_URL configurable existe
  **➡️**: `frontend/services/__init__.py` existe

 - [x] Implementar `ApiClient.login(correo, clave)`
  **🕒**: 15 min | **📋**: RF-001 | **🎯 Hecho cuando**: Hace POST a `/api/v1/login`, retorna respuesta JSON o lanza excepción
  **➡️**: `ApiClient` existe

 - [x] Implementar `ApiClient.logout(token)`
  **🕒**: 10 min | **📋**: RF-004, RF-007 | **🎯 Hecho cuando**: Hace POST a `/api/v1/logout`, retorna True si éxito
  **➡️**: `login()` implementado

 - [x] Implementar `ApiClient.get_me(token)`
  **🕒**: 10 min | **📋**: RF-008 | **🎯 Hecho cuando**: Hace GET a `/api/v1/me`, retorna datos del usuario o None
  **➡️**: `logout()` implementado

 - [x] Implementar `ApiClient.listar_usuarios(token)`
  **🕒**: 10 min | **📋**: RF-002, RF-006 | **🎯 Hecho cuando**: Hace GET a `/api/v1/users`, retorno lista de usuarios
  **➡️**: `get_me()` implementado

 - [x] Implementar `ApiClient.crear_usuario(token, correo, clave, rol)`
  **🕒**: 15 min | **📋**: RF-002, RF-006, RF-009 | **🎯 Hecho cuando**: Hace POST a `/api/v1/users`, retorno usuario creado
  **➡️**: `listar_usuarios()` implementado

 - [x] Implementar `ApiClient.eliminar_usuario(token, usuario_id)`
  **🕒**: 10 min | **📋**: RF-006 | **🎯 Hecho cuando**: Hace DELETE a `/api/v1/users/{id}`, retorno True si éxito
  **➡️**: `crear_usuario()` implementado

### Vistas

 - [x] Crear `frontend/views/login.py` con clase `LoginView`
  **🕒**: 20 min | **📋**: RF-001, RF-004, RF-008 | **🎯 Hecho cuando**: Formulario con correo, clave, botón login, mensaje de error
  **➡️**: `ApiClient.login()` implementado

 - [x] Implementar `on_login_click` en `LoginView`
  **🕒**: 20 min | **📋**: RF-001 | **🎯 Hecho cuando**: Valida campos, llaman `ApiClient.login()`, guarda token en sesión, navega a `/menu`
  **➡️**: `LoginView` existe

 - [x] Crear `frontend/views/menu.py` con clase `MenuView`
  **🕒**: 20 min | **📋**: RF-002, RF-008 | **🎯 Hecho cuando**: Muestra datos del usuario, botón logout, opciones según rol
  **➡️**: `ApiClient.get_me()` implementado

 - [x] Implementar logout en `MenuView`
  **🕒**: 10 min | **📋**: RF-004, RF-007 | **🎯 Hecho cuando**: Llama `ApiClient.logout()`, limpia sesión, navega a `/login`
  **➡️**: `MenuView` existe

 - [x] Crear `frontend/views/users.py` con clase `UsersView`
  **🕒**: 25 min | **📋**: RF-002, RF-006 | **🎯 Hecho cuando**: Tabla de usuarios, formulario crear/editar, botón eliminar
  **➡️**: `ApiClient.listar_usuarios()`, `crear_usuario()`, `eliminar_usuario()` implementados

 - [x] Implementar validación de rol en `UsersView`
  **🕒**: 10 min | **📋**: RF-002 | **🎯 Hecho cuando**: Redirige a `/menu` si usuario no es admin
  **➡️**: `UsersView` existe

 - [x] Implementar carga de usuarios en `UsersView`
  **🕒**: 15 min | **📋**: RF-006 | **🎯 Hecho cuando**: Carga y muestra lista de usuarios al entrar
  **➡️**: Validación de rol implementada

 - [x] Implementar formulario de creación en `UsersView`
  **🕒**: 20 min | **📋**: RF-006, RF-009 | **🎯 Hecho cuando**: Valida campos, llaman `ApiClient.crear_usuario()`, actualiza tabla
  **➡️**: Carga de usuarios implementada

 - [x] Implementar eliminación en `UsersView`
  **🕒**: 15 min | **📋**: RF-006 | **🎯 Hecho cuando**: Confirma eliminación, llaman `ApiClient.eliminar_usuario()`, actualiza tabla
  **➡️**: Formulario de creación implementado

### Navegación

 - [x] Crear `frontend/main.py` con manejo de rutas
  **🕒**: 15 min | **📋**: Todas | **🎯 Hecho cuando**: Configura `page.on_route_change`, maneja `/login`, `/menu`, `/usuarios`
  **➡️**: Todas las vistas existen

 - [x] Implementar redirección automática a `/login` sin token
  **🕒**: 10 min | **📋**: RF-004, RF-008 | **🎯 Hecho cuando**: Si no hay token en sesión, redirige a `/login`
  **➡️**: `frontend/main.py` existe

 - [x] Probar navegación entre vistas
  **🕒**: 15 min | **📋**: RF-001, RF-004, RF-006, RF-007, RF-008 | **🎯 Hecho cuando**: Login → Menu → Usuarios (admin) → Logout → Login funciona
  **➡️**: Redirección automática implementada

---

## 🧪 FASE 5: Tests Backend *(~2 horas)*

### Setup de Tests

 - [x] Crear `backend/tests/__init__.py`
  **🕒**: 5 min | **📋**: - | **🎯 Hecho cuando**: Archivo vacío existe
  **➡️**: Backend API funciona

 - [x] Crear `backend/tests/conftest.py` con fixtures
  **🕒**: 20 min | **📋**: Todas | **🎯 Hecho cuando**: Fixture `test_client` con BD limpia y siembra de prueba existe
  **➡️**: `backend/tests/__init__.py` existe

### Tests de Autenticación

- [x] Test: Login exitoso (200)
  **🕒**: 15 min | **📋**: RF-001 | **🎯 Hecho cuando**: POST `/api/v1/login` con credenciales válidas devuelve token y usuario
  **➡️**: Fixtures funcionan

- [x] Test: Login fallido - credenciales inválidas (401)
  **🕒**: 10 min | **📋**: RF-001 | **🎯 Hecho cuando**: POST `/api/v1/login` con clave incorrecta devuelve 401
  **➡️**: Login exitoso funciona

- [x] Test: Login fallido - usuario inactivo (403)
  **🕒**: 15 min | **📋**: RF-001 | **🎯 Hecho cuando**: POST `/api/v1/login` con usuario inactivo devuelve 403
  **➡️**: Login fallido 401 funciona

- [x] Test: Login fallido - correo inválido (422)
  **🕒**: 10 min | **📋**: RF-001, RF-009 | **🎯 Hecho cuando**: POST `/api/v1/login` con correo mal formateado devuelve 422
  **➡️**: Login fallido 403 funciona

- [x] Test: Login fallido - clave corta (422)
  **🕒**: 10 min | **📋**: RF-001, RF-009 | **🎯 Hecho cuando**: POST `/api/v1/login` con clave <8 devuelve 422
  **➡️**: Login fallido 422 correo funciona

- [x] Test: /me sin token (401)
  **🕒**: 10 min | **📋**: RF-008 | **🎯 Hecho cuando**: GET `/api/v1/me` sin header Authorization devuelve 401
  **➡️**: Login fallido clave corta funciona

- [x] Test: /me con token válido (200)
  **🕒**: 10 min | **📋**: RF-008 | **🎯 Hecho cuando**: GET `/api/v1/me` con token válido devuelve datos del usuario
  **➡️**: /me sin token funciona

- [x] Test: Logout (200)
  **🕒**: 10 min | **📋**: RF-004, RF-007 | **🎯 Hecho cuando**: POST `/api/v1/logout` invalida token, /me con token invalidado devuelve 401
  **➡️**: /me con token válido funciona

- [x] Test: Token UUID válido
  **🕒**: 10 min | **📋**: RF-004 | **🎯 Hecho cuando**: Token generado tiene 36 caracteres (UUID4)
  **➡️**: Logout funciona

- [x] Test: Solo 1 token activo por usuario
  **🕒**: 15 min | **📋**: RF-004 | **🎯 Hecho cuando**: Segundo login invalida el primer token
  **➡️**: Token UUID válido funciona

### Tests de Usuarios

- [x] Test: Listar usuarios como admin (200)
  **🕒**: 10 min | **📋**: RF-002, RF-006 | **🎯 Hecho cuando**: GET `/api/v1/users` con token admin devuelve lista de usuarios
  **➡️**: Tests de autenticación pasan

- [x] Test: Listar usuarios como vendedor (403)
  **🕒**: 10 min | **📋**: RF-002, RF-006 | **🎯 Hecho cuando**: GET `/api/v1/users` con token vendedor devuelve 403
  **➡️**: Listar usuarios admin funciona

- [x] Test: Crear usuario como admin (201)
  **🕒**: 15 min | **📋**: RF-002, RF-006, RF-009 | **🎯 Hecho cuando**: POST `/api/v1/users` con datos válidos devuelve usuario creado
  **➡️**: Listar usuarios vendedor funciona

- [x] Test: Crear usuario como vendedor (403)
  **🕒**: 10 min | **📋**: RF-002, RF-006 | **🎯 Hecho cuando**: POST `/api/v1/users` con token vendedor devuelve 403
  **➡️**: Crear usuario admin funciona

- [x] Test: Crear usuario con correo duplicado (409)
  **🕒**: 10 min | **📋**: RF-006, RF-009 | **🎯 Hecho cuando**: POST `/api/v1/users` con correo existente devuelve 409
  **➡️**: Crear usuario vendedor funciona

- [x] Test: Crear usuario con rol inválido (422)
  **🕒**: 10 min | **📋**: RF-006, RF-009 | **🎯 Hecho cuando**: POST `/api/v1/users` con rol "superadmin" devuelve 422
  **➡️**: Crear usuario correo duplicado funciona

- [x] Test: Eliminar usuario como admin (200)
  **🕒**: 10 min | **📋**: RF-006 | **🎯 Hecho cuando**: DELETE `/api/v1/users/{id}` con token admin elimina usuario
  **➡️**: Crear usuario rol inválido funciona

- [x] Test: Eliminar a sí mismo (400)
  **🕒**: 10 min | **📋**: RF-006 | **🎯 Hecho cuando**: DELETE `/api/v1/users/{id_admin}` con token admin devuelve 400
  **➡️**: Eliminar usuario admin funciona

- [x] Test: Eliminar último admin (400)
  **🕒**: 15 min | **📋**: RF-002, RF-006 | **🎯 Hecho cuando**: DELETE `/api/v1/users/{ultimo_admin}` devuelve 400
  **➡️**: Eliminar a sí mismo funciona

### Tests de Siembra

- [x] Test: Siembra inicial crea admin
  **🕒**: 15 min | **📋**: RF-005 | **🎯 Hecho cuando**: Al iniciar app sin usuarios, se crea admin desde `.env`
  **➡️**: Eliminar último admin funciona

- [x] Test: Siembra idempotente
  **🕒**: 10 min | **📋**: RF-005 | **🎯 Hecho cuando**: Reiniciar app no duplica admin
  **➡️**: Siembra crea admin funciona

- [x] Test: Siembra con usuarios no-admin
  **🕒**: 15 min | **📋**: RF-005 | **🎯 Hecho cuando**: Si hay usuarios pero no admin, se crea admin
  **➡️**: Siembra idempotente funciona

### Ejecución Final

- [x] Ejecutar `pytest -q` y confirmar que todos los tests pasan
  **🕒**: 10 min | **📋**: Todas | **🎯 Hecho cuando**: `pytest -q` devuelve `passed` sin errores
  **➡️**: Todos los tests implementados

---

## 🖼️ FASE 6: Tests Frontend *(~1 hora)*

 - [x] Crear `frontend/tests/__init__.py`
  **🕒**: 5 min | **📋**: - | **🎯 Hecho cuando**: Archivo vacío existe
  **➡️**: Backend tests pasan

 - [x] Test: Navegación entre vistas
  **🕒**: 15 min | **📋**: RF-001, RF-004, RF-006, RF-007, RF-008 | **🎯 Hecho cuando**: `/login` → `/menu` → `/usuarios` (admin) → `/login` funciona
  **➡️**: `frontend/tests/__init__.py` existe

 - [x] Test: Login exitoso
  **🕒**: 15 min | **📋**: RF-001 | **🎯 Hecho cuando**: Login con credenciales válidas navega a `/menu`
  **➡️**: Test navegación funciona

 - [x] Test: Login fallido
  **🕒**: 10 min | **📋**: RF-001 | **🎯 Hecho cuando**: Login con credenciales inválidas muestra error
  **➡️**: Login exitoso funciona

 - [x] Test: Logout
  **🕒**: 10 min | **📋**: RF-004, RF-007 | **🎯 Hecho cuando**: Logout navega a `/login` y limpia sesión
  **➡️**: Login fallido funciona

 - [x] Test: Gestión de usuarios (admin)
  **🕒**: 20 min | **📋**: RF-002, RF-006 | **🎯 Hecho cuando**: Admin puede crear usuario, ver lista, eliminar
  **➡️**: Logout funciona

 - [x] Test: Vendedor no ve gestión de usuarios
  **🕒**: 10 min | **📋**: RF-002 | **🎯 Hecho cuando**: Vendedor no tiene opción para `/usuarios`
  **➡️**: Gestión de usuarios admin funciona

 - [x] Ejecutar `pytest -q frontend/tests` y confirmar que todos pasan
  **🕒**: 10 min | **📋**: RF-001, RF-004, RF-006, RF-007, RF-008 | **🎯 Hecho cuando**: `pytest -q frontend/tests` devuelve éxito sin errores
  **➡️**: Vendedor no ve gestión funciona

---

## 🎯 Resumen

| **Fase** | **Tareas** | **Tiempo Estimado** | **RF Cubiertas** |
|----------|------------|---------------------|------------------|
| Fase 0: Preparación | 5 | ~1.5 horas | - |
| Fase 1: Modelos BD | 12 | ~2 horas | RF-001 a RF-005 |
| Fase 2: Servicios | 12 | ~3 horas | Todas |
| Fase 3: API Backend | 18 | ~2 horas | Todas |
| Fase 4: Frontend | 20 | ~3 horas | RF-001, RF-004, RF-006-008 |
| Fase 5: Tests Backend | 20 | ~2 horas | Todas |
| Fase 6: Tests Frontend | 7 | ~1 hora | RF-001, RF-004, RF-006-008 |
| **Total** | **94 tareas** | **~13 horas** | **100% RFs** |

---

## ✅ Checklist de Validación Final

- [ ] **Backend**: `pytest -q` pasa sin errores
- [ ] **Frontend**: `pytest -q frontend/tests` pasa sin errores
- [ ] **Integración**: Backend + Frontend funcionan juntos
- [ ] **Validaciones**: Todos los casos de error están cubiertos
- [ ] **Permisos**: Admin puede gestionar usuarios, vendedor no
- [ ] **Tokens**: Solo 1 token activo por usuario
- [ ] **Siembra**: Admin creado correctamente al inicio
- [ ] **Seguridad**: Contraseñas hasheadas, tokens invalidados

---

**Nota**: Cada tarea es **independiente** y puede ser asignada a diferentes desarrolladores. Las dependencias están claramente marcadas con ➡️.
