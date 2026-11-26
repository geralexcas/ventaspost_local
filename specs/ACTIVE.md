# Spec Activa

**Spec actual**: **007 - Recibo de ventas, cobros y saldos de clientes**

**Nombre**: Recibo de ventas, cobros y saldos de clientes

**Descripción**: Emisión de recibos con artículos, IVA por artículo (19 % configurable, con exentos), cobro en efectivo, plástico o crédito, saldos pendientes y abonos por cliente. Descuento de stock vía inventario, seriales vendidos a `sold` y anulación por admin o vendedor.

**Estado**: 🟡 Activa (pendiente de implementación). Tareas T1–T41 pendientes.
**Versión**: 1.0

**Fecha de inicio**: 2026-11-25

**Responsable**: GeralexCas

**Dependencias**: Spec 002, 003 y 005 (completadas).

**Última spec cerrada**: **005 - Alta de artículo con compra y números de serie** (versión 1.0, completada 2026-11-25, 574 pruebas en verde).

**Anterior cerrada**: **006 - Datos fiscales y bancarios del proveedor** (versión 1.1, completada 2026-11-24, 463 pruebas en verde).

---

## Instrucciones

Antes de implementar cualquier código, leer:
1. [`docs/constitution.md`](../docs/constitution.md) - Reglas del proyecto
2. [`specs/005-compra-articulos-seriales/spec005.md`](./005-compra-articulos-seriales/spec005.md) - Requisitos funcionales
3. [`specs/005-compra-articulos-seriales/plan.md`](./005-compra-articulos-seriales/plan.md) - Plan de implementación
4. [`specs/005-compra-articulos-seriales/tasks.md`](./005-compra-articulos-seriales/tasks.md) - Tareas detalladas

---

## Verificación de Pre-requisitos

- [ ] He leído y entendido la constitución
- [ ] He leído y entendido la spec activa
- [ ] He revisado el plan de implementación
- [ ] Tengo todas las dependencias instaladas
- [ ] Mi entorno de desarrollo está configurado
- [x] Spec 004 (Utilidad admin) completada en Linux
- [x] Spec 006 completada (tabla `suppliers` lista para la FK `supplier_id`)

---

## Siguientes Pasos

1. Implementar la spec 007 por fases, empezando por la Fase 1 (migración 009 y modelos). Tests primero.
2. Pendiente transversal: T20 de la spec 004 (verificación manual en Windows).
3. Pendiente de UI: verificación visual de la sección de proveedores.

**Cola de specs**: 007 (activa).

> Notas para 005 (verificadas antes de activar):
> - `articles` aún no tiene `supplier_id` ni `serial_tracked`; la migración 008 los añade.
> - El modelo de proveedor se llama `Proveedor` (tabla `suppliers`), no `Supplier` como sugiere el plan. Se mantiene el nombre de clase existente.
> - La spec 002 se cerró con `pytest -q` en verde: 242 pruebas. Ver `specs/CHANGES-002.md`, versión 1.1.

---

## Historial

| Fecha | Evento | Responsable |
|-------|--------|-------------|
| 2026-11-10 | Spec 002 creada | GeralexCas |
| 2026-11-10 | Spec 001 completada | GeralexCas |
| 2026-11-10 | Spec 002 activada | GeralexCas |
| 2026-11-18 | Spec 002 completada (criterios marcados, UI verificada con pytest) | GeralexCas |
| 2026-11-20 | Spec 004 creada, spec 001 modificada (RF-001, RF-005, RF-009) | GeralexCas |
| 2026-11-20 | Spec 004 activada (plan y tasks listos) | GeralexCas |
| 2026-11-22 | Spec 004 completada en Linux (367 pruebas en verde; T20 Windows pendiente) | GeralexCas |
| 2026-11-22 | Spec 003 cerrada (versión 1.0, tareas completadas); cambios fiscales movidos a spec 006 | GeralexCas |
| 2026-11-22 | Spec 006 creada y activada (datos fiscales y bancarios del proveedor) | GeralexCas |
| 2026-11-22 | Spec 005 creada (pendiente, depende de 006) | GeralexCas |
| 2026-11-24 | Spec 006 completada (Fases 5 y 6; 463 pruebas en verde; respaldo previo a migrar conectado en arranque) | GeralexCas |
| 2026-11-24 | Spec 005 activada | GeralexCas |
| 2026-11-25 | Spec 007 creada y activada (recibo de ventas, cobros y saldos) | GeralexCas |
| 2026-11-25 | Spec 005 completada (T23 y T24; criterios marcados; 574 pruebas en verde) | GeralexCas |
