# Seguridad de la beta

El registro público crea usuarios sin privilegios. Flask determina el titular en cada petición mediante identificador, versión y cuenta activa. El cierre de sesión invalida las demás sesiones de ese usuario. La suspensión y el cambio de contraseña o correo también invalidan sesiones anteriores. El panel comprueba el rol en el servidor. Ningún formulario concede roles. Las operaciones de administración quedan en auditoria.

Las contraseñas admiten de 15 a 128 caracteres. Werkzeug emplea scrypt con N=32768, r=8, p=3 y sal aleatoria. No hay verificación por enlace ni recuperación de correo. El límite compartido de registro y acceso es de 15 intentos por dirección IP en cinco minutos. En un proxy, configurar la IP real solo desde intermediarios de confianza.

Sesiones firmadas durante 12 horas con HttpOnly y SameSite=Lax. No guardar información confidencial en la cookie. Los POST de sesión requieren CSRF. La tarea interna POST /interno/avisos exige HTTPS y un secreto Bearer independiente del usuario. No guardar tokens, cookies, claves VAPID privadas ni direcciones de suscripción en Git o en registros. Ver [operación del Worker](DEPLOY.md#cloudflare). Las respuestas privadas usan no-store. El servidor aplica CSP, DENY y nosniff. En producción usa una clave NOURI_SECRET aleatoria persistente de al menos 32 bytes y activa NOURI_HTTPS=1. Sin variable de clave se usa un secreto local junto a la base.

Los datos y copias de SQLite no están cifrados por Nouri. Restringe los permisos del directorio instance al operador, protege el disco y los respaldos. En la demostración local hay credenciales generadas en instance/acceso-beta.txt. Cambia ambas contraseñas y retira ese archivo después de guardarlas en un gestor. No uses esas cuentas en un despliegue. Los datos de entrega, precios y pagos son ficticios. No introduzcas datos bancarios.

Antes de exponer el servicio hacen falta un servidor WSGI de producción, TLS, política de respaldos, revisión de permisos y validación de concurrencia y seguridad independiente. SQLite serializa las escrituras. Las pruebas funcionales no sustituyen una auditoría externa.
