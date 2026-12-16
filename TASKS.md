# Tareas de Nouri · v1.0.0

Las asignaciones corresponden al registro SDD. Los grupos sin atribución individual conservan su alcance colectivo. [Requisitos](SPECIFY.md) · [Integración](PLAN.md) · [Evidencias](VALIDATION.md).

## Módulos y entrega

| ID | Descripción | Requisito | Componente | Responsable | Depende de | Verificación | Estado |
|---|---|---|---|---|---|---|---|
| D01 | Revisar alcance inicial y acordar el orden de creación de ramas | RF01–RF10 | Documentación | Equipo | — | Aprobación explícita y flujo recogido en PLAN.md | Completada |
| A01 | Crear aplicación Flask y documentar instalación | RF01, RNF05 | Base | Alejandro Jimenez | D01 | Arranque desde entorno limpio | Completada |
| A02 | Definir esquema, carga inicial y catálogo común | RF10, RN01 | SQLite | Alejandro Jimenez | A01 | Cargar dos veces y verificar claves, 686 fichas y 200 recetas sin duplicar | Completada |
| A03 | Preparar operaciones compartidas de saldo y base temporal | RF02, RF09, RNF02 | Inventario | Alejandro Jimenez | A02 | Probar saldo ausente, suma y reversión | Completada |
| A04 | Crear plantilla, navegación y estilos adaptables | RF01, RNF01 | Interfaz | Alejandro Jimenez | A01 | Revisar foco y navegación a 360 y 1280 px | Completada |
| A05 | Implementar altas, consultas, edición y bajas | RF02, RNF03 | Despensa | Alejandro Jimenez | A03, A04 | Validar edición, eliminación y rechazo de negativos | Completada |
| A06 | Mostrar resumen, sugerencia diaria y acceso a faltantes | RF01, RF03, RF06 | Inicio | Alejandro Jimenez | A05, J03 | Contrastar resumen con módulos vacíos y con datos | Completada |
| A07 | Probar rutas, navegación e inventario persistente | RF01, RF02, RF10 | Pruebas de base | Alejandro Jimenez | A06 | Pytest y revisión de navegación tras reinicio | Completada |
| J01 | Calcular coincidencias y mostrar preparación | RF03, RF04 | Recetas | Jorge Saravia | A03, A04 | Verificar orden, 0 %, 50 %, 100 % y pasos | Completada |
| J02 | Asignar, cambiar y retirar recetas por fecha | RF05 | Plan | Jorge Saravia | J01 | Comprobar periodos de 7 y 30 días y límite de una receta | Completada |
| J03 | Agregar necesidades y calcular faltantes | RF06 | Lista | Jorge Saravia | J02 | Dos veces 200 g menos 300 g producen 100 g | Completada |
| J04 | Probar coincidencias, fechas y lista | RF03–RF06, RF10 | Pruebas de planificación | Jorge Saravia | J03 | Pytest con planes vacíos, repetidos y reabiertos | Completada |
| M01 | Crear catálogo, carrito y cálculo de precios | RF07 | Mercado | Diego Toro | A03, A04 | Comprobar que 500 g a Bs 20/kg dan Bs 10 | Completada |
| M02 | Importar faltantes al carrito | RF06, RF07 | Transferencia | Diego Toro | M01, J03 | Repetir transferencia y conservar cantidades mayores | Completada |
| M03 | Registrar dirección, envío, detalle histórico y estado | RF08, RF10 | Pedidos | Diego Toro | M01 | Rechazar dirección vacía y verificar total tras cambiar precio | Completada |
| M04 | Confirmar entrega en una transacción | RF09 | Recepción | Diego Toro | M03, A03 | Recibir 500 g dos veces sobre 100 g deja 600 g | Completada |
| M05 | Probar carrito, pedidos y fallos parciales | RF07–RF10, RNF03 | Pruebas de mercado | Diego Toro | M02, M04 | Pytest con precio manipulado y reversión de varias líneas | Completada |
| I01 | Validar flujo integrado en develop | RF01–RF10, RNF01–RNF05 | Integración | Equipo | A07, J04, M05 | Ejecutar el recorrido de PLAN.md, documentar resultados y errores | Completada |
| R01 | Preparar versión y revisar instrucciones | RF01–RF10 | release/v1.0.0 | Equipo | I01 | Repetir instalación y pruebas, solicitar aprobación de publicación | Completada |
| A08 | Cargar fichas e importar archivos autorizados | P01, RF10 | importar.py | Alejandro Jimenez | A02 | test_importacion, test_reversion_de_importacion, test_catalogo_sin_cargar_despensa | Completada |
| A09 | Migrar saldos y normalizar medidas | P02, P03, RF02 | medidas.py, v2.sql | Alejandro Jimenez | A08 | test_migrar, test_conversion, test_compras, test_rechazo, test_lotes | Completada |
| A10 | Consultar catálogo y operar lotes en móvil | P04, RF02 | despensa, plantillas, CSS y JS | Alejandro Jimenez | A09 | test_busqueda y recorrido de Chrome | Completada |
| A11 | Preparar lectura culinaria y recepción por ficha | P05, RF03, RF09 | catalogo.py | Alejandro Jimenez | A09 | test_contratos | Completada |

A06 presenta la sugerencia cuando hay coincidencias y enlaza la lista calculada por J03. M01 aplica el precio de cada presentación completa. I01 reúne la regresión sobre la integración de develop y los recorridos documentados. R01 cubre la preparación y la solicitud de revisión del [PR #9](https://github.com/rodsaravia22/nouri/pull/9). La instalación limpia y las 118 pruebas aprobadas constan en [VALIDATION.md](VALIDATION.md). Diego Toro aprobó la revisión e1b6b66.

## Cuentas, PWA y administración · RF11–RF32

Dependencia de los módulos integrados. Verificación en test_beta, test_sqlite y las capturas de [validación](VALIDATION.md).

- [x] F401–406 · Copia, recuentos, propietario reservado, esquema v5, índices y validación de integridad.
- [x] F407–413 · Registro, acceso, sesión, CSRF, cierre, consultas por titular y pruebas de aislamiento.
- [x] F414–418 · Perfil, cambio de clave, direcciones, selección principal y checkout.
- [x] F419–425 · Esquema v6, dos plazos, contador, historial, recepción y concurrencia.
- [x] F426–432 · Rol, estadísticas, usuarios, catálogo, seguimiento, auditoría y pruebas.
- [x] F433–438 · Navegación, foco, avisos, movimiento reducido, carga y revisión adaptable.
- [x] F439–444 · Manifiesto, iconos, worker, desconexión, instalación local y política HTTPS en pruebas.
- [x] F445–452 · Cierre con regresión, recuentos, revisión de privacidad, documentación, capturas, comprobación de instalabilidad local, prueba de acceso e informe.

## Ampliaciones sobre cuentas y pedidos · RF33–RF40 y RNF18

- [x] RF34, RF37 · Planificar 7 o 30 días y completar automáticamente el plan mensual, sugerir recetas, calcular opciones económicas y verificar las 886 imágenes de 686 productos y 200 recetas con el registro SHA-256.
- [x] RF35–36 · Cancelar antes de la salida, detener hitos y comprobar la bandeja privada, caducidad por lote y ausencia de duplicados.
- [x] RF33, RF38 · Migrar v9 a v10. Comprobar prueba automática de siete días, renovación de USD 4 mensuales, envío de Bs 15 o Bs 5 según vigencia, congelación, recepción y reactivación.
- [x] RF39–40 · Verificar pantalla de carga, caché pública v5, preferencias, VAPID, cola y autorización del procesador.
- [x] Integrar el PR #8 en develop. Comprobar tarifas, aislamiento y diagnóstico Web Push.
- [x] Preparar release/v1.0.0 desde 5845a9b, repetir instalación y regresión y solicitar revisión hacia main.
- [x] Comprobar HTTPS en PythonAnywhere. Registrar el reporte del usuario sobre iPhone, laptop, recepción automática y Cloudflare Workers cada minuto con HTTP 204.

## Cierre de GitFlow · 16 de diciembre de 2026

- [x] R01 · Verificar la instalación, la regresión y la solicitud de revisión del PR #9. GitHub registra la aprobación de Diego Toro y la integración en main mediante d1d1092.
- [x] Incorporar d1d1092 en develop por avance rápido y comparar su contenido con la revisión aprobada.

La [etiqueta v1.0.0](https://github.com/rodsaravia22/nouri/tree/v1.0.0) identifica el código y la documentación de entrega. La [publicación oficial](https://github.com/rodsaravia22/nouri/releases/tag/v1.0.0) reúne las notas y el enlace a la aplicación.

## Límites de la validación

No hay evidencia de una prueba física en Android ni de la cuota libre del alojamiento. La cuota se comprueba antes de un nuevo despliegue según [DEPLOY.md](DEPLOY.md).
