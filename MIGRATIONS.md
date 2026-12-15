# Migración de una instalación local

## De v9 a v10

El arranque WSGI crea un respaldo SQLite mediante backup antes de comenzar la transacción inmediata. Se crean dispositivos, preferencias_push, cola_push, limites_push, reloj_push y solicitudes_datos. La cola enlaza aviso y dispositivo, con clave compuesta. Los cambios de versión de sesión o desactivación desvinculan los dispositivos del titular. Una solicitud de datos queda registrada para atención manual, sin borrado automático.

Cada cuenta con correo y sin prueba anterior recibe 604800 segundos desde la migración. Si coincide con Plus se prioriza el período de pago sin cambiar sus fechas ni su renovación. La fila histórica sin correo recibe su prueba al vincularla. Las pruebas previas, incluso vencidas, se mantienen. La restricción parcial prueba_unica impide duplicarlas. Se preservan hashes de acceso, comprobantes, inventario y planes. Se verifica integridad antes de confirmar la versión. Si falla, detener la aplicación, conservar copia y original, revisar la versión y reintentar solo tras corregir la causa. [Procedimiento](DEPLOY.md).

## Versión 8

Antes de iniciar Flask sobre la versión 7 sigue [DEPLOY.md](DEPLOY.md). La fábrica conserva un respaldo local adicional. La migración agrega periodos, avisos, pedidos.cancelado y los datos de cocina.txt. Si el recetario previo difiere de las 60 filas previstas se interrumpe para revisión. Se conservan las cuentas y sus hashes. No importes una base de desarrollo sobre producción.


En este equipo ya se preparó la beta. No repitas la importación. El archivo operativo es instance/beta.sqlite3. Las escrituras posteriores en la base antigua no se sincronizan.

## Reanudar tras el error de función de fecha en SQLite 3.37.2

Detén los procesos y respalda la base persistente antes de reiniciar con el código corregido. Comprueba `PRAGMA user_version`, `PRAGMA integrity_check` y `PRAGMA foreign_key_check`. Si falló la migración transaccional v6, la versión debe seguir en 5, sin columnas inicio_utc ni duracion en pedidos y sin tabla historial_pedido. Reinicia con la misma ruta. La fábrica retoma v6 y v7. Desde v6 solo aplica v7 y en v7 no repite la importación.

Si hay cambios de esquema incompletos que no concuerdan con la versión, conserva la base y compara con el respaldo anterior a v6 en una copia independiente antes de continuar. No fuerces el número de versión ni borres tablas. La conversión usa strftime con segundos enteros, conserva el ajuste de cuatro horas y omite fechas inválidas.

## Para otro equipo con v4

1. Detén los servidores, cierra las conexiones y conserva una copia fuera de la carpeta de trabajo en almacenamiento privado. No publiques instance. Antes del primer arranque comprueba que no existe beta.sqlite3. Si ya existe, compara ambas bases y decide cuál usar sin sobrescribir archivos.
2. Desde la raíz y con el entorno instalado, ejecuta en PowerShell la copia consistente. Los comandos siguientes requieren una fuente v4 válida. Para instalaciones nuevas sin datos omite este paso.

```powershell
.\.venv\Scripts\python.exe -c "import sqlite3; from pathlib import Path; from nouri.migraciones import copia; db=sqlite3.connect('file:instance/nouri.sqlite3?mode=ro',uri=True); assert db.execute('pragma user_version').fetchone()[0]==4; copia(db,Path('instance/fase4-original.sqlite3')); copia(db,Path('instance/beta.sqlite3'))"
```

3. Inicia una sola instancia. La fábrica hace un respaldo SQLite antes de cada cambio v5, v6 y v7, verifica integridad y relaciones y confirma cada versión en su propia transacción. En un equipo nuevo genera los datos iniciales para el hogar reservado.
4. Compara recuentos, saldos agrupados por producto, líneas de pedidos y recepciones con la copia v4. El hogar 1 comienza bloqueado. Solo el operador local debe vincularlo al titular verificado. Usa correos distintos para estas dos órdenes interactivas. El segundo comando crea una cuenta independiente.

```powershell
.\.venv\Scripts\python.exe -m flask --app nouri crear-cuenta --hogar-anterior
.\.venv\Scripts\python.exe -m flask --app nouri crear-cuenta --admin
```

5. Si falla la validación, detén el servicio, conserva la base fallida y sus archivos auxiliares por separado. Restaura el último respaldo verificado en una ruta vacía con el código compatible. Revisa las escrituras posteriores al respaldo antes de reanudar. No reduzcas manualmente user_version. Para volver a la aplicación anterior usa su base v4 conservada. Rota la clave de sesión al restaurar para invalidar cookies antiguas.
