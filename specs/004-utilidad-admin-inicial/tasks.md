# Tareas de Implementación — Spec 004: Utilidad para crear o restablecer el administrador

Cada tarea toma **menos de 30 min**. Están ordenadas por dependencia. Marcar con `[x]` al completar.

---

## Fase 1: Política de clave en el servicio

- [x] **T1 — Implementar `validar_clave` en el servicio de usuarios**
  - Depende de: —
  - RF: RF-012
  - Hecho cuando: `backend/app/services/users.py` expone `validar_clave(clave) -> list[str]` con los cinco requisitos (longitud 8 a 16, mayúscula, dígito, especial de `string.punctuation`, sin espacios) y mensajes en español.

- [x] **T2 — Tests de la política de clave**
  - Depende de: T1
  - RF: RF-012
  - Hecho cuando: `backend/tests/test_password_policy.py` cubre cada requisito por separado, claves válidas en los límites (8 y 16 caracteres), y la lista vacía para claves válidas.

- [x] **T3 — Usar la política en `crear_usuario`**
  - Depende de: T1
  - RF: RF-012, RF-014
  - Hecho cuando: `crear_usuario` rechaza claves inválidas con `ValueError` que incluye los requisitos incumplidos. Tests existentes de la spec 001 siguen en verde o se actualizan con justificación.

---

## Fase 2: Login y restablecimiento

- [x] **T4 — Aplicar la política en el login**
  - Depende de: T1
  - RF: RF-001 (spec 001), RF-012
  - Hecho cuando: `backend/app/routes/auth.py` usa `validar_clave` en lugar de la comprobación de longitud y devuelve 422 con la lista de requisitos.

- [x] **T5 — Tests del login con la política**
  - Depende de: T4
  - RF: RF-012
  - Hecho cuando: un login con `admin123` devuelve 422; un login con clave válida sigue devolviendo 401 si la clave es incorrecta.

- [x] **T6 — Implementar `restablecer_admin` en el servicio**
  - Depende de: T3
  - RF: RF-013, RF-004
  - Hecho cuando: `backend/app/services/users.py` actualiza el hash, deja `activo = true` y rol `admin`, invalida los tokens del usuario (`session_tokens`), y rechaza a un usuario con rol `vendedor` con `ValueError`.

- [x] **T7 — Tests de restablecimiento**
  - Depende de: T6
  - RF: RF-013
  - Hecho cuando: `backend/tests/test_restablecer_admin.py` cubre: restablecer admin existente, rechazo de vendedor sin cambios, invalidación de sesiones y rechazo de correo inexistente en el servicio. La creación cuando el correo no existe la decide el script y se prueba en T12.

---

## Fase 3: Script

- [x] **T8 — Funciones de entrada inyectables en `create_admin.py`**
  - Depende de: —
  - RF: RF-011, RF-017
  - Hecho cuando: `scripts/create_admin.py` define `pedir_correo(entrada)` y `pedir_clave(entrada_oculta)` que reciben la función de entrada como parámetro; normaliza el correo (strip + lower) y usa el valor por defecto `admin@ventaspos.local` si está vacío.

- [x] **T9 — Validación de ruta y esquema de la base**
  - Depende de: —
  - RF: RF-015
  - Hecho cuando: el script resuelve la ruta según `RUTA_DATOS` o el SO, sale con código 1 si la base no existe o si no tiene la tabla `users` (nombre real del modelo; la spec 001 la llama `usuarios`), y no crea ningún archivo.

- [x] **T10 — Flujo de creación y restablecimiento en el script**
  - Depende de: T3, T6, T8, T9
  - RF: RF-010, RF-013, RF-014, RF-016
  - Hecho cuando: el script implementa el flujo del plan (sección 4), con flag `--restablecer`, reintento de clave y confirmación, transacción única y códigos de salida 0/1.

- [x] **T11 — Ctrl+C y rollback**
  - Depende de: T10
  - RF: RF-014, RF-016
  - Hecho cuando: Ctrl+C sale con código 1 sin cambios en la base, y un error durante la escritura hace rollback.

- [x] **T12 — Tests del script**
  - Depende de: T10, T11
  - RF: RF-017
  - Hecho cuando: `backend/tests/test_create_admin.py` cubre: creación cuando el correo no existe (movida desde T7), duplicado sin flag (exit 0, sin cambios), restablecimiento, vendedor rechazado, base inexistente, base sin esquema, normalización del correo, confirmación no coincidente, clave que no cumple y rollback. La clave no aparece en la salida.

---

## Fase 4: Eliminación de la siembra

- [x] **T13 — Eliminar la siembra automática en `db.py`**
  - Depende de: T10
  - RF: RF-005 (spec 001), RF-018
  - Hecho cuando: `backend/app/db.py` ya no crea ningún usuario `admin`, ni usa `admin123` ni `ADMIN_CORREO`/`ADMIN_CLAVE`.

- [x] **T14 — Quitar variables de `.env.example`**
  - Depende de: T13
  - RF: RF-018
  - Hecho cuando: `.env.example` no contiene `ADMIN_CORREO` ni `ADMIN_CLAVE`.

- [x] **T15 — Test de ausencia de credenciales por defecto**
  - Depende de: T13
  - RF: RF-018
  - Hecho cuando: un test arranca la base vacía y verifica que no existe ningún usuario tras la inicialización.

---

## Fase 5: Renombrado de scripts

- [x] **T16 — Renombrar los tres scripts de arranque**
  - Depende de: —
  - RF: RF-019
  - Hecho cuando: existen `scripts/start_all.sh`, `scripts/start_backend.sh` y `scripts/start_frontend.sh`, y ya no existen los nombres `iniciar_*.sh`.

- [x] **T17 — Actualizar referencias dentro de los scripts**
  - Depende de: T16
  - RF: RF-019
  - Hecho cuando: los comentarios de uso y los mensajes `echo` apuntan a los nombres nuevos (`start_backend.sh`, `start_frontend.sh`).

- [x] **T18 — Corregir `AGENTS.md`**
  - Depende de: T16
  - RF: RF-019
  - Hecho cuando: la línea 41 indica `scripts/start_all.sh` y el aviso de Windows se corrige para reflejar lo que existe realmente (no existe `iniciar.bat`).

---

## Fase 6: Activación y verificación

- [x] **T19 — Activar la spec 004 en `specs/ACTIVE.md`**
  - Depende de: —
  - RF: Constitución, regla 4
  - Hecho cuando: `ACTIVE.md` indica la spec 004 como activa y registra la fecha en el historial. Hecho antes de T1.

- [ ] **T20 — Verificación manual en Windows**
  - Depende de: T12, T16
  - RF: RF-016 (plataforma)
  - Hecho cuando: en Windows, el script se ejecuta con entrada oculta funcional, crea el admin, y el login con esas credenciales funciona. Resultado anotado aquí con la fecha.
  - Nota: pendiente de una máquina Windows; no verificable desde el entorno Linux de desarrollo.
  - Verificación parcial en Linux (2026-11-21): smoke test OK — crea el admin, login con la clave creada, duplicado sin cambios, `--restablecer` cambia la clave e invalida el token, y clave inválida no crea usuario. Falta la prueba real en Windows (entrada oculta y `%APPDATA%`).

- [x] **T21 — Suite completa**
  - Depende de: T2, T5, T7, T12, T15, T17, T18
  - RF: Constitución, regla 7
  - Hecho cuando: `pytest -q` pasa en `backend/tests` y `frontend/tests`.
