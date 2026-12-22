# Spec Activa

**Spec actual**: 011 - Apertura, arqueo y cierre de caja

**Descripción**: Turnos por usuario, movimientos de efectivo, conciliación e historial.

**Estado**: Completada en Linux (2026-12-21). 850 pruebas aprobadas sin advertencias.
**Versión**: 1.2
**Fecha de inicio**: 2026-12-21
**Responsable**: GeralexCas
**Dependencias**: 001, 007, 009 y 010.

**Última spec cerrada**: **011 - Apertura, arqueo y cierre de caja** (versión 1.2, 2026-12-21).

**Anterior cerrada**: **010 - Integridad de inventario y ventas** (versión 1.0, 2026-12-21).

**Histórico**: **009 - Migración del frontend a PySide6** (versión 1.1, completada 2026-12-03, 821 pruebas en verde).

**Histórico**: **007 - Recibo de ventas, cobros y saldos de clientes** (versión 1.2, completada 2026-11-28, 751 pruebas en verde).

---

## Instrucciones

Antes de implementar cualquier código, leer:
1. [`docs/constitution.md`](../docs/constitution.md) - Reglas del proyecto
2. [`specs/011-cash-shifts/spec011.md`](./011-cash-shifts/spec011.md) - Requisitos funcionales
3. [`specs/011-cash-shifts/plan.md`](./011-cash-shifts/plan.md) - Plan de implementación
4. [`specs/011-cash-shifts/tasks.md`](./011-cash-shifts/tasks.md) - Tareas detalladas

---

## Verificación de Pre-requisitos

- [ ] He leído y entendido la constitución
- [ ] He leído y entendido la spec activa
- [ ] He revisado el plan de implementación
- [ ] Tengo todas las dependencias instaladas
- [ ] Mi entorno de desarrollo está configurado
- [x] Spec 004 (Utilidad admin) completada en Linux
- [x] Spec 006 completada (tabla `suppliers` lista para la FK `supplier_id`)
- [x] Spec 009 completada (frontend PySide6; 821 pruebas en verde)

---

## Siguientes Pasos

1. Implementar endpoints de compras y OCR/Ollama en el backend.
2. Definir el empaquetado del instalador Windows para PySide6.
3. Pendiente transversal: T20 de la spec 004 (verificación manual en Windows).

**Cola de specs**: ninguna pendiente en esta cola.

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
| 2026-11-28 | Spec 007 completada (T1–T51; 22 criterios verificados; 751 pruebas en verde) | GeralexCas |
| 2026-12-02 | Spec 009 creada y activada (migración del frontend a PySide6) | GeralexCas |
| 2026-12-03 | Spec 009 completada (16 tareas; 18 criterios; 44 pruebas de UI nuevas; 821 pruebas en verde) | GeralexCas |
| 2026-12-03 | Spec 009 revisada por QA y actualizada a 1.1 (24 criterios; aclaraciones y limitaciones; sin cambios de código) | GeralexCas |
| 2026-12-21 | Spec 010 creada y activada | GeralexCas |
| 2026-12-21 | Spec 010 completada en Linux. 838 pruebas aprobadas | GeralexCas |
| 2026-12-21 | Spec 011 creada y activada | GeralexCas |
| 2026-12-21 | Spec 011 completada en Linux. 844 pruebas aprobadas | GeralexCas |
| 2026-12-21 | Spec 011 reabierta para versión 1.1 | GeralexCas |
| 2026-12-21 | Spec 011 versión 1.1 completada en Linux. 847 pruebas aprobadas | GeralexCas |
| 2026-12-21 | Spec 011 versión 1.2 activada para compatibilidad técnica | GeralexCas |
| 2026-12-21 | Spec 011 versión 1.2 completada en Linux. 850 pruebas aprobadas sin advertencias | GeralexCas |
