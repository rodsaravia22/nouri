# Especificación de Nouri · v1.0.0

## Requisitos vigentes · esquema v10

- RF33. Siete días automáticos por cuenta desde el registro. USD 4 mensuales simulados después. Bs 15 por envío en prueba y Bs 5 en el período pagado, calculados por el servidor en checkout. Conservar comprobantes y cancelar la renovación sin interrumpir el mes.
- RF38. Al alcanzar el segundo de vencimiento bloquear las funciones principales incluso por URL y POST. Mantener perfil, solicitudes de datos, avisos, seguimiento, recepción, administración por rol y pago simulado. El pago anticipado respeta los días de prueba.
- RF39. Mostrar la marca al arranque, salida automática cercana a un segundo, movimiento reducido y navegación posterior sin repetir.
- RF40. Web Push voluntario por dispositivo, preferencias por cuenta, cola persistente, claves privadas externas, baja al salir y procesamiento sin páginas abiertas mediante una ejecución cada minuto de Cloudflare. Un HTTP 204 confirma el fin del ciclo. La recepción se valida por separado en el dispositivo. La campana no depende de proveedores.
- RF34. Plus puede completar huecos del mes sin sustituir comidas elegidas, recibir una sugerencia según saldos y priorizar coste total de envases. Mantener el calendario manual anterior.
- RF35. Solo el titular puede cancelar antes de la salida. Una cancelación conserva la fecha, detiene hitos y excluye recepción y ventas.
- RF36. Bandeja por titular con lectura individual y conjunta. Eventos de pedido únicos por paso. Plus avisa de saldo bajo (hasta 100 g, 100 ml o una unidad), agotamiento, faltantes y fin de período. No inferir caducidad sin fechas.
- RF37. 200 recetas distintas con ingredientes vinculados. Mostrar kcal orientativas solo con factores para todos los ingredientes. La aceptación fotográfica completa exige comprobar 686 fichas y 200 platos individualmente, ver docs/fotos.csv.
- RNF18. Migración transaccional desde v7 con respaldo, integridad y reintento seguro. Arranque por sesión de pestaña, movimiento reducido y caché pública sin datos personales.


## Contrato de aceptación

| Requisitos | Resultado exigible |
|---|---|
| RF11 registro, RF12 acceso, RF13 salida | Correo válido y único, credenciales erróneas rechazadas y sesión anterior revocada al salir. |
| RF14 perfil, RF15 direcciones, RF16 aislamiento | Editar datos, elegir una dirección principal y reutilizarla en checkout. Dos titulares independientes no pueden leer ni alterar registros ajenos. |
| RF17 permisos, RF18 contraseña | Registro sin rol privilegiado, acceso administrativo ajeno devuelve 403. Se exige la clave vigente para cambiar correo o clave. |
| RF19 instalación, RF20 caché | Manifiesto standalone, iconos válidos y worker activo. Al desconectar, mostrar aviso genérico sin contenido privado. |
| RF21 entrega, RF22 contador, RF23 demostración | La recarga conserva el plazo. Transiciones a 300, 1200 y 2100 segundos o a 10, 35 y 60 en la demo visible. |
| RF24 historial, RF25 recepción | Registrar los hitos y acreditar una sola vez tras confirmación del titular, incluso con peticiones simultáneas. |
| RF26 panel, RF27 usuarios, RF28 productos | Consultar estadísticas, suspender y reactivar usuarios, crear variantes y editar precio y disponibilidad sin alterar importes históricos. |
| RF29 pedidos, RF30 ventas, RF31 auditoría | Buscar pedidos, consultar líneas y eventos, sumar importes simulados con envío y registrar actor y destino de las ediciones administrativas. |
| RF32 experiencia | Navegación adaptable, avisos en español, controles de foco y alternativa de movimiento reducido. |

RNF06–09 requieren hash scrypt, alcance por usuario, sesión persistente revocable y respaldo consistente. RNF10–13 exigen caché pública limitada, paginación de gestión, foco visible y ausencia de desbordamiento de página entre 320 y 1920 px. RNF14–17 requieren regresión completa, trazabilidad de operaciones, migraciones versionadas y reloj de servidor independiente de la pestaña. Véase [validación](VALIDATION.md).

---

## Antecedentes de las fases 1 a 3

Las secciones siguientes conservan el contexto histórico. Para la beta prevalecen las indicaciones anteriores.

La [validación de fase 1](VALIDATION.md) distingue los requisitos verificados de los objetivos de la versión completa. En el catálogo inicial cada SKU debe aparecer una sola vez al recorrer todas las páginas. Si una ficha declara una imagen, el recurso local debe responder correctamente. Las fichas pendientes conservan un icono de categoría.

## Ampliación aprobada de RF02, RF10 y RN01

Estas reglas amplían el catálogo inicial y sustituyen la restricción de entrada entera para kg y L. Los saldos normalizados siguen siendo enteros.

| ID | Requisito y resultado verificable |
|---|---|
| P01 | Catálogo independiente de al menos 500 alimentos genéricos en 11 categorías. Añadir fichas autorizadas por CSV o JSON no cambia el inventario. Un SKU repetido no duplica la ficha y un conflicto revierte la carga. |
| P02 | Admitir unidad, paquete, bolsa, botella, caja, lata, frasco, bandeja, docena, kilogramo, gramo, litro, mililitro, pack, sachet y Tetra Pak según producto. Dos docenas dan 24 unidades. Rechazar gramos de leche, envases negativos y fracciones de unidad base. |
| P03 | Tres paquetes de leche de 1 L y 250 ml adicionales dan 3250 ml. Dos bolsas de arroz de 5 kg dan 10000 g. Conservar marca y presentación por lote. Editar o borrar un lote mantiene los demás. |
| P04 | Buscar por prefijos de nombre o marca sin tildes, priorizar el nombre exacto y ordenar alfabéticamente. Filtrar por categoría, subcategoría y marca. Servir 12 resultados por página y ofrecer más cuando existan. |
| P05 | Migrar sin perder saldos, incluidos ceros. Agrupar para recetas únicamente fichas aptas. Bebidas alcohólicas solo para mayores de 18 años como catálogo académico, excluidas de recetas, planes y recepción comercial. Repetir la recepción de la misma ficha de un pedido no altera el saldo. |

El catálogo admite únicamente alimentos y bebidas para humanos revisados previamente. Se excluyen los demás rubros y las fuentes sin permiso de reutilización. Ninguna imagen generada representa una fotografía oficial de marca.

Los criterios siguientes se contrastan con [los resultados de validación](VALIDATION.md). Prevalecen las reglas de suscripción y tarifas de RF33.

## Requisitos funcionales y aceptación

| ID | Comportamiento requerido | Criterio verificable |
|---|---|---|
| RF01 | Navegar entre inicio, despensa, recetas, plan y mercado | Desde inicio se abre cada módulo y se vuelve a inicio. Desde plan se llega a la lista y desde mercado al carrito y los pedidos. La sección activa se identifica. |
| RF02 | Registrar, consultar, editar y eliminar alimentos | Registrar 300 g de arroz, editar a 100 g y recargar muestra 100 g en una fila. Eliminarlo lo quita de despensa y mantiene el producto en catálogo. Un valor negativo se rechaza sin modificar el saldo. |
| RF03 | Ordenar recetas por ingredientes suficientes | Con 199 de 200 g de arroz y 2 de 2 huevos se obtiene 50 %. Con 200 g se obtiene 100 %. Una receta al 100 % aparece antes que una al 50 %. |
| RF04 | Consultar detalle de receta | Abrir una receta muestra todos sus ingredientes, cantidades, unidades y pasos en orden. Las existencias permanecen iguales. |
| RF05 | Planificar una receta por día en 7 o 30 días | Con inicio el 1 de abril se incluyen hasta el 7 o el 30 de abril, respectivamente. Reemplazar la receta del día 2 deja una sola asignación. Se rechaza una fecha exterior. |
| RF06 | Generar lista de compras desde el plan y transferirla al carrito | Dos días de 200 g de arroz y 300 g en casa generan 100 g faltantes. Con 400 g la fila desaparece. Transferir dos veces 100 g deja 100 g si el carrito estaba vacío y conserva 150 g si ya tenía 150 g. |
| RF07 | Explorar catálogo y gestionar carrito en Bs | Con al menos 15 productos, añadir 500 g a Bs 20/kg da Bs 10 de subtotal. Cambiar a 250 g da Bs 5. Eliminar la línea deja el carrito vacío. |
| RF08 | Registrar pedido con dirección y simular envío | Con Bs 10 de subtotal, el total es Bs 25 en prueba y Bs 15 con suscripción mensual vigente. Una dirección vacía o un carrito vacío impiden confirmar. Un pedido válido conserva dirección, detalle y total, queda en camino y aún no modifica la despensa. |
| RF09 | Confirmar recepción una sola vez | Con 100 g en casa, recibir 500 g deja 600 g y marca el pedido recibido. Repetir la confirmación mantiene 600 g. Si falla una línea, se revierte toda la recepción. |
| RF10 | Persistir los datos del hogar en SQLite | Reiniciar conserva inventario, recetas, plan, carrito y pedidos. Cambiar un precio del catálogo no altera el detalle ni el total de un pedido previo. |

## Reglas de negocio

- **RN01.** Un hogar y un catálogo compartido. Cada producto mantiene una unidad base entre g, ml y unidad. Mínimo de 15 productos y 5 recetas con ingredientes y preparación. Ninguna cantidad puede ser negativa.
- **RN02.** Coincidencia = 100 × número de ingredientes distintos con existencia suficiente / número de ingredientes distintos requeridos. Sumar requisitos repetidos del mismo producto antes de comparar. Un producto ausente vale cero. No se pondera por peso ni se usa inteligencia artificial.
- **RN03.** Para cada producto, sumar los requisitos de todas las fechas incluidas, incluso si se repite la receta. Restar el inventario una sola vez y mostrar solo diferencias positivas. El plan no reserva ni descuenta existencias. El consumo se registra manualmente.
- **RN04.** Al transferir, cada cantidad queda en el máximo entre lo que ya hay en el carrito y lo que falta. Conservar los demás productos. El usuario puede editar el resultado.
- **RN05.** Precios ilustrativos en bolivianos. Subtotal = precio de referencia × cantidad base / cantidad de referencia. Un kilogramo equivale a 1000 g y un litro a 1000 ml. Añadir una sola vez la tarifa vigente de RF33. Congelar precios, referencias, subtotales y envío al registrar.
- **RN06.** Solo la primera recepción acreditará todas las líneas del pedido. El estado y las cantidades deben cambiar juntos.

## Requisitos no funcionales y restricciones

| ID | Condición de verificación |
|---|---|
| RNF01 | A 360 y 1280 px se completa el recorrido sin desplazamiento horizontal de la página. Los controles tienen nombre, foco visible y funcionan con teclado. |
| RNF02 | Las funciones de cálculo se pueden probar con Pytest sin navegador. Las pruebas de datos usan una base temporal independiente del hogar. |
| RNF03 | Flask valida en servidor cantidades, fechas, productos, dirección y estado. Manipular el precio enviado desde el navegador no cambia el total calculado. |
| RNF04 | El flujo funciona localmente sin cuentas, pagos, reparto real, servicios de IA ni APIs externas obligatorias. Las pantallas de pedido indican que es una simulación y usan direcciones ficticias en la demostración. |
| RNF05 | Código legible para Programación I, organizado en funciones breves con nombres descriptivos. La revisión comprueba que las plantillas no contienen reglas de negocio y que los cálculos tienen ejemplos de prueba. |

## Supuestos propuestos para aprobación

- Usar cantidades enteras en medidas base. Permitir cero en despensa, exigir valores positivos en ingredientes y líneas de compra. Rechazar fracciones de unidad y referencias de precio iguales a cero.
- Ordenar por porcentaje sin redondear y desempatar por nombre. Mostrar el porcentaje redondeado a un decimal. Rechazar recetas sin ingredientes.
- Un plan activo con fecha inicial elegida, días opcionalmente vacíos y ventanas consecutivas de 7 o 30 días. Conservar planes anteriores al crear otro. Permitir retirar una asignación ya cocinada para excluirla del cálculo sin alterar la despensa.
- Redondear cada subtotal al centavo más próximo, con medios hacia arriba, antes de sumar. Vaciar el carrito al registrar correctamente el pedido. Simular el trayecto con dos estados, en camino y recibido, sin temporizador.

## Fase 3 · Precisiones de aceptación

Para RF06 y RF07 se compran presentaciones completas. Si faltan 1500 ml y se eligen envases de 1000 ml, se proponen dos. El precio corresponde al envase del catálogo. No se fracciona una bolsa cerrada. Para RF08 y RF09 se calcula el progreso por tiempo y el titular confirma la recepción. Confirmar, preparar y despachar dejan intacta la despensa. Solo la recepción acredita. Todos los pagos y entregas son simulados.

## Criterios de cierre de RF07–RF10

- RF07. Recorrer todas las páginas debe devolver cada ficha disponible una vez, incluidas las restringidas solo para consulta.
- RF08 y RF10. Una consulta o transición de un pedido inexistente, incluso fuera del rango entero de SQLite, devuelve HTTP 404.
- RF09. Dos sesiones que confirmen simultáneamente el mismo pedido deben dejar una sola recepción por ficha y el mismo saldo que una confirmación individual.
