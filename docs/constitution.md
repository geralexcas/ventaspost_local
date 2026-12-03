# Constitución — VentasPOS Local

1. **Stack fijo y mínimo**: Python, FastAPI (127.0.0.1), SQLite, PySide6 (Qt 6), Ollama local, Tesseract, bcrypt. Ninguna dependencia de negocio nueva sin enmendar primero esta constitución. Docker es solo entorno de desarrollo/tests, nunca parte del paquete instalado.
2. **Local-first / offline**: la aplicación y el LLM funcionan sin internet. Ningún dato ni imagen sale del equipo.
3. **Datos en SQLite**: persistencia en SQLite con migraciones versionadas (`backend/app/migrations`). El archivo de base de datos vive en `%APPDATA%\VentasPOS` en Windows y `~/.local/share/VentasPOS` en Linux; exportaciones CSV en español (UTF-8, separador `;`).
4. **Spec antes que código**: ningún código se escribe sin una spec activa en `specs/`. Si código y spec divergen, primero se actualiza la spec y luego el código.
5. **Lógica fuera de la interfaz**: toda regla de negocio (IVA, validaciones, valoración de inventario, secuencias) vive en `backend/app/services/` y se expone por endpoints. La UI PySide6 es una capa delgada de presentación: no importa módulos del backend ni accede a SQLite directamente.
6. **Código en inglés**: carpetas, módulos, funciones, clases y variables en inglés (estándar del proyecto). No hay requisito de idioma para mensajes de usuario ni documentación.
7. **Sin tests no hay cambio**: toda funcionalidad incluye tests en `backend/tests/` y pruebas de UI en `frontend/tests/`, ambos con pytest. Al cerrar una tarea `pytest -q` debe pasar. (Enmienda: la verificación de UI usa pytest + pytest-qt en modo *offscreen*; ver nota al final.)
8. **Montos exactos**: valores monetarios se calculan siempre con `Decimal`; nunca `float` para dinero. Totales, IVA y acciones de redondeo (a 2 decimales) se definen en backend.
9. **Windows primero**: el objetivo del proyecto es un instalador `.exe` para Windows. Rutas y ubicación de datos se resuelven según el runtime (APPDATA, program dir). Desarrollar en Linux es aceptable, pero la compatibilidad Windows nunca se sacrifica.
10. **Códigos de barras**: EAN-13 opcional en artículos; validación por dígito de verificación. No se aceptan otros formatos salvo enmienda.
11. **IVA configurable**: los recibos no son documentos fiscales; el IVA es una tasa configurable por empresa y la valoración del inventario sale de su costo (promedio ponderado), no de precios seleccionados.
12. **Seguridad de acceso**: login local con hash de clave; roles `admin` (todo) y `vendedor` (ventas, consulta de inventario, consulta y alta de clientes, registro de abonos y consulta de saldos, cambio del indicador de IVA exento de artículos). Las sesiones usan token con expiración. Las contraseñas nunca se guardan en claro.
---

## Notas de enmienda

### 2026-11-18 — Verificación de UI con pytest (punto 7)
- **Motivo**: el comando `flet test --app frontend` no existe en `flet` 1.1.2. En esa versión `flet test` pide una plataforma (`linux`, `windows`, etc.) y ejecuta pruebas de integración de Flutter, que requieren el SDK de Flutter.
- **Decisión**: la verificación de UI se hace con pytest sobre `frontend/tests/`, usando mocks de `ApiClient` y de la página Flet. Son las pruebas que realmente se ejecutan hoy (25 de 242).
- **Impacto**: al cerrar una tarea se ejecuta `pytest -q`. No se requiere Flutter ni `flet test`.

### 2026-11-18 — Código en inglés (punto 6) y renombrado de estructura
- **Motivo**: estandarizar el código en inglés y evitar mezclar idiomas en identificadores.
- **Alcance**: carpetas y módulos (`models/`, `schemas/`, `routes/`, `services/`, `migrations/`, `views/`), clases, rutas HTTP, nombres de tablas de negocio y de usuarios.
- **Excepciones**: nombres de columnas, campos JSON, nombres de métodos y funciones y textos de la interfaz siguen en español.
- **Detalle**: ver `specs/CHANGES-002.md`, versión 1.1.

### 2026-11-18 — Vendedor puede crear clientes (punto 12)
- **Motivo**: durante una venta el vendedor necesita registrar clientes nuevos sin esperar al admin.
- **Cambio**: el rol `vendedor` puede consultar y crear clientes. No puede editarlos ni darlos de baja, ni gestionar proveedores.
- **Referencia**: `specs/003-proveedores-clientes/spec003.md`, D-2 y permisos por rol.


### 2026-11-25 — Vendedor: abonos, saldos e IVA exento de artículos (punto 12)
- **Motivo**: durante una venta a crédito el vendedor necesita registrar abonos de clientes, consultar su saldo y corregir el indicador de IVA exento de un artículo sin esperar al admin.
- **Cambio**: el rol `vendedor` puede registrar abonos, consultar saldos de clientes y cambiar el indicador `taxable` de los artículos.
- **Lo que no cambia**: el vendedor sigue sin poder dar de alta artículos, gestionar proveedores, cambiar la tasa de IVA ni hacer ajustes de inventario. La anulación de recibos por vendedor se mantiene como ya estaba definida en la spec 007 (D-7).
- **Referencia**: `specs/007-recibo-ventas/spec007.md`, RF-071, RF-075 y RF-078.

### 2026-12-02 — Migración del frontend a PySide6 (puntos 1, 5 y 7)
- **Motivo**: sustituir la capa de presentación Flet por una interfaz de escritorio nativa Qt 6 (PySide6), manteniendo intactos el backend FastAPI, SQLite, OCR y Ollama.
- **Dependencias aprobadas**: `PySide6` (Qt 6) para la UI y `pytest-qt` para las pruebas de interfaz. Se declaran en `frontend/requirements.txt`. No se añaden dependencias de negocio.
- **Alcance**:
  - `frontend/` pasa a contener la aplicación PySide6 (`main.py`, `api/`, `models/`, `ui/views/`, `ui/widgets/`, `ui/styles/`, `tests/`).
  - La app Flet anterior se conserva en `frontend_legacy/` como referencia y no se elimina.
  - La UI sigue consumiendo exclusivamente la API HTTP en `127.0.0.1:8001`; nunca importa módulos del backend ni abre SQLite.
  - Las llamadas HTTP se ejecutan en `QThreadPool` y notifican a la interfaz mediante señales; el hilo principal de Qt no realiza E/S de red.
- **Pruebas de UI**: `pytest -q` sobre `frontend/tests/` con `pytest-qt` y `QT_QPA_PLATFORM=offscreen`. No se usa Flutter ni `flet test`.
- **Pendiente**: la captura automática de facturas (OCR + Ollama) se muestra como no disponible porque el backend aún no expone esos endpoints; la recepción manual de mercancía usa el endpoint de ajuste de inventario con promedio ponderado.
- **Empaquetado**: el instalador Windows del frontend PySide6 queda pendiente de definir; el comando `flet build` solo aplica al frontend legado.

