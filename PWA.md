# Instalación de Nouri

## Verificación de iPhone

El 15 de diciembre de 2026 el usuario confirmó recepción automática de Web Push en iPhone, sin ejecutar comandos manuales. El seguimiento técnico queda en [VALIDATION.md](VALIDATION.md). Las instrucciones siguientes permiten repetir la comprobación y separar el envío directo del [procesamiento periódico](DEPLOY.md#cloudflare).

Abrir la PWA instalada desde Inicio con conexión. Comprobar Ajustes → Notificaciones → Nouri, permitir notificaciones y pantalla bloqueada. Revisar Concentración, resumen programado y dispositivos vinculados. En Perfil comprobar el permiso y la suscripción. Si el registro cambió, activar de nuevo. Esto no rota VAPID. El perfil compara las claves de la suscripción con el registro del titular y contrasta la clave pública derivada de la privada si el navegador expone applicationServerKey.

Pulsar **Enviar notificación de prueba**. Flask realiza un envío Web Push cifrado al dispositivo actual con el mismo transporte VAPID que la cola. Es una acción explícita, independiente de las categorías, con límite de una por minuto por titular. Bloquear el teléfono inmediatamente. Debe llegar Nouri con «¡Tus notificaciones están funcionando correctamente!». La aceptación del proveedor no demuestra recepción física.

Para probar con el móvil ya bloqueado, preparar antes un pedido de 35 minutos con avisos de pedidos habilitados. Cerrar la PWA y esperar el hito de preparación a los cinco minutos más el siguiente cron. No marcar el aviso como leído antes de la entrega. Se omiten avisos antiguos, leídos, deshabilitados y estados superados. Se intenta hasta tres veces ante errores transitorios. Si la prueba directa funciona y el pedido no, contrastar preferencias, cola y reloj siguiendo DEPLOY.md.

En el registro privado del servidor buscar solo las líneas «webpush canal=». Un código HTTP en resultado=proveedor viene del transporte. Un error proxy o conexion puede generar un 503 interno sin respuesta de Apple. Un 404 o 410 desvincula el registro inválido. Si aparece 401 o 403, comprobar VAPID y la respuesta del proxy por separado. No registrar URL, excepciones, claves ni contenido privado. La [lista de PythonAnywhere](https://www.pythonanywhere.com/whitelist/) incluye .apple.com. Si se confirma denegación del proxy, solicitar al alojamiento la habilitación específica de web.push.apple.com sin coste antes de considerar otro transporte. No enviar secretos ni suscripciones a un proxy público.

## Worker v5

El arranque anterior ocultaba la marca al recibir DOMContentLoaded y una marca de sessionStorage sobrevivía a aperturas en iOS. Ahora la URL inicial /?abrir=1 conserva la intención de apertura incluso al redirigir al login, luego se limpia. El CSS crítico controla la salida a los 1,06 s. Hay detección adicional de navegación standalone sin referencia. La vista de arranque es interna y comienza al recibir HTML. La pantalla nativa y las reanudaciones desde memoria dependen del sistema. La actualización del manifiesto puede tardar en instalaciones existentes.

El worker nouri-publico-v5 elimina solo cachés públicas anteriores de Nouri. Usa red primero, página offline y lista cerrada de recursos públicos. Las vistas privadas llevan no-store y se recargan al regresar desde la caché de navegación. Las suscripciones se conservan al instalar el worker. La campana interna continúa sin VAPID. El permiso solo se pide tras pulsar Activar. Para cambiar una negativa hay que abrir los permisos del sistema. El perfil controla envío por categoría. Salir invalida todas las sesiones de la cuenta conforme al modelo existente y desvincula sus dispositivos.

## Prueba física pendiente

1. En [iPhone con iOS 16.4 o superior](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/) instalar en Inicio. En Android usar Chrome. En Windows repetir en Chrome y Edge con HTTPS. Cerrar y abrir desde el icono, comprobar animación, ausencia de repetición entre páginas y movimiento reducido.
2. Registrar una cuenta de ensayo. Comprobar bienvenida, vencimiento, progreso y acceso a despensa, recetas, plan y mercado. Confirmar Bs 15 en prueba y Bs 5 al entrar en vigor el pago, cancelar antes de la salida y completar otro pedido. En una copia local de ensayo usar las pruebas de reloj de tests/test_cierre.py para verificar bloqueo y reactivación. Nunca cambiar el reloj ni fechas de cuentas reales.
3. En una instalación de ensayo aislada puede adelantarse el vencimiento de una cuenta recién creada ejecutando en flask shell, dentro del contexto de aplicación, `from nouri.db import conexion; db=conexion(); db.execute("UPDATE periodos SET fin=inicio+1 WHERE tipo='Prueba' AND usuario_id=(SELECT id FROM usuarios WHERE correo='movil-v10@example.test')"); db.commit()`. Usar exclusivamente una base desechable y ese correo de prueba. Tras unos segundos verificar bloqueo, perfil, recepción y reactivación por USD 4 simulados.
4. Probar Ahora no, permiso rechazado y activación voluntaria. Generar un pedido normal con permiso concedido y el procesador activo. Verificar aviso abierto, cerrar la app y esperar preparación, bloquear pantalla y esperar el siguiente hito. Pulsar el aviso y verificar destino. Repetir tras cerrar sesión y comprobar ausencia de nuevos envíos. Verificar preferencias y segunda cuenta. El sistema operativo controla banners y modos de concentración.

## Instalación

En Chrome de escritorio abre http://127.0.0.1:5054 y busca Instalar Nouri en la barra de direcciones o en el menú. En Mi perfil aparece el botón cuando el navegador ofrece la instalación.

Para teléfonos necesitas una URL HTTPS accesible con un certificado válido. La dirección de bucle local del ordenador no funciona desde otro dispositivo. No expongas el servidor de desarrollo.

- Android con Chrome. Abre la URL, toca ⋮, selecciona Instalar aplicación o Añadir a pantalla de inicio y confirma.
- iPhone con Safari. Abre la URL, toca Compartir y Añadir a pantalla de inicio. Activa Abrir como app web si aparece y confirma.

El manifiesto declara standalone e iconos de 192 y 512 px. iOS dispone de un icono de 180 px. Es una aplicación web instalable. No hay publicación en tiendas.

## Despliegue y comprobación

Usa el servidor WSGI del alojamiento con la entrada `wsgi:application`, una instancia y HTTPS en la raíz. Instala Flask de requirements.txt en el entorno del servidor. No ejecutes flask run en producción. Configura las variables antes de importar la aplicación, fuera del repositorio.

| Variable | Valor requerido |
|---|---|
| NOURI_DATABASE | Ruta absoluta a un archivo SQLite en un directorio privado persistente existente, escribible y fuera de los estáticos. |
| NOURI_SECRET | Secreto aleatorio estable de al menos 32 caracteres, exclusivo del entorno. |
| NOURI_HOST | Dominio exacto sin protocolo, ruta ni puerto. |
| NOURI_HTTPS | 1 |

Comprueba SQLite ≥ 3.37 y espacio para los respaldos antes de arrancar. En producción una base nueva omite los saldos de ejemplo. Crea la cuenta administrativa con `python -m flask --app wsgi:application crear-cuenta --admin` bajo las mismas variables. No copies instance, el entorno local ni credenciales de prueba. Verifica el reinicio con una cuenta ficticia antes de admitir usuarios.

Para la demostración académica se puede evaluar [PythonAnywhere con Flask](https://help.pythonanywhere.com/pages/Flask/). Agrega la raíz del proyecto al path del archivo WSGI gestionado y usa `from wsgi import application` después de cargar la configuración privada. El [plan gratuito](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/) tiene 512 MiB, un trabajador y caducidad mensual. [SQLite está disponible](https://help.pythonanywhere.com/pages/KindsOfDatabases), con limitaciones de rendimiento.

 Redirige HTTP en el frontal y configura el esquema HTTPS real en WSGI. Activa NOURI_HTTPS=1 con certificado vigente. La beta rechazará HTTP y enviará cookies Secure y HSTS. No confíes en cabeceras de clientes externos. Comprueba certificado, alcance /, tipo JavaScript de /sw.js, manifiesto, iconos y apertura independiente en dispositivos reales.

El worker intenta primero la red. Solo precarga las rutas públicas declaradas en sw.js, sin credenciales. Al cambiar la lista o el contenido incrementa el nombre de versión en sw.js. Las navegaciones sin red muestran una pantalla genérica. No almacena sesiones, páginas personales ni respuestas de la API en Cache Storage. No encola compras. Si se corta la conexión revisa Mis pedidos al volver antes de repetir el envío.
