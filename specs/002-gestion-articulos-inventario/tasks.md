# Tareas Detalladas - Spec 002: Gestión de Artículos e Inventario

> **Objetivo**: Implementar sistema de artículos con inventario, valoración a promedio ponderado, alertas de stock y EAN-13.
> **Total estimado**: ~12 horas (68 tareas) | **Dependencia**: Spec 001 completada

---

## 📌 Leyenda
- ✅ **Checkbox**: Marcar al completar
- 🕒 **Tiempo**: <30 minutos por tarea
- 📋 **RF**: Requisitos funcionales cubiertos
- 🎯 **Hecho cuando**: Criterio de aceptación verificable
- ➡️ **Dependencia**: Tarea(s) que deben completarse antes

---

## 🏗️ FASE 1: Modelos de Base de Datos *(~2 horas)*

### Modelos SQLAlchemy

- [ ] Crear `backend/app/modelos/articulo.py`
  **🕒**: 20 min | **📋**: RF-010, RF-015 | **🎯 Hecho cuando**: Modelo Articulo con todos los campos y validaciones existe
  **➡️**: Spec 001 completada

- [ ] Crear `backend/app/modelos/movimiento_inventario.py`
  **🕒**: 15 min | **📋**: RF-014 | **🎯 Hecho cuando**: Modelo MovimientoInventario con todos los campos y relaciones existe
  **➡️**: Modelo Articulo existe

- [ ] Definir relaciones SQLAlchemy entre modelos
  **🕒**: 10 min | **📋**: RF-010, RF-014 | **🎯 Hecho cuando**: `MovimientoInventario.articulo` y `MovimientoInventario.usuario` funcionan
  **➡️**: Ambos modelos existen

- [ ] Configurar índices en modelos
  **🕒**: 10 min | **📋**: RF-010, RF-014 | **🎯 Hecho cuando**: Índices para código, código_barras, nombre, categoría, articulo_id, usuario_id, fecha existen
  **➡️**: Relaciones definidas

### Migraciones

- [ ] Crear migración para tabla `articulos`
  **🕒**: 15 min | **📋**: RF-010 | **🎯 Hecho cuando**: Script SQL para crear tabla articulos existe en `backend/app/migraciones/`
  **➡️**: Modelo Articulo existe

- [ ] Crear migración para tabla `movimientos_inventario`
  **🕒**: 15 min | **📋**: RF-014 | **🎯 Hecho cuando**: Script SQL para crear tabla movimientos_inventario existe
  **➡️**: Migración articulos existe

- [ ] Ejecutar migraciones
  **🕒**: 10 min | **📋**: RF-010, RF-014 | **🎯 Hecho cuando**: `SELECT name FROM sqlite_master WHERE type='table'` muestra articulos y movimientos_inventario
  **➡️**: Todas las migraciones creadas

- [ ] Verificar estructura de tablas
  **🕒**: 10 min | **📋**: RF-010, RF-014 | **🎯 Hecho cuando**: `.schema articulos` y `.schema movimientos_inventario` muestran estructura correcta
  **➡️**: Migraciones ejecutadas

---

## ⚙️ FASE 2: Servicios Backend *(~3 horas)*

### Servicio de Artículos

- [ ] Crear `backend/app/servicios/articulos.py`
  **🕒**: 10 min | **📋**: - | **🎯 Hecho cuando**: Archivo vacío existe
  **➡️**: Modelos existen

- [ ] Implementar `listar_articulos(filtros, pagina=1, por_pagina=50)`
  **🕒**: 20 min | **📋**: RF-010, RF-011 | **🎯 Hecho cuando**: Retorna lista paginada de artículos con filtros opcionales
  **➡️**: `articulos.py` existe

- [ ] Implementar `obtener_articulo(id)`
  **🕒**: 10 min | **📋**: RF-010 | **🎯 Hecho cuando**: Retorna artículo por ID o None
  **➡️**: `listar_articulos()` implementado

- [ ] Implementar `crear_articulo(datos)`
  **🕒**: 20 min | **📋**: RF-010, RF-015 | **🎯 Hecho cuando**: Valida campos, genera código si no existe, crea artículo, retorna artículo creado
  **➡️**: `obtener_articulo()` implementado

- [ ] Implementar `actualizar_articulo(id, datos)`
  **🕒**: 20 min | **📋**: RF-010 | **🎯 Hecho cuando**: Valida campos, no permite cambiar código/código_barras, actualiza artículo
  **➡️**: `crear_articulo()` implementado

- [ ] Implementar `eliminar_articulo(id)`
  **🕒**: 15 min | **📋**: RF-010 | **🎯 Hecho cuando**: Si tiene movimientos, marca como inactivo; si no, elimina
  **➡️**: `actualizar_articulo()` implementado

- [ ] Implementar `buscar_por_codigo_barras(codigo)`
  **🕒**: 10 min | **📋**: RF-010, RF-011, RF-015 | **🎯 Hecho cuando**: Retorna artículo o None
  **➡️**: `listar_articulos()` implementado

- [ ] Implementar `generar_codigo_articulo()`
  **🕒**: 10 min | **📋**: RF-010 | **🎯 Hecho cuando**: Genera código interno único (ej: ART-001, ART-002)
  **➡️**: `crear_articulo()` implementado

- [ ] Implementar `validar_ean13(codigo)`
  **🕒**: 15 min | **📋**: RF-015 | **🎯 Hecho cuando**: Valida formato y dígito verificador EAN-13
  **➡️**: `articulos.py` existe

- [ ] Implementar `generar_ean13(prefix)`
  **🕒**: 15 min | **📋**: RF-015 | **🎯 Hecho cuando**: Genera EAN-13 válido a partir de prefix de 12 dígitos
  **➡️**: `validar_ean13()` implementado

- [ ] Implementar `obtener_alertas_stock()`
  **🕒**: 15 min | **📋**: RF-013 | **🎯 Hecho cuando**: Retorna artículos con stock <= stock_minimo y activo=true
  **➡️**: `listar_articulos()` implementado

- [ ] Implementar `obtener_estadisticas()`
  **🕒**: 15 min | **📋**: RF-017 | **🎯 Hecho cuando**: Retorna diccionario con estadísticas de inventario
  **➡️**: `obtener_alertas_stock()` implementado

- [ ] Implementar `exportar_csv()`
  **🕒**: 20 min | **📋**: RF-016 | **🎯 Hecho cuando**: Retorna string CSV con formato correcto
  **➡️**: `listar_articulos()` implementado

- [ ] Implementar `importar_csv(archivo)`
  **🕒**: 30 min | **📋**: RF-016 | **🎯 Hecho cuando**: Procesa CSV, crea/actualiza artículos, retorna resumen
  **➡️**: `exportar_csv()` implementado

### Servicio de Inventario

- [ ] Crear `backend/app/servicios/inventario.py`
  **🕒**: 10 min | **📋**: - | **🎯 Hecho cuando**: Archivo vacío existe
  **➡️**: Modelos existen

- [ ] Implementar `ajustar_inventario(articulo_id, costo_compra, cantidad, usuario_id, referencia)`
  **🕒**: 25 min | **📋**: RF-012, RF-014 | **🎯 Hecho cuando**: Calcula costo promedio ponderado, actualiza stock, crea movimiento
  **➡️**: Servicios de artículos existen

- [ ] Implementar `obtener_movimientos(articulo_id)`
  **🕒**: 15 min | **📋**: RF-014 | **🎯 Hecho cuando**: Retorna lista de movimientos de un artículo
  **➡️**: `ajustar_inventario()` implementado

- [ ] Implementar `listar_movimientos(filtros)`
  **🕒**: 20 min | **📋**: RF-014 | **🎯 Hecho cuando**: Retorna lista paginada de movimientos con filtros
  **➡️**: `obtener_movimientos()` implementado

---

## 🌐 FASE 3: API Backend *(~2 horas)*

### Router de Artículos

- [ ] Crear `backend/app/rutas/articulos.py`
  **🕒**: 10 min | **📋**: - | **🎯 Hecho cuando**: Router con prefix `/api/v1` y tag `articulos` existe
  **➡️**: Servicios de artículos implementados

- [ ] Implementar `GET /api/v1/articulos`
  **🕒**: 15 min | **📋**: RF-010, RF-011 | **🎯 Hecho cuando**: Endpoint con filtros y paginación funciona
  **➡️**: Router de articulos existe

- [ ] Implementar `GET /api/v1/articulos/{id}`
  **🕒**: 10 min | **📋**: RF-010 | **🎯 Hecho cuando**: Retorna artículo o 404
  **➡️**: GET /api/v1/articulos funciona

- [ ] Implementar `POST /api/v1/articulos`
  **🕒**: 20 min | **📋**: RF-010 | **🎯 Hecho cuando**: Crea artículo, valida campos, 201/400/409/422
  **➡️**: GET /api/v1/articulos/{id} funciona

- [ ] Implementar `PUT /api/v1/articulos/{id}`
  **🕒**: 15 min | **📋**: RF-010 | **🎯 Hecho cuando**: Actualiza artículo, valida campos, 200/400/404/409
  **➡️**: POST /api/v1/articulos funciona

- [ ] Implementar `DELETE /api/v1/articulos/{id}`
  **🕒**: 15 min | **📋**: RF-010 | **🎯 Hecho cuando**: Elimina o desactiva artículo, 200/400/404
  **➡️**: PUT /api/v1/articulos/{id} funciona

- [ ] Implementar `GET /api/v1/articulos/buscar-por-barras/{codigo_barras}`
  **🕒**: 10 min | **📋**: RF-011, RF-015 | **🎯 Hecho cuando**: Retorna artículo o 404
  **➡️**: DELETE /api/v1/articulos/{id} funciona

- [ ] Implementar `GET /api/v1/articulos/alertas-stock`
  **🕒**: 15 min | **📋**: RF-013 | **🎯 Hecho cuando**: Retorna lista de artículos con stock bajo
  **➡️**: Buscar por barras funciona

- [ ] Implementar `GET /api/v1/articulos/estadisticas`
  **🕒**: 15 min | **📋**: RF-017 | **🎯 Hecho cuando**: Retorna estadísticas de inventario
  **➡️**: Alertas stock funciona

- [ ] Implementar `POST /api/v1/articulos/{id}/ajustar-inventario`
  **🕒**: 20 min | **📋**: RF-012 | **🎯 Hecho cuando**: Ajusta inventario, 200/400/404
  **➡️**: Estadísticas funciona

- [ ] Implementar `GET /api/v1/articulos/exportar-csv`
  **🕒**: 15 min | **📋**: RF-016 | **🎯 Hecho cuando**: Retorna CSV descargable
  **➡️**: Ajustar inventario funciona

- [ ] Implementar `POST /api/v1/articulos/importar-csv`
  **🕒**: 20 min | **📋**: RF-016 | **🎯 Hecho cuando**: Importa CSV, 200/400
  **➡️**: Exportar CSV funciona

- [ ] Implementar `POST /api/v1/articulos/generar-codigo-barras`
  **🕒**: 15 min | **📋**: RF-015 | **🎯 Hecho cuando**: Genera EAN-13 aleatorio, 200
  **➡️**: Importar CSV funciona

### Router de Movimientos

- [ ] Crear `backend/app/rutas/movimientos_inventario.py`
  **🕒**: 10 min | **📋**: - | **🎯 Hecho cuando**: Router con prefix `/api/v1` y tag `movimientos_inventario` existe
  **➡️**: Servicios de inventario implementados

- [ ] Implementar `GET /api/v1/articulos/{id}/movimientos`
  **🕒**: 15 min | **📋**: RF-014 | **🎯 Hecho cuando**: Retorna historial de movimientos de un artículo
  **➡️**: Router de movimientos existe

- [ ] Implementar `GET /api/v1/movimientos-inventario`
  **🕒**: 15 min | **📋**: RF-014 | **🎯 Hecho cuando**: Retorna lista de movimientos (solo admin)
  **➡️**: GET articulos/{id}/movimientos funciona

### Integración

- [ ] Incluir router de artículos en `backend/app/main.py`
  **🕒**: 5 min | **📋**: - | **🎯 Hecho cuando**: `app.include_router(router_articulos)` existe
  **➡️**: Todos los endpoints de articulos implementados

- [ ] Incluir router de movimientos en `backend/app/main.py`
  **🕒**: 5 min | **📋**: - | **🎯 Hecho cuando**: `app.include_router(router_movimientos)` existe
  **➡️**: Router de articulos incluido

- [ ] Configurar permisos por rol en endpoints
  **🕒**: 20 min | **📋**: RF-010, RF-012 | **🎯 Hecho cuando**: Solo admin puede crear/actualizar/eliminar/ajustar, admin y vendedor pueden leer
  **➡️**: Router de movimientos incluido

- [ ] Probar API con uvicorn
  **🕒**: 15 min | **📋**: Todas | **🎯 Hecho cuando**: Todos los endpoints responden correctamente
  **➡️**: Permisos configurados

---

## 🖥️ FASE 4: Frontend *(~3 horas)*

### Estructura

- [ ] Crear `frontend/vistas/articulos.py`
  **🕒**: 15 min | **📋**: RF-010, RF-011, RF-013 | **🎯 Hecho cuando**: Vista con tabla de artículos, botones de acción
  **➡️**: Backend API funciona

- [ ] Crear `frontend/vistas/articulo_formulario.py`
  **🕒**: 20 min | **📋**: RF-010, RF-015 | **🎯 Hecho cuando**: Formulario con todos los campos de artículo
  **➡️**: Vista articulos existe

- [ ] Crear `frontend/vistas/articulo_detalle.py`
  **🕒**: 20 min | **📋**: RF-010, RF-014 | **🎯 Hecho cuando**: Vista con datos del artículo y historial de movimientos
  **➡️**: Formulario articulo existe

- [ ] Crear `frontend/vistas/movimientos_inventario.py`
  **🕒**: 15 min | **📋**: RF-014 | **🎯 Hecho cuando**: Vista con tabla de movimientos
  **➡️**: Vista articulo detalle existe

- [ ] Crear `frontend/vistas/importar_exportar.py`
  **🕒**: 20 min | **📋**: RF-016 | **🎯 Hecho cuando**: Vista para importar/exportar CSV
  **➡️**: Vista movimientos existe

### Servicios

- [ ] Crear `frontend/servicios/api_articulos.py`
  **🕒**: 15 min | **📋**: Todas | **🎯 Hecho cuando**: Cliente API con todos los métodos para artículos
  **➡️**: Vistas creadas

- [ ] Implementar métodos de API en `api_articulos.py`
  **🕒**: 30 min | **📋**: RF-010 a RF-017 | **🎯 Hecho cuando**: listar, obtener, crear, actualizar, eliminar, buscar_por_barras, ajustar_inventario, alertas, estadisticas, exportar_csv, importar_csv, generar_codigo_barras funcionan
  **➡️**: `api_articulos.py` existe

### Navegación

- [ ] Añadir ruta `/articulos` en `frontend/main.py`
  **🕒**: 10 min | **📋**: RF-010, RF-011 | **🎯 Hecho cuando**: Navegación a `/articulos` funciona
  **➡️**: `api_articulos.py` implementado

- [ ] Añadir botón "Artículos" en menú
  **🕒**: 10 min | **📋**: RF-010 | **🎯 Hecho cuando**: Botón visible para admin y vendedor
  **➡️**: Ruta /articulos funciona

- [ ] Añadir ruta `/articulos/crear`
  **🕒**: 10 min | **📋**: RF-010 | **🎯 Hecho cuando**: Navegación a formulario de creación funciona
  **➡️**: Botón en menú funciona

- [ ] Añadir ruta `/articulos/{id}`
  **🕒**: 10 min | **📋**: RF-010 | **🎯 Hecho cuando**: Navegación a detalle de artículo funciona
  **➡️**: Ruta /articulos/crear funciona

- [ ] Añadir ruta `/articulos/{id}/movimientos`
  **🕒**: 10 min | **📋**: RF-014 | **🎯 Hecho cuando**: Navegación a movimientos de artículo funciona
  **➡️**: Ruta /articulos/{id} funciona

- [ ] Añadir ruta `/movimientos-inventario`
  **🕒**: 10 min | **📋**: RF-014 | **🎯 Hecho cuando**: Navegación a movimientos generales funciona (solo admin)
  **➡️**: Ruta /articulos/{id}/movimientos funciona

- [ ] Añadir ruta `/articulos/importar-exportar`
  **🕒**: 10 min | **📋**: RF-016 | **🎯 Hecho cuando**: Navegación a importación/exportación funciona
  **➡️**: Ruta /movimientos-inventario funciona

### Implementación de Vistas

- [ ] Implementar tabla de artículos en `articulos.py`
  **🕒**: 20 min | **📋**: RF-010, RF-011 | **🎯 Hecho cuando**: Muestra lista de artículos con paginación
  **➡️**: Ruta /articulos funciona

- [ ] Implementar búsquedas y filtros en tabla
  **🕒**: 20 min | **📋**: RF-011 | **🎯 Hecho cuando**: Filtros por nombre, categoría, código funcionan
  **➡️**: Tabla de artículos funciona

- [ ] Implementar botones de acción en tabla
  **🕒**: 15 min | **📋**: RF-010 | **🎯 Hecho cuando**: Botones ver, editar, eliminar (según permisos) funcionan
  **➡️**: Búsquedas y filtros funcionan

- [ ] Implementar formulario de creación/edición
  **🕒**: 25 min | **📋**: RF-010, RF-015 | **🎯 Hecho cuando**: Formulario con validaciones, guardar y cancelar funcionan
  **➡️**: Botones de acción funcionan

- [ ] Implementar visualización de detalle
  **🕒**: 20 min | **📋**: RF-010, RF-014 | **🎯 Hecho cuando**: Muestra datos del artículo y tabla de movimientos
  **➡️**: Formulario funciona

- [ ] Implementar ajuste de inventario
  **🕒**: 20 min | **📋**: RF-012 | **🎯 Hecho cuando**: Formulario para ajustar inventario funciona
  **➡️**: Visualización de detalle funciona

- [ ] Implementar alertas de stock
  **🕒**: 20 min | **📋**: RF-013 | **🎯 Hecho cuando**: Muestra artículos con stock bajo, colores según nivel
  **➡️**: Ajuste de inventario funciona

- [ ] Implementar estadísticas
  **🕒**: 15 min | **📋**: RF-017 | **🎯 Hecho cuando**: Muestra estadísticas de inventario
  **➡️**: Alertas de stock funcionan

- [ ] Implementar exportación CSV
  **🕒**: 20 min | **📋**: RF-016 | **🎯 Hecho cuando**: Descarga archivo CSV funciona
  **➡️**: Estadísticas funcionan

- [ ] Implementar importación CSV
  **🕒**: 25 min | **📋**: RF-016 | **🎯 Hecho cuando**: Subir archivo CSV y procesarlo funciona
  **➡️**: Exportación CSV funciona

- [ ] Implementar generación de código de barras
  **🕒**: 15 min | **📋**: RF-015 | **🎯 Hecho cuando**: Botón para generar EAN-13 funciona
  **➡️**: Importación CSV funciona

---

## 🧪 FASE 5: Tests *(~2 horas)*

### Setup de Tests

- [ ] Crear `backend/tests/test_articulos.py`
  **🕒**: 10 min | **📋**: - | **🎯 Hecho cuando**: Archivo vacío existe
  **➡️**: Backend API funciona

- [ ] Crear `backend/tests/test_inventario.py`
  **🕒**: 10 min | **📋**: - | **🎯 Hecho cuando**: Archivo vacío existe
  **➡️**: test_articulos.py existe

- [ ] Añadir fixtures para artículos en `conftest.py`
  **🕒**: 20 min | **📋**: Todas | **🎯 Hecho cuando**: Fixtures para crear artículos de prueba existen
  **➡️**: test_inventario.py existe

### Tests de Modelos

- [ ] Test: Validaciones de modelo Articulo
  **🕒**: 15 min | **📋**: RF-010 | **🎯 Hecho cuando**: Tests para nombre, costo, precio, stock pasan
  **➡️**: Fixtures funcionan

- [ ] Test: Validación de EAN-13
  **🕒**: 15 min | **📋**: RF-015 | **🎯 Hecho cuando**: Tests para validar_ean13 y generar_ean13 pasan
  **➡️**: Validaciones articulo pasan

- [ ] Test: Relaciones entre modelos
  **🕒**: 10 min | **📋**: RF-014 | **🎯 Hecho cuando**: Tests para MovimientoInventario.articulo y .usuario pasan
  **➡️**: Validación EAN-13 pasa

### Tests de Servicios

- [ ] Test: listar_articulos
  **🕒**: 15 min | **📋**: RF-010, RF-011 | **🎯 Hecho cuando**: Tests de listado con filtros pasan
  **➡️**: Tests de modelos pasan

- [ ] Test: crear_articulo
  **🕒**: 15 min | **📋**: RF-010 | **🎯 Hecho cuando**: Tests de creación pasan
  **➡️**: Test listar pasa

- [ ] Test: actualizar_articulo
  **🕒**: 15 min | **📋**: RF-010 | **🎯 Hecho cuando**: Tests de actualización pasan
  **➡️**: Test crear pasa

- [ ] Test: eliminar_articulo
  **🕒**: 15 min | **📋**: RF-010 | **🎯 Hecho cuando**: Tests de eliminación pasan
  **➡️**: Test actualizar pasa

- [ ] Test: ajustar_inventario (promedio ponderado)
  **🕒**: 20 min | **📋**: RF-012 | **🎯 Hecho cuando**: Tests de cálculo de promedio ponderado pasan
  **➡️**: Test eliminar pasa

- [ ] Test: obtener_alertas_stock
  **🕒**: 10 min | **📋**: RF-013 | **🎯 Hecho cuando**: Tests de alertas de stock pasan
  **➡️**: Test ajustar inventario pasa

- [ ] Test: exportar_importar_csv
  **🕒**: 20 min | **📋**: RF-016 | **🎯 Hecho cuando**: Tests de CSV pasan
  **➡️**: Test alertas stock pasa

### Tests de Endpoints

- [ ] Test: GET /api/v1/articulos (200)
  **🕒**: 10 min | **📋**: RF-010, RF-011 | **🎯 Hecho cuando**: Test pasa
  **➡️**: Tests de servicios pasan

- [ ] Test: GET /api/v1/articulos/{id} (200, 404)
  **🕒**: 10 min | **📋**: RF-010 | **🎯 Hecho cuando**: Tests pasan
  **➡️**: GET articulos pasa

- [ ] Test: POST /api/v1/articulos (201, 400, 409, 422)
  **🕒**: 20 min | **📋**: RF-010 | **🎯 Hecho cuando**: Tests pasan
  **➡️**: GET articulos/{id} pasa

- [ ] Test: PUT /api/v1/articulos/{id} (200, 400, 404, 409)
  **🕒**: 15 min | **📋**: RF-010 | **🎯 Hecho cuando**: Tests pasan
  **➡️**: POST articulos pasa

- [ ] Test: DELETE /api/v1/articulos/{id} (200, 400, 404)
  **🕒**: 15 min | **📋**: RF-010 | **🎯 Hecho cuando**: Tests pasan
  **➡️**: PUT articulos pasa

- [ ] Test: GET /api/v1/articulos/buscar-por-barras/{codigo} (200, 404)
  **🕒**: 10 min | **📋**: RF-011, RF-015 | **🎯 Hecho cuando**: Tests pasan
  **➡️**: DELETE articulos pasa

- [ ] Test: GET /api/v1/articulos/alertas-stock (200)
  **🕒**: 10 min | **📋**: RF-013 | **🎯 Hecho cuando**: Test pasa
  **➡️**: Buscar por barras pasa

- [ ] Test: POST /api/v1/articulos/{id}/ajustar-inventario (200, 400, 404)
  **🕒**: 15 min | **📋**: RF-012 | **🎯 Hecho cuando**: Test pasa
  **➡️**: Alertas stock pasa

- [ ] Test: GET /api/v1/articulos/exportar-csv (200)
  **🕒**: 10 min | **📋**: RF-016 | **🎯 Hecho cuando**: Test pasa
  **➡️**: Ajustar inventario pasa

- [ ] Test: POST /api/v1/articulos/importar-csv (200, 400)
  **🕒**: 15 min | **📋**: RF-016 | **🎯 Hecho cuando**: Test pasa
  **➡️**: Exportar CSV pasa

- [ ] Test: GET /api/v1/articulos/{id}/movimientos (200, 404)
  **🕒**: 10 min | **📋**: RF-014 | **🎯 Hecho cuando**: Test pasa
  **➡️**: Importar CSV pasa

- [ ] Test: GET /api/v1/movimientos-inventario (200, 403)
  **🕒**: 10 min | **📋**: RF-014 | **🎯 Hecho cuando**: Test pasa (solo admin)
  **➡️**: GET articulos/{id}/movimientos pasa

### Tests de Permisos

- [ ] Test: Vendedor no puede crear artículo (403)
  **🕒**: 10 min | **📋**: RF-010 | **🎯 Hecho cuando**: Test pasa
  **➡️**: Tests de endpoints pasan

- [ ] Test: Vendedor no puede actualizar artículo (403)
  **🕒**: 10 min | **📋**: RF-010 | **🎯 Hecho cuando**: Test pasa
  **➡️**: Test vendedor no crea pasa

- [ ] Test: Vendedor no puede eliminar artículo (403)
  **🕒**: 10 min | **📋**: RF-010 | **🎯 Hecho cuando**: Test pasa
  **➡️**: Test vendedor no actualiza pasa

- [ ] Test: Vendedor no puede ajustar inventario (403)
  **🕒**: 10 min | **📋**: RF-012 | **🎯 Hecho cuando**: Test pasa
  **➡️**: Test vendedor no elimina pasa

- [ ] Test: Vendedor no puede ver movimientos (403)
  **🕒**: 10 min | **📋**: RF-014 | **🎯 Hecho cuando**: Test pasa
  **➡️**: Test vendedor no ajusta inventario pasa

### Tests Frontend

- [ ] Test: Navegación a /articulos
  **🕒**: 10 min | **📋**: RF-010 | **🎯 Hecho cuando**: Test pasa
  **➡️**: Tests de permisos pasan

- [ ] Test: Navegación a /articulos/crear
  **🕒**: 10 min | **📋**: RF-010 | **🎯 Hecho cuando**: Test pasa
  **➡️**: Test navegación articulos pasa

- [ ] Test: Crear artículo desde formulario
  **🕒**: 15 min | **📋**: RF-010 | **🎯 Hecho cuando**: Test pasa
  **➡️**: Test navegación crear pasa

- [ ] Test: Editar artículo desde formulario
  **🕒**: 15 min | **📋**: RF-010 | **🎯 Hecho cuando**: Test pasa
  **➡️**: Test crear articulo pasa

- [ ] Test: Eliminar artículo
  **🕒**: 10 min | **📋**: RF-010 | **🎯 Hecho cuando**: Test pasa
  **➡️**: Test editar articulo pasa

- [ ] Test: Ajustar inventario
  **🕒**: 15 min | **📋**: RF-012 | **🎯 Hecho cuando**: Test pasa
  **➡️**: Test eliminar articulo pasa

- [ ] Test: Ver alertas de stock
  **🕒**: 10 min | **📋**: RF-013 | **🎯 Hecho cuando**: Test pasa
  **➡️**: Test ajustar inventario pasa

- [ ] Test: Importar/exportar CSV
  **🕒**: 15 min | **📋**: RF-016 | **🎯 Hecho cuando**: Test pasa
  **➡️**: Test alertas stock pasa

### Ejecución Final

- [ ] Ejecutar `pytest -q` y confirmar que todos los tests pasan
  **🕒**: 10 min | **📋**: Todas | **🎯 Hecho cuando**: `pytest -q` devuelve `passed` sin errores
  **➡️**: Todos los tests implementados

- [ ] Ejecutar `flet test --app frontend` y confirmar que todos pasan
  **🕒**: 10 min | **📋**: RF-010 a RF-017 | **🎯 Hecho cuando**: `flet test` devuelve éxito
  **➡️**: pytest pasa

---

## 🎯 Resumen

| **Fase** | **Tareas** | **Tiempo Estimado** | **RF Cubiertas** |
|----------|------------|---------------------|------------------|
| Fase 1: Modelos BD | 8 | ~2 horas | RF-010, RF-011, RF-014, RF-015 |
| Fase 2: Servicios | 18 | ~3 horas | RF-010 a RF-017 |
| Fase 3: API Backend | 20 | ~2 horas | RF-010 a RF-017 |
| Fase 4: Frontend | 27 | ~3 horas | RF-010 a RF-017 |
| Fase 5: Tests | 35 | ~2 horas | RF-010 a RF-017 |
| **Total** | **108 tareas** | **~12 horas** | **100% RFs** |

---

## ✅ Checklist de Validación Final

### Backend
- [ ] Todos los modelos existen y funcionan
- [ ] Todos los servicios funcionan correctamente
- [ ] Todos los endpoints responden según especificación
- [ ] Cálculo de promedio ponderado es correcto
- [ ] Validación EAN-13 funciona
- [ ] Importación/exportación CSV funciona
- [ ] Alertas de stock mínimo funcionan
- [ ] Permisos por rol funcionan

### Frontend
- [ ] Todas las vistas existen y funcionan
- [ ] Navegación entre vistas funciona
- [ ] Formularios validan correctamente
- [ ] Ajuste de inventario funciona
- [ ] Alertas de stock funcionan
- [ ] Importación/exportación CSV funciona
- [ ] Generación de código de barras funciona

### Tests
- [ ] `pytest -q` pasa sin errores
- [ ] `flet test --app frontend` pasa sin errores
- [ ] Cobertura de tests es completa

### Integración
- [ ] Backend + Frontend funcionan juntos
- [ ] Todos los flujos de usuario funcionan
