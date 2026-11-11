# Spec Activa

**Spec actual**: [002-gestion-articulos-inventario](./002-gestion-articulos-inventario/spec.md)

**Nombre**: Gestión de Artículos e Inventario

**Descripción**: Sistema de gestión de artículos con inventario en tiempo real, valoración a **promedio ponderado**, control de stock mínimo, alertas de productos por agotarse, soporte para **códigos de barras EAN-13** y exportación/importación CSV.

**Estado**: 🟡 En progreso
**Versión**: 1.0

**Fecha de inicio**: 2026-11-10

**Responsable**: GeralexCas

**Dependencias**: Spec 001 - Autenticación y Gestión de Usuarios (Completada)

---

## Instrucciones

Antes de implementar cualquier código, leer:
1. [`docs/constitution.md`](../docs/constitution.md) - Reglas del proyecto
2. [`specs/002-gestion-articulos-inventario/spec.md`](./002-gestion-articulos-inventario/spec.md) - Requisitos funcionales
3. [`specs/002-gestion-articulos-inventario/plan.md`](./002-gestion-articulos-inventario/plan.md) - Plan de implementación
4. [`specs/002-gestion-articulos-inventario/tasks.md`](./002-gestion-articulos-inventario/tasks.md) - Tareas detalladas

---

## Verificación de Pre-requisitos

- [ ] He leído y entendido la constitución
- [ ] He leído y entendido la spec activa
- [ ] He revisado el plan de implementación
- [ ] Tengo todas las dependencias instaladas
- [ ] Mi entorno de desarrollo está configurado
- [ ] Spec 001 (Autenticación) está completada y funcionando

---

## Siguientes Pasos

1. Completar todas las tareas en [`tasks.md`](./002-gestion-articulos-inventario/tasks.md)
2. Ejecutar `pytest -q` y confirmar que todos los tests pasan
3. Ejecutar `flet test --app frontend` y confirmar que todos los tests pasan
4. Actualizar este archivo a "Completado" cuando la spec esté lista

---

## Historial

| Fecha | Evento | Responsable |
|-------|--------|-------------|
| 2026-11-10 | Spec 002 creada | GeralexCas |
| 2026-11-10 | Spec 001 completada | GeralexCas |
| 2026-11-10 | Spec 002 activada | GeralexCas |
