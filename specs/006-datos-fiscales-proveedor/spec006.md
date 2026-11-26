# Spec 006: Datos fiscales y bancarios del proveedor

**Versión**: 1.1

## Descripción
Amplía el registro de proveedores (spec 003, cerrada) con el NIT y la cuenta bancaria opcionales. Renombra la tabla `proveedores` a `suppliers`, como exige la constitución para nombres de tablas de negocio.

Dependencias:
- Spec 003 - Proveedores y Clientes (completada). Esta spec modifica su tabla y añade campos a su API.
- Constitución, enmienda 2026-11-18: nombres de tablas de negocio en inglés; nombres de columnas y campos JSON en español.

Estado: **activa** (ver `specs/ACTIVE.md`).

---

## Convención de nombres

**Decisión** (corrige v1.0): solo cambia el nombre de la tabla. Columnas, campos JSON y rutas conservan su nombre en español, según la enmienda de la constitución de 2026-11-18.

| Elemento | Antes | Ahora |
|----------|-------|-------|
| Tabla | `proveedores` | `suppliers` |
| Columnas | `nombre`, `contacto`, `telefono`, `email`, `direccion`, `condiciones_pago`, `activo`, `fecha_creacion` | **sin cambio** |
| Columnas nuevas | — | `nit`, `cuenta_bancaria` |
| Campos JSON | español (igual que columnas) | **sin cambio** + `nit`, `cuenta_bancaria` |
| Ruta HTTP | `/api/v1/proveedores` | **sin cambio** |

**Nota de nombres nuevos**: `nit` ya es un nombre válido en español. `cuenta_bancaria` se elige en español para mantener coherencia con las columnas existentes (en lugar de `bank_account`).

**Mensajes de error y textos de interfaz**: en español.

**Nota sobre la spec 002**: `articles` y `inventory_movements` usan columnas en inglés por la spec 002 v1.2, anterior a la enmienda de la constitución. Esa discrepancia queda fuera de esta spec y se registra en el apartado de pendientes.

---

## Requisitos Funcionales

### RF-060: Renombrado de tabla
- **Migración**: `007_rename_proveedores_to_suppliers`.
- Renombra la tabla `proveedores` a `suppliers`. No renombra columnas.
- Recrea los índices existentes con el nuevo nombre de tabla y **elimina** los antiguos `idx_proveedores_nombre` e `idx_proveedores_activo`, para no dejar índices huérfanos.
- Los datos existentes se conservan.
- **Idempotente**: si la tabla `suppliers` ya existe y `proveedores` no, no hace nada.
- **Reversible**: define `down()`, que renombra `suppliers` de vuelta a `proveedores` y recrea los índices antiguos. Sigue el patrón de `005_create_proveedores.py`.
- **Respaldo previo**: antes de aplicar la migración, la aplicación o el script de arranque copia el archivo de base de datos a `ventaspos.db.bak-<fecha>` en la misma carpeta. Si la copia falla, la migración no se ejecuta.
- **Versión de SQLite**: la migración requiere SQLite 3.25 o superior para `RENAME COLUMN`. Como esta migración no renombra columnas, el requisito es solo `ALTER TABLE ... RENAME TO`, disponible desde SQLite 3.x antiguo. Si falla, error explícito y no se aplica nada.

### RF-061: Campos `nit` y `cuenta_bancaria`
- **`nit`**: opcional.
  - Se eliminan espacios al inicio y al final.
  - Se aceptan solo dígitos y guion (`-`). Cualquier otro carácter (incluido el espacio interno) devuelve 422.
  - Longitud entre 5 y 20 caracteres después de normalizar.
  - Se guarda sin guiones (solo dígitos) para comparar duplicados. El valor original se conserva en la columna para mostrarlo tal como se capturó.
  - **Único** cuando se proporciona, comparando la forma normalizada (sin guiones).
  - Cadena vacía o solo espacios se guarda como `NULL`.
- **`cuenta_bancaria`**: opcional.
  - Se eliminan espacios al inicio y al final, y se eliminan espacios internos y guiones para validar.
  - Se aceptan solo caracteres alfanuméricos (letras `A-Z`, `a-z` y dígitos `0-9`), porque el formato IBAN incluye letras. Otros caracteres devuelven 422.
  - Longitud entre 8 y 34 caracteres después de normalizar (límite de IBAN).
  - Se guarda en mayúsculas.
  - No es única.
  - Cadena vacía o solo espacios se guarda como `NULL`.
- Ambos se validan en `backend/app/services/proveedores.py`, no en la interfaz (constitución, punto 5).

### RF-062: API de proveedores
- Mismos endpoints y permisos de la spec 003 (solo admin), en `/api/v1/proveedores`.
- Campos JSON en español, igual que hoy, con los nuevos campos `nit` y `cuenta_bancaria`.
- **Filtros de listado**: `nombre` (parcial, igual que hoy), `activo` (igual que hoy) y `nit` (**exacto**, sobre la forma normalizada sin guiones).
- **Actualización (PUT)**: enviar `nit` o `cuenta_bancaria` como cadena vacía **borra** el valor (lo guarda como `NULL`). Omitir el campo no modifica el valor. Así se resuelve el caso de borrar un dato ya guardado.
- **Errores**:
  - Formato inválido de `nit` o `cuenta_bancaria`: **422**.
  - `nit` duplicado: **409**.
  - Proveedor inexistente: **404**.
  - Usuario sin rol admin: **403**.
- **Orden de validación**: primero formato (422), después unicidad (409).

### RF-063: Interfaz
- El formulario de proveedores (`frontend/views/proveedores.py`) añade los campos `nit` y `cuenta_bancaria`, opcionales.
- `frontend/services/api_client.py`: `crear_proveedor` y `actualizar_proveedor` aceptan `nit` y `cuenta_bancaria`. Los métodos de listado aceptan el filtro `nit`.
- La UI no valida formato; muestra el mensaje de error que devuelve el backend.

### RF-064: Concurrencia y unicidad en base de datos
- La unicidad de `nit` se garantiza también en base de datos con un índice único parcial: `CREATE UNIQUE INDEX idx_suppliers_nit ON suppliers(nit_normalizado) WHERE nit_normalizado IS NOT NULL`.
- Para esto se añade la columna `nit_normalizado` (solo dígitos), que es la que se indexa. La columna `nit` conserva el valor capturado.
- Si dos altas simultáneas pasan la validación del servicio, el índice rechaza la segunda con `IntegrityError`. El servicio captura ese error y lo devuelve como **409**.

---

## Criterios de Aceptación
- [x] Migración 007 renombra `proveedores` a `suppliers`, conserva datos y no renombra columnas
- [x] Migración 007 elimina los índices `idx_proveedores_*` y crea los nuevos
- [x] Migración 007 es idempotente
- [x] Migración 007 tiene `down()` que revierte el renombrado
- [x] Se crea respaldo `.bak-<fecha>` antes de migrar; si falla, no se migra
- [x] `nit`: se normaliza, valida (422), guarda `nit_normalizado` y es único (409)
- [x] `nit` con espacios internos devuelve 422
- [x] `cuenta_bancaria`: se normaliza, acepta letras, valida longitud 8 a 34 (422) y guarda en mayúsculas
- [x] Cadena vacía o solo espacios en `nit` o `cuenta_bancaria` se guarda como `NULL`
- [x] PUT con cadena vacía borra el valor; PUT sin el campo lo conserva
- [x] Filtro `nit` es exacto sobre la forma normalizada; filtro `nombre` sigue siendo parcial
- [x] Índice único de base de datos rechaza NIT duplicado aunque la validación se salte
- [x] Usuario sin rol admin recibe 403 en todos los endpoints de proveedores
- [x] La UI muestra y envía `nit` y `cuenta_bancaria`
- [x] Tests cubren migración (con datos, idempotencia, reversión), validaciones, unicidad, PUT con vacío, filtros y permisos
- [x] `pytest -q` pasa sin errores

---

## Pendientes fuera de esta spec
- **P-1**: discrepancia entre la spec 002 v1.2 (columnas de `articles` en inglés) y la enmienda de la constitución (columnas en español). Requiere decisión propia; no se corrige aquí.
- **P-2**: la regla de la spec 003 que impide borrar proveedores con artículos depende de `Article.proveedor_id`, que se crea en la spec 005. Hasta entonces, la comprobación no tiene efecto y debe marcarse en tests como pendiente.
