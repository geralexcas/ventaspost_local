# Plan de Implementación - Spec 005: Alta de artículo con compra y números de serie

**Spec**: [spec005.md](./spec005.md)
**Versión**: 1.0
**Dependencias**: Spec 002 (completada), Spec 003 (proveedores, en implementación)

---

## Módulos

### Backend
| Módulo | Archivo | Responsabilidad |
|--------|---------|-----------------|
| Migración | `backend/app/migrations/008_article_purchase_and_serials.py` | Agrega `supplier_id` y `serial_tracked` a `articles`; crea `serial_numbers`. |
| Modelo | `backend/app/models/serial_number.py` | Modelo `SerialNumber`. |
| Modelo (cambio) | `backend/app/models/articles.py` | Campos `supplier_id`, `serial_tracked`. |
| Esquemas | `backend/app/schemas/articles.py` | Campos `purchase_quantity`, `purchase_cost`, `supplier_id`, `serial_tracked`, `serial_numbers`. |
| Servicio | `backend/app/services/serial_numbers.py` | Validación, alta y retiro de seriales. |
| Servicio (cambio) | `backend/app/services/articles.py` | Alta con compra en transacción; llama a `InventoryService` y a `serial_numbers`. |
| Rutas | `backend/app/routes/serial_numbers.py` | Endpoints de seriales. |
| Rutas (cambio) | `backend/app/routes/articles.py` | Acepta los campos nuevos en `POST`. |

### Frontend
| Módulo | Archivo | Responsabilidad |
|--------|---------|-----------------|
| Vista (cambio) | `frontend/views/inventory.py` | Formulario de alta con cantidad, costo, proveedor (dropdown), checkbox de serie y campo de seriales. |
| Servicio API (cambio) | `frontend/services/api_client.py` | Métodos para seriales y para los campos nuevos. |

---

## Decisiones técnicas
- **Transacción única**: alta, movimiento y seriales se confirman juntos con `db.commit()` al final; ante error se hace `rollback`.
- **Reutilizar `InventoryService`**: no duplicar la fórmula de promedio ponderado (regla 5 de la constitución).
- **Índice único parcial en SQLite**: `CREATE UNIQUE INDEX ... WHERE status = 'in_stock'`.
- **Migración idempotente**: `IF NOT EXISTS` y comprobación de columnas con `PRAGMA table_info` antes de `ALTER TABLE`.
- **Escáner**: no requiere código especial; el campo de seriales acepta lectura línea por línea.

---

## Orden de implementación
1. Migración 008 y modelos.
2. Servicio de seriales (validaciones y operaciones).
3. Extender alta de artículo en `services/articles.py`.
4. Endpoints de seriales y ajuste en `POST /articles`.
5. Tests backend (unitarios e integración).
6. Frontend (formulario y llamadas API).
7. Tests de UI y `pytest -q` completo.

---

## Riesgos
- **Concurrencia en seriales**: dos altas con el mismo serial al mismo tiempo. Mitigación: índice único parcial (la base rechaza el segundo).
- **Migración sobre datos existentes**: artículos previos quedan con `serial_tracked = 0` y `supplier_id = NULL`, sin impacto.
