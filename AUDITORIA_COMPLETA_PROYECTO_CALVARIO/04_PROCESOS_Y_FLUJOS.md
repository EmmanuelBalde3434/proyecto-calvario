# 04 - Procesos y Flujos

## Flujo principal confirmado por codigo

VENTA -> PROGRAMACION REMOLQUE -> PROGRAMACION UNIDAD + OPERADOR -> VIAJE -> CHECKLIST -> VIGILANCIA -> MONITOREO -> LIQUIDACION -> CARTA PORTE -> FACTURA -> COBRANZA

## Automatizaciones confirmadas

1. Movimiento de Almacen actualiza disponibilidad del remolque (models.py - MovimientoAlmacenRemolque.save)
2. Programacion de Remolque desde Venta (views.py)
3. Programacion de Unidad desde Remolque (views.py)
4. Carta Porte y Factura desde Viaje (views.py)

## Huecos no encontrados

- Inventario de producto: No existe
- Reserva de producto: No existe
- Despacho fisico de cajas: No existe
- Cierre de inventario: No existe
- GPS real: No existe
