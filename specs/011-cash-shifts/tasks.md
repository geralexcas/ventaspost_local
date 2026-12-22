# Tareas 011
- [x] Persistencia y apertura por usuario.
- [x] Ventas, abonos, anulaciones y movimientos manuales.
- [x] Arqueo, cierre, historial y permisos.
- [x] Vista PySide6 y navegación.
- [x] Pruebas de regresión y suite completa.

Verificación en Linux con pytest -q y Qt offscreen. 844 pruebas aprobadas, 73 advertencias, 0 fallos. Falta validación manual en Windows.

## Versión 1.1
- [x] Apertura obligatoria y estado en Ventas.
- [x] Resumen y navegación.
- [x] Gastos, retiros y correcciones.
- [x] Conteo ciego por denominación.
- [x] Diferencias y autorizaciones.
- [x] Entrega y confirmación.
- [x] Filtros, impresión y PDF.
- [x] Pruebas integrales.

Verificación 1.1 en Linux. 847 pruebas aprobadas, 72 advertencias y 0 fallos. Se verificaron dos comprobantes PDF, la actualización desde 1.0 y la competencia entre sesiones por aprobar, contar y cerrar. Pendientes de validación manual la impresión física y la ejecución en Windows.

## Mantenimiento 1.2
- [x] Actualizar FastAPI y SQLAlchemy sin cambiar los contratos HTTP.
- [x] Aislar transacciones y actualizar el cliente de pruebas.
- [x] Comprobar la suite con advertencias como errores y en ejecución normal.

Verificación 1.2 en Linux. Tanto `pytest -q` como `pytest -q -W error` completaron 850 pruebas sin fallos ni advertencias. Se verificaron dos arranques seguidos en SQLite temporal, con 12 migraciones y dos roles sin duplicados. Se corrigió también el cierre explícito de la conexión SQLite de la prueba de migración de caja.
