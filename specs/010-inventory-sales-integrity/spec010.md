# 010 · Integridad de inventario y ventas

Versión 1.0 · 2026-12-21 · [Plan](plan.md) · [Tareas](tasks.md)

## Alcance
Corregir cuatro errores reproducidos en SQLite. Complementa 002, 005, 007 y 009. Se mantienen permisos, promedio ponderado, cálculo único de IVA sobre la base gravada y compatibilidad de los artículos comunes. Quedan fuera el saneamiento de datos históricos, la caja y el rediseño de compras.

## Requisitos y aceptación
- RF-096. Las salidas y reposiciones operan a tres decimales con control atómico de existencias. Desde 0,300 se venden 0,100 y 0,200, queda cero y otra salida de 0,001 devuelve 409. Rechazar cantidades con precisión superior a milésimas (422).
- RF-097. Cada serial disponible se consume una sola vez por recibo. Repetirlo entre líneas devuelve 422 sin movimientos ni cobros. Si pierde disponibilidad al confirmar, devolver 409 y revertir la venta.
- RF-098. Para artículos rastreables el ajuste exige cantidad entera y un serial distinto por unidad. Validar según 005, rechazar datos inválidos con 422 y conflictos de disponibilidad con 409. Registrar seriales, movimiento y costo juntos. Exponer serial_tracked en artículos. Compras permite pegar un serial por línea y conserva los datos ante errores.
- RF-099. Las partes del descuento suman el descuento en centavos y se mantienen entre cero y el bruto de cada línea. Conservar la regla de 007 de asignar el residuo a la última línea y extenderla hacia atrás solo si se exceden los límites. Cuatro líneas de 1,00 con descuento 0,02 deben quedar en 0,01 / 0,01 / 0,00 / 0,00.
