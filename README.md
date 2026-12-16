# Nouri · Innovation Challenge

**Programación I · [Versión oficial v1.0.0](https://github.com/rodsaravia22/nouri/releases/tag/v1.0.0)**

Alejandro Jimenez · Jorge Saravia · Diego Toro

[Usar Nouri en PythonAnywhere](https://rodsaravia.pythonanywhere.com/) · [Instalar la PWA](PWA.md) · [Validación](VALIDATION.md) · [Notas de entrega](docs/RELEASE-v1.0.0.md)

Nouri ayuda a hogares en Bolivia a decidir qué cocinar y qué comprar. Compara las cantidades de la despensa con los ingredientes de cada receta. El catálogo incluye **686 productos y 200 recetas con 886 fotografías ilustrativas verificadas**. Los [WebP generados con IA](docs/FOTOS.md) se sirven localmente.

## Recorrido para la defensa

1. Abrir la aplicación, observar la pantalla de carga personalizada, registrarse e iniciar sesión. Guardar una dirección ficticia en el perfil. Cada cuenta tiene su propia despensa.
2. Registrar 300 g de arroz y consultar las recomendaciones. Revisar cantidades, pasos y porcentaje de ingredientes suficientes. Las calorías son orientativas.
3. Elegir un plan semanal o mensual (7 o 30 días). Si dos comidas requieren 200 g de arroz cada una, la lista muestra 100 g faltantes. Planificar no descuenta existencias.
4. Transferir la lista al carrito, revisar las presentaciones completas en Mercado y confirmar el total. **Los pagos y las entregas son simulados con fines académicos.**
5. En Mis pedidos, cancelar antes de la salida. En otro pedido elegir la demostración acelerada de 60 segundos, seguir el progreso y confirmar la recepción. La despensa suma el contenido comprado una sola vez. El modo normal dura 35 minutos.
6. Consultar la campana interna. Para recibir Web Push reales, activar el permiso desde el perfil en la PWA desplegada por HTTPS. Cloudflare Workers ejecuta el proceso cada minuto. El usuario confirmó el funcionamiento en iPhone y laptop y la recepción automática en iPhone.

## Acceso y tarifas

| Período | Precio | Envío por pedido |
|---|---|---|
| Prueba automática al registrarse | 7 días gratis | Bs 15 |
| Nouri Plus activo | USD 4 mensuales | Bs 5 |

Programar el pago durante la prueba conserva los días gratuitos. Al vencer sin renovación se congela el acceso principal. Se mantienen los datos, el perfil, los avisos, el historial, la recepción pendiente y la reactivación.

## Entorno

Python 3.12, Flask, Jinja2, SQLite con FTS5 y tablas STRICT (esquema v10, compatible con SQLite 3.37.2), HTML, CSS y JavaScript. El servidor local usa `instance/beta.sqlite3`. Antes de actualizar una base existente, consultar [migraciones](MIGRATIONS.md). Los avisos internos funcionan sin claves Web Push.

## Ejecutar en Windows

Desde la raíz del proyecto en PowerShell, con Python 3.12 instalado, preparar el entorno una sola vez. La instalación inicial requiere internet.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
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

## Equipo y módulos

La tabla reproduce la asignación documentada en [TASKS](TASKS.md). Las ampliaciones sin responsable individual registrado se describen por requisito.

| Integrante | Área | Rama |
|---|---|---|
| Alejandro Jimenez | Arquitectura, interfaz, navegación, inicio y despensa | feature/pantry |
| Jorge Saravia | Recetas, coincidencia, planificación y lista | feature/recipes-planner |
| Diego Toro | Mercado, carrito, pedidos y recepción | feature/market-delivery |

## Documentación SDD

[Problema e hipótesis](DISCOVERY.md) → [Requisitos](SPECIFY.md) → [Plan técnico](PLAN.md) → [Tareas](TASKS.md) → [Validación y capturas](VALIDATION.md).

[Contratos de integración](INTEGRACION.md) · [Despliegue y Cloudflare](DEPLOY.md) · [Seguridad](SECURITY.md) · [Licencia Manrope](nouri/static/Manrope-LICENSE.txt)

## Origen y carga de fichas

Catálogo educativo independiente de Hipermaxi. La revisión de sus [condiciones](https://informacion.hipermaxi.com/terminos-y-condiciones-generales/) y de la tienda pública de La Paz no identificó una exportación o API pública con permiso de reutilización masiva. No se copiaron sus fichas ni imágenes. El listado propio en `nouri/alimentos.txt` aporta 683 alimentos genéricos, con otra presentación de leche y dos ejemplos comerciales. Las referencias para el nombre y tamaño son [PIL](https://farmacorp.com/collections/leches/products/7771259753599) y [Coca-Cola Bolivia](https://www.coca-cola.com/bo/es/brands/coca-cola). Los SKU NOU son internos. Todos los precios iniciales son ilustrativos, incluso cuando aparece una marca. Las categorías de origen nacional o importado son ejemplos, sin certificación de origen ni disponibilidad por tienda.

El catálogo incluido tiene 686 fichas, 11 categorías y 113 combinaciones categoría/subcategoría. Vegetales congelados se repite en dos categorías. Cada ficha y receta dispone de su propia [imagen WebP ilustrativa](docs/FOTOS.md). La búsqueda de la página consulta únicamente las existencias. Agregar abre el catálogo, con selección de marca por filtro o ficha.

Usar SQLite con FTS5 y tablas STRICT. Antes de cambiar de versión detener el servidor y respaldar la base. No usar la aplicación antigua para escribir en la base nueva.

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
