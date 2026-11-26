# Plan de Implementación - Spec 006: Datos fiscales y bancarios del proveedor

**Spec**: [spec006.md](./spec006.md)
**Versión**: 1.1
**Dependencias**: Spec 003 (completada)

---

## Módulos

### Backend
| Módulo | Archivo | Responsabilidad |
|--------|---------|-----------------|
| Migración | `backend/app/migrations/007_rename_proveedores_to_suppliers.py` | Renombra tabla; agrega `nit`, `nit_normalizado` y `cuenta_bancaria`; elimina índices antiguos; crea nuevos. Incluye `down()`. |
| Respaldo | `backend/app/migrations/__init__.py` (o helper en `db.py`) | Copia `ventaspos.db` a `ventaspos.db.bak-<fecha>` antes de migrar 007. |
| Registro | `backend/app/migrations/__init__.py` | Añade `007_rename_proveedores_to_suppliers` a `MIGRACIONES_REGISTRADAS`. |
| Modelo | `backend/app/models/proveedor.py` | `__tablename__ = "suppliers"`; añade `nit`, `nit_normalizado`, `cuenta_bancaria`. Columnas existentes sin cambio. |
| Servicio | `backend/app/services/proveedores.py` | Normalización y validación de `nit` y `cuenta_bancaria`; unicidad por `nit_normalizado`; captura de `IntegrityError` → 409; PUT con vacío borra; filtro `nit`. |
| Rutas | `backend/app/routes/proveedores.py` | Esquemas con `nit` y `cuenta_bancaria`; parámetro de filtro `nit`. |

### Frontend
| Módulo | Archivo | Responsabilidad |
|--------|---------|-----------------|
| Vista | `frontend/views/proveedores.py` | Campos `nit` y `cuenta_bancaria` en el formulario y en la tabla. Sin validación de formato. |
| Cliente API | `frontend/services/api_client.py` | `crear_proveedor` y `actualizar_proveedor` aceptan `nit` y `cuenta_bancaria`; listado acepta filtro `nit`. |

---

## Decisiones técnicas

- **Renombrado de tabla**: `ALTER TABLE proveedores RENAME TO suppliers`. No hay `RENAME COLUMN`, así que no depende de la versión de SQLite más allá de `ALTER TABLE` básico.
- **Índices antiguos**: `DROP INDEX IF EXISTS idx_proveedores_nombre` y `idx_proveedores_activo`; luego se crean `idx_suppliers_nombre` y `idx_suppliers_activo`. El índice único de `nombre` ya existe como `UNIQUE` en la definición de tabla; se mantiene.
- **Índice de NIT**: `CREATE UNIQUE INDEX idx_suppliers_nit ON suppliers(nit_normalizado) WHERE nit_normalizado IS NOT NULL`.
- **Normalización de NIT**: `nit.strip()`; validar `^[0-9-]+$` y longitud 5 a 20 sobre el valor sin espacios; `nit_normalizado = nit.replace("-", "")`, validar longitud de dígitos 5 a 20 también.
- **Normalización de cuenta**: `strip()`, quitar espacios y guiones internos, validar `^[A-Za-z0-9]+$` y longitud 8 a 34; guardar `.upper()`.
- **Respaldo**: `shutil.copy2` a `ventaspos.db.bak-YYYYMMDD-HHMMSS`. Si la copia lanza excepción, la migración se aborta antes de tocar la base.
- **Reversión**: `down()` renombra `suppliers` a `proveedores`, elimina `nit_normalizado`/`nit`/`cuenta_bancaria` (SQLite no soporta `DROP COLUMN` en versiones antiguas; ver riesgo R-2) y recrea los índices antiguos.
- **Captura de concurrencia**: en `crear_proveedor`, `db.commit()` dentro de `try` que captura `IntegrityError` y lanza `HTTPException(409)`.

---

## Orden de implementación
1. Helper de respaldo y migración 007 (con `down()`), registro en `__init__.py`.
2. Modelo `Proveedor` con `__tablename__ = "suppliers"` y columnas nuevas.
3. Servicio: normalización, validaciones, unicidad, PUT con vacío, filtro `nit`, `IntegrityError`.
4. Rutas: esquemas y parámetro `nit`.
5. Tests backend (migración, validaciones, permisos, concurrencia simulada).
6. Vista y cliente API de la UI.
7. `pytest -q` completo.

---

## Riesgos
- **R-1 Código que usa el nombre antiguo de tabla**: buscar `proveedores` como nombre de tabla en `__tablename__`, `FROM`, `text()` o migraciones posteriores antes de cerrar.
- **R-2 `DROP COLUMN` en `down()`**: requiere SQLite 3.35+. Si la versión es menor, `down()` debe recrear la tabla (copiar datos y reconstruir). Se decide en implementación según la versión instalada; se documenta en el test de reversión.
- **R-3 Datos duplicados de NIT existentes**: hoy no existe la columna `nit`, así que la migración crea el índice sobre columna vacía. No hay riesgo de datos previos.
- **R-4 Spec 005**: depende de `suppliers` y de `nit`. Debe ejecutarse después de esta spec.
- **R-5 Pendiente P-1 (spec 002)**: no bloquea esta spec.
