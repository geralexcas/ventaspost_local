# Plan 010
1. Reproducir los cuatro casos con SQLite aislado y comprobar el contrato de compras en Qt.
2. Normalizar la comparación y actualización SQL de stock, incluidas anulaciones. Mantener la condición de disponibilidad en el UPDATE.
3. Validar seriales por recibo y reservarlos con escritura condicional dentro de la transacción. Reutilizar el alta de seriales de 005 en ajustes.
4. Extender el contrato HTTP con serials opcional y conectar la vista PySide6. Mantener las validaciones en servicios.
5. Distribuir el residuo en orden inverso con Decimal. Verificar la suite completa. Sin dependencias ni migraciones nuevas.

## Verificación

- [Pruebas de servicios y API](../../backend/tests/test_inventory_sales_integrity.py). Incluyen venta fraccionada, rechazo de sobreventa, serial repetido, pérdida simulada de disponibilidad, recepción con promedio ponderado, conflictos y límites de descuento.
- [Pruebas de Compras](../../frontend/tests/test_purchases_ocr_flow.py). Comprobar la visibilidad del campo y la conservación de los seriales tras un error.
- Comprobación adicional en memoria. Para cuatro líneas de 0 a 5 centavos cada una, alternando gravadas y exentas, se recorrieron todos los descuentos enteros en centavos desde cero hasta el subtotal. Las 14.256 combinaciones conservaron la suma exacta sin salir de los límites de cada línea.
- Para verificar manualmente en escritorio, ingresar dos unidades rastreables en Compras con un serial por línea, comprobar el nuevo stock, vender ambas con seriales diferentes y anular el recibo. Revisar la disponibilidad de ambas unidades.
