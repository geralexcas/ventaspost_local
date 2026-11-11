# Plan de Implementación - Spec 002: Gestión de Artículos e Inventario

## Objetivo
Implementar el sistema de gestión de artículos con inventario, valoración a promedio ponderado, alertas de stock mínimo y soporte para códigos de barras EAN-13.

---

## Dependencias
- **Spec 001: Autenticación y Gestión de Usuarios** (completada)
  - Sistema de autenticación funcional
  - Roles admin y vendedor implementados
  - Middleware de autenticación

---

## Fases de Implementación

### Fase 1: Modelos de Base de Datos *(~2 horas)*
**Objetivo**: Crear estructura de datos para artículos y movimientos de inventario

1. **Modelo Articulo** (`backend/app/modelos/articulo.py`)
   - Campos: id, codigo, codigo_barras, nombre, descripcion, costo, precio, stock, stock_minimo, unidad_medida, categoria, activo, fecha_creacion, fecha_actualiza
   - Validaciones: nombre requerido, costo >= 0, precio >= 0, stock >= 0
   - Índices: UNIQUE(codigo), UNIQUE(codigo_barras)

2. **Modelo MovimientoInventario** (`backend/app/modelos/movimiento_inventario.py`)
   - Campos: id, articulo_id, tipo, cantidad, costo_unitario, stock_anterior, stock_nuevo, usuario_id, fecha, referencia
   - Relaciones: ForeignKey a Articulo y Usuario
   - Índices: articulo_id, usuario_id, fecha, tipo

3. **Migraciones**
   - Crear migración para tabla `articulos`
   - Crear migración para tabla `movimientos_inventario`
   - Ejecutar migraciones

---

### Fase 2: Servicios Backend *(~3 horas)*
**Objetivo**: Implementar lógica de negocio

1. **Servicio de Artículos** (`backend/app/servicios/articulos.py`)
   - `listar_articulos(filtros, paginacion)` → List[Articulo]
   - `obtener_articulo(id)` → Articulo | None
   - `crear_articulo(datos)` → Articulo
   - `actualizar_articulo(id, datos)` → Articulo
   - `eliminar_articulo(id)` → bool
   - `buscar_por_codigo_barras(codigo)` → Articulo | None
   - `generar_codigo_articulo()` → str
   - `validar_ean13(codigo)` → bool
   - `generar_ean13(prefix)` → str
   - `obtener_alertas_stock()` → List[Articulo]
   - `obtener_estadisticas()` → dict
   - `exportar_csv()` → str (contenido CSV)
   - `importar_csv(archivo)` → dict (resumen)

2. **Servicio de Inventario** (`backend/app/servicios/inventario.py`)
   - `ajustar_inventario(articulo_id, costo_compra, cantidad, usuario_id, referencia)` → MovimientoInventario
     - Calcula costo promedio ponderado
     - Actualiza stock del artículo
     - Crea registro en movimientos_inventario
   - `obtener_movimientos(articulo_id)` → List[MovimientoInventario]
   - `listar_movimientos(filtros)` → List[MovimientoInventario]

---

### Fase 3: API Backend *(~2 horas)*
**Objetivo**: Exponer funcionalidad mediante endpoints REST

1. **Router de Artículos** (`backend/app/rutas/articulos.py`)
   - `GET /api/v1/articulos` - Listar (paginado, filtros)
   - `GET /api/v1/articulos/{id}` - Obtener por ID
   - `POST /api/v1/articulos` - Crear (solo admin)
   - `PUT /api/v1/articulos/{id}` - Actualizar (solo admin)
   - `DELETE /api/v1/articulos/{id}` - Eliminar (solo admin)
   - `GET /api/v1/articulos/buscar-por-barras/{codigo_barras}` - Buscar por código de barras
   - `GET /api/v1/articulos/alertas-stock` - Alertas de stock mínimo
   - `GET /api/v1/articulos/estadisticas` - Estadísticas
   - `POST /api/v1/articulos/{id}/ajustar-inventario` - Ajustar inventario (solo admin)
   - `GET /api/v1/articulos/exportar-csv` - Exportar CSV (solo admin)
   - `POST /api/v1/articulos/importar-csv` - Importar CSV (solo admin)
   - `POST /api/v1/articulos/generar-codigo-barras` - Generar EAN-13 (solo admin)

2. **Router de Movimientos** (`backend/app/rutas/movimientos_inventario.py`)
   - `GET /api/v1/articulos/{id}/movimientos` - Historial de un artículo
   - `GET /api/v1/movimientos-inventario` - Lista todos los movimientos (solo admin)

3. **Integración en main.py**
   - Incluir nuevos routers
   - Configurar rutas con prefix `/api/v1`

---

### Fase 4: Frontend *(~3 horas)*
**Objetivo**: Interfaz de usuario para gestión de artículos

1. **Vistas**
   - `frontend/vistas/articulos.py` - Vista principal de artículos
     - Tabla con lista de artículos (paginada)
     - Botón para crear nuevo artículo
     - Botón para exportar CSV
     - Botón para importar CSV
     - Botón para ver alertas de stock
   
   - `frontend/vistas/articulo_formulario.py` - Formulario crear/editar artículo
     - Campos: nombre, descripcion, costo, precio, stock, stock_minimo, unidad_medida, categoria, codigo_barras
     - Validación de campos
     - Botón para generar código de barras
     - Botón para guardar
     - Botón para cancelar
   
   - `frontend/vistas/articulo_detalle.py` - Detalle de artículo
     - Datos del artículo
     - Historial de movimientos de inventario
     - Botón para ajustar inventario
     - Botón para editar
     - Botón para eliminar (solo si no tiene movimientos)
   
   - `frontend/vistas/movimientos_inventario.py` - Historial de movimientos
     - Tabla con movimientos
     - Filtros por tipo, artículo, fecha
     - Botón para volver

2. **Servicios**
   - `frontend/servicios/api_articulos.py` - Cliente API para artículos
     - Métodos: listar, obtener, crear, actualizar, eliminar, buscar_por_barras, ajustar_inventario, alertas, estadisticas, exportar_csv, importar_csv, generar_codigo_barras
   
   - Actualizar `frontend/servicios/api_cliente.py` (opcional)
     - Si se prefiere mantener todo en un solo archivo

3. **Navegación**
   - Añadir ruta `/articulos` en `frontend/main.py`
   - Añadir botón "Artículos" en el menú (solo para admin y vendedor)
   - Añadir ruta `/articulos/crear`
   - Añadir ruta `/articulos/{id}`
   - Añadir ruta `/articulos/{id}/movimientos`
   - Añadir ruta `/movimientos-inventario` (solo admin)

4. **Alertas de Stock**
   - Mostrar indicador visual en el menú cuando hay artículos con stock bajo
   - Color rojo para artículos agotados (stock = 0)
   - Color amarillo para artículos por debajo del mínimo

---

### Fase 5: Tests *(~2 horas)*
**Objetivo**: Garantizar calidad del código

1. **Tests Backend**
   - Tests de modelos (validaciones, relaciones)
   - Tests de servicios (cálculo de promedio ponderado, EAN-13)
   - Tests de endpoints (todas las rutas, todos los códigos de respuesta)
   - Tests de CSV (exportación, importación)
   - Tests de movimientos de inventario

2. **Tests Frontend**
   - Tests de navegación entre vistas
   - Tests de formulario (crear, editar, validaciones)
   - Tests de alertas de stock
   - Tests de importación/exportación CSV

---

## Cronograma Estimado

| Fase | Tareas | Tiempo | Dependencias |
|------|--------|--------|--------------|
| Fase 1: Modelos BD | 3 | ~2 horas | Spec 001 completada |
| Fase 2: Servicios | 12 | ~3 horas | Fase 1 |
| Fase 3: API Backend | 15 | ~2 horas | Fase 2 |
| Fase 4: Frontend | 18 | ~3 horas | Fase 3 |
| Fase 5: Tests | 20 | ~2 horas | Fase 4 |
| **Total** | **68 tareas** | **~12 horas** | - |

---

## Arquitectura

```
┌─────────────────────────────────────────────────────────────────┐
│                        FRONTEND (Flet)                          │
├─────────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────────────┐ │
│  │  vistas/     │  │  servicios/   │  │  main.py               │ │
│  │  • articulos │  │  • api_artic.│  │  • Navegación          │ │
│  │  • formulario│  │    los.py    │  │  • Ruta /articulos     │ │
│  │  • detalle   │  │  • api_cliente│  │  • Autenticación       │ │
│  │  • movimientos│  │    .py       │  │                         │ │
│  └──────────────┘  └──────────────┘  └────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      BACKEND (FastAPI)                          │
├─────────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────────────┐ │
│  │  modelos/    │  │  servicios/   │  │  rutas/                │ │
│  │  • articulo  │  │  • articulos  │  │  • articulos.py        │ │
│  │  • movimiento│  │  • inventario │  │  • movimientos_inv.py │ │
│  │  • usuario   │  │  • auth       │  │  • autenticacion.py    │ │
│  │  • rol       │  │                │  │  • usuarios.py         │ │
│  │  • token     │  │                │  │                         │ │
│  └──────────────┘  └──────────────┘  └────────────────────────┘ │
├─────────────────────────────────────────────────────────────────┤
│  ┌────────────────────────────────────────────────────────────┐ │
│  │  db.py (SQLite + SQLAlchemy)                             │ │
│  │  • Conexión a SQLite                                      │ │
│  │  • Migraciones                                            │ │
│  │  • Siembra inicial (ya implementado en Spec 001)         │ │
│  └────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    BASE DE DATOS (SQLite)                      │
├─────────────────────────────────────────────────────────────────┤
│  ┌──────────────┐      ┌──────────────────────────┐              │
│  │  usuarios    │      │      articulos            │              │
│  └──────────────┘      └──────────────────────────┘              │
│         │                     │                         │
│         │ has many            │ has many                │
│         ▼ *                    ▼ *                       │
│  ┌──────────────┐      ┌──────────────────────────┐              │
│  │  tokens_sesion│      │   movimientos_inventario │              │
│  └──────────────┘      └──────────────────────────┘              │
└─────────────────────────────────────────────────────────────────┘
```

---

## Recomendaciones

1. **Priorizar el backend primero**: Sin la API, el frontend no puede funcionar
2. **Implementar el cálculo de promedio ponderado correctamente**: Es el corazón del sistema de inventario
3. **Probar la validación EAN-13**: Asegurarse de que solo se aceptan códigos válidos
4. **Manejar errores en importación CSV**: Mostrar mensajes claros al usuario
5. **Optimizar consultas**: Usar índices adecuados para búsquedas rápidas
6. **Documentar el formato CSV**: Para que los usuarios sepan cómo importar/exportar

---

## Riesgos y Mitigaciones

| Riesgo | Impacto | Probabilidad | Mitigación |
|--------|---------|--------------|------------|
| Error en cálculo de promedio ponderado | Alto | Media | Hacer tests unitarios exhaustivos |
| Problemas con Decimal | Alto | Baja | Usar siempre Decimal, nunca float |
| Importación CSV lenta | Medio | Media | Procesar en chunks, mostrar progreso |
| Validación EAN-13 incorrecta | Medio | Baja | Implementar algoritmo estándar |
| Duplicación de códigos | Alto | Media | Validar UNIQUE en BD y aplicación |

---

## Entregables

1. **Backend**
   - Modelos: Articulo, MovimientoInventario
   - Servicios: articulos.py, inventario.py
   - Rutas: articulos.py, movimientos_inventario.py
   - Migraciones: tablas articulos y movimientos_inventario
   - Tests: Cobertura completa de funcionalidad

2. **Frontend**
   - Vistas: articulos.py, articulo_formulario.py, articulo_detalle.py, movimientos_inventario.py
   - Servicios: api_articulos.py
   - Navegación: Rutas y menú actualizados

3. **Documentación**
   - Spec completa (spec.md, plan.md, tasks.md)
   - Guía de usuario para importación/exportación CSV
   - Documentación de API (ya proporcionada por FastAPI docs)

---

## Validación Final

- [ ] Todos los endpoints funcionan según especificación
- [ ] Cálculo de promedio ponderado es correcto
- [ ] Validación EAN-13 funciona
- [ ] Importación/exportación CSV funciona
- [ ] Alertas de stock mínimo funcionan
- [ ] Tests pasan (`pytest -q`)
- [ ] Tests de frontend pasan (`flet test --app frontend`)
- [ ] Integración backend-frontend funciona
