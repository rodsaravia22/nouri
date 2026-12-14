# Nouri

**Tu mercado, tu cocina, tu tiempo.**

Proyecto final universitario de Programación I para Bolivia. Nouri propone conectar la despensa de un hogar con la elección de recetas, la planificación de comidas y la compra simulada de los ingredientes faltantes.

## Estado

Fase IMPLEMENT · Base local en `feature/pantry`. Inicio y despensa funcionales. Recetas, planificador, mercado, carrito y pedidos muestran avisos de desarrollo. La inspiración culinaria procede de datos de ejemplo y aún no se calcula por coincidencia.

## Ejecutar en Windows

Desde la raíz del proyecto en PowerShell, con Python 3.12 instalado, preparar el entorno una sola vez. La instalación inicial requiere internet.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Iniciar cada sesión con el siguiente comando y abrir [Nouri local](http://127.0.0.1:5050/). Detener con Ctrl+C. Es un servidor de desarrollo para un solo hogar.

```powershell
.\.venv\Scripts\python.exe -m flask --app nouri run --host 127.0.0.1 --port 5050
```

Para personalizar el saludo, definir `$env:NOURI_NOMBRE = "Jorge"` antes de arrancar. El nombre predeterminado es Alejandro. Recargar la página después de reiniciar el servidor para renovar la sesión de formularios.

Ejecutar las pruebas independientes desde la misma carpeta.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## Guía para la demostración

1. Abrir Mi despensa y buscar arroz. La primera carga incluye 300 g. Agregar 200 g muestra 500 g en una única tarjeta.
2. Editar el total a 100 g y recargar. Filtrar por Cereales y granos. Cancelar una eliminación y después confirmarla. El arroz sigue disponible en el selector del catálogo.
3. Volver a Inicio. El contador refleja productos distintos con saldo positivo. Editar a cero conserva la fila sin contarla como disponible. El carrito muestra la cantidad de productos distintos registrados.

## Cómo funciona

- `nouri/__init__.py` crea Flask y registra las rutas de inicio y despensa. Los formularios usan un token de sesión para evitar solicitudes falsificadas.
- `db.py` abre una conexión SQLite por contexto y activa claves foráneas. `schema.sql` define nueve tablas. `seed.sql` carga 16 productos y cinco recetas. La primera inicialización añade ocho saldos ilustrativos. La base local `instance/nouri.sqlite3` está excluida de Git.
- `catalogo.py` comparte productos, saldos y la función `sumar(db, producto_id, cantidad)`. Quien llama confirma la transacción completa. Esto permitirá que un pedido revierta todas sus líneas si una falla.
- `despensa.py` valida enteros de hasta nueve cifras y productos del catálogo. Las altas suman cantidades positivas. La edición reemplaza el total. El borrado requiere confirmación. Las consultas usan parámetros y cada cambio exitoso redirige a la lista.
- `inicio.py` consulta SQLite y sirve también las pantallas pendientes. Jinja2 genera HTML en `templates/`. En `static/`, CSS adapta el diseño y JavaScript abre el formulario, actualiza las unidades y pide confirmación. Se necesita JavaScript para los diálogos.
- Las imágenes de estilo fotográfico son originales generadas con IA. Los campos foto indican posiciones en los mosaicos locales. Manrope se distribuye con su [licencia SIL OFL](nouri/static/Manrope-LICENSE.txt). La aplicación funciona sin servicios externos después de instalar las dependencias.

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

La versión estable vive en `main`. Los módulos se integran en `develop`. La primera rama de trabajo es `feature/pantry`. Las ramas de Jorge y Diego se crearán desde `develop` cuando la base esté integrada y cada uno comience su módulo. Se creará `release/v1.0.0` únicamente tras integrar y validar la aplicación. Consulta el [plan de integración](PLAN.md#integración).
