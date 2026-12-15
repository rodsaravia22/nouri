# Tareas de Nouri

## Cierre v1.0.0 · esquema v10

- [x] Migrar desde v9, activar prueba única, congelar, renovar y reactivar. Conservar entregas pendientes y tarifas históricas.
- [x] Arranque interno, worker v5, permisos explícitos, VAPID, cola y ejecutor.
- [x] Integrar el PR #8 en develop. Validar tarifas, aislamiento del dispositivo y verificación de Web Push.
- [x] Registrar la recepción automática en iPhone y el ciclo de un minuto con HTTP 204 confirmados por el usuario.
- [x] Preparar release/v1.0.0 desde 5845a9b y revisar los documentos de operación y validación.
- [ ] Obtener revisión humana de la rama de release, integrar en main y devolver los ajustes a develop.
- [ ] Verificar el commit integrado, crear el tag v1.0.0 y publicar el GitHub Release.

## Hitos anteriores

Los estados siguientes son registros históricos de cada entrega. El estado de cierre figura arriba.

- [x] Períodos, tarifas, renovación, planificación asistida y compra económica.
- [x] Cancelación transaccional, historial y bandeja por cuenta.
- [x] Arranque, worker v3, migración del recetario y auditoría local.
- [x] Completar las imágenes y registrar la verificación en docs/fotos.csv.
- [ ] Validar cuota remota, dispositivos físicos, revisión humana y despliegue.


## Seguimiento de la beta local

- [x] F401–406 · Copia, recuentos, propietario reservado, esquema v5, índices y validación de integridad.
- [x] F407–413 · Registro, acceso, sesión, CSRF, cierre, consultas por titular y pruebas de aislamiento.
- [x] F414–418 · Perfil, cambio de clave, direcciones, selección principal y checkout.
- [x] F419–425 · Esquema v6, dos plazos, contador, historial, recepción y concurrencia.
- [x] F426–432 · Rol, estadísticas, usuarios, catálogo, seguimiento, auditoría y pruebas.
- [x] F433–438 · Navegación, foco, avisos, movimiento reducido, carga y revisión adaptable.
- [x] F439–444 · Manifiesto, iconos, worker, desconexión, instalación local y política HTTPS en pruebas.
- [x] F445–452 · Cierre con regresión, recuentos, revisión de privacidad, documentación, capturas, comprobación de instalabilidad local, prueba de acceso e informe.
- [ ] Validación externa posterior con TLS real y teléfonos Android e iOS.

---

## Antecedentes de las fases 1 a 3

Las secciones siguientes conservan el contexto histórico. Para la beta prevalecen las indicaciones anteriores.

## Ampliación de despensa · feature/pantry

| ID | Descripción | Requisito | Componente | Responsable previsto | Depende de | Verificación | Estado |
|---|---|---|---|---|---|---|---|
| A08 | Cargar fichas e importar archivos autorizados | P01, RF10 | importar.py | Alejandro Jimenez | A02 | test_importacion, test_reversion_de_importacion, test_catalogo_sin_cargar_despensa | Completada con catálogo provisional |
| A09 | Migrar saldos y normalizar medidas | P02, P03, RF02 | medidas.py, v2.sql | Alejandro Jimenez | A08 | test_migrar, test_conversion, test_compras, test_rechazo, test_lotes | Completada |
| A10 | Consultar catálogo y operar lotes en móvil | P04, RF02 | despensa, plantillas, CSS y JS | Alejandro Jimenez | A09 | test_busqueda y recorrido de Chrome | Completada |
| A11 | Preparar lectura culinaria y recepción por ficha | P05, RF03, RF09 | catalogo.py | Alejandro Jimenez | A09 | test_contratos | Contratos probados, integración pendiente |

Se ejecutaron 60 pruebas de Pytest en bases temporales. Se ajustaron las expectativas antiguas de 16 alimentos y seis categorías. En Chrome se verificaron tarjetas, búsqueda y formulario a 360, 390, 430, 768 y 1440 px, altas de cuatro productos, edición con remanente y eliminación. Una base temporal con 30 000 fichas sintéticas adicionales dio medias de 1 a 30 ms en cinco consultas locales de primera página (diez repeticiones por consulta). Esta medición no cubre red, concurrencia ni páginas profundas.

Implementación en `feature/pantry` con revisión visual aprobada y [validación técnica de fase 1](VALIDATION.md) realizada. Se añadieron 125 imágenes y una prueba de paginación y recursos, para un total final de 61 pruebas aprobadas. Quedan 540 fichas con iconos. Pendiente de revisión de Jorge o Diego antes de integrar. La columna Responsable recoge la distribución prevista. Véase [SPECIFY.md](SPECIFY.md).

**Verificación de la base.** Pytest cubre arranque, datos de ejemplo, saldos, reversión, filtros, validación, persistencia y navegación. Chrome se comprobó a 360, 390, 430, 768, 940, 1280 y 1440 px. El resumen y las imágenes de inspiración de A06 ya se consultan en SQLite. La receta diaria y los faltantes dependen de J02 y J03.

| ID | Descripción | Requisito | Componente | Responsable | Depende de | Verificación prevista | Estado |
|---|---|---|---|---|---|---|---|
| D01 | Revisar alcance inicial y acordar el orden de creación de ramas | RF01–RF10 | Documentación | Equipo | — | Aprobación explícita y flujo recogido en PLAN.md | Aprobada |
| A01 | Crear aplicación Flask y documentar instalación | RF01, RNF05 | Base | Alejandro Jimenez | D01 | Arranque desde entorno limpio | Completada |
| A02 | Definir esquema, carga inicial y catálogo común | RF10, RN01 | SQLite | Alejandro Jimenez | A01 | Cargar dos veces y verificar claves, al menos 15 productos y 5 recetas sin duplicar | Completada |
| A03 | Preparar operaciones compartidas de saldo y base temporal | RF02, RF09, RNF02 | Inventario | Alejandro Jimenez | A02 | Probar saldo ausente, suma y reversión | Completada |
| A04 | Crear plantilla, navegación y estilos adaptables | RF01, RNF01 | Interfaz | Alejandro Jimenez | A01 | Revisar foco y navegación a 360 y 1280 px | Completada |
| A05 | Implementar altas, consultas, edición y bajas | RF02, RNF03 | Despensa | Alejandro Jimenez | A03, A04 | Validar edición, eliminación y rechazo de negativos | Completada |
| A06 | Mostrar resumen, receta diaria y faltantes | RF01, RF03, RF06 | Inicio | Alejandro Jimenez | A05, J03 | Contrastar resumen con módulos vacíos y con datos | Parcial |
| A07 | Probar rutas, navegación e inventario persistente | RF01, RF02, RF10 | Pruebas de base | Alejandro Jimenez | A06 | Pytest y revisión de navegación tras reinicio | Base probada, pendiente integración A06 |
| J01 | Calcular coincidencias y mostrar preparación | RF03, RF04 | Recetas | Jorge Saravia | A03, A04 | Verificar orden, 0 %, 50 %, 100 % y pasos | Verificada localmente |
| J02 | Asignar, cambiar y retirar recetas por fecha | RF05 | Plan | Jorge Saravia | J01 | Comprobar periodos de 7 y 30 días y límite de una receta | Verificada localmente |
| J03 | Agregar necesidades y calcular faltantes | RF06 | Lista | Jorge Saravia | J02 | Dos veces 200 g menos 300 g producen 100 g | Verificada localmente |
| J04 | Probar coincidencias, fechas y lista | RF03–RF06, RF10 | Pruebas de planificación | Jorge Saravia | J03 | Pytest con planes vacíos, repetidos y reabiertos | Verificada localmente |
| M01 | Crear catálogo, carrito y cálculo de precios | RF07 | Mercado | Diego Toro | A03, A04 | Comprobar que 500 g a Bs 20/kg dan Bs 10 | Verificada en feature/market-delivery |
| M02 | Importar faltantes al carrito | RF06, RF07 | Transferencia | Diego Toro | M01, J03 | Repetir transferencia y conservar cantidades mayores | Verificada en feature/market-delivery |
| M03 | Registrar dirección, envío, detalle histórico y estado | RF08, RF10 | Pedidos | Diego Toro | M01 | Rechazar dirección vacía y verificar total tras cambiar precio | Verificada en feature/market-delivery |
| M04 | Confirmar entrega en una transacción | RF09 | Recepción | Diego Toro | M03, A03 | Recibir 500 g dos veces sobre 100 g deja 600 g | Verificada en feature/market-delivery |
| M05 | Probar carrito, pedidos y fallos parciales | RF07–RF10, RNF03 | Pruebas de mercado | Diego Toro | M02, M04 | Pytest con precio manipulado y reversión de varias líneas | Verificada en feature/market-delivery |
| I01 | Validar flujo integrado en develop | RF01–RF10, RNF01–RNF05 | Integración | Equipo | A07, J04, M05 | Ejecutar el recorrido de PLAN.md, documentar resultados y errores | Pendiente |
| R01 | Preparar versión y revisar instrucciones | RF01–RF10 | release/v1.0.0 | Equipo | I01 | Repetir instalación y pruebas, solicitar aprobación de publicación | Pendiente |

**Orden de integración.** Compartir A01–A04 en develop antes de iniciar los módulos dependientes. Integrar J03 antes de A06 y M02. La autorización para implementar y la autorización para publicar se gestionan por separado.

## Cierre local de M01–M05 · Diego Toro

El 14 de diciembre de 2026 se repitieron los casos de mercado, planificación y despensa en feature/market-delivery. M01 y M04 incluyen ahora el caso de 500 g y dos confirmaciones simultáneas. Véase el [informe de cierre](VALIDATION.md#cierre-local-de-la-fase-3). I01 y R01 siguen pendientes del equipo.
