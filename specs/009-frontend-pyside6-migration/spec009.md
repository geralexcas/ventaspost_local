# Spec 009: Migración del frontend a PySide6

**Versión**: 1.1

## Descripción
Sustituir la capa de presentación Flet por una aplicación de escritorio nativa con **PySide6 (Qt 6)**, manteniendo intactos el backend FastAPI, SQLite, las migraciones, la valoración de inventario y la futura integración OCR/Ollama. La UI debe consumir exclusivamente la API HTTP local y ofrecer una experiencia más limpia y estable en Windows y Linux.

## Alcance
- Crear la nueva aplicación en `frontend/` con `QApplication`, ventana principal y navegación por roles.
- Mantener la app Flet anterior en `frontend_legacy/` como referencia; no se elimina.
- Implementar las vistas existentes: login, panel, usuarios, proveedores, clientes, artículos, compras y ventas.
- Mover toda la E/S HTTP a hilos de trabajo Qt y notificar a la interfaz con señales.
- Centralizar el tema visual en una hoja QSS.
- Adaptar scripts de arranque, documentación y pruebas.
- **Fuera de alcance**: modificar endpoints, esquemas o reglas de negocio del backend; implementar OCR/Ollama; definir el empaquetado definitivo del instalador Windows.
- **Limitación conocida**: el backend no devuelve `serial_tracked` en `ArticleResponse`; la UI ya soporta seriales, pero el flujo real quedará activo cuando ese campo se exponga desde el backend.
- **Autoridad del backend**: las validaciones críticas (EAN-13, política de contraseña, stock, crédito y totales fiscales) viven en el backend. La UI solo replica feedback inmediato y muestra los errores devueltos por la API.

## Requisitos Funcionales

### RF-084: Stack de presentación PySide6
- La aplicación de escritorio usa **PySide6 (Qt 6)**.
- La UI no importa módulos de `backend/` ni abre SQLite directamente.
- Toda operación pasa por la API HTTP configurada en `frontend/config.py`: por defecto `http://127.0.0.1:8001`, sobrescribible con la variable de entorno `BACKEND_URL`; el timeout por defecto es de 30 s (`API_TIMEOUT`).
- El cliente crea un `httpx.Client` por petición para no compartir estado mutable entre hilos.
- El token de sesión vive solo en memoria (`frontend/api/session.py`).

### RF-085: Login y sesión por roles
- Pantalla de login con correo y contraseña, validación local y mensajes de error en español.
- Tras autenticarse, se crea un `Workspace` con sidebar filtrado por rol `admin` o `vendedor`.
- El cierre de sesión limpia el token y vuelve al login.
- Un vendedor no puede navegar a Usuarios ni a Compras/OCR aunque intente invocar la ruta por código.
- Claves de navegación: `dashboard`, `sales`, `products` y `partners` para ambos roles; `purchases` y `users` solo para `admin`. `Workspace.navigate()` ignora cualquier clave no permitida y las vistas administrativas vuelven a comprobar el rol.
- El backend solo emite los roles `admin` y `vendedor`; cualquier otro valor se trata como no administrador.

### RF-086: Panel de control
- Muestra artículos activos, valor del inventario, agotados y bajo mínimo.
- Carga estadísticas y alertas de stock desde el backend.
- Presenta un aviso destacado cuando hay artículos en o por debajo del mínimo.
- Permite actualizar los datos sin bloquear la ventana.

### RF-087: Administración de usuarios
- Solo el rol `admin` puede listar, crear, editar y eliminar usuarios.
- La política es la del backend (`UserService.validar_clave`): 8–16 caracteres, al menos una mayúscula, un número y un carácter especial, sin espacios. La UI la replica en `AuthService.validate_new_password` para dar feedback inmediato; el backend la vuelve a validar y su error se muestra al usuario.
- La edición permite cambiar correo, rol y estado activo.
- El backend impide eliminar al propio usuario y al último administrador; la UI además bloquea la eliminación del propio usuario antes de llamar a la API.

### RF-088: Proveedores y clientes
- El administrador gestiona proveedores y clientes.
- El vendedor solo consulta y crea clientes; no edita ni elimina clientes ni accede a proveedores.
- Los formularios validan campos obligatorios y valores no negativos.

### RF-089: Artículos e inventario
- Catálogo con búsqueda por nombre, filtro por categoría/estado y búsqueda directa por EAN-13.
- Alta y edición de artículos con costo, precio, unidad, categoría, stock mínimo, IVA y estado.
- Soporte de códigos de barras EAN-13 y generación desde el backend. La validación EAN-13 (13 dígitos con dígito verificador) la realiza el backend (`validar_ean13`); la UI no reimplementa el algoritmo y muestra el error 422 devuelto. La generación usa `POST /api/v1/articles/generate-barcode`, que devuelve `{ "barcode": ... }`.
- Alta con compra inicial, proveedor y números de serie.
- Ajuste de inventario con costo de compra y cantidad, mostrando el nuevo costo promedio y stock devueltos por el backend. La UI valida costo numérico y cantidad mayor que cero; el backend calcula y devuelve `new_cost` y `new_stock`.
- El vendedor puede consultar artículos y cambiar el indicador de IVA exento, pero no crear, editar, eliminar ni ajustar inventario. El resto de acciones administrativas están ocultas y además protegidas por comprobación de rol.

### RF-090: Compras y captura de facturas
- La vista solo está disponible para `admin`; `Workspace.allowed_keys()` no la expone al vendedor.
- La vista de Compras indica explícitamente que la captura automática OCR/Ollama está pendiente porque el backend no expone esos endpoints.
- El botón «Capturar factura» permanece deshabilitado.
- La recepción manual de mercancía funciona mediante `POST /api/v1/articles/{id}/adjust-inventory` con promedio ponderado.
- Se listan las últimas entradas de inventario del backend mediante `GET /api/v1/inventory-movements`.

### RF-091: Punto de venta, recibos y saldos
- Búsqueda de artículos por EAN-13 o nombre y carrito editable. La búsqueda por EAN-13 se delega al backend (`search-by-barcode`); un código inválido o inexistente se presenta como «No existe un artículo con ese código de barras» en el POS.
- Para artículos con serie, la UI activa el diálogo de selección solo cuando el artículo trae `serial_tracked` verdadero. **Limitación conocida**: `ArticleResponse` del backend aún no expone `serial_tracked`, por lo que en producción el flujo queda inactivo; cuando el backend incluya el campo, la UI exige exactamente `quantity` seriales y el backend valida que estén `in_stock` (la lógica y sus pruebas ya existen con datos simulados).
- Selección de cliente y cobro mixto en efectivo/plástico; el saldo no cubierto queda a crédito. La UI muestra el `limite_credito` del cliente y un aviso, pero no pre-valida el crédito: el backend (`validar_credito`) rechaza con 422 si no hay límite o si se supera el disponible.
- La UI no comprueba stock antes de añadir al carrito; el backend rechaza la venta con 409 si no hay stock suficiente.
- El backend calcula subtotal, descuento, IVA y total; la UI no recalcula importes fiscales. Los importes estimados y las validaciones de entrada usan `Decimal`; los totales fiscales se muestran tal como los devuelve el backend.
- Emisión de recibo, consulta de recibos, detalle y anulación.
- Consulta de saldo por cliente y registro de abonos en efectivo/plástico.
- El carrito vive solo en memoria: al cerrar sesión o destruir la vista se descarta y no se recupera.

### RF-092: Concurrencia y responsividad
- Ninguna llamada HTTP se ejecuta en el hilo principal de Qt.
- Se usa `QThreadPool` con `QRunnable` y señales (`success`, `error`, `finished`).
- Los workers permanecen referenciados hasta finalizar y los callbacks toleran widgets ya destruidos.
- Al cerrar sesión se destruye el `Workspace`; las peticiones en vuelo pueden terminar, pero sus callbacks se ignoran si el widget receptor ya no existe (`_safe_call`). No se cancelan peticiones activas.
- La interfaz muestra estados de carga y errores sin congelarse. Un fallo de conexión se presenta como «No se pudo conectar con el servidor: …»; no hay reintento automático.

### RF-093: Tema visual centralizado
- Una única hoja QSS (`frontend/ui/styles/main.qss`) define el tema claro corporativo.
- Sidebar oscura, acentos azules, tablas con filas alternas, tarjetas de estadísticas y estados de error/éxito consistentes.
- Los textos visibles al usuario están en español; los identificadores de código en inglés.

### RF-094: Pruebas de interfaz
- Las pruebas usan `pytest` + `pytest-qt` con `QT_QPA_PLATFORM=offscreen`.
- Cubren login, permisos por rol, panel, artículos, socios, usuarios, compras/OCR y punto de venta.
- Se usan servicios falsos; las pruebas no requieren backend ni red.
- `pytest -q` completo debe pasar. La suite completa incluye backend, UI nueva y `frontend_legacy/`.

### RF-095: Arranque, documentación y dependencias
- `frontend/requirements.txt` declara PySide6, httpx, pytest y pytest-qt.
- `scripts/start_frontend.sh` y `scripts/start_all.sh` arrancan con `python -m frontend.main`.
- `docs/constitution.md` registra la enmienda de dependencias y la sustitución de Flet por PySide6.
- `AGENTS.md` y `docs/guia.md` reflejan el nuevo stack y comandos.
- El empaquetado del instalador Windows para PySide6 queda pendiente de definir.
- La UI no resuelve rutas de datos ni de base de datos; esas rutas siguen siendo responsabilidad del backend (constitución, punto 9).

## Comportamiento ante errores y limitaciones conocidas

| Situación | Comportamiento actual |
|---|---|
| Backend no disponible / timeout | `ApiClient` lanza `ApiError` con «No se pudo conectar con el servidor: …»; la vista lo muestra en su etiqueta de estado. Sin reintento automático. |
| Respuesta 401/403 (token expirado o sin permiso) | Se muestra el mensaje del backend como error. **No hay redirección automática al login**; el usuario debe cerrar sesión manualmente. Pendiente. |
| Token expirado en medio de una operación | Igual que 401/403; la operación falla y se informa. Pendiente de manejo específico. |
| Eliminar el último administrador | El backend responde 400 y la UI muestra el error. |
| Stock insuficiente en una venta | El backend responde 409; la UI muestra el error y no descuenta stock. |
| Crédito sin límite o excedido | El backend responde 422 (`validar_credito`); la UI muestra el error. |
| EAN-13 inválido o inexistente | El backend responde 422/404; el POS lo presenta como «No existe un artículo con ese código de barras». |
| Cierre de sesión con workers en vuelo | Las peticiones pueden terminar, pero sus callbacks se ignoran si el widget fue destruido. |
| Cierre de sesión con venta a medio completar | El carrito en memoria se descarta; no hay borrador persistido. |
| Artículo con `serial_tracked` ausente | El flujo de selección de seriales no se activa (limitación del contrato actual). |
| Captura OCR/Ollama | Vista informativa con botón deshabilitado; solo recepción manual. |
| Instalador Windows | Pendiente de definir para PySide6. |

## Dependencias
- **Spec 001** (completada): autenticación y roles.
- **Spec 002** (completada): artículos, inventario y estadísticas.
- **Spec 003** (completada): proveedores y clientes.
- **Spec 005** (completada): compra inicial, proveedor y seriales.
- **Spec 006** (completada): datos fiscales del proveedor.
- **Spec 007** (completada): recibos, cobros, saldos y anulaciones.
- **Spec 008** (completada): búsqueda y creación rápida en ventas (comportamiento heredado en la nueva UI).

## Tecnologías
- **PySide6 6.12** sobre Qt 6.
- **httpx** para el cliente HTTP.
- **pytest + pytest-qt** para pruebas de UI.
- **QSS** para el tema visual.
- Sin nuevas dependencias de negocio ni cambios en el backend.

## Decisiones de diseño

### D-1: PySide6 en lugar de Flet
**Elegido**: PySide6 como capa de presentación.
**Motivo**: widgets nativos, mejor control de layouts, tablas y diálogos, y una apariencia de escritorio más limpia.
**Descartado**: seguir con Flet. La app anterior se conserva en `frontend_legacy/` para referencia y comparación.

### D-2: HTTP en hilos de trabajo, no en el hilo Qt
**Elegido**: `QThreadPool` + `QRunnable` + señales.
**Motivo**: evitar bloqueos y cierres de ventana durante llamadas lentas.
**Descartado**: llamadas síncronas con `httpx` en el hilo principal.

### D-3: Toda la lógica de negocio en el backend
**Elegido**: la UI solo presenta datos y envía payloads; los totales, IVA, promedios y validaciones críticas siguen en FastAPI.
**Motivo**: cumple la constitución (punto 5) y evita duplicar reglas.
**Descartado**: calcular totales o valoración de inventario en Qt.

### D-4: Compras/OCR como vista informativa
**Elegido**: mostrar la captura automática como pendiente y habilitar solo la recepción manual.
**Motivo**: el backend actual no expone endpoints de compras ni OCR/Ollama; inventarlos habría salido del alcance.
**Descartado**: añadir endpoints nuevos o simular OCR en la UI.

### D-5: Tema QSS único
**Elegido**: una hoja QSS central con object names estables.
**Motivo**: consistencia visual y cambios de tema localizados.
**Descartado**: estilos inline dispersos por vista.

### D-6: Token solo en memoria
**Elegido**: `Session` en memoria, sin persistencia en disco.
**Motivo**: reducir exposición de credenciales en un equipo compartido y mantener el flujo local-first.
**Descartado**: guardar el token en un archivo o en el registro del sistema.

### D-7: Compatibilidad con el frontend legado
**Elegido**: conservar `frontend_legacy/` y ajustar sus imports a `frontend_legacy.*`.
**Motivo**: no perder trabajo previo ni pruebas de referencia durante la transición.
**Descartado**: borrar la app Flet de inmediato.

## Criterios de aceptación

- [x] CA-01: `python -m frontend.main` abre la ventana PySide6 sin errores.
- [x] CA-02: El login valida correo/contraseña y muestra errores en español.
- [x] CA-03: El sidebar muestra Usuarios y Compras solo al administrador.
- [x] CA-04: Un vendedor no puede navegar a Usuarios ni Compras/OCR.
- [x] CA-05: El panel muestra estadísticas y alertas de stock del backend.
- [x] CA-06: El administrador lista, crea, edita y elimina usuarios; el vendedor no.
- [x] CA-07: El administrador gestiona proveedores y clientes; el vendedor solo consulta/crea clientes.
- [x] CA-08: Los artículos se buscan por nombre y por EAN-13.
- [x] CA-09: El ajuste de inventario muestra el nuevo costo promedio y stock del backend.
- [x] CA-10: La vista de Compras deshabilita la captura OCR y explica el motivo.
- [x] CA-11: La recepción manual de mercancía registra una entrada de inventario.
- [x] CA-12: El POS añade artículos por código/nombre y calcula solo el total estimado local.
- [x] CA-13: El POS permite cobro mixto y muestra los totales devueltos por el backend.
- [x] CA-14: Se consultan recibos, se anulan y se gestionan saldos/abonos.
- [x] CA-15: Las llamadas HTTP no bloquean el hilo principal de Qt.
- [x] CA-16: El tema QSS se aplica a toda la aplicación.
- [x] CA-17: `pytest -q` pasa completo con backend, UI nueva y frontend legado.
- [x] CA-18: La documentación y los scripts de arranque reflejan PySide6.
- [x] CA-19: La UI usa `BACKEND_URL` con default `http://127.0.0.1:8001` y timeout de 30 s.
- [x] CA-20: La validación EAN-13 y la política de contraseña se delegan en el backend; la UI replica el feedback y muestra el error devuelto.
- [x] CA-21: Stock insuficiente, crédito excedido y eliminación del último admin se rechazan en el backend y la UI muestra el mensaje.
- [x] CA-22: El comportamiento ante backend caído, 401/403 y cierre de sesión con workers en vuelo está documentado y no bloquea la UI.
- [x] CA-23: La vista de Compras solo está disponible para `admin`.
- [x] CA-24: El carrito se descarta al cerrar sesión y no hay borrador persistido.

## Estado
✅ **Completada** (2026-12-03). Implementación en `frontend/`, 44 pruebas de UI nuevas y **821 pruebas en verde** en la suite completa. Versión 1.1: revisión QA que aclara configuración, guardas de rol, validaciones del backend, concurrencia y limitaciones conocidas, sin cambios de código.

## Historial de cambios

### 1.1 — 2026-12-03
- Revisión QA: se documentan `BACKEND_URL`/timeout, claves de navegación por rol, política de contraseña, generación/validación EAN-13, flujo de seriales, crédito, stock y `Decimal`.
- Se añade la sección «Comportamiento ante errores y limitaciones conocidas».
- Se añaden CA-19 a CA-24.
- Sin cambios en el backend ni en la implementación.

### 1.0 — 2026-12-03
- Versión inicial de la migración a PySide6.
