# Plan 011
1. Añadir cash_shifts y cash_entries con importes en centavos, un índice único parcial por usuario y enlaces a los documentos. Mantener cash_movements de 007 como registro legado de devoluciones, sin sumarlo dos veces.
2. Integrar el servicio de caja en las transacciones de venta, abono y anulación. Serializar las escrituras mediante SQLite y controlar la versión observada al cerrar.
3. Exponer consultas y comandos bajo /api/v1/cash. Calcular importes con Decimal en el backend. Usar la sesión para identificar al operador.
4. Conectar Caja al menú y al cliente HTTP en segundo plano. Verificar migración, permisos, arqueo, anulaciones entre turnos y navegación.

## Versión 1.1
Migración 012 aditiva. Persistir estado, configuración del turno y solicitudes con decisiones auditadas. Capturar configuración al abrir. Actualización condicional por versión y fase antes de modificar caja. Los movimientos comerciales conservan su transacción. Pruebas existentes de ventas abren explícitamente un turno en la preparación. Generar PDF con Qt PrintSupport desde el detalle autorizado.

## Verificación de 1.1
- Migrar una copia de una base con turnos 1.0 y volver a consultar e imprimir el cierre previo. Comparar el efectivo y la diferencia con la versión original.
- Simular fondo de 100.000, gasto de 5.000 y retiro aprobado de 10.000. Contar 85.000 con cuatro billetes de 50.000, 20.000, 10.000 y 5.000. Reservar 35.000 y confirmar entrega de 50.000.
- Probar diferencias, rechazo de justificación y reenvío, permisos, bloqueo de operaciones tras confirmar y prevención de duplicados con sesiones SQLite concurrentes.
- En Qt comprobar disponibilidad de botones según el estado y el cálculo de subtotales. Verificar contenido del PDF y comprobar la impresión física en el equipo destino.
- Al actualizar, cerrar versiones anteriores del servidor y de la interfaz que apunten al mismo archivo de datos antes de iniciar la aplicación actualizada. El arranque aplica la migración 012 con respaldo previo.

## Mantenimiento 1.2
Usar lifespan, la constante de estado 422 vigente y SQLAlchemy ORM 2. Cada prueba comparte su propia conexión SQLite entre sus solicitudes y la sesión de preparación. Comprobar el arranque con y sin TESTING y el rollback tras un commit. Usar httpx2 en TestClient y conservar httpx en PySide6.
