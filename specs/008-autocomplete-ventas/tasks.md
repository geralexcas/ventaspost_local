# Tasks - Spec 008: Autocomplete y creación rápida en pantalla de ventas

**Spec**: [spec008.md](./spec008.md) · **Plan**: [plan.md](./plan.md) · **Versión**: 1.0

## Tareas

### T1: Convertir campo cliente de Dropdown a AutoComplete (RF-081)
- [x] Modificar `frontend/views/sales.py`:
  - Reemplazar `ft.Dropdown` por `ft.AutoComplete` en `selector_cliente`
  - Configurar `suggestions_max_height=200`
  - Cargar sugerencias vía API `listar_clientes_venta` con búsqueda por nombre
  - Añadir sugerencia especial `➕ Crear nuevo cliente` al final
  - Manejar `on_select` para distinguir entre cliente existente y "crear nuevo"
  - Al seleccionar "crear nuevo", navegar o mostrar diálogo de creación

### T2: Convertir campo artículo de TextField a AutoComplete (RF-082)
- [x] Modificar `frontend/views/sales.py`:
  - Reemplazar `ft.TextField` por `ft.AutoComplete` en `txt_busqueda`
  - Configurar `suggestions_max_height=200`
  - Cargar sugerencias vía API `buscar_articulo_venta` con búsqueda por nombre/ código
  - Añadir sugerencia especial `➕ Crear nuevo artículo` al final
  - Manejar `on_select` para distinguir entre artículo existente y "crear nuevo"
  - Al seleccionar "crear nuevo", navegar a pantalla de creación de artículos

### T3: Implementar lógica de creación rápida (RF-083)
- [x] Añadir manejador en `SalesView` para selección "➕ Crear nuevo cliente"
  - Validar nombre no vacío
  - Llamar a API `crear_cliente` o navegar a vista de creación
- [x] Añadir manejador en `SalesView` para selección "➕ Crear nuevo artículo"
  - Navegar a vista de creación `/articulos` o `ArticlesView`
  - Mantener sesión y datos en memoria

### T4: Actualizar métodos helper y UI (RF-081, RF-082)
- [x] Actualizar `_opciones_clientes()` o reemplazarlo con método `obtener_sugerencias_clientes()`
- [x] Actualizar lógica de búsqueda en `on_añadir_click` o evento AutoComplete
- [x] Probar que el AutoComplete no rompe flujo existente de selección de cliente y artículo

### T5: Verificación y tests (opcional)
- [x] Ejecutar `pytest -q frontend/tests/` para confirmar que no hay regresiones
- [x] Verificar manualmente en la UI que las sugerencias aparecen al teclear