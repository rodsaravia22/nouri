# Guía de integración de la base de Nouri

## Contrato vigente · SQLite v10

Las fases anteriores se conservan como registro técnico. V8 incorporó períodos, avisos y cancelación. V9 separó lotes por fecha de caducidad. V10 añadió prueba automática, asociación de dispositivos, preferencias y cola de envío. Ver [migraciones](MIGRATIONS.md).

Flask autoriza por titular, rol y vigencia. La tarifa de mercado.tarifa se obtiene del período efectivo en el servidor, con 1500 centavos durante la prueba y 500 con Plus mensual. Los pedidos conservan su propio importe. La recepción de pedidos anteriores continúa disponible con la cuenta congelada.

El perfil gestiona permisos y pruebas por POST /push con sesión y CSRF. El programador solo invoca POST /interno/avisos por HTTPS con autorización de servicio. Ver [contrato de Cloudflare](DEPLOY.md#cloudflare).

## Antecedentes del esquema v7

La fábrica usa instance/beta.sqlite3. Ver [procedimiento de copia](MIGRATIONS.md) antes del primer inicio sobre una instalación v4. No accedas directamente a las tablas de otro titular.

- v5 introduce usuarios, intentos, direcciones y usuario_id en lotes, planes, carrito y pedidos. La vista despensa agrupa por usuario_id y producto_id. carrito tiene clave compuesta de usuario y ficha. Solo puede haber una dirección principal y un plan activo por titular. El propietario 1 se reserva para el hogar anterior.
- g.usuario se resuelve en auth.acceso. SQLite titular() devuelve su id o NULL fuera de sesión. Todas las lecturas y escrituras personales deben limitarse por usuario_id=titular(). Los hijos dias_plan, lineas_pedido, recepciones e historial_pedido se consultan tras validar su padre. Especifica el propietario al insertar. Los valores predeterminados de migración no sustituyen este requisito.
- Conserva productos.id, fichas.id, SKU y las unidades normalizadas. Usa catalogo.saldos() y para_recetas() para inventario. Las fotografías pasan por catalogo.presentar(). Mantén los importes en centavos y la referencia de cada línea inmutable.
- v6 añade inicio_utc y duracion a pedidos. Usa delivery.sincronizar() antes de leer y delivery.actualizar(db) dentro de una transacción existente. La etapa 0–3 determina el progreso y estado recibido identifica la confirmación. historial_pedido usa (pedido_id,paso). Las horas se presentan en UTC−4. El historial anterior conserva solo fechas conocidas.
- v7 registra actor, acción y destino administrativo en auditoria. Reserva el alcance global de sincronización y estadísticas para admin. El panel consulta pedidos y eventos. El titular confirma la recepción.
- GET y POST /login, /registro, /perfil. POST /salir y /direcciones. GET /checkout?ubicacion=ID y POST /checkout con modo normal o demo. GET /admin, /admin/usuarios, /admin/productos y /admin/pedidos. POST /admin/usuarios/ID y /admin/productos/ID. Todos los POST incluyen el token csrf de sesión.
- Reutiliza base.html, ui.html, tienda.html y beta.css. El documento de acceso también importa pwa.html. Los recursos privados quedan fuera de sw.js. [Guía PWA](PWA.md).
- Ejecuta la suite desde la raíz con el comando del README. tests/__init__.py prepara exclusivamente el hogar de los casos históricos. Para pruebas nuevas crea la app de nouri con DATABASE temporal y registra cada cliente como en tests/test_beta.py.

---

## Antecedentes de las fases 1 a 3

Las secciones siguientes conservan el contexto histórico. Para la beta prevalecen las indicaciones anteriores.

## Revisar y comenzar

Cada integrante debe usar su propia sesión de GitHub y su propia identidad Git. Para revisar antes del merge, clonar el repositorio y consultar la rama publicada. Si ya hay una copia local, revisar git status y usar git fetch origin en ella.

```powershell
git clone https://github.com/rodsaravia22/nouri.git
cd nouri
git switch feature/pantry
git var GIT_AUTHOR_IDENT
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m flask --app nouri run --host 127.0.0.1 --port 5050
```

Abrir http://127.0.0.1:5050/ y seguir [la validación](VALIDATION.md). Revisar el diff del PR desde la cuenta propia, comunicar los hallazgos y aprobar solo si corresponde. Esperar a que el responsable integre el PR en develop. Al iniciar su módulo, cada integrante ejecutará git fetch origin y solo la línea que le corresponda.

```powershell
# Jorge
git switch --no-track -c feature/recipes-planner origin/develop
# Diego
git switch --no-track -c feature/market-delivery origin/develop
```

No compartir la carpeta instance ni copiar credenciales. Si cambia la identidad o el correo de Git, configurarlos en el clon personal. Publicar el trabajo propio en su rama y solicitar revisión hacia develop.

## Inicialización y datos

Flask descubre nouri.create_app. La factoría acepta una configuración opcional con DATABASE, DEMO, NOMBRE y TESTING. Una ruta SQLite vacía crea el esquema de schema.sql y las semillas de seed.sql, después ejecuta v2.sql y la carga de alimentos.txt desde importar.py. DEMO=False en la primera inicialización evita los ocho saldos de ejemplo. Para pruebas usar una ruta temporal, no :memory:, pues cada contexto abre su propia conexión. Se necesita SQLite con STRICT y FTS5.

db.conexion() entrega una conexión sqlite3.Row por contexto Flask, con claves externas activas. db.cerrar libera el recurso al terminar. Usar parámetros SQL y una única transacción del llamador por operación. La base local es instance/nouri.sqlite3. Para un cambio de esquema futuro preparar una migración versionada posterior a user_version 2 y probar tanto la actualización como una instalación limpia. Modificar solo schema.sql no actualiza bases existentes.

| Entidad | Identidad y relaciones |
|---|---|
| productos | id identifica el alimento genérico. nombre_normalizado es único. unidad_base es g, ml o unidad. Mantener los identificadores referenciados por las recetas. |
| fichas | id comercial local, sku único de intercambio, producto_id apunta a productos. Varias marcas, formatos y contenidos comparten un genérico. Incluye precio_centavos por presentación, tipo, fuente, fecha, marca, subcategoría, foto_local y disponible. |
| comerciales y busqueda | Vista de fichas con datos del genérico e indicadores apto y alcohol. Índice FTS5 alimentado por inserciones. Si en el futuro se cambia o borra una ficha, sincronizar el índice. |
| lotes | id de registro doméstico, ficha_id, formato, contenido individual normalizado, cantidad de envases completos y resto. total se genera en SQLite. No actualizar total manualmente. |
| despensa y respaldo_v1 | despensa es una vista de lectura agrupada por producto_id. respaldo_v1 conserva la tabla previa y no se consulta para el saldo actual. |
| recetas e ingredientes | recetas.id se asocia a productos.id mediante la clave doble receta_id y producto_id de ingredientes. cantidad positiva siempre en unidad base. |
| planes y dias_plan | planes.id tiene inicio ISO, duración 7 o 30 y un único activo. Cada pareja plan_id y fecha apunta a una sola receta. Validar el intervalo en servidor. |
| carrito y lineas_pedido | Hoy la clave del carrito es producto_id. En líneas es pedido_id con producto_id. Ambas tienen ficha_id opcional. Antes de vender variantes simultáneas migrar las claves a ficha_id y a pedido_id con ficha_id. Conservar nombre, unidad, referencia, precio y subtotal históricos. |
| pedidos y recepciones | pedidos.id identifica dirección, fecha, estado, envío, total y recepción. recepciones identifica la pareja pedido_id y ficha_id para impedir una segunda acreditación. |

## Jorge · lectura para recetas y planificación

Dentro de un contexto Flask importar desde nouri.catalogo las funciones producto, saldos y para_recetas. producto(id) devuelve una fila genérica o None. saldos() devuelve todas las cantidades por id genérico. para_recetas() conserva solo las fichas de tipo ingrediente. Leer con disponibles.get(producto_id, 0). Nunca usar ficha_id, SKU o nombre como clave de ingredientes. Consultar una sola vez por cálculo, sin descontar consumo ni modificar inventario.

Ejemplo con una única ficha de tres envases de 1 L y un resto de 250 ml. El genérico leche recibe 3250 ml. Otra marca aporta 900 ml y el saldo se convierte en 4150 ml. Comparar cada requisito completo con ese saldo. Para el plan sumar las necesidades por genérico y restar las existencias una sola vez. Eliminar bebidas alcohólicas del universo elegible. Acordar con Diego la selección de una ficha compatible antes de convertir faltantes en envases. Un faltante en gramos no equivale al número de bolsas.

## Diego · catálogo y recepción

- buscar(filtros, inventario=False, limite=12) devuelve (filas, hay_mas). Admite q, pagina desde 1, marca, categoria y subcategoria. Los resultados incluyen imagen resuelta, opciones, contenido, unidad_base, SKU, precio e identificadores. Con inventario=True añade lote, neto, envase, cantidad, resto y total. productos() devuelve los genéricos completos, evitarlo para la búsqueda interactiva.
- ficha(id) devuelve la fila comercial o None. Usar presentar(fila) para obtener imagen y formatos. Verificar disponible y alcohol antes de admitir compras. Mantener importes en centavos. El precio comercial se aplica al contenido de la ficha, no necesariamente a un kg o litro.
- medidas.normalizar(valor, unidad, base) usa Decimal y devuelve enteros exactos. 1 kg equivale a 1000 g y 1 L a 1000 ml. Una docena equivale a 12 unidades. medidas.calcular(datos, ficha) devuelve formato, contenido, cantidad y resto. En venta suelta la cantidad ya está normalizada y el contenido vale 1. mostrar(n, base) es solo para presentación.
- guardar(db, ficha_id, formato, contenido, cantidad, resto, lote=None) requiere medidas ya validadas. sumar(db, producto_id, cantidad) es para ajustes genéricos en unidad base. No usarla para repetir una recepción.
- Para un pedido abrir una transacción, comprobar que esté en camino y que las líneas le pertenezcan, consolidar por ficha y llamar una vez a recibir_linea(db, pedido_id, ficha_id, cantidad) por cada ficha. cantidad cuenta presentaciones comerciales completas. Devuelve True si acreditó y False si ya se registró. El llamador controla el estado, fecha, validación del pedido y confirmación o reversión conjunta. La función auxiliar no sustituye al módulo de pedidos. Si falla cualquier línea deshacer toda la operación.

## Rutas y componentes compartidos

| Método y ruta | Contrato |
|---|---|
| GET / | inicio.inicio consulta el saldo positivo y las recetas con foto. El procesador compartido añade fecha y contador del carrito. |
| GET /despensa | despensa.lista devuelve HTML con inventario y filtros. |
| GET /despensa/catalogo | JSON con productos y mas. Parámetros equivalentes a buscar. Ejemplo /despensa/catalogo?q=leche&pagina=1. |
| POST /despensa/agregar, /despensa/editar y /despensa/eliminar | Formulario con csrf y producto, que aquí es el id de ficha. Para editar o eliminar enviar lote. Para eliminar incluir confirmar=si. Para cantidades usar formato, cantidad, contenido, unidad, resto y unidad_resto según corresponda. Con Accept application/json se devuelve ok o error de validación. Los errores HTTP generales pueden devolver HTML. |
| GET /recetas, /planificador, /mercado, /carrito y /pedidos | Vistas temporales de inicio.pendiente. El plan acepta dias=7 o dias=30. Sustituirlas con rutas específicas de cada Blueprint y registrar esos módulos en create_app. |

Las plantillas extienden base.html y definen el bloque contenido. Pasar activo con el identificador del menú y titulo para la pestaña. ui.html aporta icon(nombre) y simbolos(). Para alimentos usar la ruta static de imagen resuelta con carga diferida y el icono de categoría si falta. Reutilizar .card, .btn, .row, .grid, .link y .vacio en nouri.css. Mantener foco visible, navegación inferior y barra lateral. El script app.js contiene lógica específica de despensa, por lo que los futuros diálogos deben tener inicialización independiente. Todo POST debe incluir session.csrf y un GET inicial para establecer la sesión. Tras reiniciar Flask recargar las vistas abiertas.

## Fase 2 · J01 a J04 · versión 3

Esta sección sustituye las referencias anteriores a las rutas provisionales de recetas y plan. Al iniciar Flask, después de v2, recetas.migrar ejecuta una transacción. Crea detalles_receta, añade dias_plan.tandas con valor inicial 1 y carga recetario.txt. Las primeras cinco filas amplían las recetas existentes. Para las restantes se resuelve el nombre normalizado y la unidad al cargar. Las consultas posteriores usan producto_id. Las imágenes proceden de platos.png y de los recursos locales ya presentes en el catálogo de Nouri. Si falta una imagen se muestra un símbolo del plato.

GET /recetas admite q, categoria, minimo y tiempo. GET /recetas/<id> admite tandas de 1 a 6. Se escala por recetas completas para mantener enteras las unidades. El tiempo es una estimación para la tanda original. El agua de cocción se considera disponible. La disponibilidad se vuelve a calcular al consultar la página.

GET /planificador permite previsualizar inicio (ISO) y dias (7 o 30). Cada combinación identifica un plan independiente. POST con csrf, plan (id activo o 0), inicio, dias y accion permite activar, guardar o quitar. Guardar requiere fecha, receta y tandas. Quitar requiere fecha y el plan activo. Cambiar de rango conserva los planes anteriores. GET /lista muestra solo el plan activo.

### Interfaz para Diego · M02

En contexto Flask, nouri.lista.faltantes() devuelve una lista de diccionarios con producto_id, nombre, categoria, unidad_base, necesario, disponible, falta y opciones. Cada opción ofrece id de ficha, producto_id, nombre, marca, formato, contenido y envases mínimos redondeados hacia arriba. Son alternativas entre sí. Confirmar la selección comercial antes de crear líneas. Una bolsa de 5000 g puede cubrir una falta de 100 g y la necesidad sigue siendo 100 g.

nouri.lista.para_carrito(actual) recibe y devuelve un diccionario de producto_id a cantidad en unidad base. Para cada falta conserva el máximo entre el valor existente y el necesario. Repetir la operación con el mismo plan e inventario conserva el resultado. Mantiene otros productos y no escribe en SQLite. Diego debe aplicar la propuesta dentro de su transacción y validar fichas, cantidades y disponibilidad. La persistencia de la transferencia queda en M02.

## Fase 3 · Guía de integración de Diego

Esta sección actualiza las rutas provisionales y el esquema anterior. Antes de integrar, cerrar Flask y respaldar instance/nouri.sqlite3 con SQLite. Probar la rama en una copia, ejecutar python -m pytest -q y revisar las capturas. No reemplazar la base del hogar por una base de demostración. El primer arranque aplica v4 después de recetas.migrar. No ejecutar el SQL a mano. Se conservan carrito_v3 y lineas_v3 como respaldo. La conversión heredada supone cantidades base y usa la primera ficha del genérico cuando falta el identificador. Revisar manualmente pedidos antiguos con presentaciones ambiguas antes de recibirlos. La base local de referencia no contenía pedidos ni carrito.

- GET /mercado admite q, categoria, subcategoria, formato, orden y pagina. GET /carrito devuelve el resumen y POST acepta agregar, mas, menos, quitar, vaciar con confirmación o lista. En lista cada campo vincula un producto_id a una ficha compatible u omitir. El servidor vuelve a leer faltantes y aplica RN04 considerando todas las variantes.
- GET y POST /checkout requieren carrito para confirmar. El alta y el vaciado son atómicos. GET /pedidos muestra el historial y GET /pedidos/<id> el detalle. Los POST requieren CSRF.
- POST /pedidos/<id> recibe la etapa observada. etapa 0, 1, 2 y 3 representa confirmado, preparación, camino y entregado. El campo heredado estado conserva en_camino para pedidos abiertos y recibido al cerrar. Para mostrar el avance usar etapa. Cada línea tiene clave pedido + ficha. recibir_linea acredita una sola vez y comparte transacción con el cambio de estado. Si cambia el contenido de una ficha se bloquea la recepción para evitar saldos incorrectos.
- Tras integrar en develop, repetir I01 con una base limpia y una copia migrada. Verificar PRAGMA integrity_check, foreign_key_check y los saldos antes de liberar. La integración y publicación quedan pendientes del equipo.
