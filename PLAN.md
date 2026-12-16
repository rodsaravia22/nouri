# Plan técnico de Nouri

## Cierre por GitFlow · v1.0.0

La rama `release/v1.0.0` partió de `5845a9b` en develop, con los PR #1 a #8 integrados. Diego Toro aprobó el último commit de esa rama, `e1b6b66`, e integró el [PR #9](https://github.com/rodsaravia22/nouri/pull/9) en main el 16 de diciembre de 2026. Develop avanzó hasta el mismo commit de integración, `d1d1092`.

Las correcciones de cierre se integran mediante un PR documental hacia main. Develop incorpora el mismo historial por avance rápido. La etiqueta [v1.0.0](https://github.com/rodsaravia22/nouri/releases/tag/v1.0.0) identifica la revisión final de main. La publicación en GitHub es independiente del despliegue en PythonAnywhere.

## Arquitectura del esquema v10

Migrar después del respaldo. Resolver vigencia antes de despachar la ruta. Tratar cada período como [inicio, fin) en segundos UTC con meses calendario de Bolivia. Mantener avisos como fuente de eventos y registrar entregas por dispositivo en la misma transacción. Enviar fuera del bloqueo de escritura. Verificar por separado navegación, cifrado y recepción real. No desplegar ni integrar sin revisión y autorización.

## Flujo de datos

| Requisitos | Implementación | Decisión de diseño |
|---|---|---|
| RF01–02, RF10, P01–05 | inicio, importar, medidas, catalogo y despensa | Las fichas comerciales identifican envases. Los lotes conservan presentación y caducidad. El saldo culinario agrupa por ingrediente en g, ml o unidades. |
| RF03–06, RF34, RF37 | recetas, energia, plan y lista | Se comparan cantidades suficientes, se agregan las necesidades de 7 o 30 días y se descuenta el saldo una vez. |
| RF07–09, RF21–25, RF35 | mercado, pedidos y delivery | El servidor calcula envases e importes en centavos, conserva el precio histórico y acredita todas las líneas en una transacción. |
| RF11–18, RF26–31, RF33, RF38 | auth, perfil, admin y plus | La sesión determina el titular. La vigencia controla el acceso y la tarifa. El panel requiere rol administrativo. |
| RF19–20, RF32, RF36, RF39–40 | pwa, plantillas, sw.js y push | La PWA limita la caché a recursos públicos. La campana funciona sin permiso Web Push. Cloudflare Workers invoca el procesador cada minuto. |

## Integración

Los PR [#1](https://github.com/rodsaravia22/nouri/pull/1), [#2](https://github.com/rodsaravia22/nouri/pull/2) y [#3](https://github.com/rodsaravia22/nouri/pull/3) conectaron despensa, planificación y mercado. Los PR #4 y #5 incorporaron cuentas, PWA y compatibilidad de migraciones. Los PR #6 a #8 completaron el recetario, Plus, avisos y tarifas. [Tareas y dependencias](TASKS.md) · [Contratos](INTEGRACION.md).

## Verificación integrada I01

Seguir el [recorrido de defensa](README.md#recorrido-para-la-defensa) con datos ficticios. Contrastar el saldo antes y después de recibir, repetir la confirmación y comprobar el aislamiento con otra cuenta. Probar vencimiento y renovación con reloj controlado. Ejecutar pytest, comparar el registro de imágenes y comprobar integridad en una base temporal. Consultar [resultados y límites](VALIDATION.md) y el [procedimiento de actualización](DEPLOY.md).
