# 03 - Mapa de Relaciones

## Relaciones clave confirmadas

- Venta -> ProgramacionRemolque
- ProgramacionRemolque -> ProgramacionUnidad
- ProgramacionUnidad -> Viaje
- Viaje -> Venta (nullable)
- MovimientoAlmacenRemolque -> Remolque (actualiza disponibilidad)
- LiquidacionViaje -> Operador
- CartaPorte generada desde Viaje
- Factura generada desde Viaje / CartaPorte
