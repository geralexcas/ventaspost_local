# AGENTS.md — VentasPOS Local

**Proyecto**
Aplicación de escritorio local (totalmente offline) para inventario y compraventa de productos de un negocio.

La aplicación tendrá:
- Panel de administración de usuarios con roles **admin** y **vendedor** (login local).
- Módulos de gestión: proveedores, clientes, artículos, compras (facturas de compra) y ventas (recibos).
- Inventario con valoración a **promedio ponderado**, stock mínimo y **avisos de productos por agotarse**.
- Soporte de **códigos de barras EAN-13** para articulos y recibo de ventas.
- **Captura automática de facturas** (PDF con texto, JPG o PDF escaneado) usando OCR (Tesseract) + LLM local (Ollama) para extraer datos y cargarlos tras revisión manual.
- Recepción de pagos en efectivo/plástico/crédito dentro del recibo de venta.
- Empaquetado como **instalador .exe para Windows**.

## Tecnologías
- Python para backend y frontend.
- Backend: **FastAPI** (servidor en `127.0.0.1`).
- Base de datos: **SQLite** (archivo único local) + migraciones versionadas.
- Frontend: **Flet** (interfaz de escritorio).
- OCR: **Tesseract**.
- LLM local: **Ollama**.
- Docker: solo para el entorno de desarrollo y tests. No se usa en producción (el .exe es standalone).

## Estructura del monorepo
```
ventaspos_local/
├── backend/        # FastAPI (lógica + API)
├── frontend/       # Flet (interfaz de escritorio)
├── ops/            # docker-compose y archivos de producción
├── specs/          # specs activas (una carpeta por spec)
├── docs/           # documentación (esta guía, constitución, actas)
└── scripts/        # scripts de utilidades (OCR, arranque, backups)
```

## Comandos
- **Backend (local)**: `uvicorn backend.app.main:app --reload`
- **Frontend**: `flet run frontend/`
- **Desarrollo con Docker**: `docker compose -f ops/compose.dev.yml up --build`
- **Tests backend y UI**: `pytest -q` (la UI se verifica con `pytest -q frontend/tests`)
- **Construir instalador Windows**: `flet build`
- **Arrancar el entorno completo**: `scripts/start_all.sh` (Linux). En Windows no hay `.bat`; ejecutar el mismo script desde Git Bash.

## Reglas
- Lee `docs/constitution.md` y la spec activa en `specs/` antes de tocar código.
- No modifiques archivos dentro de `specs/` salvo petición explícita.
- Código en **inglés**: nombres de carpetas, módulos, funciones, clases y variables. Sin requisito de idioma para mensajes de usuario ni documentación.
- No se añaden nuevas dependencias de negocio sin enmendar `docs/constitution.md`.

## Al terminar cualquier tarea
- Ejecuta `pytest -q` (backend y UI en `frontend/tests`) y confirma que todo pasa.