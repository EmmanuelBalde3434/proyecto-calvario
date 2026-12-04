# Auditoría comparativa — Huevo El Calvario

Documento único. Los dos repositorios se revisaron en solo lectura.



---

# Resumen ejecutivo

Fecha de auditoría: 2026-12-04.
Tipo: solo lectura. No se modificó ningún repositorio, no se instalaron dependencias y no se ejecutaron migraciones.

## Versiones revisadas

| Proyecto | Rama | Commit | Fecha del commit | Mensaje |
|---|---|---|---|---|
| proyecto-calvario | main | `bd98b7f3a63056e66049e95191713307217b6781` | 2026-12-02 10:56 -0600 | Agrega WhatsApp e integraciones |
| erp-el-calvario | main | `7b4c82c8d155273ba16ba76040bf1223a4786670` | 2026-12-04 18:00 UTC | Show status colors and full notes in Excel exports |

Ambos remotos respondieron. HEAD de proyecto-calvario es `refs/heads/main`. erp-el-calvario no tiene submódulos. proyecto-calvario no declara submódulos; sí trae `.venv`, varias SQLite y la carpeta previa `AUDITORIA_COMPLETA_PROYECTO_CALVARIO`, que se trató como documentación antigua y no como evidencia de código.

## Qué es cada sistema

El original es un Django operativo: 76 clases en `core/models.py`, 206 rutas en `core/urls.py`, lógica en `core/views.py` (8107 líneas) y automatizaciones dentro de `Model.save` (ocupación de unidad, operador y remolque). Persiste en SQLite. El operador tiene portal web propio.

El nuevo es un frontend Vite + React + TypeScript. El estado vive en Zustand y LocalStorage (`src/services/store.ts`, `src/services/commerce-store.ts`). No hay API, base ni autenticación de servidor. La app `operator-mobile` es Expo y guarda GPS en una cola local. Su propio README dice que Monitoreo de otra computadora no recibe esas coordenadas.

## Conclusión

El nuevo ERP ya recorre el flujo comercial y de inventario que el original no tenía como producto: venta con partidas, reserva, preparación, despacho, devolución, merma y cierre. También mejora navegación, áreas, tablas y Excel de salida.

No sustituye todavía al original en cuatro frentes que sí operan ahí:

1. El viaje histórico no hereda cajas, piezas, peso, prioridad, segundo remolque, remisión, pedido, guía ni vales. En el original `HistoricoViaje` es un proxy de `ProgramacionUnidad`, así que esa información no se pierde al pasar de pantalla.
2. Nómina semanal, ECM, rendimiento de combustible, gestoría, pronósticos, nivel de servicio y disponibilidad global existen como módulos en el original y en el nuevo están ausentes o reducidos a captura simple.
3. Portal del operador, aviso con código, WhatsApp, GPS compartido y timbrado son procesos de servidor en el original. En el nuevo son pantallas o contratos documentados.
4. Todo el nuevo ERP es de un solo navegador. Dos usuarios no comparten registros. Borrar el almacenamiento local borra la operación.

No conviene rehacer el frontend. Conviene conservar sus módulos nuevos de inventario y cerrar la pérdida de campos del viaje antes de abrir el backend.

## Calificación global

| Sistema | Cobertura del proceso diario | Listo para producción | Nota |
|---|---|---|---|
| Original | Alta en logística, baja en inventario de producto | Sí como sistema interno, con riesgos de seguridad | 4/5 funcional, 2/5 técnico |
| Nuevo | Alta en recorrido visual y en inventario; incompleta en viaje, nómina, GPS y fiscal | No | 3/5 funcional, 3/5 de experiencia, 2/5 de madurez |


---

# Arquitectura comparada

## Original — proyecto-calvario @ `bd98b7f3a63056e66049e95191713307217b6781`

- Django, app única `core`. Entrada `manage.py`. Settings en `config/`.
- Persistencia: `db.sqlite3` y copias `db_backup*.sqlite3` en la raíz del repositorio.
- Modelos, vistas, formularios, admin y templates en el mismo paquete. No hay `signals.py`. Las reglas de negocio están en métodos de modelo, sobre todo `ProgramacionUnidad.save`, que llama `ocupar_recursos` y `liberar_recursos` (`core/models.py` alrededor de las líneas 2109-2144).
- Auth de Django: `login/` y `logout/` en `core/urls.py`. Grupos creados por comandos `core/management/commands/crear_grupos.py` y `configurar_grupos_erp.py`.
- Excel con `openpyxl`, importado en `core/views.py` líneas 22-23.
- Portal operador bajo el prefijo `operador/` (viajes, recolecta, Huamantla, checklist, bitácora, gasto, ubicación).
- No se encontró cliente HTTP de OpenAI ni WebSocket en `core/*.py`. La IA y WhatsApp son modelos, vistas y un webhook que registran mensajes.

## Nuevo — erp-el-calvario @ `7b4c82c8d155273ba16ba76040bf1223a4786670`

- React, Vite, TypeScript, Tailwind, TanStack Router, Zustand, React Hook Form, Zod, TanStack Table, Recharts, ExcelJS, Leaflet.
- Rutas de archivo en `src/routes`. Layout de trabajo en `src/routes/_app.tsx`.
- Datos de demostración en `src/services/mock`. Mutaciones en `src/services/store.ts` y `src/services/commerce-store.ts`.
- Sesión simulada en LocalStorage. Permisos de módulo en el cliente.
- `operator-mobile/` es otra app. No comparte proceso con el dev server del ERP.
- `server/` del scaffold no es el backend de negocio. No hay modelos Django ni Prisma de la operación.

## Diferencia de arquitectura

| Tema | Original | Nuevo |
|---|---|---|
| Fuente de verdad | SQLite | LocalStorage del navegador |
| Usuarios simultáneos | Sí | No |
| Reglas al guardar | En el modelo | En funciones del store, solo si la pantalla las llama |
| Operador | Portal web autenticado | App Expo desconectada |
| Fiscal | Campos, archivos y acciones de timbrar | Estados de demostración, sin PAC |
| Despliegue | `runserver` / Django | Vite. El working tree además tiene salida `.vercel/output` no commiteada; no se usó como fuente funcional |

El nuevo está bien separado para conectar una API después: los identificadores (`saleId`, `slotId`, `unitPlanId`, `tripId`) ya viajan entre módulos. Esa preparación no reemplaza la persistencia.


---

# Catálogo de módulos

Evidencia original: nombres de ruta en `core/urls.py` (206 `path`) y clases de `core/models.py` (76).
Evidencia nueva: `createFileRoute` en `src/routes` y páginas bajo `src/modules`.

## Operación

| Módulo | Original | Nuevo | Estado |
|---|---|---|---|
| Programación recolecta | `programacion-recolecta/` + `ProgramacionRecolecta` | `/programacion/recolecta` | PARCIAL |
| Programación Huamantla | `programacion-huamantla/` | `/programacion/huamantla` | PARCIAL |
| Almacenes de remolque | `almacenes/<area>/` + `MovimientoAlmacenRemolque` | `/almacenes` | MEJORADO en presentación, SIMPLIFICADO en historial de asignación |
| Venta | `ventas/` modelo de una línea | `/ventas` con `Sale.items` | MEJORADO |
| Programación remolques | `programacion-remolques/` | `/programacion/remolques` `TrailerSlot` | PARCIAL |
| Programación unidades | `programacion-unidades-operadores/` | `/programacion/unidades` `UnitPlan` | PARCIAL |
| Histórico | proxy `HistoricoViaje` | `/viajes` `Trip` | SIMPLIFICADO |
| Gastos y liquidaciones | `gastos-liquidaciones/` | `/gastos` y `/liquidaciones` | PARCIAL |
| Monitoreo | `monitoreo/` + mapa operadores | `/monitoreo` Leaflet | PREPARADO / MOCK |
| Carta porte | `carta-porte/` con generar, pdf, xml, cancelar | `/carta-porte` | MOCK |
| Facturación | `facturacion/` con timbrar | `/facturacion` | MOCK |
| Vigilancia | salida y regreso por tipo de programación | `/vigilancia` | PARCIAL |
| Rendimiento | `rendimiento/` ligado a diesel y ECM | cálculo simple en `/diesel` | SIMPLIFICADO |
| ECM | `ecm/` importar y exportar | no hay modelo `RegistroECM` | AUSENTE |
| Nóminas | `nominas/` semana y viajes 1-10 | pestaña en gastos | SIMPLIFICADO |
| Inteligencia artificial | `inteligencia-artificial/` y modelos IA | configuración y textos de demostración | MOCK |
| Disponibilidad | `disponibilidad/` remolques, unidades, dollys, operadores | filtros en cada catálogo | SIMPLIFICADO |
| Portal operador | `operador/*` | `operator-mobile` solo GPS local | AUSENTE como portal |

## Catálogos y administración

| Módulo | Original | Nuevo | Estado |
|---|---|---|---|
| Parámetros de empresa | `Empresa` fiscal y timbrado | compañía en datos mock | SIMPLIFICADO |
| Países y estados | `PaisERP`, `EstadoERP` | catálogo corto | SIMPLIFICADO |
| Cuentas y plantillas de correo | modelos con password | `MailSetting`, `DocTemplate` | MOCK |
| Memos | `MemoERP` y atención | no hay flujo de memo | AUSENTE |
| Usuarios y permisos | Django auth + grupos | `/app/configuracion/usuarios` local | MOCK |
| Tipos de cambio | `TipoCambioDiario` | no encontrado como captura diaria | AUSENTE |
| Remolques, operadores, unidades, dollys | catálogos con importar/exportar | catálogos; dolly es tipo de remolque, no entidad | PARCIAL |
| Destinos | km, costo, horarios, coordenadas | ficha comercial | SIMPLIFICADO |
| Nivel de servicio | ruta propia | no hay módulo | AUSENTE |
| Pronósticos | `PronosticoUnidad` | opción de catálogo, sin proceso | AUSENTE |
| Estación diesel | `CargaDiesel` | `/diesel` | PARCIAL |
| Incidentes | `incidentes/` | `Incident` en dominio, sin módulo de flota equivalente verificado | PARCIAL |
| Gestoría | `gestoria/` | opción de catálogo | AUSENTE |

## Módulos que solo tiene el nuevo

Inventario de producto: existencias, lotes, movimientos, entradas, preparación, despachos, devoluciones, mermas, empaques, cierre. Compras. Secciones de granja. Cargas por remolque. Actividades de operador. Bitácora de viaje como pantalla. Checklist con firma. Áreas de trabajo y portada. Reportes. Integraciones como pantalla.

Esos módulos son NUEVO respecto del original y, salvo el recorrido interno del store, son MOCK.


---

# Comparación funcional

Escala: CONSERVADO, MEJORADO, PARCIAL, SIMPLIFICADO, AUSENTE, NUEVO, PREPARADO, MOCK.
Puntaje 1-5: 1 no sirve para operar, 5 cubre el proceso con reglas y persistencia real.

## Ventas — 4/5 de pantalla, 2/5 de producción

- Original: `Venta` es una fila (`fecha`, `prioridad`, `destino`, `cliente` texto, `numero_cajas`, `piezas`, `peso`, `tipo_producto`, `descripcion_producto`, `comentarios`). Acciones `ventas_nueva`, `ventas_importar`, `ventas_exportar`, `ventas_detalle`, `ventas_editar`.
- Nuevo: `Sale` + `SaleItem` (`src/types/domain.ts`). Cliente y destino son ids. Hay precio, descuento, estado, reserva y backorder. Importación y exportación en `src/modules/sales/pages.tsx`. `programTrailerFromSale` crea el slot.
- Perdido respecto del original: el cliente ya no es texto libre (mejora) pero no se copian cajas/piezas/peso al viaje. El tipo de producto del encabezado pasó a partidas.
- Mejora: varias partidas, política de reserva, estados.

## Programación de remolques — 3/5

- Original: `ProgramacionRemolque` cuelga de una venta. Campos `remolque`, `remolque_1`, `remolque_2`, remisión, guía, pedido, vale de salida, `observaciones_almacen`. Ruta `programacion_remolques_desde_venta`.
- Nuevo: `TrailerSlot` guarda `saleId`, `trailerId`, `trailer2Id`, remisión, pedido, guía, vale y notas. La pantalla de programación llama `programTrailerFromSale` con esos extras (`src/modules/scheduling/special-pages.tsx`).
- Hueco: no se comprobó un tablero de ventas pendientes equivalente al listado original fuera del filtro de la propia pantalla. Importar Excel de esta programación no está conectado (`exportOnly`).

## Programación de unidad y operador — 3/5

- Original: `ProgramacionUnidad` exige coherencia de permiso full y torton (`clean`, líneas 2100-2107). Al guardar ocupa o libera recursos. Aviso `AvisoViajeOperador` con código, WhatsApp, SMS, aceptación y rechazo. Acción `programacion_unidades_aplicar_ia`.
- Nuevo: `UnitPlan` tiene unidad, operador, dolly, tipo de viaje, vale de cena, aviso, respuesta, método, código, vigilancia y un texto `whatsapp`. `programUnitFromSlot` valida disponibilidad básica en `commerce-store.ts` (unidad en taller, operador de baja, choque de horario).
- Perdido: código real, envío, ocupación automática de toda la flota al estilo `ocupar_recursos`, recomendación de IA. El texto de WhatsApp no abre un canal.

## Viajes e histórico — 2/5

- Original: `HistoricoViaje` es proxy de `ProgramacionUnidad` (`core/models.py` 2781). La pantalla junta venta, remolques, documentos y liquidación porque viven en las relaciones. Exporta.
- Nuevo: `Trip` tiene folio, cliente, origen, destino texto, un remolque, carga texto, km, estado, `saleId`, `slotId`, `unitPlanId`. La tabla (`src/modules/trips/pages.tsx` líneas 118-131) no muestra prioridad, cajas, piezas, peso, tipo de producto, segundo remolque, remisión, pedido, guía ni vale.
- Esos datos siguen en `Sale` y `TrailerSlot`, pero el histórico no los proyecta. Eso es pérdida de información en la pantalla que la operación usa para cerrar el viaje.

## Almacenes de patio — 3/5

- Original: `MovimientoAlmacenRemolque` guarda área, estatus, supervisor, usuario, fecha de asignación, hora estimada y observaciones. Rutas por área.
- Nuevo: el remolque tiene `locationId`, `yardStatus`, `color`, `eta`, `responsible`. `Movement` guarda from, to, fecha, responsable y nota. La tabla de almacén pinta estatus con badge y color con un círculo (`src/modules/warehouses/warehouses-page.tsx`).
- Perdido: supervisor distinto del último usuario, fecha de asignación separada de la última actualización. El color del Excel se corrigió en el commit `7b4c82c` para escribir Verde/Amarillo/Rojo/Gris.

## Recolecta y Huamantla — 3/5

- Original: modelos propios, exportar, importar asignaciones de recolecta, tomar remolque, vigilancia y checklist por cada una, aviso al operador.
- Nuevo: `PickupOp` y `HuamantlaOp` con sección, carga de granja, tolvas, dolly y notas. Faltan tomar remolque como acción de patio, importar asignaciones y el portal del operador para aceptarlas.

## Liquidaciones — 3/5

- Original: `LiquidacionViaje` calcula saldo, color, cerrado económico, saldar, cerrar y reabrir. Gastos con archivo comprobante. También existe `LiquidacionOperador` con adeudo.
- Nuevo: `Settlement` con anticipo, casetas, combustible, viáticos, bonos, descuentos y notas. No se encontró archivo de comprobante ni semáforo de adeudo del operador como entidad separada.

## Vigilancia y checklist — 3/5

- Original: `RegistroVigilancia` confirma unidad, dos remolques, dolly, operador, destino, llanta, checklist mecánico, devolución y producto de regreso. Puede autorizar salida documental.
- Nuevo: `GateLog` y checklist con firma. No se verificó la matriz completa de confirmaciones ni la autorización documental que desbloquea la salida.

## Facturación, carta porte y cobranza — 2/5 operativo, 4/5 de maqueta

- Original: cliente fiscal largo, sellos, folios, conceptos, UUID, XML, PDF, error de timbrado, pagos, notas de crédito, contra-recibos y envío de estado de cuenta. Acciones `facturacion_timbrar` y `carta_porte_generar`.
- Nuevo: mismos nombres de pantalla y estados. Los textos de la propia UI dicen que no es timbre del SAT. No hay PAC.

## Diesel, ECM, rendimiento, nómina — 2/5

- Original: carga con golpes, documentos del operador, ECM (RPM, frenadas, exceso de velocidad) y rendimiento que produce descuento o premio de nómina. Nómina semanal con diez viajes.
- Nuevo: cargas y un rendimiento entre odómetros en `/diesel`. Nómina es una pestaña, no el formato semanal. ECM ausente.

## Inventario de producto — 4/5 dentro del mock, NUEVO

`confirmSale`, reservas, preparación, despacho contra lote y cierre están implementados en `commerce-store.ts`. El original no tiene este circuito. Sigue siendo un navegador.

## Acceso — 3/5 de experiencia, 1/5 de seguridad

Portada, huevo, login, áreas y usuarios de demostración funcionan en cliente. Un usuario que conozca la ruta no está detenido por un servidor.


---

# Diccionario de datos comparado

Fuente original: campos asignados en `core/models.py`.
Fuente nueva: interfaces de `src/types/domain.ts`.
No se asumió equivalencia solo por nombre parecido.

## Venta

| Campo original | Campo nuevo | Estado |
|---|---|---|
| fecha | Sale.date | CONSERVADO |
| prioridad | Sale.priority opcional | CONSERVADO, ahora opcional |
| destino FK | Sale.destinationId | CONSERVADO como id |
| cliente texto | Sale.clientId | MEJORADO, deja de ser texto suelto |
| numero_cajas | suma de SaleItem.qty y Sale no tiene un entero obligatorio | PARCIAL |
| piezas | Sale.pieces y SaleItem.pieces | CONSERVADO opcional |
| peso | Sale.weightKg y SaleItem.weightKg | CONSERVADO opcional |
| tipo_producto | Product.eggType vía partida | MEJORADO |
| descripcion_producto | SaleItem.description | PARCIAL |
| comentarios | Sale.notes | CONSERVADO |
| — | folio, status, backorder, payCondition, cargoNote, unitPrice, discount | NUEVO |

## ProgramacionRemolque → TrailerSlot

| Campo original | Campo nuevo | Estado |
|---|---|---|
| venta | saleId | CONSERVADO |
| remolque / remolque_1 | trailerId | CONSERVADO |
| remolque_2 | trailer2Id | CONSERVADO opcional |
| numero_remision | remission | CONSERVADO opcional |
| numero_pedido | orderNumber | CONSERVADO opcional |
| numero_guia | guide | CONSERVADO opcional |
| numero_vale_salida | exitVoucher | CONSERVADO opcional |
| observaciones_almacen | notes | CONSERVADO |
| fecha_programacion | date + startTime + endTime | MEJORADO |

## ProgramacionUnidad → UnitPlan + Trip

| Campo original | Campo nuevo | Estado |
|---|---|---|
| unidad | UnitPlan.vehicleId y Trip.vehicleId | CONSERVADO |
| operador | operatorId | CONSERVADO |
| dolly | dollyId | CONSERVADO opcional |
| tipo_viaje | tripType | CONSERVADO opcional |
| numero_vale_cena | dinnerVoucher | CONSERVADO opcional |
| numero_vale_combustible | no encontrado | AUSENTE |
| observaciones_programacion | notes | CONSERVADO |
| estado | ScheduleStatus / TripStatus | SIMPLIFICADO, catálogos distintos |
| aviso, código, respuesta | operatorNotice, noticeCode, replyStatus, sendMethod, whatsapp | PARCIAL, sin envío |
| cajas, piezas, peso, prioridad, remisión, pedido, guía, vale de salida | no están en Trip | AUSENTE en el viaje aunque existan en venta o slot |

## Remolque y movimiento

| Campo original | Campo nuevo | Estado |
|---|---|---|
| numero_economico | economicNumber | CONSERVADO |
| placa | plates | CONSERVADO |
| tipo_remolque / tipo_caja | type y bodyClass | PARCIAL, catálogos distintos |
| permiso_federal, permiso_full, permiso_sct | no están en Trailer | AUSENTE |
| disponible | status | SIMPLIFICADO |
| Movimiento.area, estatus, supervisor, hora_estimada | locationId, yardStatus, responsible, eta | PARCIAL |
| color visual de patio | color | NUEVO, antes el color salía del estatus |

## Operador y unidad

| Campo original | Campo nuevo | Estado |
|---|---|---|
| nombre, teléfono, licencia y vigencia | name, phone, license, licenseExpires | CONSERVADO |
| usuario OneToOne | no hay cuenta de operador real | AUSENTE |
| RFC, apodo 1028, foto, médico, accidente, bloqueo | no están | AUSENTE |
| Unidad.kilometraje_actual | Vehicle.odometer | CONSERVADO |
| aseguradora y póliza | insurer, policy | CONSERVADO |
| permiso SCT y configuración vehicular | no están | AUSENTE |
| Dolly como modelo | TrailerClass dolly | SIMPLIFICADO |

## Destino

| Campo original | Campo nuevo | Estado |
|---|---|---|
| destino, domicilio, municipio, estado, cp, país | name, street, city, state, postal, country | CONSERVADO |
| kilometros, tipo_viaje, costo_viaje | no están | AUSENTE |
| latitud, longitud | no están en Destination | AUSENTE |
| horarios de convoy, llegada y descarga | no están | AUSENTE |
| cliente texto | clientId | MEJORADO |

## Liquidación, carta porte, factura

`LiquidacionViaje.saldo_pendiente` y `color_estado` no tienen equivalente calculado con la misma fórmula. `CartaPorte.uuid`, xml y pdf existen como texto o estado demo (`uuidDemo`, `satStatus`). `ClienteFiscal` del original tiene decenas de banderas EDI, SAP, bancos y crédito en dos monedas. `Client` nuevo es una ficha corta. `FacturaConcepto` sí tiene paralelo conceptual en conceptos de factura, sin importes fiscales reales.

## Inventario nuevo sin original

`Product`, `ProductLot`, `StockMove`, `Reservation`, `DispatchOrder`, `ReturnNote`, `WasteNote`, `InventoryClose`, `PurchaseOrder`, `PackageItem`, `TrailerLoad`, `FarmSection`. No hay tabla Django equivalente. Son NUEVO.


---

# Relaciones y procesos

## Original

```mermaid
flowchart LR
  Venta --> ProgramacionRemolque
  ProgramacionRemolque --> ProgramacionUnidad
  ProgramacionUnidad --> AvisoViajeOperador
  ProgramacionUnidad --> ChecklistPreoperativo
  ProgramacionUnidad --> RegistroVigilancia
  ProgramacionUnidad --> UbicacionOperador
  ProgramacionUnidad --> LiquidacionViaje
  ProgramacionUnidad --> CartaPorte
  CartaPorte --> Factura
  Factura --> PagoAbonoCobranza
  ProgramacionUnidad --> HistoricoViaje
```

`HistoricoViaje` no copia datos: es la misma fila de `ProgramacionUnidad` vista con otro nombre (`proxy = True`).

Al guardar una programación activa, el modelo ocupa unidad, operador y remolques. Si se desactiva, los libera. Eso está en `ProgramacionUnidad.save`, no en un signal.

Recolecta y Huamantla tienen vigilancia, checklist y aviso propios. No pasan por `Venta`.

## Nuevo

```mermaid
flowchart LR
  Producto --> Venta
  Venta --> Reserva
  Reserva --> Preparacion
  Preparacion --> Despacho
  Venta --> TrailerSlot
  TrailerSlot --> UnitPlan
  UnitPlan --> Trip
  Trip --> Checklist
  Trip --> GateLog
  Trip --> Settlement
  Trip --> Waybill
  Waybill --> Invoice
  Invoice --> Payment
```

Las funciones que sí encadenan registros son `programTrailerFromSale`, `programUnitFromSlot` y las de inventario en `src/services/commerce-store.ts`. Si alguien crea un viaje desde el formulario de viajes sin esas funciones, el enlace queda manual.

## Dónde se pierde información

- La venta guarda partidas. El slot guarda documentos de caja. El viaje guarda un texto `cargo` y un solo `trailerId`.
- No hay un paso que copie cajas, piezas, peso, remolque 2 ni vales hacia `Trip`.
- El despacho conoce lo cargado por lote. El viaje no muestra esa carga por remolque.
- Dos pestañas del navegador no se ven. El original sí comparte la base.

## Qué no se debe copiar

No hace falta repetir el proxy de histórico. Sí hace falta una vista de viaje que lea venta, slot, plan, despacho, liquidación y documentos por id, sin duplicar la captura.


---

# Formularios y campos faltantes

## Ventas

Conservados en formulario o tabla nueva: fecha, prioridad, destino, cliente, cajas por partida, piezas, peso, producto, observaciones, nota de carga, Excel.

No hace falta volver al cliente escrito a mano.

## Programación de remolques

Presentes como extras del slot: remolque 1, remolque 2, remisión, pedido, guía, vale de salida, observaciones.

Falta importación. En el original existe `programacion_remolques_importar`.

## Unidades y operadores

Presentes: unidad, dolly, operador, tipo de viaje, vale de cena, observaciones, aviso, respuesta, método, código, salida y regreso de vigilancia.

Ausentes como proceso: vale de combustible, validación full/torton, envío real del aviso, aplicar IA.

## Histórico — columnas pedidas y no mostradas

La tabla de `src/modules/trips/pages.tsx` muestra folio, fecha, cliente, destino, carga, operador, unidad, un remolque, liquidación, carta, factura, salió, regresó y estado.

No muestra, y `Trip` tampoco guarda: prioridad, cajas, piezas, peso, tipo de producto, remolque 2, remisión, pedido, guía, vale de salida, tipo de viaje, dolly, color de liquidación, saldo, semáforo del operador, UUID de carta, UUID de factura, fecha y hora de salida distintas del estado.

Esos UUID y el saldo existen en otros objetos (`Waybill`, `Invoice`, `Settlement`) pero la pantalla de histórico no los junta.

## Almacén

Faltan supervisor de asignación y fecha de asignación separadas. Color y estatus sí existen. El círculo de la UI no dice el nombre; el Excel del commit revisado ya escribe el nombre del color.

## Recolecta

Cubiertos a nivel de tipo: sección, carga de granja, unidad, operador, fecha, observaciones, estado. Falta el mapa operativo de tomar remolque (`programacion_recolecta_tomar`) y la importación de asignaciones.

## Huamantla

Cubiertos: fecha, operación, tipo de viaje, destino, unidad, tolva 1, tolva 2, dolly, operador, carga de salida y retorno, estado. Falta el aviso real al operador.

## Operador

Faltan RFC, fotos, apodo, accidente, bloqueo por seguridad vial, médico y usuario ligado. No se inventaron esos campos en el nuevo.

## Destino

Faltan kilómetros, costo, coordenadas y horarios acordados (`Destino` líneas 1717 en adelante del original).


---

# Auditoría de Excel

## Original

`core/views.py` importa `openpyxl` (Workbook, load_workbook, Font, PatternFill, Alignment, Border, Side). Hay rutas de exportar en ventas, programación de remolques, unidades, recolecta, asignaciones, Huamantla, histórico, gastos, rendimiento, ECM, nóminas, vigilancia, disponibilidad y catálogos. Hay importar en ventas, ambas programaciones comerciales, asignaciones de recolecta, ECM, nóminas y catálogos.

No se abrió un xlsx generado del original en esta auditoría. La existencia de la ruta no demuestra el formato visual de cada libro. Sí demuestra que la función está cableada a una vista.

## Nuevo

Librería: ExcelJS en `src/services/excel.ts`.
Componente: `src/components/excel/excel-tools.tsx`.
Hojas de reporte: la primera hoja es el detalle del módulo; la última se llama Totales. Encabezado congelado, filtro automático, calce de impresión. No se usa tabla XML de Excel porque Excel la reparaba junto con el dibujo del logotipo (se quitaron en commits previos de la misma rama).

Textos largos y color: `writeTable` pinta estatus conocidos y escribe Verde, Amarillo, Rojo o Gris. Las columnas de observaciones, descripción y comentarios aumentan alto de fila. Verificado generando un libro en memoria durante el arreglo, no reabierto en Microsoft Excel en esta auditoría.

## Matriz

| Módulo | Importar | Exportar | Detalle | Estado |
|---|---|---|---|---|
| Ventas | Sí, borradores | Sí | saleReport | PARCIAL, la plantilla de importación no trae todas las columnas del reporte |
| Remolques | Solo notas de uno existente | Sí | trailerReport | PARCIAL |
| Unidades | Solo aseguradora de una existente | Sí | vehicleReport | PARCIAL |
| Operadores | Solo teléfono de uno existente | Sí | operatorReport | PARCIAL |
| Productos | Código, nombre, tipo | Sí | productReport | PARCIAL, la descripción larga no entra por la plantilla corta |
| Clientes | Sí en catálogo | Sí | clientReport | PARCIAL |
| Programación remolques | No | Sí | slotReport | EXPORT |
| Programación unidades | No | Sí | unitPlanReport | EXPORT |
| Recolecta | No | Sí | pickupReport | EXPORT |
| Almacenes | No | Sí, reutiliza trailerReport | trailerReport | EXPORT |
| Histórico | No | Sí | tripReport, le faltan columnas del original | SIMPLIFICADO |
| Liquidaciones | No | Sí | settlementReport | EXPORT |
| Gastos | No | Sí | expenseReport | EXPORT |
| Carta porte | No | Sí | waybillReport | EXPORT, demo |
| Cobranza | No | Sí | collectionReport | EXPORT |
| Monitoreo | No | Sí | viaje/eventos, posiciones marcadas como demo | EXPORT |
| Huamantla, diesel, vigilancia, checklist, facturación, inventario de lotes, usuarios | No visto | No visto | — | AUSENTE |

La exportación no está limitada a la página de la tabla cuando el `build` recibe el arreglo completo o el filtro, no el slice de paginación. En histórico el código dice que exporta lo que se está viendo con los filtros. No se encontró un tope de página dentro de `makeReport`.

## Riesgo

El archivo ya no mete tabla y dibujo juntos, que era la causa del cuadro de reparación de Excel. Esta auditoría no volvió a abrir el xlsx en Excel de escritorio. Si el usuario todavía ve reparación, es de un archivo generado antes del commit que quitó la tabla y el logo.


---

# Monitoreo y GPS

## Original

- `UbicacionOperador`: una posición por operador, programación, latitud, longitud, precisión, fuente y fecha (`core/models.py` cerca de 2557).
- Ruta `operador/ubicacion/actualizar/` → `operador_ubicacion_actualizar`.
- Mapa `operadores/mapa/` → `operadores_mapa`.
- `RutaMonitoreo` guarda URL de Google Maps, minutos de detención y bandera de avisos.
- `ParadaAutorizada` tiene latitud, longitud y radio.
- `EventoMonitoreo` liga ruta, programación y operador.
- Eso es un servidor compartido. No se auditó si el mapa dibuja tiles o solo enlaces. La URL de Google es un campo, no una prueba de SDK.

## Nuevo centro de monitoreo

`src/components/maps/geo-map.tsx` usa Leaflet y teselas de OpenStreetMap. Las ciudades de demostración están fijas en código. El letrero de posiciones del propio navegador las marca como locales. `src/modules/monitoring/monitoring-page.tsx` dice en la descripción del Excel que las posiciones no son GPS del camión.

No hay WebSocket ni polling a un API de ubicaciones.

## App del operador

`operator-mobile/README.md` y `src/locationTrackingService.ts`:

- Pide permiso en primer plano y luego en segundo plano.
- Usa tarea de Expo Location y notificación.
- Encola posiciones en el teléfono.
- El transporte activo es de demostración.
- `ApiLocationTransport` documenta `POST /api/v1/tracking/sessions` y `POST /api/v1/tracking/locations`. No está conectado.
- Android e iOS pueden matar la tarea. El README lo dice. No se inventa posición.

## Conclusión

El GPS no une al operador con el monitorista. Cada lado guarda lo suyo. Falta el backend de esas cuatro rutas y un mapa que lea ese historial. Hasta entonces el seguimiento es una maqueta más una app capaz de medir, no de publicar.


---

# IA y WhatsApp

## IA original

Modelos: `AlertaIA`, `ConsultaAdminIA`, `PropuestaModuloIA`, `FlujoModuloIA`, `BitacoraFlujoModuloIA`, `ConectorExternoIA`, `GrupoOperacionIA`, `CasoOperacionIA`.
Vistas: `inteligencia_artificial_lista` y `programacion_unidades_aplicar_ia`.
No se encontró import de OpenAI, Anthropic ni `requests` de un proveedor en `core/views.py` durante la búsqueda de integraciones. El conector guarda URL, método y bandera `probado`. Eso es configuración, no una llamada comprobada.
`sugerir_respuesta_whatsapp_ia` está definida en `views.py` (línea 322) como función local. Es regla o texto armado en el servidor, no un modelo externo verificado.

Clasificación: interfaz y reglas. No es IA conectada.

## IA nueva

Hay tipos `AiAlert` y `ChatMessage`, y pantallas de configuración. No hay cliente de proveedor ni clave. Las recomendaciones de tráfico no ejecutan un modelo. Clasificación: MOCK.

Conviene rediseñar el asistente cuando exista backend. No conviene copiar `PropuestaModuloIA` como generador de módulos.

## WhatsApp original

- Webhook `whatsapp/ia/webhook/` → `whatsapp_ia_webhook`.
- Modelos `CanalWhatsAppIA` y `MensajeWhatsAppIA`.
- `AvisoViajeOperador` tiene estados de enviado, error y respuesta, más campos SMS.
- `admin.py` arma un enlace `wa.me` con el teléfono. Eso abre el chat del usuario; no demuestra API de Meta.
- No se imprimen tokens. No se leyeron secretos.

Clasificación: parcial. Hay webhook y bitácora. El envío automático al operador no quedó demostrado como API de WhatsApp Business.

## WhatsApp nuevo

`UnitPlan.whatsapp` es texto. `WaChannel` y `WaMessage` son tipos. No hay webhook. Clasificación: simulada.

Correo: el original guarda servidor, usuario y password en `CuentaCorreoERP`. El nuevo guarda una ficha mock. Ninguno de los dos se probó enviando correo en esta auditoría.


---

# Usuarios y permisos

## Original

Login y logout de Django. Comandos `crear_grupos` y `configurar_grupos_erp`. Permisos de modelo, por ejemplo `can_timbrar_cartaporte` y `can_timbrar_factura` declarados en `CartaPorte` y `Factura`. Pantalla `configuracion/usuarios-permisos/`. El operador tiene usuario OneToOne y su propio login. La autorización de salida documental guarda `usuario_autoriza`.

Eso restringe en el servidor. No se revisó cada decorador de las 8107 líneas de vistas; la existencia del login no prueba que todas las vistas estén protegidas. Sí hay un sistema real de usuarios.

## Nuevo

Usuarios, roles y áreas en datos mock. La sesión se guarda en LocalStorage. El menú se filtra en cliente. Varias acciones muestran el error "Tu rol solo permite consulta" antes de escribir. Quien edite el almacenamiento local cambia su rol.

No hay permiso por planta ni por almacén más allá del área elegida en pantalla. No hay usuario de operador ligado a `Operator`.

## Cuando exista backend

La sesión debe dejar de ser la fuente de autorización. El cliente puede seguir ocultando botones. El servidor tiene que repetir la regla en cada alta, programación y timbrado. Roles sugeridos, tomados de lo que ya se usa: dirección, ventas, programación, almacén, vigilancia, administración, finanzas y operador. El operador no debe entrar al ERP completo.


---

# Calidad y seguridad

No se corrió el test suite ni se abrió el contenido de las bases. No se copiaron registros.

## Original

- No hay `.gitignore` en la raíz. Están versionados `.venv` y al menos seis SQLite: `db.sqlite3`, `db_backup.sqlite3`, `db_backup_antes_almacenes.sqlite3`, `db_backup_antes_estabilizar_programacion.sqlite3`, `db_backup_permisos.sqlite3`, `db_backup_excel.sqlite3`.
- `Empresa` guarda `password_timbrado` y `api_key_timbrado` como CharField. `CuentaCorreoERP` guarda `password`. `CertificadoSelloDigital` guarda `password_llave` y archivos de certificado. Aunque esta auditoría no leyó los valores, el diseño los persiste en claro en SQLite y esa base está en Git.
- `core/views.py` y `core/admin.py` son archivos de miles de líneas. Cuesta cambiar un módulo sin tocar los demás.
- `core/tests.py` existe. No se ejecutó.
- Hay `__pycache__` dentro del árbol clonado. Forma parte de lo que Git entregó en este clone.

Riesgo alto: quien clone el repositorio puede llevarse base, entorno y secretos de timbrado si fueron capturados. Hay que sacarlos del historial, no solo borrarlos del último commit. No se hizo en esta auditoría.

## Nuevo

- El código de negocio no incluye esas bases.
- La autorización y los datos operativos están en LocalStorage. Es adecuado para demostración y peligroso si se presenta como sistema de la empresa.
- No se encontró un backend fiscal. El riesgo de timbrar por accidente es bajo porque la UI se declara de demostración.
- `operator-mobile` no transmite. No filtra GPS a otro equipo; tampoco lo protege un servidor.
- El working tree del sandbox tenía cambios en `.vercel/output` ajenos a `src`. No se usaron como evidencia y no se tocaron.
- TypeScript del exportador se revisó en el trabajo previo de la misma rama. Esta auditoría no volvió a ejecutar `tsc` para no instalar ni alterar lockfiles. No se afirma que el árbol completo compile en este instante más allá de que el commit `7b4c82c` es el HEAD.

## Duplicación

El nuevo parte el estado en dos stores y arma reportes en `report-rows.ts`. Es más mantenible que `views.py`, pero varias páginas de programación siguen siendo archivos largos (`special-pages.tsx`).


---

# Experiencia de uso

## Dónde el nuevo es mejor

- Menú por área, no un índice plano de Django admin mezclado con pantallas propias.
- Portada y login con la marca, en lugar de la caja genérica de Django.
- Tablas con búsqueda, filtros y selección.
- Venta con partidas en lugar de un solo renglón de producto.
- Almacén con color de patio visible.
- Checklist en formulario, con firma y evidencia, menos lista infinita.
- Excel abre en la hoja de registros, no en un conteo.

## Dónde todavía estorba

- El histórico no muestra las columnas con las que tráfico cierra el día. La información existe en otras pantallas y hay que brincar.
- El color del almacén en pantalla sigue siendo un círculo sin texto. El Excel ya dice el color. La tabla web no.
- Observaciones largas en tablas web pueden seguir apretadas. El Excel ya les da alto. La pantalla no se reescribió en esta auditoría.
- Hay dos entradas de programación (venta y pantalla de remolques) que pueden confundir si no se explica cuál crea el viaje.
- El área de dirección muestra módulos que un operador de patio no debería ver. El filtro depende del usuario mock.
- La app móvil no se puede juzgar como experiencia de viaje: no acepta viajes ni manda ubicación al mapa.

## Original

Las pantallas de `core/templates/core` cubren el proceso, pero el admin de Django se siente como mantenimiento, no como herramienta de andén. Conviene no copiar esa densidad. Sí conviene copiar la cantidad de columnas del histórico y de la nómina.


---

# Hallazgos que no estaban en el recuento inicial

Verificado en código, no en la documentación vieja del propio repositorio.

1. `HistoricoViaje` es proxy. No es una tabla. Borrar columnas del proxy no borra datos; en el nuevo, al no copiar campos, sí se dejan de ver.
2. `ProgramacionUnidad.save` ocupa y libera recursos. Es la automatización de flota. No está en un signal.
3. Validación torton y permiso full dentro de `clean`. El nuevo no la tiene.
4. `numero_vale_combustible` en programación de unidad. No está en `UnitPlan`.
5. `LiquidacionOperador` aparte de `LiquidacionViaje`. El nuevo solo liquida el viaje.
6. `AutorizacionDocumentalSalida`. Vigilancia puede dejar salir sin carta o factura. No está en el gate nuevo.
7. `EstadoCuentaEnvio` con archivo y correo. Cobranza nueva no envía estados de cuenta.
8. `TipoCambioDiario` y la ruta `inicio/tipo-cambio/`.
9. `AvisoInicioERP` con lectura por usuario. El nuevo no tiene aviso de arranque administrativo.
10. `MemoERP` y atención.
11. `ConfiguracionPortalOperador` con JSON de checklist, fotos obligatorias y rechazo de viaje.
12. `PronosticoUnidad` nace de un checklist y avisa al operador.
13. `RegistroAsistenciaOperador` ligado a faltas consecutivas del operador.
14. Destino con `costo_viaje`, `horario_salida_convoy`, `horario_llegada_acordada` y `tiempo_descarga_acordada`.
15. Cliente fiscal con banderas EDI, SAP, ICL/Mazda y crédito en dólares. No se copiaron.
16. Disponibilidad exportable de cuatro flotas. El nuevo filtra catálogo por catálogo.
17. Importar asignaciones de recolecta, distinto de importar la programación.
18. Webhook de WhatsApp y sugeridor local de respuesta.
19. Enlace `wa.me` armado en admin, además del webhook.
20. Inventario de huevo, compras, empaque, secciones y cierre. No existen en el original. Son el mayor avance del nuevo.
21. App Expo con contrato de API ya escrito y transporte apagado.
22. El original no tiene `.gitignore` y versiona `.venv` y SQLite.


---

# Arquitectura objetivo

No se implementó. Es la decisión que conviene tomar antes del backend.

```mermaid
flowchart TB
  Web[ERP web React]
  Movil[App operador Expo]
  Api[API propia]
  Db[(Base relacional)]
  Gps[Servicio de ubicaciones]
  Pac[PAC de timbrado]
  Wa[WhatsApp Business]
  Web --> Api
  Movil --> Gps
  Gps --> Api
  Api --> Db
  Api --> Pac
  Api --> Wa
```

## Decisiones previas

1. La venta, el slot, el plan y el viaje se guardan una vez. El histórico es una consulta, no otra captura.
2. El despacho escribe lo cargado. El viaje lo lee.
3. La sesión del ERP y la del operador son distintas.
4. GPS solo entra por la app nativa hacia `POST /api/v1/tracking/locations`. El mapa solo pinta lo que ese servicio guardó.
5. Carta porte y factura no se timbran desde el navegador. El navegador pide el folio; el servidor habla con el PAC. Las llaves no viven en LocalStorage ni en SQLite de Git.
6. Excel sigue generándose en cliente para lo consultado, o en servidor cuando el archivo sea de toda la empresa. La forma de las columnas ya está en `report-rows.ts`.
7. IA, si se usa, sugiere sobre datos del API. No crea módulos sola.
8. WhatsApp avisa un viaje ya guardado. No es la fuente del viaje.

Hasta no existir esa API, el frontend actual debe seguir marcado como demostración.


---

# Plan de implementación

Solo frontend donde se indica. Lo demás espera backend.

## Fase A — Frontend, sin API

1. Hacer que el histórico lea venta, slot, plan, liquidación, carta y factura por id y muestre las columnas faltantes. No duplicar la captura.
2. Mostrar el nombre del color en almacén, no solo el círculo.
3. Completar vale de combustible, segundo remolque y documentos en la ficha del viaje.
4. Unir despacho y viaje: cantidad vendida, programada y cargada.
5. Dejar visible que nómina, ECM, gestoría, pronósticos y timbrado no están listos, o construir la nómina semanal todavía en mock si el negocio la pide antes del servidor.

## Fase B — Backend de operación

1. Sacar el estado de LocalStorage.
2. Usuarios, áreas y permisos reales.
3. Las mismas funciones que hoy están en `commerce-store.ts`, del lado servidor.
4. Ocupar y liberar flota al programar, con la regla full/torton.

## Fase C — Operador y mapa

1. Encender `ApiLocationTransport`.
2. Historial de posiciones por viaje.
3. Aceptar o rechazar viaje en la app, con el código que hoy es un texto.

## Fase D — Fiscal y avisos

1. PAC en servidor.
2. WhatsApp como aviso, no como captura.
3. Estado de cuenta.

No rehacer el ERP. Cada fase toca un módulo.


---

# Trazabilidad

| Hallazgo | Repo | Commit | Archivo | Evidencia |
|---|---|---|---|---|
| 76 modelos | proyecto-calvario | bd98b7f3 | core/models.py | clases AST, entre ellas Venta L1769, ProgramacionRemolque L1805, ProgramacionUnidad L1847 |
| Ocupa recursos al guardar | proyecto-calvario | bd98b7f3 | core/models.py | ProgramacionUnidad.save L2109-2144 |
| Histórico es proxy | proyecto-calvario | bd98b7f3 | core/models.py | class HistoricoViaje L2781 |
| 206 rutas | proyecto-calvario | bd98b7f3 | core/urls.py | path() extraídos, incluidas ventas, monitoreo, operador y whatsapp |
| Excel openpyxl | proyecto-calvario | bd98b7f3 | core/views.py | import líneas 22-23 |
| Webhook WhatsApp | proyecto-calvario | bd98b7f3 | core/urls.py | whatsapp/ia/webhook/ |
| Sugeridor local | proyecto-calvario | bd98b7f3 | core/views.py | sugerir_respuesta_whatsapp_ia L322 |
| SQLite en Git | proyecto-calvario | bd98b7f3 | raíz | seis archivos sqlite3, sin .gitignore |
| Password de timbrado en modelo | proyecto-calvario | bd98b7f3 | core/models.py | Empresa.password_timbrado L246. No se leyó el valor |
| Trip sin columnas comerciales | erp-el-calvario | 7b4c82c | src/types/domain.ts | interface Trip L224 |
| Tabla de histórico corta | erp-el-calvario | 7b4c82c | src/modules/trips/pages.tsx | columnas L118-131 |
| Encadenar venta y programación | erp-el-calvario | 7b4c82c | src/services/commerce-store.ts | programTrailerFromSale L146, programUnitFromSlot L183 |
| Excel de detalle | erp-el-calvario | 7b4c82c | src/services/excel.ts | makeReport y writeTable |
| Mapa OSM demo | erp-el-calvario | 7b4c82c | src/components/maps/geo-map.tsx | Leaflet |
| GPS no publicado | erp-el-calvario | 7b4c82c | operator-mobile/README.md | transporte de demostración |
| Rutas nuevas de inventario | erp-el-calvario | 7b4c82c | src/routes/_app/inventario | existencias, lotes, despachos, cierre |

La carpeta `AUDITORIA_COMPLETA_PROYECTO_CALVARIO` dentro del original es un informe anterior. No se usó como prueba.


---

# Matriz maestra

| Modulo | Original | Nuevo | Diferencia | Importancia | Recomendacion |
| --- | --- | --- | --- | --- | --- |
| Ventas | Una fila de producto con Excel | Partidas, estados, reserva e importacion | El viaje no hereda cajas, piezas ni peso | Alta | Proyectar la venta en el historico |
| Programacion remolques | Desde la venta, dos cajas y documentos | Slot con los mismos extras | Sin importacion | Alta | Conservar y agregar importacion solo si operacion la usa |
| Programacion unidades | Ocupa flota, aviso y regla full/torton | Plan con campos de aviso en texto | No ocupa flota ni envia aviso | Alta | Reglas al guardar cuando haya API; mientras, copiar validacion en el store |
| Historico | Proxy de la programacion | Trip reducido | Faltan prioridad, segundo remolque, vales, UUID y saldo | Alta | Consulta unida, no otro formulario |
| Almacenes | Movimiento con supervisor y hora | Ubicacion, color y estatus | Circulo sin nombre en la web | Media | Escribir el color junto al circulo |
| Recolecta | Tomar remolque e importar asignaciones | Captura y exportacion | Sin tomar ni importar | Media | Recuperar tomar remolque |
| Huamantla | Programacion, vigilancia y aviso | Captura propia | Sin aviso real | Media | Dejar el aviso como pendiente de API |
| Liquidaciones | Saldo, color, cerrar y reabrir | Conceptos y exportacion | Sin adeudo de operador ni archivo | Alta | Calcular saldo con la formula del negocio |
| Vigilancia | Confirmaciones y autorizacion documental | Registro de salida | Falta autorizacion documental | Alta | No dejar salir solo por un boton |
| Carta porte y factura | Generar, XML, PDF, timbrar | Pantallas demo | No hay PAC | Alta | No prometer timbrado |
| Cobranza | Pagos, notas, contra-recibo, estado de cuenta | Pagos y notas mock | Sin envio de estado de cuenta | Media | Despues del PAC |
| Monitoreo | Posicion en servidor y ruta | Mapa OSM de demostracion | No llega el GPS del operador | Alta | API de tracking ya descrita |
| App operador | Portal web de aceptar viaje | Expo con cola local | No comparte datos | Alta | Conectar transporte |
| Diesel ECM rendimiento | Tres modulos ligados a nomina | Cargas y rendimiento simple | ECM ausente | Alta | No inventar ECM; recuperarlo con campos reales |
| Nominas | Semana, diez viajes, premios | Pestana | No es el formato de pago | Alta | Formato semanal en mock y luego API |
| Excel | openpyxl en muchas rutas | ExcelJS de detalle | Huamantla, diesel, vigilancia y lotes sin Excel | Media | Exportar donde ya hay tabla |
| IA | Reglas y conectores sin proveedor visto | Textos mock | No hay modelo externo | Baja | Redisenar, no copiar |
| WhatsApp | Webhook y enlace wa.me | Campo de texto | No envia | Media | Aviso despues de guardar el viaje |
| Usuarios | Django y grupos | LocalStorage | Se puede falsificar el rol | Alta | Autorizar en servidor |
| Inventario producto | No existe | Lotes, despacho y cierre | Nuevo y solo local | Alta | Conservar y mover al API |
| Destinos | Km, costo, horario, coordenadas | Ficha comercial | Se perdieron costo y horario | Media | Agregar campos al destino |
| Seguridad original | SQLite, venv y passwords en modelo | No aplica | Secreto y base en Git | Alta | Sacar del historial sin leerlos aqui |


---

# Matriz de prioridades

| Prioridad | Problema | Modulo | Donde | Impacto | Solucion | Dificultad |
| --- | --- | --- | --- | --- | --- | --- |
| P0 | El historico no muestra la carga ni los documentos del viaje | Viajes | Frontend | Trafico cierra con datos incompletos | Armar la fila leyendo venta, slot y plan | Media |
| P0 | Dos personas no comparten la operacion | Plataforma | Backend | No puede usarse en planta | API y base, reusando los ids actuales | Alta |
| P0 | GPS del operador no llega al mapa | Monitoreo | Backend y app | El seguimiento es falso si se presenta como real | Encender el contrato ya escrito | Alta |
| P0 | Bases y posibles llaves de timbrado estan en Git | Original | Repo Django | Quien clone se lleva la operacion | Rotar llaves y limpiar historial | Alta |
| P1 | Nomina semanal y ECM no existen | Administracion | Frontend primero | Se pierde el cierre de pago | Pantalla con los campos del modelo, sin calcular de oido | Alta |
| P1 | La programacion no ocupa ni libera la flota como el original | Programacion | Frontend ahora, servidor despues | Se pueden duplicar unidad u operador | Completar la validacion del store | Media |
| P1 | Timbrado y WhatsApp son demostracion | Fiscal | Backend | Riesgo de creer que ya factura | Dejar el rotulo y no simular UUID como real | Media |
| P1 | El rol vive en el navegador | Acceso | Backend | Cualquiera se vuelve direccion | Sesion de servidor | Alta |
| P2 | Circulo de color sin nombre en almacenes | Almacenes | Frontend | El Excel ya lo dice y la pantalla no | Texto Verde, Amarillo, Rojo o Gris | Baja |
| P2 | Destino sin kilometros, costo ni horario | Catalogos | Frontend | La liquidacion no puede heredar el costo | Campos en Destination | Baja |
| P2 | Excel falta en Huamantla, diesel, vigilancia y lotes | Excel | Frontend | Esas areas no entregan archivo | Reusar makeReport | Media |
| P2 | Vale de combustible ausente | Programacion | Frontend | El original lo captura | Campo opcional en UnitPlan | Baja |
| P3 | Archivos views.py y admin.py enormes | Original | Solo si se sigue manteniendo | Cuesta corregir | No migrar ese estilo al nuevo | Baja |
| P3 | Propuesta de IA que inventa modulos | IA | No hacer | Genera sistemas ajenos al proceso | Descartar | Baja |
