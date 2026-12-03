# Tasks - Spec 009: Migración del frontend a PySide6

**Spec**: [spec009.md](./spec009.md) · **Plan**: [plan.md](./plan.md) · **Versión**: 1.1

## Tareas completadas

### T1: Aprobar dependencias y registrar enmienda constitucional (RF-084, RF-095)
- [x] Añadir `PySide6` y `pytest-qt` a `frontend/requirements.txt`.
- [x] Enmendar `docs/constitution.md` (puntos 1, 5 y 7) y registrar la nota del 2026-12-02.
- [x] Verificar que el backend y sus dependencias no cambian.

### T2: Crear la estructura base del frontend (RF-084)
- [x] Crear `frontend/main.py`, `config.py`, `context.py` y `__init__.py`.
- [x] Implementar `frontend/api/client.py` con `httpx`, `ApiError` y manejo del token.
- [x] Implementar `frontend/api/session.py` con token/usuario en memoria y helpers de rol.
- [x] Implementar servicios `auth_service`, `inventory_service`, `partners_service`, `purchases_service` y `sales_service`.

### T3: Implementar modelos Qt (RF-086, RF-089, RF-091)
- [x] Crear `frontend/models/table_models.py`.
- [x] Modelos de artículos, alertas, proveedores, clientes, usuarios, recibos, movimientos, saldos y seriales.
- [x] Implementar `CartTableModel` con fusión de líneas, seriales y total estimado en `Decimal`.
- [x] Aplicar formato monetario y colores de alerta sin mover reglas de negocio a la UI.

### T4: Implementar infraestructura de concurrencia (RF-092)
- [x] Crear `frontend/ui/workers.py` con `Worker`, `WorkerSignals` y `run_async`.
- [x] Retener workers vivos hasta su finalización.
- [x] Proteger callbacks cuando el widget receptor ya fue destruido.
- [x] Verificar que ninguna vista llama a HTTP desde el hilo principal.

### T5: Implementar tema y widgets reutilizables (RF-093)
- [x] Crear `frontend/ui/styles/main.qss` con el tema claro corporativo.
- [x] Implementar sidebar filtrado por rol.
- [x] Implementar `BarcodeInput` para lectores EAN-13 de teclado.
- [x] Implementar aviso de stock, toasts y diálogos de confirmación/error.

### T6: Implementar login y shell de navegación (RF-085)
- [x] Crear `LoginView` con validación, estado de carga y mensajes de error.
- [x] Crear `Workspace` con sidebar, `QStackedWidget` y navegación perezosa.
- [x] Crear `MainWindow` que alterna login y workspace.
- [x] Implementar cierre de sesión y limpieza del formulario.

### T7: Implementar panel de control (RF-086)
- [x] Crear `DashboardView` con tarjetas de estadísticas.
- [x] Cargar alertas de stock y mostrarlas en tabla y banner.
- [x] Añadir actualización manual y navegación a artículos desde las alertas.

### T8: Implementar administración de usuarios (RF-087)
- [x] Crear `UsersView` solo para admin, con estado de acceso denegado para vendedor.
- [x] Crear `UserDialog` para alta con política de contraseña.
- [x] Añadir edición de correo, rol y estado activo.
- [x] Añadir eliminación con protección del propio usuario.
- [x] Confirmar que el backend protege además al último administrador y devuelve el error a la UI.
- [x] Exponer `list_users`, `create_user`, `update_user` y `delete_user` en el cliente/servicio.

### T9: Implementar proveedores y clientes (RF-088)
- [x] Crear `PartnersView` con pestañas.
- [x] Mostrar proveedores y clientes al admin.
- [x] Mostrar solo clientes al vendedor, con alta permitida y edición/eliminación ocultas.
- [x] Validar nombre obligatorio y límite de crédito no negativo.

### T10: Implementar artículos e inventario (RF-089)
- [x] Crear `ProductsView` con búsqueda por nombre, categoría, estado y EAN-13.
- [x] Crear `ArticleFormDialog` para alta/edición, IVA, proveedor y seriales.
- [x] Integrar generación de código de barras desde el backend.
- [x] Crear `StockAdjustmentDialog` para entradas con costo promedio ponderado.
- [x] Restringir alta/edición/eliminación/ajuste a admin; permitir cambio de IVA a vendedor.
- [x] Mostrar el nuevo costo y stock devueltos por el backend.

### T11: Implementar compras y placeholder OCR (RF-090)
- [x] Crear `PurchasesService` con `ocr_available() == False` y `FeatureUnavailableError`.
- [x] Crear `PurchasesView` con banner de captura pendiente y botón deshabilitado.
- [x] Implementar recepción manual mediante `adjust-inventory`.
- [x] Listar entradas recientes de inventario.
- [x] Probar explícitamente el comportamiento de placeholder.

### T12: Implementar punto de venta, recibos y saldos (RF-091)
- [x] Crear `PosSalesView` con pestañas «Nueva venta», «Recibos» y «Saldos».
- [x] Añadir artículos por EAN-13 o nombre, con selector cuando hay varias coincidencias.
- [x] Implementar carrito con cantidades, eliminación y total estimado local.
- [x] Añadir selección de seriales cuando el artículo traiga `serial_tracked`; con el contrato actual queda inactiva en producción.
- [x] Implementar cobro mixto efectivo/plástico y descuento.
- [x] Mostrar subtotal, IVA, descuento y total devueltos por el backend.
- [x] Implementar consulta/detalle/anulación de recibos.
- [x] Implementar consulta de saldo y registro de abonos.
- [x] Cargar la tasa de IVA vigente para mostrarla en la cabecera.

### T13: Implementar pruebas de UI (RF-094)
- [x] Configurar `QT_QPA_PLATFORM=offscreen` en `frontend/tests/conftest.py`.
- [x] Crear servicios falsos para auth, inventario, socios, ventas y compras.
- [x] Escribir `test_login_view.py`, `test_navigation_roles.py`, `test_products_view.py`, `test_partners_view.py`, `test_users_view.py`, `test_purchases_ocr_flow.py`, `test_pos_sales_view.py` y `test_table_models.py`.
- [x] Verificar 44 pruebas de UI en verde.

### T14: Preservar el frontend Flet (RF-095)
- [x] Mover la app anterior a `frontend_legacy/`.
- [x] Reescribir imports de `frontend.*` a `frontend_legacy.*`.
- [x] Ajustar las pruebas legadas que importaban `frontend.main` para apuntar a `frontend_legacy.main`.
- [x] Confirmar que las pruebas legadas siguen pasando.

### T15: Actualizar arranque y documentación (RF-095)
- [x] Actualizar `scripts/start_frontend.sh` para usar `python -m frontend.main`.
- [x] Actualizar `scripts/start_all.sh` en los modos separado, segundo plano y solo frontend.
- [x] Actualizar `AGENTS.md`.
- [x] Actualizar `docs/guia.md`.
- [x] Crear `docs/frontend-pyside6.md`.
- [x] Verificar sintaxis de los scripts con `bash -n`.

### T16: Verificación final (RF-094)
- [x] Ejecutar `QT_QPA_PLATFORM=offscreen backend/.venv/bin/python -m pytest frontend/tests -q` → 44 passed.
- [x] Ejecutar `QT_QPA_PLATFORM=offscreen backend/.venv/bin/python -m pytest -q` → **821 passed**.
- [x] Revisar visualmente login, panel y POS en modo offscreen.

### T17: Revisión QA y actualización documental a 1.1 (RF-084 a RF-095)
- [x] Documentar `BACKEND_URL` (default `http://127.0.0.1:8001`) y `API_TIMEOUT` (30 s) en RF-084.
- [x] Documentar claves de navegación por rol y doble comprobación en RF-085.
- [x] Documentar la política de contraseña del backend y la protección del último admin en RF-087.
- [x] Documentar generación/validación EAN-13 y validaciones del ajuste en RF-089.
- [x] Documentar que Compras es solo admin y sus endpoints en RF-090.
- [x] Documentar seriales, crédito, stock, `Decimal` y carrito en RF-091.
- [x] Documentar workers al cerrar sesión y errores de conexión en RF-092.
- [x] Añadir la sección «Comportamiento ante errores y limitaciones conocidas».
- [x] Añadir CA-19 a CA-24.
- [x] Confirmar que no hay cambios de código ni de backend.

## Tareas pendientes (fuera del alcance de esta spec)

- [ ] Exponer `serial_tracked` en `ArticleResponse` para activar la selección real de seriales en el POS.
- [ ] Implementar endpoints de compras y OCR/Ollama en el backend.
- [ ] Definir el empaquetado del instalador Windows para PySide6.
- [ ] Redirigir automáticamente al login ante 401/403 o token expirado.
- [ ] Añadir pantalla/estado de «backend no disponible» con reintento manual.
- [ ] Pre-validar stock y crédito en la UI antes de emitir el recibo.
- [ ] Añadir guardia de último administrador también en la UI (hoy la aplica el backend).

## Resultado

- **44** pruebas de UI nuevas.
- **821** pruebas totales en verde.
- Sin cambios en rutas, servicios, modelos ni migraciones del backend.
- **v1.1**: revisión QA documentada; sin cambios de código.
