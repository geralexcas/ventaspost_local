# 011 · Apertura, arqueo y cierre de caja
Versión 1.2 · 2026-12-21 · [Plan](plan.md) · [Tareas](tasks.md)

## Alcance y aceptación
- RF-100. Cada usuario autenticado puede abrir un único turno propio, con fondo en efectivo no negativo. Exigir apertura explícita incluso con fondo cero para vender, abonar o anular. El turno sobrevive al cierre de sesión.
- RF-101. Registrar en la misma transacción ventas por medio (efectivo, plástico, crédito), abonos por medio y anulaciones. Revertir cada medio original en el turno del operador que anula. Registrar una vez en efectivo la devolución de abonos de 007. El crédito representa ventas financiadas netas, no saldo pendiente. Los turnos cerrados quedan intactos.
- RF-102. Entrada, gasto o retiro manual de efectivo con importe positivo y motivo obligatorio. Importes finitos con hasta dos decimales. Conservar operador, fecha, origen y referencia.
- RF-103. Calcular efectivo esperado = fondo + ventas netas en efectivo + abonos en efectivo − devoluciones de abonos + entradas − retiros − gastos. Separar plástico y crédito. Exigir conteo confirmado y confirmar cierre con efectivo contado no negativo. Diferencia = contado − esperado. Rechazar cierre repetido o desactualizado. Ejemplo: fondo 100, cobro 50, gasto 10 y contado 135 producen esperado 140 y diferencia −5.
- RF-104. Caja en PySide6 para ambos roles, con detalle y consulta paginada de turnos. Vendedor consulta los propios y administrador consulta todos. Operaciones de escritura solo en turno propio.
- RF-105. Migración SQLite versionada y pruebas backend/UI. No reconstruir turnos previos a instalar 011. Quedan fuera múltiples gavetas por usuario y conciliación bancaria.

## Ampliación 1.1
- RF-106. Sin apertura explícita, bloquear operaciones monetarias con 409, incluso ventas a crédito. Permitir consultas. Mostrar estado en Ventas y fondo y nota al abrir.
- RF-107. Organizar Caja en Resumen, Movimientos, Arqueo y cierre e Historial. Mostrar indicadores, detalle y estado del turno. En turno abierto del vendedor ocultar el esperado y el importe de los movimientos de efectivo en la API de caja.
- RF-108. Categorías configurables para gastos, beneficiario y referencia de soporte. Distinguir retiros de gastos. Vendedor solicita retiro, admin aprueba o rechaza y solo al aprobar se contabiliza una vez. Bloquear conteo si hay retiros pendientes. Administrador puede registrar correcciones compensatorias en su propio turno con motivo y vínculo a un cierre previo.
- RF-109. Contar por denominaciones configurables. Proponer valores de pesos colombianos, sin imponer moneda. Calcular el total en el servidor. Confirmar una vez y congelar el turno antes de mostrar diferencia al vendedor. El conteo sobrevive al reinicio. El administrador puede consultar turnos y resolver solicitudes.
- RF-110. Toda diferencia exige explicación. Si supera la tolerancia configurada (inicialmente cero), el vendedor solicita autorización. El administrador puede aprobar el cierre o rechazar la justificación para que se complete sin cambiar el conteo. El administrador puede justificar y cerrar su propio turno.
- RF-111. Separar reserva para próximo turno y entrega al administrador, sin duplicar salidas. Proponer la reserva en la próxima apertura explícita. Registrar confirmación de recepción con fecha y usuario, sin modificar importes cerrados.
- RF-112. Historial paginado por intervalo de fechas locales y operador. Imprimir y exportar comprobante PDF con negocio, turno, vendedor, fechas, totales por medio, recibos, abonos, devoluciones, gastos, retiros, arqueo, entrega, observaciones y firmas. Mantener acceso a cierres 1.0.
- RF-113. Verificar migración, permisos, invariantes monetarias, concurrencia, interfaz y PDF. Sin cambios en los medios de pago ni nuevas dependencias.

## Operación diaria
1. El vendedor entra en Caja. Verificar el fondo sugerido contra el efectivo físico y pulsar **Abrir caja**. El fondo sugerido corresponde a la reserva del turno anterior del mismo usuario. Se puede cambiar antes de abrir.
2. En **Movimientos**, registrar entradas y gastos con motivo. Elegir la categoría del gasto. Para retirar dinero solicitar autorización y esperar a que el administrador lo apruebe en **Resumen** antes de sacar el efectivo. Usar **Actualizar** para consultar decisiones recientes.
3. En **Arqueo y cierre**, indicar cantidades de monedas y billetes. Revisar el total antes de confirmar. La confirmación bloquea las operaciones y registra el conteo definitivamente. El vendedor podrá ver la diferencia en ese momento.
4. Indicar la reserva y justificar las diferencias. Revisar el importe de entrega. Si requiere aprobación, el administrador debe consultar el turno y resolver la solicitud en su propio **Resumen**. Si la rechaza, el vendedor podrá modificar la justificación y la reserva. La entrega de efectivo se confirma por separado cuando se recibe.
5. En **Historial** seleccionar el cierre y pulsar **Detalle e impresión**. Los filtros de fecha usan el día local de cierre, incluidos ambos extremos. Los turnos anteriores a 1.1 conservan sus importes y muestran sin desglose si no registraron denominaciones.
6. Para corregir un cierre, el administrador abre su propio turno y registra un movimiento compensatorio positivo o negativo con motivo y número del turno cerrado. Los saldos históricos no se reescriben.

## Configuración y límites
La configuración de negocio, denominaciones, categorías y tolerancia se aplica a turnos nuevos. Separar los elementos con punto y coma y usar punto decimal para importes fraccionarios. Una tolerancia de cero exige revisión de toda diferencia de vendedor. Las entregas no descuentan dos veces del efectivo contado. Un retiro aprobado sí reduce el efectivo esperado.

El arqueo ciego restringe los campos de caja antes de confirmar el conteo. Se conserva el acceso a los recibos de venta individuales según 007. El operador que conozca todas las operaciones podría reconstruir el esperado por su cuenta. Los reportes son internos y no representan conciliación bancaria.

## Mantenimiento 1.2 · Estabilización y compatibilidad técnica
- RF-114. Conservar las respuestas HTTP 422 y modernizar las llamadas de SQLAlchemy y el ciclo de vida FastAPI. Mantener el respaldo, migraciones e inicialización al arrancar y el aislamiento en modo de pruebas.
- RF-115. Aislar por prueba la base SQLite del cliente FastAPI. Los commits y rollbacks del servicio deben respetar los registros previamente confirmados sin contaminar otras pruebas.
- RF-116. Emplear el transporte compatible de Starlette en pruebas sin cambiar el cliente HTTP de escritorio. Verificar toda la suite con pytest -q y pytest -q -W error sin silenciar advertencias.
