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
