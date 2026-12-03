# Guía de desarrollo y operación — VentasPOS Local

## 1. Arquitectura

```
                     ┌─────────────────────┐
  Usuario → PySide6   │  Frontend PySide6   │
  (ventana           │  (vistas, controles)│
  escritorio)         └─────────┬───────────┘
                                │ HTTP 127.0.0.1:8001
                     ┌──────────▼───────────┐
                     │ FastAPI (backend/app)│
                     │  routes ← services → │
                     │  SQLAlchemy/SQLite   │
                     └──────────┬───────────┘
                                │ archivo db.sqlite
                     ┌──────────▼───────────┐
                     │      SQLite          │
                     └──────────────────────┘

  OCR:      scripts/ocr → tesseract
  LLM:      backend/app/libreria_cliente_ollama → http://localhost:11434
```

- La aplicación consiste en un **FastAPI embebido** que escucha en `127.0.0.1:8001` y una **UI PySide6 (Qt 6)** que lo consume. En el `.exe` de Windows ambos se ejecutan dentro del mismo proceso (FastAPI como servicio interno). La app Flet anterior se conserva en `frontend_legacy/` como referencia.
- **SQLite** es la única fuente de verdad: `inventario.sqlite` en la carpeta de datos.
- Ollama se instala **en el host**; el paquete no lo incluye. Si no está presente, la captura de facturas muestra un aviso de compatibilidad degradada.

## 2. Mapa de la app

```
backend/
  app/
    main.py              # FastAPI + contexto de aplicación
    db.py                # sesión SQLite y helper de consultas
    routes/              # routers (los endpoints de la API)
    services/            # lógica de negocio (IVA, inventario, captura)
    models/              # modelos SQL (una capa de acceso a datos)
    schemas/             # esquemas Pydantic (request/response)
    migrations/          # migraciones de esquema versionadas
    ollama_client.py     # cliente HTTP del LLM local (pendiente)
  tests/                 # pytest (integración API)

frontend/
  main.py                # entrada QApplication + tema QSS
  api/                   # cliente HTTP, sesión y servicios por dominio
  models/                # modelos de tabla QAbstractTableModel
  ui/
    styles/              # tema claro central (main.qss)
    widgets/             # sidebar, lector de códigos, avisos, toasts
    views/               # login, panel, ventas, artículos, socios, compras, usuarios
  tests/                 # pruebas de UI (pytest + pytest-qt, offscreen)

frontend_legacy/         # app Flet anterior, solo referencia

ops/                     # compose.development.yaml, compose.produccion.yaml
specs/                   # specs activas (NNN-nombre/{specNNN.md,plan.md,tasks.md})
scripts/                 # utilidades: ocr.py, backups.sh/backup.bat, iniciar
docs/                    # esta guía, constitución, actas
```

## 3. Flujo de trabajo por specs

1. Cada nueva funcionalidad se desarrolla en una spec `specs/NNN-nombre/` con:
   - `specNNN.md` (p. ej. `spec001.md`, `spec002.md`) — requisito, comportamientos, contratos de endpoints (RF-*).
   - `plan.md` — plan de implementación a seguir.
   - `tasks.md` — tarea a ejecutar.
2. La spec activa se indica en `specs/ACTIVE.md`.
3. Antes de implementar, leer `docs/constitution.md` y la spec activa.
4. Implementar apartado por apartado del plan, dejar tests, pasar `pytest -q` (backend y UI).

## 4. Variables de configuración (`.env` en la raíz del proyecto)

| Variable | Descripción |
|---|---|
| `PUERTO_API` | Puerto del FastAPI (por defecto `8000`) |
| `RUTA_DATOS` | Directorio de la base de datos y respaldos (Windows: `%APPDATA%\VentasPOS`) |
| `ADMIN_CORREO` / `ADMIN_CLAVE` | Cuenta admin inicial (se siembra idempotente) |
| `OLLAMA_URL` | URL del LLM local (por defecto `http://localhost:11434`) |
| `MODELO_TEXTO` | Modelo de lenguaje para PDFs con texto (se elige al instalar) |
| `MODELO_VISION` | Modelo de visión para escaneos/JPG (se recomienda `qwen2.5-vl`) |
| `IVA_REGIMEN` | `comun` o `exento`; define el tratamiento del IVA en los recibos |
| `TASA_IVA` | `0.19` por defecto (modificar según regla) |
| `STOCK_MINIMO` | Umbral de alerta de productos por agotarse (por defecto `5`) |

> Los modelos del LLM no se fijan por adelantado: se eligen al instalar el programa (`ollama pull <modelo>`).

## 5. Base de datos y respaldos

- Esquema versionado en `backend/app/migrations` (scripts que se ejecutan idempotente al iniciar).
- Respaldo automático: al cerrar la app se copia `db.sqlite` a `backups/db-<timestamp>.sqlite` dentro de la ruta de datos.
- Restauración manual: copiar el archivo deseado sobre `db.sqlite` y verificar que está en una versión coherente.

## 6. Roles y permisos

| Rol | Permisos |
|---|---|
| `admin` | Todo: usuarios, artículos, compras, ventas, inventario, reportes |
| `vendedor` | Ventas (recibos), consulta de inventario, consulta y alta de clientes |

- Login por correo/clave con hash. Token con expiración de 8 horas.
- El token se gestiona en memoria en `frontend/api/session.py` y nunca se escribe en disco.

## 7. Captura de datos de facturas (OCR + LLM local)

Proceso de 4 pasos:

1. **Preparación**: PDF con texto (PyMuPDF) o escaneado/JPG. Si no hay texto leíble, se corre **Tesseract**.
2. **LLM**: si el documento es escaneado o la extracción es mala, se envía a `MODELO_VISION` con la imagen y un prompt definido en `services/prompt_templates.py` pidiendo JSON estricto (`proveedor`, fecha, artículos, cantidades y precios, totales).
3. **Validación**: el servicio valida el JSON (fecha conocida o no, artículos con nombre y costo, totales aritméticos).
4. **Revisión manual**: la UI presenta la captura en una pantalla de revisión (campos editables) antes de guardarla.

> **Estado actual**: el backend todavía no expone los endpoints de OCR/Ollama. La vista de Compras de PySide6 muestra la captura como *pendiente* y permite la recepción manual de mercancía mediante el ajuste de inventario con promedio ponderado.

Si Ollama no está disponible, el usuario carga/edita manualmente.

## 8. Empaquetado de Windows (.exe)

- El objetivo es un **instalador Windows** con el frontend PySide6 empaquetado (el mecanismo definitivo está pendiente de definir; `flet build` solo aplica al frontend legado).
- Ruta de instalación: `Program Files/VentasPOS`; datos en `%APPDATA%\VentasPOS`.
- El instalador no incluye Ollama: el programa detecta si `ollama` existe en el PATH y si no, explica cómo instalarlo; mientras tanto se usa captura manual.
- Antes de publicar, validar el empaquetado: arranque limpio, dependencias empaquetadas (imports), recursos de imagen y modo offline total.

## 9. Reportes

- Listado de inventario, kardex de movimiento (entradas/salidas), ventas del día y reporte de alertas de stock bajo.
- Exportables a CSV (UTF-8, separador `;`, decimal `,`) para abrir en Excel en español.

## 10. Resolución usual de problemas

- **`Ollama no responde`**: la captura de PDFs queda en modo manual; revisar `OLLAMA_URL` en `.env` y que Ollama siga corriendo.
- **`Port 8000 ocupado`**: cambia `PUERTO_API`.
- **`database is locked` (SQLite)**: usar una sola sesión por proceso y `check_same_thread=False` en Linux.
- **`El .exe no carga recursos`**: verificar los recursos incluidos por el empaquetador de PySide6 (plantillas de prompt, imágenes del logo).

## 11. Comandos frecuentes

```bash
# Tests
pytest -q                                  # backend
pytest -q frontend/tests                   # UI (con mocks)

# Desarrollo
python -m frontend.main                # UI PySide6
uvicorn backend.app.main:app --reload  # API

# Docker (solo dev/tests)
docker compose -f ops/compose.dev.yml up --build

# Empaquetado
# Pendiente de definir para PySide6 (el frontend legado todavía usa flet build)

# Respaldos
scripts/backup.bat                       # copia de db.sqlite
```

---

*Documento vivo: si esta guía y la constitución divergen, gana la spec activa señalada en `specs/ACTIVE.md`.*