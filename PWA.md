# Instalación de Nouri

## Worker v3

Los recursos públicos se renuevan al sustituir el worker. El registro usa updateViaCache none y el worker da prioridad a la red. La pantalla inicial se activa una vez por pestaña y desaparece al cargar el documento, con salida de seguridad y movimiento reducido.

La campana ofrece avisos internos al consultar Nouri. No hay Web Push externo. El [proxy del plan gratuito](https://help.pythonanywhere.com/pages/403ForbiddenError/) limita conexiones salientes. No se verificó el acceso a todos los servicios de entrega de los navegadores ni se configuraron claves de envío. [iOS requiere una web instalada en Inicio para Web Push](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/). No se solicitan permisos de notificación.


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

El worker intenta primero la red. Solo precarga seis rutas públicas, sin credenciales. Al cambiar la lista o el contenido incrementa el nombre de versión en sw.js. Las navegaciones sin red muestran una pantalla genérica. No almacena sesiones, páginas personales ni respuestas de la API en Cache Storage. No encola compras. Si se corta la conexión revisa Mis pedidos al volver antes de repetir el envío.
