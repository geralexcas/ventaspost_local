# Plan de Implementación — Spec 004: Utilidad para crear o restablecer el administrador

**Spec**: `specs/004-utilidad-admin-inicial/spec004.md`  
**Constitución**: `docs/constitution.md`  
**Estado**: listo para implementar  
**Depende de**: Spec 001 (Autenticación y Gestión de Usuarios, completada)

---

## 1. Visión general

Reemplazar la siembra automática del administrador por un script interactivo que pide correo y clave por consola. Aplicar una política única de clave (8 a 16 caracteres, mayúscula, dígito, especial, sin espacios) en el servicio de usuarios, de modo que la usan el script, la creación desde la interfaz y el login. Renombrar los scripts de arranque a inglés y actualizar sus referencias.

La lógica de negocio vive en `backend/app/services/users.py` (constitución, regla 5). El script es una capa delgada de entrada y salida.

---

## 2. Cambios por módulo

| Módulo | Ruta | Cambio | RF |
|--------|------|--------|----|
| Servicio de usuarios | `backend/app/services/users.py` | Añadir `validar_clave(clave) -> list[str]` con la lista de requisitos incumplidos. Añadir `restablecer_admin(db, correo, clave)` (hash nuevo, rol admin, activo, invalidar tokens). Llamar a `validar_clave` en `crear_usuario` | RF-012, RF-013, RF-014 |
| Login | `backend/app/routes/auth.py` | Reemplazar la validación de longitud por `validar_clave` (422). Mantener regex de correo | RF-001 (spec 001), RF-012 |
| Creación desde interfaz | `backend/app/routes/users.py` | Sin cambio de lógica: al llamar a `crear_usuario` ya se valida la clave. Ajustar mensajes 422 | RF-012 |
| Script | `scripts/create_admin.py` | Entrada por consola (correo con valor por defecto, clave oculta, confirmación), flag `--restablecer`, códigos de salida, Ctrl+C | RF-010, RF-011, RF-013, RF-016 |
| Siembra | `backend/app/db.py` | Eliminar la creación automática de `admin` y sus valores por defecto (`admin123`) | RF-018 |
| Variables | `.env.example` | Eliminar `ADMIN_CORREO` y `ADMIN_CLAVE` | RF-018 |
| Scripts de arranque | `scripts/iniciar_todo.sh`, `iniciar_backend.sh`, `iniciar_frontend.sh` | Renombrar a `start_all.sh`, `start_backend.sh`, `start_frontend.sh`. Actualizar comentarios de uso y mensajes `echo` | RF-019 |
| Documentación de comandos | `AGENTS.md` (línea 41) | Corregir el comando de arranque a los nombres nuevos | RF-019 |
| Spec 001 | `specs/001-autenticacion-usuarios/spec001.md` | Ya actualizada (RF-001, RF-005, RF-009) | — |

---

## 3. Política de clave (una sola implementación)

`validar_clave(clave)` devuelve la lista de requisitos incumplidos. Lista vacía significa clave válida. Cada requisito tiene un mensaje en español.

| Requisito | Regla | Mensaje si falla |
|-----------|-------|------------------|
| Longitud | `8 <= len(clave) <= 16` | "La clave debe tener entre 8 y 16 caracteres" |
| Mayúscula | al menos un `A-Z` | "Debe contener al menos una mayúscula" |
| Dígito | al menos un `0-9` | "Debe contener al menos un número" |
| Especial | al menos un carácter de `string.punctuation` | "Debe contener al menos un carácter especial" |
| Sin espacios | ningún carácter de espacio | "No puede contener espacios" |

El script muestra cada mensaje de la lista. La ruta de login devuelve 422 con la lista en `detail`.

---

## 4. Flujo del script `create_admin.py`

```
1. Resolver ruta de la base (RUTA_DATOS o ruta por SO)
2. Verificar que la base existe            → si no: error, salir 1
3. Verificar esquema (tabla users)        → si no: error, salir 1
4. Pedir correo (default admin@ventaspos.local)
   - normalizar: strip + lower
   - validar regex (RF-009)                → si falla: repetir
5. Buscar usuario por correo
   - sin --restablecer y existe            → informar, salir 0 (sin cambios)
   - con --restablecer y existe con rol vendedor → rechazar, salir 1
   - con --restablecer y existe como admin  → pedir clave, restablecer
   - no existe                              → pedir clave, crear
6. Pedir clave (oculta) y confirmación
   - validar_clave                          → si falla: mostrar requisitos, repetir clave
   - si no coincide: repetir clave y confirmación
7. Ejecutar en una transacción
   - crear: UserService.crear_usuario (rol admin, activo)
   - restablecer: restablecer_admin (hash nuevo, activo, rol admin, invalidar tokens)
   - error: rollback, salir 1
8. Mensaje de éxito, salir 0
```

Ctrl+C en cualquier paso: salir con código 1 y sin cambios (la transacción se abre solo en el paso 7).

---

## 5. Estructura de la prueba y testabilidad

- Funciones con entrada inyectable: `pedir_correo(entrada)`, `pedir_clave(entrada_oculta)`, para que los tests usen listas de respuestas y no un terminal.
- Base de datos de pruebas: SQLite temporal con migraciones aplicadas, pasada como parámetro (RF-017).
- Casos de test en `backend/tests/test_create_admin.py` y `backend/tests/test_password_policy.py`.
- Verificación en Windows: manual, documentada en `tasks.md`.

---

## 6. Orden de implementación

1. Política de clave en el servicio (sin tocar el script)
2. Login usa la política
3. Restablecimiento y creación en servicio
4. Script
5. Eliminación de la siembra y de variables
6. Renombrado de scripts y `AGENTS.md`
7. Verificación completa (`pytest -q`)

Ver el desglose en `tasks.md`.

---

## 7. Riesgos

- **Cuentas existentes no entran**: las cuentas con claves antiguas (`admin123`) fallan la política al login. Mitigación: documentar `--restablecer` como primer paso tras el cambio.
- **Base con datos**: la eliminación de la siembra no borra datos. Si la base ya tiene un admin, el script lo restablece con `--restablecer`.
- **Renombrado**: si algún usuario tiene accesos directos o documentación externa con los nombres antiguos, dejarán de funcionar. Mitigación: los nombres solo aparecen en el repositorio (ver RF-019).
