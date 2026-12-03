# Frontend PySide6 — notas de migración

## Estado

- La capa de presentación activa vive en `frontend/` y usa **PySide6 (Qt 6)**.
- La app Flet anterior se conserva en `frontend_legacy/` como referencia y **no se elimina**.
- El backend (FastAPI, SQLite, migraciones, OCR/Ollama previsto) no se modificó.
- La UI consume exclusivamente la API HTTP (`127.0.0.1:8001`). No importa módulos del backend ni abre SQLite.

## Estructura

```
frontend/
├── main.py               # QApplication, tema QSS y ventana principal
├── config.py             # URL del backend, timeouts y rutas de estilos
├── context.py            # AppContext: cliente HTTP + sesión + servicios
├── api/
│   ├── client.py         # httpx, ApiError y endpoints
│   ├── session.py        # token y usuario en memoria
│   ├── auth_service.py
│   ├── inventory_service.py
│   ├── partners_service.py
│   ├── purchases_service.py
│   └── sales_service.py
├── models/table_models.py # QAbstractTableModel para tablas y carrito
├── ui/
│   ├── styles/main.qss   # tema claro corporativo centralizado
│   ├── widgets/          # sidebar, lector EAN-13, avisos, toasts, diálogos
│   ├── views/            # login, panel, ventas, artículos, socios, compras, usuarios
│   └── workers.py        # QRunnable + señales; nunca HTTP en el hilo Qt
└── tests/                # pytest + pytest-qt (offscreen)
```

## Vistas y permisos

| Vista | Admin | Vendedor |
|---|---|---|
| Login | sí | sí |
| Panel (estadísticas y alertas) | sí | sí |
| Ventas / recibos / saldos | sí | sí |
| Artículos (consulta; alta/edición/ajuste solo admin) | sí | consulta |
| Proveedores y clientes | sí | clientes (consulta y alta) |
| Compras / OCR | sí | no |
| Usuarios | sí | no |

## Concurrencia

Toda llamada HTTP se ejecuta en `QThreadPool` mediante `frontend/ui/workers.py`.
Los resultados se entregan a la interfaz con señales Qt; el hilo principal nunca
bloquea con red. Los workers vivos se mantienen referenciados hasta su finalización.

## Pruebas

```bash
QT_QPA_PLATFORM=offscreen backend/.venv/bin/python -m pytest frontend/tests -q
backend/.venv/bin/python -m pytest -q      # backend + UI + legacy
```

`frontend/tests/conftest.py` configura `QT_QPA_PLATFORM=offscreen` y ofrece
servicios falsos para login, inventario, socios, ventas y compras.

## Compras / OCR

El backend actual no expone endpoints de compras ni de OCR/Ollama. La vista de
Compras lo indica explícitamente y deshabilita «Capturar factura». La recepción
manual de mercancía sí funciona: usa `POST /api/v1/articles/{id}/adjust-inventory`
y respeta la valoración a promedio ponderado del backend.

## Arranque

```bash
scripts/start_frontend.sh      # requiere backend en 127.0.0.1:8001
python -m frontend.main        # alternativa directa
scripts/start_all.sh           # backend + frontend
```

## Pendiente

- Empaquetado del instalador Windows para PySide6 (el `flet build` documentado
  anteriormente solo aplica al frontend legado).
- Endpoints de compras/OCR en el backend para habilitar la captura automática.
