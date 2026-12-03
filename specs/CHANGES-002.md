# CHANGES-002: Gestión de Artículos e Inventario

## Descripción
Este documento registra los cambios y decisiones relacionados con la **Spec 002: Gestión de Artículos e Inventario**.

---

## Versiones

### Versión 1.0 (2026-11-10)
**Estado**: Creada
**Responsable**: GeralexCas

**Cambios:**
- Creación inicial de la spec
- Definición de requisitos funcionales (RF-010 a RF-017)
- Diseño de estructura de base de datos (articulos, movimientos_inventario)
- Definición de endpoints API
- Creación de plan de implementación
- Creación de tareas detalladas

**Archivos creados:**
- `specs/002-gestion-articulos-inventario/spec002.md`
- `specs/002-gestion-articulos-inventario/plan.md`
- `specs/002-gestion-articulos-inventario/tasks.md`

**Dependencias:**
- Spec 001: Autenticación y Gestión de Usuarios (Completada)

---

### Versión 1.1 (2026-11-18) — Nota explicativa
**Estado**: Completada
**Responsable**: GeralexCas

**Por qué hubo cambios después de cerrar la implementación:**
Antes de crear la spec 003 se revisó la estructura del proyecto. Se encontraron tres problemas: árboles de código duplicados (`models/` y `modelos/`, `schemas/` y `esquemas/`, `api/v1/endpoints/` y `rutas/`), nombres de archivo de spec inconsistentes y dependencia de un comando de UI que no existe en la versión de Flet instalada.

**Cambios aplicados:**

1. **Un solo árbol de código, en inglés.** Se eliminaron las carpetas duplicadas y se dejó la estructura en inglés: `models/`, `schemas/`, `routes/`, `services/`, `migrations/` y, en el frontend, `views/` y `services/`. Motivo: estándar del proyecto y evitar mezclar idiomas. La constitución (punto 6) y `AGENTS.md` se actualizaron para reflejarlo.

2. **Clases, rutas HTTP y tablas en inglés.**
   - Clases: `Articulo` → `Article`, `ServicioArticulos` → `ArticleService`, `VistaLogin` → `LoginView`, `APICliente` → `ApiClient`, entre otras.
   - Rutas: `/api/v1/articulos` → `/api/v1/articles`, `/api/v1/movimientos-inventario` → `/api/v1/inventory-movements`, `/api/v1/usuarios` → `/api/v1/users`, y sus segmentos.
   - Tablas: `articulos` → `articles`, `movimientos_inventario` → `inventory_movements`, `usuarios` → `users`, `tokens_sesion` → `session_tokens`.
   - Las tablas se renombran mediante las migraciones `002` y `003`. Ambas renombran solo si la tabla antigua existe y la nueva no, así que son seguras en bases con datos. `inicializar_bd` ahora aplica migraciones antes de `create_all`, para que no se creen tablas vacías junto a las antiguas.
   - La migración `001` cambió la referencia de `usuarios` a `users` en la clave foránea de movimientos. Es el único cambio sobre una migración ya escrita. Solo afecta a instalaciones nuevas; en bases existentes, la migración `003` actualiza la referencia.

3. **Nombres de archivo de spec.** Cada spec usa su número: `spec001.md` y `spec002.md`. Antes, 001 usaba `spec.md`. `docs/guia.md` lo documenta.

4. **Verificación de UI con pytest, no con `flet test`.** El comando `flet test --app frontend` no existe en `flet` 1.1.2. En esa versión, `flet test` pide una plataforma y ejecuta pruebas de integración de Flutter, que requieren el SDK de Flutter. La UI se verifica ahora con `pytest -q frontend/tests` (25 pruebas, con mocks). Detalle en la constitución, sección "Notas de enmienda".

5. **Cierre de la spec.** Con la verificación de UI resuelta, los criterios de aceptación de esta spec se marcaron como cumplidos. La base es la suite completa en verde (242 pruebas) y las tareas T1 a T24 marcadas. `ACTIVE.md` pasa a "Completado".

**Lo que NO cambió (intencionalmente):**
- Nombres de columnas (`nombre`, `costo`, `stock_minimo`, etc.), campos JSON de las respuestas (`articulos`, `total_articulos`, etc.), nombres de métodos y funciones (`crear_articulo`, `listar_articulos`, etc.) y parámetros de ruta (`usuario_id`). Siguen en español.
- Textos de la interfaz y mensajes de error.
- Nombres de archivo de test (`test_fase*`).
- Nombre de la migración `001_crear_articulos_y_movimientos`, porque se guarda como texto en la tabla `_migraciones`.

**Verificación:**
- `pytest -q`: 242 pruebas pasan (217 de backend y 25 de UI).
- Migración sobre base legada con datos: los registros se conservan y no hay claves foráneas rotas.
- Migración sobre base nueva seguida de `create_all`: no hay claves foráneas rotas.

---

### Versión 1.2 (2026-11-18) — Convención de nombres en inglés
**Estado**: Completada
**Responsable**: GeralexCas

**Cambios:**
- Columnas de `articles` e `inventory_movements` renombradas al inglés mediante la migración `004_rename_articles_columns_to_english`. SQLite actualiza automáticamente índices y claves foráneas. Probado sobre una base legada con datos.
- Parámetros de consulta `page` y `per_page` (antes `pagina` y `por_pagina`), y campos JSON en inglés. El mapeo completo está en `spec002.md`, sección "Convención de nombres".
- Nombres de clases, atributos y variables de la 002 en inglés.
- Excepción: los encabezados CSV siguen en español (constitución, punto 3).
- Los nombres de métodos y funciones de la 002 (`listar_articulos`, `crear_articulo`, etc.) siguen en español. Pendiente para una revisión posterior.
- El módulo de usuarios (spec 001) no cambió: sus campos siguen en español (`correo`, `activo`, `rol`). Pendiente.

**Verificación**: `pytest -q` pasa (242 pruebas).

---

### Versión 1.3 (2026-11-30) — Corrección de acceso al ajuste desde artículos
**Estado**: Implementada; pendiente de retest manual
**Responsable**: GeralexCas

**Motivo**: La acción «Ajustar» del listado se había cambiado de un botón a texto con evento `DataCell.on_tap`. Los registros compartidos mostraban las peticiones de carga inicial, pero ninguna petición de artículo o movimientos después de elegir la acción.

**Alcance**:
- Mostrar «Ajustar» como `FilledButton` de tamaño explícito en la celda de acciones, solo para admin.
- Navegar a `/inventario/{id}` desde el evento del propio botón.
- Añadir pruebas que comprueben el clic y el despacho de la ruta con el identificador correcto.

**Fuera de alcance**: cambios de API, backend, permisos y cálculo del promedio ponderado.

**Verificación**:
- `pytest -q frontend/tests/test_fase9_ui.py`: 19 pruebas pasan.
- `pytest -q`: 761 pruebas pasan tras sustituir el contenedor por un botón explícito.
- Pendiente: retest manual del clic en la aplicación ejecutándose con `start_all.sh`.

---

## Decisiones de Diseño

### 1. Uso de Decimal para valores monetarios y stock
**Decisión**: Todos los campos monetarios (`costo`, `precio`, `costo_unitario`) y de cantidad (`stock`, `stock_minimo`, `cantidad`) usan tipo `DECIMAL` en la base de datos y `Decimal` en Python.

**Razón**: 
- Evitar problemas de precisión con `float`
- Cumplir con la constitución (Punto 8: "Montos exactos")
- Stock puede requerir decimales (ej: 1.5 kg, 0.25 litros)

**Precisión:**
- Monetarios: 2 decimales (centavos)
- Stock: 3 decimales (para unidades fraccionarias)

---

### 2. Código de barras EAN-13
**Decisión**: 
- Campo `codigo_barras` es opcional y único
- Validación estricta usando algoritmo EAN-13
- Implementación de funciones de validación y generación

**Razón:**
- EAN-13 es el estándar para retail
- Permite identificación rápida con escáner
- La constitution (Punto 10) especifica EAN-13 como el formato

---

### 3. Valoración de Inventario (Promedio Ponderado)
**Decisión**: Implementar cálculo automático de costo promedio ponderado en cada ajuste de inventario.

**Fórmula:**
```
Nuevo costo promedio = (Costo actual × Stock actual + Costo nuevo × Cantidad nueva) / (Stock actual + Cantidad nueva)
```

**Razón:**
- Método estándar de contabilidad para inventarios
- Requerido por la constitution (Punto 11: "valoración del inventario sale de su costo (promedio ponderado)")
- Simple y preciso

---

### 4. Registro de Movimientos de Inventario
**Decisión**: Cada cambio de stock genera un registro en la tabla `movimientos_inventario`.

**Tipos de movimiento:**
- `entrada`: Incremento de stock (compras, ajustes positivos)
- `salida`: Decremento de stock (ventas, ajustes negativos)
- `ajuste`: Cambio manual de stock (puede ser positivo o negativo)

**Razón:**
- Auditabilidad completa del inventario
- Permite reconstruir el historial
- Requerido para reportes y análisis

---

### 5. Eliminación de Artículos
**Decisión**: Un artículo **no puede ser eliminado** si tiene movimientos de inventario registrados.

**Comportamiento:**
- Si tiene movimientos → Marcar como `activo = false` (oculto pero conservado)
- Si no tiene movimientos → Eliminar físicamente

**Razón:**
- Preservar el historial de movimientos
- Evitar problemas de referencialidad
- Permitir reactivación si es necesario

---

### 6. Restricción de códigos
**Decisión**: No permitir cambiar `codigo` o `codigo_barras` de un artículo existente.

**Razón:**
- Estos campos son referenciados en documentos (facturas, ventas)
- Cambiarlos rompería la integridad de los datos históricos
- Mejor práctica: crear nuevo artículo con nuevo código

---

### 7. Permisos por Rol
**Decisión:**
- **Admin**: CRUD completo + ajuste de inventario + ver movimientos de todos
- **Vendedor**: Solo lectura de artículos + ver movimientos propios (en futuro)

**Razón:**
- Separación de responsabilidades
- Prevenir cambios accidentales por usuarios sin permisos
- Cumplir con el modelo de roles definido en Spec 001

---

### 8. Importación/Exportación CSV
**Decisión:**
- Formato: UTF-8, separador `;`, con header
- Exportación: Todos los campos del artículo
- Importación: 
  - Si `id` existe → Actualiza
  - Si `id` no existe → Crea nuevo
  - Validaciones estrictas en ambos casos

**Razón:**
- Facilitar migración de datos
- Permitir backup/restore
- Formato estándar compatible con Excel

---

### 9. Alertas de Stock Mínimo
**Decisión:**
- Consultar artículos con `stock <= stock_minimo` y `activo = true`
- Mostrar alerta visual en el frontend (menú y vista de artículos)
- Colors: Rojo para stock = 0, Amarillo para stock < mínimo

**Razón:**
- Ayudar al usuario a identificar productos que necesitan reposición
- Prevenir ventas de productos agotados
- Requerido por el AGENTS.md

---

## Cambios Pendientes

| Ítem | Descripción | Prioridad | Estado |
|------|-------------|-----------|--------|
| - | Implementación de backend | Alta | Completada |
| - | Implementación de frontend | Alta | Completada |
| - | Tests unitarios | Media | Completada |
| - | Tests de integración | Media | Completada |

---

## Notitas Técnicas

### Algoritmo EAN-13
```python
def validar_ean13(codigo: str) -> bool:
    """Valida código EAN-13 (13 dígitos con dígito verificador)"""
    if len(codigo) != 13 or not codigo.isdigit():
        return False
    
    # Calcular dígito verificador
    suma = 0
    for i, digito in enumerate(codigo[:12]):
        multiplicador = 3 if (i + 1) % 2 == 0 else 1
        suma += int(digito) * multiplicador
    
    verificador = (10 - (suma % 10)) % 10
    return verificador == int(codigo[12])

def generar_verificador_ean13(prefix: str) -> str:
    """Genera código EAN-13 completo a partir de prefix de 12 dígitos"""
    if len(prefix) != 12 or not prefix.isdigit():
        raise ValueError("Prefix debe ser 12 dígitos")
    
    suma = 0
    for i, digito in enumerate(prefix):
        multiplicador = 3 if (i + 1) % 2 == 0 else 1
        suma += int(digito) * multiplicador
    
    verificador = (10 - (suma % 10)) % 10
    return prefix + str(verificador)
```

### Cálculo de Promedio Ponderado
```python
from decimal import Decimal, getcontext

def calcular_promedio_ponderado(
    stock_actual: Decimal,
    costo_actual: Decimal,
    cantidad_nueva: Decimal,
    costo_nuevo: Decimal
) -> Decimal:
    """Calcula nuevo costo promedio ponderado"""
    total_anterior = stock_actual * costo_actual
    total_nuevo = cantidad_nueva * costo_nuevo
    total_final = total_anterior + total_nuevo
    stock_final = stock_actual + cantidad_nueva
    return total_final / stock_final
```

---

## Referencias

- [Spec 001: Autenticación y Gestión de Usuarios](../001-autenticacion-usuarios/spec001.md)
- [Constitución del Proyecto](../docs/constitution.md)
- [AGENTS.md - Descripción General](../AGENTS.md)
- [Algoritmo EAN-13](https://es.wikipedia.org/wiki/EAN-13)
