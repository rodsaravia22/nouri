# Guía de integración de la base de Nouri

## Contrato vigente · SQLite v10

V8 incorporó períodos, avisos y cancelación. V9 separó lotes por fecha de caducidad. V10 añadió prueba automática, asociación de dispositivos, preferencias y cola de envío. Ver [migraciones](MIGRATIONS.md).

Flask autoriza por titular, rol y vigencia. La tarifa de mercado.tarifa se obtiene del período efectivo en el servidor, con 1500 centavos durante la prueba y 500 con Plus mensual. Los pedidos conservan su propio importe. La recepción de pedidos anteriores continúa disponible con la cuenta congelada.

El perfil gestiona permisos y pruebas por POST /push con sesión y CSRF. El programador solo invoca POST /interno/avisos por HTTPS con autorización de servicio. Ver [contrato de Cloudflare](DEPLOY.md#cloudflare).

## Titularidad, sesiones y rutas

La fábrica usa instance/beta.sqlite3. Ver [procedimiento de copia](MIGRATIONS.md) antes del primer inicio sobre una instalación v4. No accedas directamente a las tablas de otro titular.

- v5 introduce usuarios, intentos, direcciones y usuario_id en lotes, planes, carrito y pedidos. La vista despensa agrupa por usuario_id y producto_id. carrito tiene clave compuesta de usuario y ficha. Solo puede haber una dirección principal y un plan activo por titular. El propietario 1 se reserva para el hogar anterior.
- g.usuario se resuelve en auth.acceso. SQLite titular() devuelve su id o NULL fuera de sesión. Todas las lecturas y escrituras personales deben limitarse por usuario_id=titular(). Los hijos dias_plan, lineas_pedido, recepciones e historial_pedido se consultan tras validar su padre. Especifica el propietario al insertar. Los valores predeterminados de migración no sustituyen este requisito.
- Conserva productos.id, fichas.id, SKU y las unidades normalizadas. Usa catalogo.saldos() y para_recetas() para inventario. Las fotografías pasan por catalogo.presentar(). Mantén los importes en centavos y la referencia de cada línea inmutable.
- v6 añade inicio_utc y duracion a pedidos. Usa delivery.sincronizar() antes de leer y delivery.actualizar(db) dentro de una transacción existente. La etapa 0–3 determina el progreso y estado recibido identifica la confirmación. historial_pedido usa (pedido_id,paso). Las horas se presentan en UTC−4. El historial anterior conserva solo fechas conocidas.
- v7 registra actor, acción y destino administrativo en auditoria. Reserva el alcance global de sincronización y estadísticas para admin. El panel consulta pedidos y eventos. El titular confirma la recepción.
- GET y POST /login, /registro, /perfil. POST /salir y /direcciones. GET /checkout?ubicacion=ID y POST /checkout con modo normal o demo. GET /admin, /admin/usuarios, /admin/productos y /admin/pedidos. POST /admin/usuarios/ID y /admin/productos/ID. En estas rutas los POST incluyen el token csrf de sesión.
- Reutiliza base.html, ui.html, tienda.html y beta.css. El documento de acceso también importa pwa.html. Los recursos privados quedan fuera de sw.js. [Guía PWA](PWA.md).
- Ejecuta la suite desde la raíz con el comando del README. tests/__init__.py prepara exclusivamente el hogar de los casos históricos. Para pruebas nuevas crea la app de nouri con DATABASE temporal y registra cada cliente como en tests/test_beta.py.

## Recetas, planes y lista

GET /recetas admite q, categoria, minimo y tiempo. GET /recetas/{id} admite tandas de 1 a 6. Se escala por recetas completas para mantener enteras las unidades. El tiempo es una estimación para la tanda original. El agua de cocción se considera disponible. La disponibilidad se vuelve a calcular al consultar la página.

GET /planificador permite previsualizar inicio (ISO) y dias (7 o 30). Cada combinación identifica un plan independiente. POST con csrf, plan (id activo o 0), inicio, dias y accion permite activar, guardar o quitar. Guardar requiere fecha, receta y tandas. Quitar requiere fecha y el plan activo. Cambiar de rango conserva los planes anteriores. GET /lista muestra solo el plan activo.

### Transferencia al carrito · M02

En contexto Flask, nouri.lista.faltantes() devuelve una lista de diccionarios con producto_id, nombre, categoria, unidad_base, necesario, disponible, falta y opciones. Cada opción ofrece id de ficha, producto_id, nombre, marca, formato, contenido y envases mínimos redondeados hacia arriba. Son alternativas entre sí. Confirmar la selección comercial antes de crear líneas. Una bolsa de 5000 g puede cubrir una falta de 100 g y la necesidad sigue siendo 100 g.

nouri.lista.para_carrito(actual) recibe y devuelve un diccionario de producto_id a cantidad en unidad base. Para cada falta conserva el máximo entre el valor existente y el necesario. Repetir la operación con el mismo plan e inventario conserva el resultado. Mantiene otros productos y no escribe en SQLite.

## Mercado y pedidos

- GET /mercado admite q, categoria, subcategoria, formato, orden y pagina. GET /carrito devuelve el resumen y POST acepta agregar, mas, menos, quitar, vaciar con confirmación o lista. En lista cada campo vincula un producto_id a una ficha compatible u omitir. El servidor vuelve a leer faltantes y aplica RN04 considerando todas las variantes.
- GET y POST /checkout requieren carrito para confirmar. El alta y el vaciado son atómicos. GET /pedidos muestra el historial y GET /pedidos/{id} el detalle. Los POST requieren CSRF.
- POST /pedidos/{id} recibe la etapa observada. etapa 0, 1, 2 y 3 representa confirmado, preparación, camino y entregado. El campo heredado estado conserva en_camino para pedidos abiertos y recibido al cerrar. Para mostrar el avance usar etapa. Cada línea tiene clave pedido + ficha. recibir_linea acredita una sola vez y comparte transacción con el cambio de estado. Si cambia el contenido de una ficha se bloquea la recepción para evitar saldos incorrectos.

El titular puede cancelar antes de la salida. El pedido cancelado conserva el historial y queda excluido de recepción y ventas. Véanse [RF35 y RF38](SPECIFY.md) y las [pruebas](VALIDATION.md).
