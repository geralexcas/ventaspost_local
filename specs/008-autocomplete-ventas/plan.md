# Plan - Spec 008: Autocomplete y creación rápida en pantalla de ventas

**Spec**: [spec008.md](./spec008.md) · **Tasks**: [tasks.md](./tasks.md) · **Versión**: 1.0

## Módulos afectados

| Módulo | Archivo | Rol | RFs cubiertas |
|--------|---------|-----|---------------|
| **UI - Ventas** | `frontend/views/sales.py` | Convertir `ft.Dropdown` → `ft.AutoComplete` para cliente; convertir `ft.TextField` → `ft.AutoComplete` para búsqueda de artículo; manejar `on_select` para selección existente vs. "crear nuevo" | RF-081, RF-082, RF-083 |
| **UI - Artículos** | `frontend/views/articles.py` (parcial) | Patrón replicable para AutoComplete de artículos en pantalla distinta (no es cambio directo de esta spec, pero el patrón se reutiliza) | — |
| **Services - Clientes** | `frontend/services/api_client.py` | Exposición de `listar_clientes_venta()` con soporte de filtro `nombre` (mejora menor para RF-081) | RF-081 |
| **Routes - Clientes** | `backend/app/routes/clientes.py` | Endpoint `GET /api/v1/clientes` ya soporta parámetro `nombre` (no requiere cambios) | RF-081 |
| **Routes - Artículos** | `backend/app/routes/articles.py` | Endpoint `GET /api/v1/articles` ya soporta parámetro `name` (no requiere cambios) | RF-082 |
| **Tests - UI** | `frontend/tests/test_fase8_ventas_ui.py` | Actualizar tests existentes para reflejar nuevos tipos de control y añadir tests de flujo "crear nuevo" | RF-081, RF-082, RF-083 |

## Modelo de datos

No se añaden nuevas tablas ni modelos de Django/Pydantic. El modelo ya existe; la spec toca únicamente la capa de presentación.

### Datos existentes usados

| Entidad | Tabla/Origen | Campos usados en AutoComplete |
|---------|-------------|-------------------------------|
| **Cliente** | `clientes` (SQLite) | `id`, `nombre`, `activo` |
| **Artículo** | `articles` (SQLite) | `id`, `code`, `name`, `active` |

### Especificaciones de AutoCompleteSuggestion

```json
{
  "key": "cadena-única-para-identificar",
  "value": "texto-mostrado-al-usuario"
}
```

- **Para cliente**: `key=str(c["id"])`, `value=c["nombre"]` + entrada especial `key="nuevo"`, `value="➕ Crear nuevo cliente"`
- **Para artículo**: `key=str(a["id"])`, `value=f"{a.get('code','')} - {a.get('name','')}"` + entrada especial `key="nuevo"`, `value="➕ Crear nuevo artículo"`

### Flujo de datos

1. Usuario tecla en AutoComplete → `on_select` dispara
2. Si `value == "➕ Crear nuevo..."` → navegar a vista de creación o llamar a API `crear_cliente`/`crear_articulo`
3. Si `value` es un ID existente → asignar `cliente_id` o `article_id` y continuar flujo normal

## Decisiones tomadas (con alternativa descartada)

### Decisión 1: AutoComplete nativo Flet vs. Dropdown personalizado con búsqueda

**Elegido**: `ft.AutoComplete` y `ft.AutoCompleteSuggestion` de Flet 1.1.2.
- **Por qué**: Widget oficial, soporte nativo de `on_select`, `suggestions_max_height`, y `AutoCompleteSuggestion` con `key`/`value`. Integración natural con la UI existente.
- **Descartado**: Crear un Dropdown personalizado con un TextField arriba y un ListView de sugerencias debajo.
- **Por qué fue descartado**: Más código, comportamiento de scroll personalizado, inconsistencia con el resto de la app, y `ft.AutoComplete` ya está disponible en flet==1.1.2 sin dependencias extras.

### Decisión 2: Campo "➕ Crear nuevo..." como última sugerencia vs. en posición variable

**Elegido**: Siempre como la última opción en la lista de sugerencias.
- **Por qué**: Predecible, UX consistente (el usuario sabe que desplazándose hacia abajo llegará a la opción de creación), más fácil de implementar en el `on_select` (`if valor == "nuevo"`).
- **Descartado**: Posicionar la opción "crear nuevo" alfabéticamente según el nombre tecleado.
- **Por qué fue descartado**: Confuso para el usuario (la opción cambiaría de posición según lo que teclee), implementación más compleja sin beneficios claros.

### Decisión 3: Cargar sugerencias vía API en tiempo real vs. cargar una vez al iniciar

**Elegido**: AutoComplete sugiere en tiempo real al teclear (llamadas a la API mientras el usuario escribe).
- **Por qué**: Búsqueda as-you-type, feedback inmediato, refleja cambios en la base de datos (nuevos clientes/artículos añadidos por otro usuario en sesiones concurrentes).
- **Descartado**: Cargar todas las sugerencias una sola vez al iniciar la vista `SalesView` y mantenerlas estáticas.
- **Por qué fue descartado**: Si el admin o vendedor crea un nuevo cliente desde otra pantalla, no aparecería en las sugerencias hasta reiniciar vista. La spec dice "búsqueda-as-you-type" que implica búsqueda dinámica.

### Decisión 4: Navegar a pantalla de creación vs. abrir diálogo modal para "crear nuevo"

**Elegido**: Navegar a la pantalla correspondiente (`/articulos` para artículos, `/clientes/nuevo` o vista similar para clientes).
- **Por qué**: Mantener consistencia con la navegación existente en la app (el patrón `/articulos` ya se usa para la vista de gestión de artículos). Diálogos modales pueden perder estado si el usuario cambia de opinión.
- **Descartado**: Abrir un `ft.AlertDialog` o `ft.Modal` dentro de la misma pantalla de ventas.
- **Por qué fue descartado**: La spec RF-083 dice "navegar a la pantalla de creación de artículos" para el caso de artículo; para consistencia, se aplicó el mismo patrón al cliente (navegar a una vista de creación), aunque también se menciona "abrir diálogo o navegar" — se optó por navegación para unificar el comportamiento.

## Estrategia de tests

### Tests unitarios / de integración (pytest)

| Test | Descripción | RF |
|------|-------------|----|
| `test_autocomplete_cliente_sugerencias` | Verificar que `ft.AutoComplete` en selector_cliente muestra sugerencias al tepear nombre; selección de cliente existente asigna `cliente_id`; selección "➕ Crear nuevo cliente" navega a vista de creación | RF-081 |
| `test_autocomplete_articulo_sugerencias` | Verificar que `ft.AutoComplete` en `txt_busqueda` muestra sugerencias al tepear código/nombre; selección de artículo existente lo añade como línea; selección "➕ Crear nuevo artículo" navega a `/articulos` | RF-082 |
| `test_flujo_crear_nuevo_cliente_desde_autocomplete` | Simular teclear nombre nuevo → opción "➕ Crear nuevo cliente" seleccionada → navegar a `/clientes/nuevo` o crear cliente y recargar sugerencias | RF-083 |
| `test_flujo_crear_nuevo_articulo_desde_autocomplete` | Simular teclear descripción nueva → opción "➕ Crear nuevo artículo" seleccionada → navegar a `/articulos` | RF-083 |
| `test_autocomplete_sin__results` | Verificar comportamiento cuando no hay coincidencias (lista vacía, sin error UI) | RF-081, RF-082 |

### Patrón de mock en tests

Usar el patrón existente en `frontend/tests/test_fase8_ventas_ui.py`:

```python
def _api_mock():
    api = Mock()
    api.get_me.return_value = USUARIO_VENDEDOR
    # Sugerencias de clientes al tepear "Cliente"
    api.listar_clientes_venta.return_value = {
        "clientes": [{"id": 3, "nombre": "Cliente A", "activo": True}]
    }
    # Sugerencias de artículos al tepear "Pantalla"
    api.buscar_articulo_venta.return_value = {
        "articles": [{"id": 1, "code": "ART-1", "name": "Pantalla", "price": "100.00", "taxable": True, "serial_tracked": False}]
    }
    api.crear_venta.return_value = RECIBO_BACKEND
```

### Ejecución de tests

- `pytest -q frontend/tests/` — debe pasar con los mocks actualizados
- `pytest -q backend/tests/` — no debería verse afectado (cambios son solo en UI)
- Después de la implementación: `pytest -q` completo para verificar sin regresiones

## Mapeo RF → parte del plan

| RF | Parte del plan que la cubre |
|----|---------------------------|
| **RF-081** | AutoComplete para cliente: módulo `sales.py` (selector_cliente), `api_client.py` (listar_clientes_venta con filtro nombre), tests `test_autocomplete_cliente_sugerencias` |
| **RF-082** | AutoComplete para artículo: módulo `sales.py` (txt_busqueda), `api_client.py` (buscar_articulo_venta), tests `test_autocomplete_articulo_sugerencias` |
| **RF-083** | Creación rápida desde AutoComplete: manejadores `on_select` en `sales.py`, navegación a `/articulos` y vistas de creación de cliente, tests `test_flujo_crear_nuevo_*_desde_autocomplete` |