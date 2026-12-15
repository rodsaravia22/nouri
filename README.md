# Nouri

## Programación I · v1.0.0

[Aplicación](https://rodsaravia.pythonanywhere.com/) · [Validación](VALIDATION.md) · [Instalación en el teléfono](PWA.md) · [Operación y Cloudflare](DEPLOY.md)

Nouri es un proyecto universitario para Bolivia. Conecta la despensa de cada hogar con recetas, planificación y una lista de compras. **Los pagos, las renovaciones y las entregas son simulaciones académicas.** Usa datos ficticios. Las notificaciones Web Push son reales y requieren permiso.

El servidor usa Python 3.12, Flask y SQLite con esquema v10. La PWA utiliza HTML, CSS, JavaScript y la caché pública nouri-publico-v5. El cron de Cloudflare solicita el procesamiento de los avisos cada minuto. La aplicación local funciona con la campana interna sin configurar claves de producción.

Consulta [actualización segura en PythonAnywhere](DEPLOY.md) antes de iniciar sobre una instalación previa. Esta versión conserva las 686 fichas iniciales y amplía el recetario a 200. Prevalece sobre las cifras históricas de las fases anteriores.

El registro activa siete días completos sin tarjeta. Después se requiere Nouri Plus por USD 4 mensuales simulados. El envío cuesta Bs 15 durante la prueba y Bs 5 desde el inicio efectivo de la suscripción mensual pagada. En /plus puedes programar la suscripción y gestionar su renovación. Al vencer se conserva todo y siguen disponibles perfil, avisos, historial, recepción y reactivación. Consulta [Web Push y compatibilidad](PWA.md) para habilitar la entrega fuera de la app. En Mis pedidos abre el seguimiento para cancelar antes de la salida. La campana reúne los avisos internos. En la despensa puedes indicar la caducidad por lote. Al abrir la aplicación se avisa desde tres días antes y al vencer. Las fechas distintas se conservan por separado.

## Recorrido de demostración

Registro e inicio de sesión, perfil y direcciones, despensa privada, recetas, planes, lista, carrito, pedidos simulados y administración por rol. Hay 686 fichas y 200 recetas con estimaciones energéticas orientativas. Hay 36 fichas restringidas para adultos. Las cuentas nuevas empiezan con la despensa vacía.

Antes de iniciar por primera vez en otro equipo con datos, consulta [migración y alta de administrador](MIGRATIONS.md). El entorno local opera en instance/beta.sqlite3 y deja intacta la base v4. [Instalación PWA y configuración WSGI para HTTPS](PWA.md) · [Seguridad](SECURITY.md)

Para revisar la aplicación, crea una cuenta o inicia sesión. Abre Mi perfil desde la inicial. Guarda una dirección ficticia, elige productos en Mercado y selecciona Demostración acelerada en la compra. Comprueba el contador tras recargar y confirma la recepción al minuto. El modo normal tarda unos 35 minutos. Solo los pedidos anteriores sin reloj conservan los controles manuales.

[Validación y capturas](VALIDATION.md) · [Contratos de integración para Jorge y Diego](INTEGRACION.md)

## Ejecutar en Windows

Desde la raíz del proyecto en PowerShell, con Python 3.12 instalado, preparar el entorno una sola vez. La instalación inicial requiere internet.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Iniciar cada sesión con el siguiente comando y abrir [Nouri local](http://127.0.0.1:5054/). Detener con Ctrl+C. Es un servidor de desarrollo local.

```powershell
.\.venv\Scripts\python.exe -m flask --app nouri run --host 127.0.0.1 --port 5054
```

El saludo usa el nombre del perfil. Usa cuentas de prueba y datos ficticios.

Ejecutar las pruebas independientes desde la misma carpeta.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## Archivo histórico de las fases 1–3

Las instrucciones anteriores prevalecen para v1.0.0. Los datos y pasos que siguen describen las versiones anteriores.

### Guía para la demostración

1. En Mi despensa, elegir Agregar y buscar leche. Elegir Paquete de 1 L. Registrar tres completos y 250 ml en otro abierto. La tarjeta indica 3,25 L. Si ya quedaba leche en otra presentación, comprobar también el saldo conjunto.
2. Agregar arroz, elegir Gramo para registrar una cantidad suelta o Bolsa para varios envases. Filtrar por Cereales, granos y pastas. Editar un registro, cancelar una eliminación y después confirmarla. El ingrediente sigue en el catálogo.
3. Volver a Inicio. El contador refleja productos distintos con saldo positivo. Editar a cero conserva la fila sin contarla como disponible. El carrito muestra la cantidad de productos distintos registrados.

## Cómo funciona

- `nouri/__init__.py` crea Flask y registra las rutas de inicio y despensa. Los formularios usan un token de sesión para evitar solicitudes falsificadas.
- `db.py` abre una conexión SQLite por contexto y activa claves foráneas. `schema.sql` y `seed.sql` crean la base inicial con cinco recetas. `v2.sql` y `importar.py` amplían el catálogo y conservan los saldos. Solo una instalación nueva carga ocho saldos ilustrativos. La base local `instance/nouri.sqlite3` está excluida de Git.
- `catalogo.py` comparte productos, saldos y la función `sumar(db, producto_id, cantidad)`. Quien llama confirma la transacción completa. Esto permitirá que un pedido revierta todas sus líneas si una falla.
- `despensa.py` y `medidas.py` convierten medidas compatibles a enteros de hasta nueve cifras. Las altas suman cantidades positivas. La edición sustituye un lote y el borrado requiere confirmación. Las consultas usan parámetros.
- `inicio.py` consulta SQLite para mostrar los contadores. `mercado.py` gestiona la compra y `pedidos.py` el checkout y la entrega. Jinja2 genera HTML en `templates/`. En `static/`, CSS adapta el diseño y JavaScript abre el formulario, actualiza las unidades y pide confirmación. Se necesita JavaScript para los diálogos.
- Las imágenes de estilo fotográfico son originales generadas con IA. La despensa carga WebP locales bajo demanda o un icono de categoría. Manrope se distribuye con su [licencia SIL OFL](nouri/static/Manrope-LICENSE.txt). La aplicación funciona sin servicios externos después de instalar las dependencias.

## Origen y carga de fichas

Catálogo educativo independiente de Hipermaxi. La revisión de sus [condiciones](https://informacion.hipermaxi.com/terminos-y-condiciones-generales/) y de la tienda pública de La Paz no identificó una exportación o API pública con permiso de reutilización masiva. No se copiaron sus fichas ni imágenes. El listado propio en `nouri/alimentos.txt` aporta 683 alimentos genéricos, con otra presentación de leche y dos ejemplos comerciales. Las referencias para el nombre y tamaño son [PIL](https://farmacorp.com/collections/leches/products/7771259753599) y [Coca-Cola Bolivia](https://www.coca-cola.com/bo/es/brands/coca-cola). Los SKU NOU son internos. Todos los precios iniciales son ilustrativos, incluso cuando aparece una marca. Las categorías de origen nacional o importado son ejemplos, sin certificación de origen ni disponibilidad por tienda.

La carga inicial tiene 686 fichas, 11 categorías y 113 combinaciones categoría/subcategoría. Vegetales congelados se repite en dos categorías. Cada ficha y receta inicial dispone de su propia [imagen WebP ilustrativa](docs/FOTOS.md). La búsqueda de la página consulta únicamente las existencias. Agregar abre el catálogo, con selección de marca por filtro o ficha.

Usar SQLite con FTS5 y tablas STRICT. Antes de cambiar de versión detener el servidor y respaldar la base. La versión 2 conserva la tabla antigua como `respaldo_v1` y verifica la igualdad de saldos antes de confirmar. No usar la aplicación antigua para escribir en la base nueva.

### Importación autorizada

Revisar previamente los derechos, la clasificación y el destino alimentario humano de cada registro. Usar UTF-8, encabezado CSV separado por comas o lista JSON de objetos con esas mismas claves. Emplear una combinación admitida de categoría y subcategoría de `alimentos.txt`. Un ejemplo ficticio para una base de prueba sería

```csv
sku,nombre,marca,ingrediente,categoria,subcategoria,formato,contenido,unidad,unidad_base,precio_centavos,fuente,fecha
PRUEBA-800,Leche de ejemplo,,Leche,Lácteos y huevos,Paquete,800,ml,ml,650,Ejemplo local,2026-12-14
```

```powershell
.\.venv\Scripts\python.exe -m flask --app nouri importar .\catalogo.csv
.\.venv\Scripts\python.exe -m flask --app nouri importar .\catalogo.json
```

Elegir un archivo. Usar precio entero por presentación en centavos de Bs. Opcionales: `foto_local` (nombre de un WebP autorizado ya presente en nouri/static), `disponible` (1 o 0) y `tipo` (directo para excluir un ingrediente). Se omiten duplicados, sin actualizar precios existentes. Un error revierte el archivo completo. Para cargas grandes preferir CSV, que se lee fila por fila. Los JSON se leen completos. No versionar archivos privados del proveedor.

## Equipo y responsabilidades previstas

| Integrante | Área | Rama |
|---|---|---|
| Alejandro Jimenez | Arquitectura, interfaz, navegación, inicio y despensa | feature/pantry |
| Jorge Saravia | Recetas, coincidencia, planificación y lista | feature/recipes-planner |
| Diego Toro | Mercado, carrito, pedidos y recepción | feature/market-delivery |

Cada integrante tendrá a cargo las pruebas de su módulo. La distribución describe trabajo previsto.

## Documentación

1. [Descubrimiento](DISCOVERY.md) explica el problema y las hipótesis.
2. [Especificación](SPECIFY.md) define requisitos y ejemplos verificables.
3. [Plan técnico](PLAN.md) propone contratos, datos, interfaz e integración.
4. [Tareas](TASKS.md) asigna dependencias y verificaciones.

## Tecnologías previstas

Python, Flask, Jinja2, HTML5, CSS3, JavaScript vanilla cuando sea necesario, SQLite y Pytest. Control de versiones con Git y GitHub.

## Flujo de trabajo

La versión estable vive en `main`. Los módulos se integran en `develop`. La primera rama de trabajo es `feature/pantry`. Diego trabaja sobre las dos primeras fases integradas en `develop`. Se creará `release/v1.0.0` únicamente tras integrar y validar la aplicación. Consulta el [plan de integración](PLAN.md#integración).

## Revisión de la fase 3

Con Flask en ejecución, abre /mercado, busca PIL y selecciona Tetra Pak. Al pulsar Buscar aparece la leche de 1 L. Agrega cuatro envases a un carrito vacío y verifica Bs 32 de productos y Bs 10 de envío. Completa la entrega con datos ficticios. La confirmación final suma cuatro litros al saldo anterior. Usa una copia de la base para ensayos que no quieras conservar.

La base actual usa la versión 4. Consulta la [guía de migración](INTEGRACION.md) y las [pruebas y capturas](VALIDATION.md#cierre-local-de-la-fase-3). La revisión corresponde a la rama local de Diego y la integración en develop sigue pendiente.
