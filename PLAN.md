# Plan técnico de Nouri

## Cierre por GitFlow · v1.0.0

La rama release/v1.0.0 parte de 5845a9b en develop, con los PR #1 a #8 integrados. El alcance del cierre es documental. Se repiten las pruebas y se verifica el historial antes de solicitar revisión hacia main. La aprobación del PR #8 corresponde únicamente a esa entrega.

Tras la revisión humana del último commit de la rama de release, comprobar que la base siga siendo main y que no existan conflictos ni controles pendientes. Conservar el historial con merge commit, devolver a develop los ajustes de cierre y etiquetar el commit integrado en main. Comprobar ambos historiales antes de publicar las notas. Mantener las ramas y la base de producción intactas.

## Arquitectura del esquema v10

Migrar después del respaldo. Resolver vigencia antes de despachar la ruta. Tratar cada período como [inicio, fin) en segundos UTC con meses calendario de Bolivia. Mantener avisos como fuente de eventos y registrar entregas por dispositivo en la misma transacción. Enviar fuera del bloqueo de escritura. Verificar por separado navegación, cifrado y recepción real. No desplegar ni integrar sin revisión y autorización.

## Antecedente v8

Migrar a v8 antes de habilitar Plus. Conservar pedidos y usuarios, generar períodos y avisos en SQLite y añadir 140 recetas en la misma transacción. Resolver cambios temporales al consultar el servidor. Priorizar notificaciones internas. Revisar en local, solicitar revisión humana y seguir [DEPLOY.md](DEPLOY.md) solo tras integrar.


## Dependencias de la fase 4

1. 4.1 Copiar v4 y validar el cambio de propietario por tabla. Detener la migración ante diferencias.
2. 4.2 Introducir la identidad en Flask y SQLite antes de habilitar rutas privadas.
3. 4.3 Asociar perfil y direcciones al titular para completar checkout.
4. 4.4 Añadir reloj, historial y transacción de recepción sobre pedidos existentes.
5. 4.5 Incorporar gestión y auditoría sobre los datos ya separados.
6. 4.6 Verificar diseño y navegación con un hogar de prueba.
7. 4.7 Instalar el worker limitado a estáticos y validar desconexión y cookies.
8. 4.8 Comparar la copia migrada, ejecutar regresión, documentar evidencias y abrir la beta en local.

La conservación de datos y los controles de acceso son condiciones de entrega. El despliegue externo, la distribución de la PWA y la ampliación fotográfica se evalúan por separado. [Migración](MIGRATIONS.md) · [Seguridad](SECURITY.md)

---

## Antecedentes de las fases 1 a 3

Las secciones siguientes conservan el contexto histórico. Para la beta prevalecen las indicaciones anteriores.

La [guía de integración](INTEGRACION.md) describe las firmas, vistas SQL, rutas y responsabilidades vigentes para la entrega de fase 1. La sección de versión 2 prevalece sobre el diseño inicial. La resolución visual en presentar usa foto_local o el archivo local static/catalogo/SKU.webp y conserva las fotos originales para los alimentos sueltos. El inventario existente no requiere reimportación.

## Ampliación implementada de despensa · versión 2

Esta sección actualiza el modelo inicial de las tablas siguientes. SQLite mantiene `productos` como identidad genérica compatible con las recetas originales. `fichas` registra nombre comercial, SKU único, marca, subcategoría, formato, neto normalizado, importe por presentación, fuente, fecha, disponibilidad, imagen y tipo. La vista `comerciales` añade unidad, categoría y los indicadores de alcohol y aptitud culinaria. El campo fecha queda vacío para datos ilustrativos sin consulta externa.

Cada ficha tiene cero o más `lotes`. La cantidad de envases completos por su contenido más el resto de otro abierto da el total. Se puede registrar un segundo abierto en otro lote. Los registros sueltos guardan contenido 1. Las altas equivalentes sin remanente anterior se acumulan. Los cambios de formato hechos en casa pertenecen al lote y no modifican la presentación vendida. `medidas.py` usa Decimal antes de convertir a g, ml o unidades. La vista `despensa` suma por ingrediente. La migración de `db.py` conserva los identificadores originales, valida los saldos y cambia user_version en una transacción.

- **Jorge.** `catalogo.para_recetas()` devuelve un diccionario de identificador genérico a saldo normalizado de fichas de tipo ingrediente. Un identificador ausente equivale a cero. `saldos()` incluye también consumo directo y bebidas.
- **Diego.** `buscar(filtros)` devuelve página y señal de continuación. `ficha(id)` consulta datos de venta. Verificar disponibilidad y excluir alcohol antes de comprar. `recibir_linea(db, pedido, ficha_id, cantidad)` toma envases completos y utiliza la clave única de recepciones por pedido y ficha. Consolidar por ficha y ejecutar todas las líneas y el cambio de estado en una sola transacción del llamador. Las claves originales de carrito y líneas todavía se basan en producto genérico. Al implementar el mercado deberán adaptarse para varias fichas de un mismo ingrediente por pedido y conservar precios históricos.
- **Búsqueda.** FTS5 indexa los términos normalizados al insertar. Hay índices de marca, subcategoría, categoría, nombre e identificadores relacionados. La interfaz consulta `/despensa/catalogo` por páginas con espera de 180 ms al escribir. Carga las imágenes WebP bajo demanda y conserva el diseño general.
- **Procedencia.** Consultar README para fuentes, carga local, permisos y límites. No existe conexión en tiempo de ejecución con tiendas externas.

## Arquitectura propuesta

Una aplicación Flask renderiza HTML5 con Jinja2. El navegador envía formularios y recibe páginas completas. Las rutas validan entradas y llaman a funciones de negocio. Estas reciben datos simples y delegan la persistencia a consultas SQLite parametrizadas. CSS3 resuelve el diseño adaptable. JavaScript vanilla queda reservado a mejoras opcionales, como previsualizar una cantidad.

Un solo proceso de aplicación y una base local bastan para el hogar de demostración. Separar los cálculos de las rutas permite explicar y probar cada regla de forma independiente.

## Estructura futura

| Ruta prevista | Responsabilidad |
|---|---|
| nouri/__init__.py | Crear Flask, cargar configuración y registrar módulos |
| nouri/db.py, nouri/schema.sql, nouri/seed.sql | Conexión por solicitud, esquema y datos ilustrativos |
| nouri/catalogo.py | Lectura compartida de productos, unidades y precios |
| nouri/inicio.py, nouri/despensa.py | Resumen, navegación y operaciones de inventario |
| nouri/recetas.py, nouri/plan.py, nouri/lista.py | Detalle, coincidencia, calendario y faltantes |
| nouri/mercado.py, nouri/pedidos.py | Catálogo, carrito, importes, registro y recepción |
| nouri/templates/ | Plantilla base y subcarpetas por módulo |
| nouri/static/ | Estilos, fotografías, iconos y mejoras opcionales |
| instance/nouri.sqlite3 | Datos locales excluidos de Git |
| tests/ | Fixtures, pruebas de cálculos, rutas e integración con Pytest |
| requirements.txt, README.md | Dependencias e instrucciones reproducibles cuando exista la aplicación |

## Modelo relacional

Las claves id son enteras. Los campos terminados en _id referencian la tabla correspondiente. Las parejas indicadas como clave evitan filas duplicadas. Se activarán las claves foráneas en cada conexión.

| Tabla | Clave | Otros campos y restricciones |
|---|---|---|
| productos | id | nombre único, unidad_base, referencia positiva, precio_centavos no negativo, foto |
| despensa | producto_id | cantidad no negativa |
| recetas | id | nombre, preparación ordenada, foto |
| ingredientes | receta_id + producto_id | cantidad positiva |
| planes | id | inicio en fecha ISO, duración de 7 o 30, activo con índice único parcial para el valor verdadero |
| dias_plan | plan_id + fecha | receta_id, fecha dentro del intervalo validada en servidor |
| carrito | producto_id | cantidad positiva |
| pedidos | id | fecha, dirección, estado, envío_centavos, total_centavos, recibido_en opcional |
| lineas_pedido | pedido_id + producto_id | nombre, unidad, cantidad, referencia, precio_centavos y subtotal_centavos históricos |

Un producto tiene como máximo una fila en despensa y una en carrito. Recetas y productos se relacionan muchos a muchos mediante ingredientes. Cada plan contiene varias fechas y cada fecha asignada apunta a una receta. Un pedido agrupa líneas que conservan la referencia al producto. Impedir borrar productos referenciados o cambiar su unidad base. Quitar de despensa solo elimina la fila de inventario.

La lista se calcula al consultarla, sin tabla propia. El catálogo inicial compartirá identificadores entre los módulos. La carga inicial debe poder repetirse sin duplicar datos ni reiniciar saldos. Se propone incluir arroz y huevos para reproducir los ejemplos.

## Contratos entre módulos

Los nombres son propuestas de funciones Python internas. Las cantidades se intercambian en la unidad del catálogo y los importes en centavos de Bs.

| Proveedor | Entrada → salida | Consumidor y garantía |
|---|---|---|
| Catálogo | identificador → nombre, unidad, referencia, precio y foto | Todos usan el mismo identificador. Producto desconocido produce error. |
| Despensa | consulta → diccionario de producto a cantidad | Inicio, recetas y lista leen el saldo actual. Ausencia equivale a cero. |
| Recetas | receta y saldos → detalle, suficientes, total y porcentaje | Inicio y recetas ordenan con RN02. Plan usa los requisitos completos. |
| Plan | plan activo → asignaciones por fecha con ingredientes | Lista agrega por producto antes de restar saldos. Sin plan devuelve lista vacía. |
| Lista | asignaciones y saldos → faltantes positivos por producto | Mercado vuelve a calcular al transferir y combina con RN04. |
| Mercado | carrito y dirección → pedido con líneas y total | Pedidos usa precios de servidor y aplica RN05. |
| Despensa | conexión, producto y cantidad recibida → nuevo saldo | Pedidos reutiliza la conexión abierta. La operación de inventario no confirma la transacción por su cuenta. |
| Pedidos | identificador → recibido o ya recibido | Inicio y despensa vuelven a leer los saldos. Un identificador inexistente devuelve error. |

### Operaciones críticas

1. **Registrar.** En una transacción validar dirección y carrito, leer precios, calcular cada línea con aritmética decimal y guardar cabecera y detalle. Vaciar el carrito y confirmar juntos. Ante error conservar el carrito.
2. **Recibir.** En una transacción intentar cambiar a recibido solo el pedido en camino. Si ninguna fila cambia, distinguir entre inexistente y ya recibido, sin sumar. Si cambia una, agregar todas las cantidades a despensa y confirmar. Cualquier fallo revierte también el estado.
3. **Navegar.** Usar GET para lecturas y POST para cambios con protección frente a solicitudes falsificadas. Redirigir tras el éxito. Ante datos inválidos conservar los campos y mostrar un mensaje junto al control.

## Interfaz

Diseñar primero para móvil. En inicio, mostrar un resumen de despensa, la receta del día, recomendaciones y acceso a faltantes. La barra inferior incluye Inicio, Despensa, Recetas, Plan y Mercado. La lista se abre desde Plan y el carrito y los pedidos desde Mercado. En escritorio, ampliar a columnas y trasladar la navegación a la cabecera.

| Color | Uso |
|---|---|
| Verde bosque #234D38 | Encabezados, navegación activa y botones destacados |
| Verde principal #367C54 | Acciones y enlaces |
| Verde suave #DCE9D9 | Selección y fondos secundarios |
| Crema #F8F7F2 | Fondo general |
| Blanco #FFFFFF | Tarjetas y superficies |
| Texto principal #202B24 | Lectura y etiquetas |

Usar tipografía moderna del sistema, tarjetas redondeadas, espacio generoso, iconos lineales con etiquetas y fotografías locales de alimentos con permiso de uso y texto alternativo. Indicar coincidencias con porcentaje y cantidades, además del color. Para 30 días, agrupar por semana en móvil. Incluir estados vacíos, foco visible, controles táctiles de al menos 44 px y confirmación de eliminación. Mostrar precios en Bs, envío separado y aviso de simulación antes del pedido.

## Integración

1. Partir de la documentación en `main`, crear `develop` desde ella y luego `feature/pantry` desde `develop`. Al recibir las instrucciones de diseño y programación, preparar Flask, esquema, catálogo, datos de ejemplo e inventario en la rama de Alejandro. Coordinar los datos con Jorge y Diego.
2. Revisar y fusionar A01–A04 en `develop`. Alejandro continúa con despensa e inicio. Cuando cada integrante comience su módulo, crear su rama desde la base integrada en `develop`. Jorge trabajará en `feature/recipes-planner` y Diego en `feature/market-delivery`.
3. Integrar entregas pequeñas en `develop` por revisión. Coordinar cambios al esquema con Alejandro. Conectar la transferencia cuando estén listos lista y carrito. Verificar el recorrido completo antes del cierre.
4. Crear `release/v1.0.0` desde el commit de `develop` que haya superado la validación integrada I01. Aplicar solo correcciones de cierre y repetir las pruebas. Tras aprobación, integrar en `main`, etiquetar v1.0.0 y devolver correcciones a `develop`.

Publicar únicamente las ramas, etiquetas y cambios autorizados.

## Estrategia de pruebas

- **Unitarias.** Pytest parametrizado para suficiencia exacta, parcial y nula, empates, suma de días, máximo del carrito, precios por kg, litro y unidad, y redondeo de medio centavo.
- **Integración.** Usar cliente de pruebas Flask con SQLite temporal por caso. Verificar claves, fechas límite, entradas inválidas, persistencia al reabrir, precio histórico, doble confirmación y reversión tras un fallo en la segunda línea.
- **Recorrido.** Registrar 300 g, planificar dos veces 200 g, transferir dos veces el faltante de 100 g, pedir, recibir dos veces y comprobar 400 g finales antes del consumo manual.
- **Interfaz.** Revisar RNF01 en móvil y escritorio, textos de simulación, estados vacíos y navegación por teclado. Registrar resultados reales y pendientes en cada revisión. El informe vigente está en [VALIDATION.md](VALIDATION.md).

## Fase 3 · Diseño implementado

M01 y M02 reutilizan la vista comerciales y el índice FTS5. La consulta pagina de doce en doce. El carrito guarda envases por ficha. La lista agrupa las necesidades por ingrediente y resta el saldo del hogar una vez. Se resta también la cobertura del carrito y se redondea hacia arriba solo la diferencia positiva. El usuario puede omitir ingredientes.

M03 conserva cantidades, nombres, formato, contenido, unidad, precio y subtotal al confirmar. Cada presentación tiene precio propio en centavos. El servidor multiplica enteros y añade 1500 centavos en prueba o 500 durante el período mensual pagado. M04 usa una transacción de escritura para comprobar la etapa, acreditar y cerrar el pedido. M05 se documenta en VALIDATION.md.
