# Validación de la primera fase de Nouri

14 de diciembre de 2026 · Rama feature/pantry · Código validado en 7eba6e3.

## Resultado y reproducción

En Windows con Python 3.12, Flask 3.1.2 y Pytest 8.4.2 se ejecutó desde la raíz del repositorio

```powershell
.\.venv\Scripts\python.exe -m pytest -q --tb=short
```

Resultado final de la suite completa, **61 aprobadas, 0 fallidas en 22,77 s**. Los casos de Pytest crean bases temporales. La prueba de cobertura recorre las 58 páginas del catálogo inicial, comprueba que los SKU no se repiten y que cada imagen declarada responde con un WebP. No evalúa por sí sola la fidelidad visual.

| Alcance | Evidencia y resultado |
|---|---|
| RF01, A01 y A04 | test_inicio y test_navegacion verifican Flask, el estado vacío, enlaces de regreso y avisos de módulos pendientes. |
| RF02, A05 | test_agregar_y_sumar, test_editar_y_persistir y test_borrar_con_confirmacion verifican la suma, edición, cero y borrado confirmado. test_producto_y_sesion comprueba el rechazo de producto inválido y POST sin token. |
| RF10, A02 y A03 | test_inicializacion, test_reversion y test_migrar verifican carga repetida, claves foráneas, reversión y conservación de los saldos al pasar de v1 a v2. La base local devolvió ok en integrity_check y cero filas en foreign_key_check. |
| P01 y P04 | test_importacion, test_reversion_de_importacion, test_catalogo_sin_cargar_despensa, test_busqueda y test_recursos_y_paginacion_completa verifican CSV, JSON, conflicto de SKU, marcas, tildes, categorías, paginación y separación entre catálogo y hogar. |
| P02 y P03 | test_conversion, test_compras, test_lotes, test_rechazo, test_cantidad_invalida y test_limites cubren g, ml, unidades, docenas, envases, remanentes, edición selectiva y cantidades fuera de rango. |
| P05, A11 | test_contratos verifica la suma entre marcas para recetas, exclusión de alcohol y segunda recepción sin incremento. RF03 y RF09 siguen pendientes como flujos completos. |

## Revisión adicional en Chrome

Se ejecutó una comprobación local con Playwright y Chrome sobre otra base temporal. Se registraron 6 L de leche, 2,7 L de aceite, 10 kg de arroz y 60 huevos. El inicio mostró cuatro alimentos. Se volvió a la despensa desde la navegación y se buscó mandarina con su imagen. Se comprobó la ausencia de desbordamiento horizontal de página y diálogo en tarjetas, búsqueda y registro a 360, 390, 430, 768 y 1440 px. Se editó la leche a 3,25 L y se eliminó la fila. El recorrido final terminó sin errores JavaScript detectados.

En el primer intento, Escape limpió la búsqueda sin cerrar el diálogo. La repetición usó Cerrar. Las capturas son de la sesión de prueba, sin datos del hogar del usuario. El guion auxiliar de navegador es local y no forma parte de la suite Pytest.

[Inicio](docs/capturas/inicio.jpg) · [Despensa](docs/capturas/despensa.jpg) · [Registro](docs/capturas/registro.jpg)

## Límites para la revisión

- 686 fichas, 683 alimentos genéricos, 11 categorías, 113 pares de categoría y subcategoría, dos marcas. Hay 146 fichas con imagen de estilo fotográfico y 540 con iconos. Se comparten algunas imágenes entre variantes. Los recursos generados con IA son ilustrativos y no certifican marca, variedad, peso ni apariencia exacta del envase.
- El catálogo es de demostración. Los precios son ilustrativos. No se importó el catálogo de Hipermaxi. Véanse las fuentes y límites en README.
- A06 es parcial. La inspiración no es una recomendación calculada. Tampoco se validaron planificación, lista automática, ventas, pedidos ni reparto como módulos terminados.
- La aplicación se limita a un hogar local. No se ensayaron concurrencia, despliegue productivo ni dispositivos físicos. Las pruebas de anchos corresponden al navegador de escritorio.
- La integración queda pendiente de revisión y aprobación de Jorge Saravia o Diego Toro. Este informe no constituye una aprobación del PR.

## Fase 2 · Validación local del 14 de diciembre de 2026

En feature/recipes-planner se ejecutó .\.venv\Scripts\python.exe -m pytest -q --tb=short con 74 casos aprobados en 38,44 s. Se mantienen los 61 casos anteriores con expectativas actualizadas en test_inicializacion y test_navegacion para las 60 recetas y las dos rutas habilitadas. Los 13 casos de test_recetas.py cubren RF03–RF06 y RF10, incluidos saldos parciales, tres litros de leche, tandas, límites temporales, cambios y reapertura del plan, agregación, propuestas repetidas y conservación del inventario.

Se compararon las filas de productos, fichas, lotes y recetas previas al migrar la base local. Permanecieron los 683 genéricos, las 686 fichas, los 9 lotes y las cinco recetas originales. SQLite devolvió ok en integrity_check y ninguna infracción en foreign_key_check. La base final tiene 60 recetas. Inicio, despensa, recetas, detalle, planificador, lista y mercado respondieron HTTP 200 en el puerto 5050.

### Evidencia visual

En Edge con Playwright y base aislada de demostración se buscó arroz con huevo, se abrió el detalle, se guardaron dos comidas y se volvió a consultar el calendario y la lista. Se comprobó que el plan mensual presenta 30 días. La lista mostró 400 g necesarios, 300 g disponibles y 100 g faltantes de arroz. Se revisaron visualmente las capturas. La anchura del documento coincidió con 360 y 1280 px en las cuatro vistas. Para las capturas móviles largas se amplió la altura para situar la navegación fija al final. Son vistas de navegador, sin validación en un teléfono físico.

| Vista | Escritorio | Móvil |
|---|---|---|
| Recetas | [1280](docs/recetas-1280.jpg) | [360](docs/recetas-360.jpg) |
| Detalle | [1280](docs/detalle-1280.jpg) | [360](docs/detalle-360.jpg) |
| Plan | [1280](docs/plan-1280.jpg) | [360](docs/plan-360.jpg) |
| Lista | [1280](docs/lista-1280.jpg) | [360](docs/lista-360.jpg) |

La propuesta para el carrito se verificó en memoria. La transferencia efectiva depende de M02. Las recetas y sus tiempos son orientativos y no se han probado en cocina. La composición de imágenes representa ingredientes cuando no existe fotografía del plato.

## Fase 3 · 14 de diciembre de 2026

En feature/market-delivery, `.venv/Scripts/python.exe -m pytest -q --tb=short` terminó con **82 passed in 47.37s**. Se conservaron 74 casos y se añadieron ocho. Los casos anteriores de navegación y versión esperan ahora pantallas funcionales y versión 4.

| Requisito | Evidencia en tests/test_mercado.py | Resultado |
|---|---|---|
| RF01–RF06 | test_plan_a_despensa | Dos transferencias conservan un envase por ficha. La receta 4 pasa de 0 a 100 % tras recibir. |
| RF06 | test_leche_y_variantes | 1500 ml requieren dos paquetes de litro. Cambiar de marca al repetir no duplica. |
| RF07 | test_catalogo, test_carrito, test_filtros_precio_y_persistencia | Búsqueda, filtros, orden, bloqueo de alcohol, cantidades, eliminación, confirmación y reapertura correctos. |
| RF08, RF10 | test_checkout | Rechazo de campos vacíos y total manipulado ignorado. Cuatro paquetes a Bs 8 más Bs 10 conservan Bs 42 al cambiar el precio y reabrir. |
| RF09 | test_recibir, test_reversion | Dos paquetes más cuatro quedan en seis litros. Repetir no suma. Un fallo en la segunda línea revierte todo. |

SQLite local pasó de 3 a 4 con integrity_check ok y sin infracciones de claves externas. Comparación exacta con el respaldo de 683 productos, 686 fichas, 10 lotes, 60 recetas, 245 ingredientes y 60 detalles. Planes y días estaban vacíos.

### Capturas de Edge en una base de ensayo independiente

Se añadieron leche, tomate y espinaca y se simularon las entregas. No hubo desbordamiento horizontal en las doce mediciones. Las imágenes de mercado muestran la primera pantalla.

| Pantalla | Escritorio | Móvil |
|---|---|---|
| Mercado | [1280 px](docs/mercado-1280.jpg) | [360 px](docs/mercado-360.jpg) |
| Carrito | [1280 px](docs/carrito-1280.jpg) | [360 px](docs/carrito-360.jpg) |
| Checkout | [1280 px](docs/checkout-1280.jpg) | [360 px](docs/checkout-360.jpg) |
| Seguimiento | [1280 px](docs/seguimiento-1280.jpg) | [360 px](docs/seguimiento-360.jpg) |
| Historial | [1280 px](docs/historial-1280.jpg) | [360 px](docs/historial-360.jpg) |
| Despensa tras recibir | [1280 px](docs/recepcion-1280.jpg) | [360 px](docs/recepcion-360.jpg) |

### Límites

Prototipo local de un hogar. Los datos de entrega permanecen en SQLite, por lo que se deben usar datos ficticios. Los precios son ejemplos y muchas fichas comparten el precio de referencia del catálogo. Las fichas sin foto muestran un icono. No hay cobro, despacho, ubicación ni actualización de precios externos. Las capturas corresponden a Edge en dos anchos y no certifican otros navegadores o dispositivos físicos.

## Cierre local de la fase 3

14 de diciembre de 2026 · Diego Toro · feature/market-delivery. La primera ejecución de cierre dio 82 pruebas aprobadas en 46,20 s. Una consulta adicional a /pedidos/9223372036854775808 reprodujo un OverflowError. Se añadió una comprobación de rango antes de consultar SQLite. Tras reiniciar Flask, el pedido 1 y el mercado respondieron 200 y la consulta fuera de rango devolvió 404.

Ejecución final con Python 3.12.0 y pytest 8.4.2 mediante `.venv/Scripts/python.exe -m pytest --tb=short -ra`. **87 aprobadas en 63,34 s**. Se ejecutaron 28 casos de test_nouri, 33 de test_presentaciones, 13 de test_recetas y 13 de test_mercado.

| Requisito | Comprobación adicional | Resultado |
|---|---|---|
| RF07 | test_catalogo_completo | 58 páginas, 686 identificadores únicos, sin omisiones. |
| RF08 y RF10 | test_pedido_inexistente | GET y POST con 0, 999 ausente y 2 elevado a 63 devolvieron 404. |
| RF07 y RF09 | test_precio_y_recepcion_concurrente | Ficha de ensayo de 500 g a Bs 10 más Bs 10 de envío. Dos sesiones enviaron la recepción simultáneamente. Hubo una acreditación y el saldo pasó de 100 g a 600 g. |

La base del usuario se consultó en modo de solo lectura. Se contaron 686 fichas, 650 comprables en la simulación, 36 restringidas y 60 recetas. SQLite informó integridad correcta y cero errores de claves externas.

En Edge se repitió el recorrido sobre una base independiente inicialmente vacía. La búsqueda PIL y Tetra Pak dio una ficha. Cada compra de leche, tomate y espinaca sumó Bs 43,50 más Bs 10 de envío. Tras las dos entregas se observaron dos pedidos entregados, seis acreditaciones, 8 L de leche, 2 kg de tomate y 500 g de espinaca. Las seis vistas de la tabla anterior y estas dos se capturaron de nuevo en ambos anchos sin desbordamiento horizontal del documento.

| Pantalla | Escritorio | Móvil |
|---|---|---|
| Búsqueda filtrada | [1280 px](docs/busqueda-1280.jpg) | [360 px](docs/busqueda-360.jpg) |
| Pedido entregado | [1280 px](docs/entregado-1280.jpg) | [360 px](docs/entregado-360.jpg) |

La prueba móvil empleó una ventana de Edge de 360 px. El recorrido de planificación se comprobó con el cliente de Flask. La integración en develop y la publicación permanecen pendientes. Administración, autenticación de usuarios, temporizadores y PWA quedan fuera del cierre.
