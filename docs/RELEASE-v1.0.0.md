# Nouri v1.0.0 — Lanzamiento oficial

**Programación I · Innovation Challenge**

Alejandro Jimenez · Jorge Saravia · Diego Toro

[Abrir Nouri](https://rodsaravia.pythonanywhere.com/) · [Instalar la PWA](https://github.com/rodsaravia22/nouri/blob/v1.0.0/PWA.md) · [Guía para la defensa](https://github.com/rodsaravia22/nouri/blob/v1.0.0/README.md)

Nouri conecta la despensa del hogar con la planificación de comidas y la compra de ingredientes faltantes. Es una PWA universitaria para Bolivia. Los pagos y las entregas son simulaciones académicas.

## Incluye

- Despensa privada con presentaciones comerciales, conversiones y caducidad por lote.
- 686 productos y 200 recetas con imágenes locales y estimaciones energéticas orientativas.
- Planificación semanal y mensual, recomendaciones y lista de compras según las existencias.
- Registro, autenticación, perfiles y congelación al vencer sin renovación.
- Mercado y carrito con presentaciones completas. Nouri Plus con siete días de prueba automática y mensualidad simulada de USD 4. Envío de Bs 15 durante la prueba y Bs 5 con el período mensual activo.
- Seguimiento, cancelación antes de la salida y recepción que acredita el inventario una sola vez.
- Administración por rol, avisos internos y Web Push opcional por dispositivo.
- PWA instalable con pantalla de carga personalizada.

## Tecnologías

Python 3.12, Flask, Jinja2 y SQLite con esquema v10. La interfaz utiliza HTML, CSS y JavaScript. PythonAnywhere sirve la aplicación por HTTPS. Cloudflare Workers ejecuta el procesamiento de avisos cada minuto.

## Validación

- 118 pruebas aprobadas y 0 fallidas en 147,27 segundos en un entorno limpio con Python 3.12.0 y SQLite 3.42.0. Una ejecución anterior también aprobó los 118 casos con SQLite 3.37.2.
- 886 imágenes WebP verificadas mediante SHA-256. Son ilustraciones generadas con IA. Las estimaciones energéticas son orientativas.
- Base temporal con integridad correcta y sin infracciones de claves externas. La consulta pública por HTTPS devolvió HTTP 200.
- El usuario confirmó el funcionamiento en iPhone y laptop, la recepción automática de Web Push en iPhone sin comandos manuales y la respuesta HTTP 204 de Cloudflare. El 204 acredita el ciclo del procesador. La recepción física se confirmó por separado.

[Informe de validación](https://github.com/rodsaravia22/nouri/blob/v1.0.0/VALIDATION.md) · [Tareas y responsables](https://github.com/rodsaravia22/nouri/blob/v1.0.0/TASKS.md) · [PR de entrega](https://github.com/rodsaravia22/nouri/pull/9)
