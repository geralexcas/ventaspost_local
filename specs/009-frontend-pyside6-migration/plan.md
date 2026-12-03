# Plan - Spec 009: Migración del frontend a PySide6

**Spec**: [spec009.md](./spec009.md) · **Tasks**: [tasks.md](./tasks.md) · **Versión**: 1.1

## Objetivo técnico
Reemplazar la capa Flet por una aplicación PySide6 que hable con el mismo backend FastAPI, sin tocar rutas, servicios ni base de datos. La app anterior se conserva en `frontend_legacy/` para referencia.

## Módulos afectados

| Módulo | Archivo | Rol | RFs cubiertas |
|--------|---------|-----|---------------|
| **Entrada** | `frontend/main.py` | `QApplication`, estilo Fusion, carga del QSS y ventana principal | RF-084, RF-093 |
| **Configuración** | `frontend/config.py` | URL del backend (`BACKEND_URL`, default `http://127.0.0.1:8001`), timeout (`API_TIMEOUT`, 30 s) y rutas de estilos | RF-084 |
| **Contexto** | `frontend/context.py` | Une cliente HTTP, sesión y servicios de dominio | RF-084, RF-085 |
| **HTTP** | `frontend/api/client.py` | Cliente `httpx`, `ApiError`, auth, usuarios, artículos, socios y ventas | RF-084 |
| **Sesión** | `frontend/api/session.py` | Token y usuario en memoria; helpers de rol | RF-085 |
| **Servicios** | `frontend/api/*_service.py` | Fachadas por dominio; compras reporta OCR no disponible | RF-084, RF-090 |
| **Modelos Qt** | `frontend/models/table_models.py` | `QAbstractTableModel` para tablas y carrito | RF-086 a RF-091 |
| **Concurrencia** | `frontend/ui/workers.py` | `QRunnable` + señales, retención de workers y callbacks seguros | RF-092 |
| **Tema** | `frontend/ui/styles/main.qss` | Tema claro corporativo centralizado | RF-093 |
| **Widgets** | `frontend/ui/widgets/` | Sidebar, lector EAN-13, aviso de stock, toasts y diálogos | RF-085 a RF-093 |
| **Vistas** | `frontend/ui/views/` | Login, panel, artículos, socios, compras, POS, recibos, saldos y usuarios | RF-085 a RF-091 |
| **Pruebas UI** | `frontend/tests/` | pytest + pytest-qt con servicios falsos | RF-094 |
| **Legado** | `frontend_legacy/` | App Flet preservada; imports ajustados a `frontend_legacy.*` | — |
| **Scripts** | `scripts/start_frontend.sh`, `scripts/start_all.sh` | Arranque con `python -m frontend.main` | RF-095 |
| **Docs** | `docs/constitution.md`, `AGENTS.md`, `docs/guia.md`, `docs/frontend-pyside6.md` | Enmienda y guía del nuevo stack | RF-095 |

## Modelo de datos

No se añaden tablas, columnas, migraciones ni esquemas Pydantic. La UI reutiliza los contratos existentes:

| Entidad | Endpoint principal | Campos usados por la UI |
|---|---|---|
| Usuario | `POST /api/v1/login`, `GET/POST/PUT/DELETE /api/v1/users` | `id`, `correo`, `rol`, `activo`, `token` |
| Artículo | `GET/POST/PUT/DELETE /api/v1/articles` | `id`, `code`, `barcode`, `name`, `cost`, `price`, `stock`, `minimum_stock`, `taxable`, `active` |
| Alerta | `GET /api/v1/articles/stock-alerts` | `id`, `code`, `name`, `stock`, `minimum_stock`, `unit_of_measure` |
| Estadísticas | `GET /api/v1/articles/statistics` | `total_active`, `inventory_value`, `out_of_stock_articles`, `low_stock_articles` |
| Movimiento | `GET /api/v1/inventory-movements` | `type`, `quantity`, `unit_cost`, `previous_stock`, `new_stock`, `date`, `reference` |
| Proveedor | `GET/POST/PUT/DELETE /api/v1/proveedores` | `id`, `nombre`, `contacto`, `telefono`, `email`, `nit`, `cuenta_bancaria`, `activo` |
| Cliente | `GET/POST/PUT/DELETE /api/v1/clientes` | `id`, `nombre`, `contacto`, `telefono`, `email`, `limite_credito`, `activo` |
| Recibo | `GET/POST /api/v1/sales` | `id`, `number`, `status`, `date`, `subtotal_gross`, `discount`, `tax`, `total`, `lines`, `payments` |
| Saldo | `GET /api/v1/clientes/{id}/saldo`, `POST /api/v1/clientes/{id}/abonos` | `balance`, `receipts`, `amount`, `method` |
| IVA | `GET/PUT /api/v1/settings/tax-rate` | `tasa_iva` |
| Código de barras | `POST /api/v1/articles/generate-barcode`, `GET /api/v1/articles/search-by-barcode/{barcode}` | `barcode` |
| Ajuste de inventario | `POST /api/v1/articles/{id}/adjust-inventory` | `previous_stock`, `new_stock`, `new_cost` |
| Seriales | `GET/POST /api/v1/articles/{id}/serials` | `serial`, `status` |
| Sesión | `GET /api/v1/me`, `POST /api/v1/logout` | `usuario`, `token` |

> Nota: `serial_tracked` solo se envía al crear un artículo; `ArticleResponse` no lo devuelve, por lo que el flujo de seriales en el POS queda inactivo con el contrato actual.

### Flujo de datos

1. La vista dispara una acción (cargar, guardar, cobrar).
2. Se crea un `Worker` con la llamada al servicio; se ejecuta en `QThreadPool`.
3. Al terminar, la señal entrega el resultado al slot de la vista en el hilo Qt.
4. La vista actualiza modelos/tablas o muestra error; nunca calcula reglas de negocio.

## Decisiones tomadas (con alternativa descartada)

### Decisión 1: PySide6 frente a seguir con Flet
**Elegido**: PySide6/Qt 6.
**Por qué**: widgets nativos, tablas y layouts más predecibles, diálogos y una apariencia de escritorio más limpia.
**Descartado**: continuar con Flet.
**Por qué fue descartado**: el resultado visual no convencía y el control de tablas/layouts era limitado para el flujo de POS e inventario.

### Decisión 2: `QThreadPool` + señales frente a `asyncio`/hilos manuales
**Elegido**: `QRunnable` con señales `success`, `error` y `finished`.
**Por qué**: integración directa con el bucle de eventos Qt y sin mezclar bucles asyncio.
**Descartado**: `asyncio` con `qasync` o `threading.Thread` con callbacks directos.
**Por qué fue descartado**: añade dependencias o riesgo de tocar widgets desde hilos no-Qt.

### Decisión 3: Mantener `frontend_legacy/`
**Elegido**: conservar la app Flet y adaptar sus imports.
**Por qué**: no se pierde trabajo previo y sirve como referencia funcional durante la transición.
**Descartado**: eliminar la app Flet al migrar.
**Por qué fue descartado**: la migración es gradual y el usuario pidió preservarla.

### Decisión 4: Compras/OCR como placeholder informativo
**Elegido**: deshabilitar «Capturar factura» y explicar que faltan endpoints.
**Por qué**: el backend no expone OCR/Ollama ni compras; simularlo daría una falsa impresión.
**Descartado**: crear endpoints nuevos o un OCR simulado en Qt.
**Por qué fue descartado**: fuera del alcance de la migración de presentación y de la constitución.

### Decisión 5: Token solo en memoria
**Elegido**: `Session` en memoria.
**Por qué**: evita persistir credenciales y encaja con un equipo local compartido.
**Descartado**: guardar el token en disco.
**Por qué fue descartado**: riesgo de seguridad sin beneficio funcional.

### Decisión 6: Validaciones críticas en el backend
**Elegido**: EAN-13, política de contraseña, stock, crédito y totales fiscales se validan en FastAPI; la UI replica solo feedback inmediato.
**Por qué**: cumple la constitución (puntos 5, 8 y 10) y evita duplicar reglas.
**Descartado**: reimplementar esas reglas en Qt o confiar solo en la validación de la UI.
**Por qué fue descartado**: dos fuentes de verdad y riesgo de divergencia.

## Estrategia de tests

### Pruebas de UI (`frontend/tests/`, 44 tests)

| Archivo | Qué cubre | RF |
|---|---|---|
| `test_login_view.py` | Validación, éxito, error del backend y limpieza de contraseña | RF-085 |
| `test_navigation_roles.py` | Sidebar admin/vendedor y bloqueo de rutas | RF-085 |
| `test_products_view.py` | Listado, permisos, formularios, seriales y ajuste de inventario | RF-089 |
| `test_partners_view.py` | Pestañas por rol, validación y creación de clientes | RF-088 |
| `test_users_view.py` | Listado, política de contraseña, edición y autoprotección | RF-087 |
| `test_purchases_ocr_flow.py` | OCR no disponible y recepción manual | RF-090 |
| `test_pos_sales_view.py` | EAN-13, carrito, cobro mixto, recibos, anulación y saldos | RF-091 |
| `test_table_models.py` | Formato, colores de alerta, carrito y seriales | RF-086, RF-089, RF-091 |

### Infraestructura de pruebas
- `conftest.py` fija `QT_QPA_PLATFORM=offscreen` antes de crear objetos Qt.
- Servicios falsos para auth, inventario, socios, ventas y compras.
- `pytest-qt` gestiona el ciclo de vida de widgets y esperas con `qtbot.waitUntil`.

### Ejecución
```bash
QT_QPA_PLATFORM=offscreen backend/.venv/bin/python -m pytest frontend/tests -q
QT_QPA_PLATFORM=offscreen backend/.venv/bin/python -m pytest -q
```

## Comportamiento ante errores (v1.1)

| Situación | Manejo | Criterio |
|---|---|---|
| Backend caído / timeout | `ApiError` «No se pudo conectar con el servidor: …» en la etiqueta de estado; sin reintento | CA-22 |
| 401/403 o token expirado | Mensaje del backend; sin redirección automática al login (pendiente) | CA-22 |
| Último administrador | Backend responde 400; UI muestra el error | CA-21 |
| Stock insuficiente | Backend responde 409; UI no descuenta stock | CA-21 |
| Crédito sin límite o excedido | Backend responde 422 (`validar_credito`) | CA-21 |
| EAN-13 inválido o inexistente | Backend 422/404; el POS muestra «No existe un artículo con ese código de barras» | CA-20 |
| Cierre de sesión con workers en vuelo | Callbacks ignorados si el widget fue destruido; no se cancelan peticiones | CA-22 |
| Cierre con venta a medio completar | El carrito en memoria se descarta | CA-24 |

## Mapeo RF → parte del plan

| RF | Parte del plan que la cubre |
|----|---------------------------|
| **RF-084** | `frontend/main.py`, `config.py`, `context.py`, `api/client.py`; pruebas de tabla y POS |
| **RF-085** | `api/session.py`, `ui/views/login_view.py`, `ui/views/main_window.py`, `ui/widgets/sidebar.py`; `test_login_view.py`, `test_navigation_roles.py` |
| **RF-086** | `ui/views/dashboard_view.py`, `models/table_models.AlertTableModel` |
| **RF-087** | `ui/views/users_view.py`, `api/auth_service.py`; `test_users_view.py` |
| **RF-088** | `ui/views/partners_view.py`; `test_partners_view.py` |
| **RF-089** | `ui/views/products_view.py`, `models/table_models.ArticleTableModel`; `test_products_view.py` |
| **RF-090** | `api/purchases_service.py`, `ui/views/purchases_view.py`; `test_purchases_ocr_flow.py` |
| **RF-091** | `ui/views/pos_sales_view.py`, `models/table_models.CartTableModel`; `test_pos_sales_view.py` |
| **RF-092** | `ui/workers.py`; esperas y callbacks en todas las pruebas de vista |
| **RF-093** | `ui/styles/main.qss` y object names de widgets |
| **RF-094** | `frontend/tests/` completo |
| **RF-095** | `frontend/requirements.txt`, `scripts/`, `docs/`, `AGENTS.md` |

## Revisión QA 1.1

La revisión QA de la spec 1.0 no cambió código; solo documentó el comportamiento real y las limitaciones.

| Hallazgo | Resolución documental |
|---|---|
| A-1 `BACKEND_URL` | Default y timeout en `frontend/config.py` |
| A-2/A-3 `Workspace` y guardas | Claves por rol y doble comprobación |
| A-4 contraseña | `UserService.validar_clave` + espejo en `AuthService.validate_new_password` |
| A-5 generación EAN | `POST /articles/generate-barcode` |
| A-6 seriales | Activación solo con `serial_tracked`; limitación del contrato |
| A-7 crédito | `validar_credito` en backend |
| A-8 workers al cerrar | `_safe_call` y retención de workers |
| A-9 `pytest -q` | Suite completa backend + UI + legado |
| C-1 compras y rol | Vista Compras solo admin |
| C-2 `Decimal` | Estimados/validaciones con `Decimal`; fiscales en backend |
| C-3 EAN-13 | `validar_ean13` en backend |
| L-1…L-12 | Sección «Comportamiento ante errores» |
| X-1 Windows | Rutas de datos en backend; instalador pendiente |

Criterios nuevos: **CA-19 a CA-24**.

## Riesgos y limitaciones conocidas

| Riesgo | Impacto | Mitigación |
|---|---|---|
| `ArticleResponse` no expone `serial_tracked` | La selección de seriales no se activa con el backend actual | La UI y sus pruebas están listas; se activará cuando el backend incluya el campo. Documentado en la spec. |
| Backend sin endpoints de compras/OCR | No se puede capturar facturas | Vista informativa + recepción manual por ajuste de inventario. |
| Empaquetado Windows indefinido | No hay instalador PySide6 todavía | Se documenta como pendiente; `flet build` queda solo para el frontend legado. |
| Callbacks tras cerrar una vista | Errores de objetos Qt eliminados | `run_async` conserva workers y `_safe_call` ignora callbacks sobre widgets destruidos. |
| Token expirado sin redirección | El usuario debe cerrar sesión manualmente | Documentado como pendiente; el error del backend se muestra. |
| Backend caído sin reintento | La operación falla y hay que reintentar a mano | Mensaje claro en el estado de la vista; pendiente de reintento automático. |
| Carrito no persistido | Se pierde una venta a medio completar al cerrar sesión | Documentado; no hay borrador local. |
| UI no pre-valida stock/crédito | El rechazo llega al emitir el recibo | El backend responde 409/422 y la UI muestra el mensaje. |
