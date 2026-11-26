# Spec 004: Utilidad para crear o restablecer el administrador

## Descripción
Script de utilidad que crea el usuario `admin`, o restablece su clave, cuando no es posible iniciar sesión. El script pide el correo y la clave por consola, por lo que la clave no se guarda en el `.env` ni en el código. La creación y el restablecimiento usan la lógica de negocio de `backend/app/services/users.py`, con lo que la clave se guarda con hash bcrypt.

Dependencias: Spec 001 - Autenticación y Gestión de Usuarios (Completada).

Estado: **activa**. Plan y tareas en `plan.md` y `tasks.md`.

---

## Requisitos Funcionales

### RF-010: Ejecución del script
- **Ubicación**: `scripts/create_admin.py`
- **Ejecución**: `python scripts/create_admin.py` o `python scripts/create_admin.py --restablecer`
- **Flag `--restablecer`**: opcional; su comportamiento se define en RF-013
- **Interacción**:
  1. Pide el correo. Valor por defecto `admin@ventaspos.local`. El usuario puede escribir otro (por ejemplo `xxxxx@gmail.com`) o pulsar Enter para usar el valor por defecto.
  2. Pide la clave con entrada oculta (sin eco en pantalla).
  3. Pide repetir la clave para confirmar.
- **Opción no interactiva**: no soportada. La clave no se lee de argumentos ni de variables de entorno.
- **Plataforma**: Linux y Windows (constitución, regla 9).

### RF-011: Normalización y validación de entrada
- **Correo**:
  - Se eliminan espacios al inicio y al final, y se pasa a minúsculas.
  - Debe cumplir la regex de RF-009. La regex se mantiene: `admin@local` sigue siendo rechazado (decisión P1).
  - Si está vacío tras normalizar, se usa el valor por defecto.
  - Si no cumple el formato, se indica el error y se vuelve a pedir.
- **Clave**:
  - No se recortan espacios. Los espacios no se permiten en la clave.
  - Si no cumple la política de RF-012, se indica qué requisito falla y se vuelve a pedir.
  - Si la confirmación no coincide, se informa y se vuelven a pedir clave y confirmación (el correo no se vuelve a pedir).
- **Reintentos**: sin límite. La salida es con Ctrl+C (RF-016).

### RF-012: Política de clave
Se implementa como validación en `backend/app/services/users.py` (constitución, regla 5), y el script solo la invoca.
- Longitud entre **8 y 16 caracteres** (decisión P5).
- Al menos **una letra mayúscula** ASCII (`A-Z`).
- Al menos **un dígito** (`0-9`).
- Al menos **un carácter especial**, definido como cualquier carácter de `string.punctuation` (`!"#$%&'()*+,-./:;<=>?@[\]^_`{|}~`).
- **Sin espacios**.
- Aplica en la creación desde el script, en `--restablecer`, en la creación de usuarios desde la interfaz y en el login (decisión P6, opción B).
- **Login**: aplica la política completa. Las cuentas con claves anteriores deben restablecerse con `--restablecer` (ver nota de migración en Spec 001, RF-009).

### RF-013: Comportamiento según existencia del correo

**Sin `--restablecer`:**
- Si el correo no existe, crea el usuario con rol `admin` y `activo = true` (RF-014).
- Si el correo ya existe, **no modifica nada**, informa que el usuario ya existe y sugiere usar `--restablecer`. Código de salida `0`.

**Con `--restablecer`:**
- Si el correo existe, actualiza el hash de la clave, deja `activo = true` y el rol en `admin`. **Invalida todos los tokens de sesión activos del usuario** (RF-004).
- Si el correo no existe, se comporta como la creación sin flag (RF-014).
- Si el usuario existente tiene rol `vendedor`, **se rechaza**: no modifica nada, código de salida `1`, e indica que debe usarse otro correo (decisión P2, opción B).

### RF-014: Creación del administrador
- Usa `UserService.crear_usuario` para validar correo y rol.
- La clave se guarda con hash bcrypt (RF-003). Nunca en claro.
- La operación se ejecuta en **una sola transacción**. Si falla, se hace rollback y no queda ningún cambio parcial.

### RF-015: Base de datos
- **Ruta**: se resuelve igual que el backend. Si `RUTA_DATOS` está definida en `.env`, se usa esa; si no, `%APPDATA%\VentasPOS` en Windows y `~/.local/share/VentasPOS` en Linux (constitución, regla 3).
- **Base inexistente**: error, código de salida `1`. No se crea una base vacía.
- **Base sin esquema** (sin tablas o sin migraciones aplicadas): error, código de salida `1`, mensaje que indica ejecutar las migraciones. No se altera el esquema.
- **Base bloqueada** (por ejemplo, el backend la usa): error, código de salida `1`, mensaje claro. No hay reintentos automáticos.
- **Restricción de administrador (RF-002)**: tras cualquier operación debe existir al menos un usuario `admin` activo. Se cumple siempre por construcción, y se verifica antes de confirmar.

### RF-016: Salida y cancelación
- Mensajes en español.
- Código de salida `0` en éxito o en "ya existe sin `--restablecer`", y `1` en error.
- **Ctrl+C** en cualquier punto: sale con código `1`, sin cambios en la base (por la transacción de RF-014).
- Nunca imprime la clave, ni en pantalla ni en errores.
- No escribe archivos de log en esta versión. Solo usa salida estándar y de error.

### RF-017: Testabilidad
- La lógica del script está en funciones que reciben la fuente de entrada (correo, clave, confirmación) como parámetros, para que los tests no dependan de un terminal real.
- La base de datos de pruebas se pasa como parámetro o se configura por entorno; no se toca la base real.

### RF-018: Eliminación de credenciales por defecto (decisión P3 y P4)
- Se eliminan `ADMIN_CORREO` y `ADMIN_CLAVE` de `.env.example`.
- Se elimina la siembra automática del admin en `backend/app/db.py`, incluido el valor por defecto `admin123`.
- Consecuencia: el primer admin se crea solo con este script. Es válido porque la base aún no tiene datos importantes (P4).
- Esto **modifica RF-005 de la spec 001**. Requiere actualizar esa spec (solo con petición explícita; ver Entregables).

### RF-019: Renombrado de scripts (decisión P7)
Los scripts existentes se renombran a inglés (constitución, regla 6):

| Actual | Nuevo |
|--------|-------|
| `scripts/iniciar_todo.sh` | `scripts/start_all.sh` |
| `scripts/iniciar_backend.sh` | `scripts/start_backend.sh` |
| `scripts/iniciar_frontend.sh` | `scripts/start_frontend.sh` |

Referencias que deben actualizarse en el mismo cambio:
- `scripts/iniciar_todo.sh`: comentario de uso (línea 3) y mensaje `echo` (línea 20).
- `scripts/iniciar_frontend.sh`: comentario de uso (línea 3) y mensaje `echo` (línea 17).
- `scripts/iniciar_backend.sh`: comentario de uso (línea 3).
- `AGENTS.md`, línea 41: el comando de arranque. Hoy ya es incorrecto porque apunta a `scripts/iniciar.sh` y `scripts/iniciar.bat`, que no existen. Debe corregirse a los nombres nuevos. Editar `AGENTS.md` requiere autorización explícita.

No hay referencias en código Python, pruebas ni `docs/` a estos scripts, según la búsqueda realizada.

---

## Decisiones Tomadas

- **Correo por defecto**: `admin@ventaspos.local`, editable en el momento de ejecución.
- **Clave**: la escribe el usuario en cada ejecución. No se toma del `.env`.
- **Nombre del script**: `create_admin.py` (regla 6).
- **Normalización del correo**: se recortan espacios y se pasa a minúsculas.
- **Regex de correo**: se mantiene (P1). `admin@local` sigue rechazado.
- **Política de clave**: 8 a 16 caracteres, mayúscula, dígito, especial de `string.punctuation`, sin espacios (P5).
- **Credenciales por defecto**: se eliminan de `db.py` y `.env.example` (P3 y P4).
- **Restablecer un vendedor**: se rechaza (P2, opción B).
- **Política de clave en el login**: se aplica (P6, opción B).
- **Código de salida al existir el correo sin `--restablecer`**: `0`, porque no es un error.
- **Invalidación de sesiones al restablecer**: sí, todos los tokens del usuario.
- **Transacción**: una sola, con rollback ante error o cancelación.

---

## Pendientes

Ninguno. P1 a P7 están resueltos. La spec 001 (RF-001, RF-005, RF-009) y `AGENTS.md` quedan autorizados y actualizados en esta misma entrega.

---

## Entregables antes de programar

- [x] `plan.md` con la estructura de funciones y el flujo del script
- [x] `tasks.md` con tareas y pruebas
- [x] Activación en `specs/ACTIVE.md`
- [x] Resolución de P1 a P7
- [x] Actualización de la spec 001 (RF-001, RF-005 y RF-009)
- [ ] Edición de `AGENTS.md` (línea 41), que se hace junto con el renombrado de scripts (RF-019)

---

## Criterios de Aceptación

- [x] El script pide correo y clave, y crea el admin con hash bcrypt
- [x] El correo por defecto `admin@ventaspos.local` se usa al pulsar Enter
- [x] La entrada de correo se normaliza (espacios y minúsculas)
- [x] `admin@local` sigue siendo rechazado
- [x] Rechaza claves que no cumplan RF-012 e indica qué requisito falla
- [x] El login rechaza claves que no cumplan RF-012 (422)
- [x] Un vendedor con el correo indicado en `--restablecer` es rechazado sin cambios (P2)
- [x] Rechaza la confirmación distinta y vuelve a pedir clave y confirmación
- [x] Permite iniciar sesión con el correo y la clave creados
- [x] Ejecutarlo dos veces sin `--restablecer` no duplica usuarios ni modifica el existente
- [x] Con `--restablecer` cambia la clave y invalida las sesiones del usuario
- [x] Si la base no existe, o no tiene esquema, sale con error sin modificar nada
- [ ] Si la base está bloqueada, sale con error claro (no cubierto por test automatizado; verificación manual pendiente)
- [x] Ctrl+C no deja cambios parciales
- [x] La clave nunca aparece en salida ni en errores
- [x] `backend/app/db.py` ya no crea admin con credenciales por defecto
- [x] `.env.example` ya no contiene `ADMIN_CORREO` ni `ADMIN_CLAVE`
- [x] Los tres scripts de arranque tienen el nombre nuevo y sus mensajes apuntan a los nombres nuevos
- [x] `AGENTS.md` referencia los scripts de arranque con los nombres nuevos
- [ ] Funciona en Linux y Windows (Linux verificado; Windows pendiente de prueba manual, ver T20 en `tasks.md`)
- [x] Tests en `backend/tests/` cubren: creación, duplicado sin flag, restablecimiento, invalidación de sesiones, política de clave (cada requisito), normalización del correo, base inexistente, base sin esquema, rollback y ausencia de siembra con credenciales por defecto
- [x] `pytest -q` pasa en verde (367 pruebas, verificado el 2026-11-22)

---

## Fuera de Alcance

- Gestión de usuarios desde la interfaz (cubierta por Spec 001, salvo la política de RF-012)
- Cambio de correo del admin existente
- Creación de usuarios con rol `vendedor` desde el script
- Modo no interactivo (clave por argumentos o variables de entorno)
- Sistema de logs
- Renombrado de `iniciar.bat` (no existe en el repositorio; ver RF-019)
- Creación o cambio de rol de vendedores desde el script (P2)
