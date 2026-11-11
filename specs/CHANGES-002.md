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
- `specs/002-gestion-articulos-inventario/spec.md`
- `specs/002-gestion-articulos-inventario/plan.md`
- `specs/002-gestion-articulos-inventario/tasks.md`

**Dependencias:**
- Spec 001: Autenticación y Gestión de Usuarios (Completada)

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
| - | Implementación de backend | Alta | Pendiente |
| - | Implementación de frontend | Alta | Pendiente |
| - | Tests unitarios | Media | Pendiente |
| - | Tests de integración | Media | Pendiente |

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

- [Spec 001: Autenticación y Gestión de Usuarios](../001-autenticacion-usuarios/spec.md)
- [Constitución del Proyecto](../docs/constitution.md)
- [AGENTS.md - Descripción General](../AGENTS.md)
- [Algoritmo EAN-13](https://es.wikipedia.org/wiki/EAN-13)
