# Spec 008: Autocomplete y creación rápida en pantalla de ventas

**Versión**: 1.0

## Descripción
Añadir capacidades de búsqueda/autocomplete y creación rápida de clientes y artículos en la pantalla de ventas (/ventas). Cuando el usuario digita en el campo de cliente o producto, deben mostrarse coincidencias en tiempo real, con una opción para crear un nuevo registro si no existe.

## Alcance
- **Campo cliente**: AutoComplete con búsqueda-as-you-type + opción "➕ Crear nuevo cliente"
- **Campo artículo/producto**: AutoComplete con búsqueda-as-you-type + opción "➕ Crear nuevo artículo"
- El campo de búsqueda de artículos ya existente (`txt_busqueda`) se sustituye o complementa con AutoComplete

## Requisitos Funcionales

### RF-081: AutoComplete para cliente en pantalla de venta
- El campo "Cliente" (selector_cliente) debe convertirse de un `ft.Dropdown` estático a un widget `ft.AutoComplete`
- Debe mostrar sugerencias en tiempo real al teclear el nombre del cliente
- Debe incluir una sugerencia especial `➕ Crear nuevo cliente` al final de la lista
- Al seleccionar "➕ Crear nuevo cliente", abrir un diálogo o navegar a la creación de cliente
- Las sugerencias provienen de la API `GET /api/v1/clientes?nombre=xxx&activo=true`

### RF-082: AutoComplete para artículo en pantalla de venta
- El campo de búsqueda de artículos (`txt_busqueda`) debe convertirse de un `ft.TextField` a un widget `ft.AutoComplete`
- Debe mostrar sugerencias en tiempo real al teclear código, código de barras o nombre
- Debe incluir una sugerencia especial `➕ Crear nuevo artículo` al final de la lista
- Al seleccionar "➕ Crear nuevo artículo", navegar a la pantalla de creación de artículos
- Las sugerencias provienen de la API `GET /api/v1/articles?name=xxx`

### RF-083: Creación rápida desde AutoComplete
- Seleccionar "➕ Crear nuevo cliente" debe crear un nuevo cliente y recargar las sugerencias
- Seleccionar "➕ Crear nuevo artículo" debe navegar a la pantalla de creación de artículos (`/articulos` o vista correspondiente)
- El flujo debe ser no bloqueante y mantener la sesión activa

## Dependencias
- **Spec 003** (completada): API `GET /api/v1/clientes` con filtro `nombre`
- **Spec 002** (completada): API `GET /api/v1/articles` con filtro `nombre`
- **Spec 007** (completada): Pantalla de venta existente `frontend/views/sales.py`

## Tecnologías
- **Flet** `ft.AutoComplete` y `ft.AutoCompleteSuggestion` (disponible en flet==1.1.2)
- **Backend APIs** ya existentes para búsqueda y creación
- Sin nuevas dependencias de negocio

## Decisiones de diseño
- El AutoComplete debe tener `suggestions_max_height=200` para limitar el tamaño en desktop
- Las sugerencias deben ordenarse por relevancia (coincidencia exacta en nombre al inicio)
- La opción "➕ Crear nuevo..." debe aparecer siempre como la última opción en la lista
- Mantener compatibilidad con el flujo existente: usuario puede seguir usando el dropdown/cliente ID si lo prefiere