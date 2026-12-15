# PythonAnywhere · actualización de v9 a v10

Solo después de la aprobación humana, integración en develop y autorización del titular. Usar la misma consola Bash. Cada error obliga a detenerse. No ejecutar sobre una base vacía. No mostrar config.sh, tokens, endpoints ni archivos PEM.

## 1. Estado, cuota y destino

~~~bash
set -eu
set +x
umask 077
export GIT_PAGER=cat
cd /home/rodsaravia/nouri
source /home/rodsaravia/.virtualenvs/nouri/bin/activate
export PRIV=/home/rodsaravia/nouri-private
set -a
source "$PRIV/config.sh"
set +a
test "$NOURI_DATABASE" = "$PRIV/nouri.sqlite3"
test -s "$NOURI_DATABASE"
test "$NOURI_HOST" = rodsaravia.pythonanywhere.com
test "$NOURI_HTTPS" = 1
test "${#NOURI_SECRET}" -ge 32
test -z "$(git status --porcelain)"
test "$(git branch --show-current)" = develop
du -sh "$HOME" "$PRIV" "$NOURI_DATABASE"
python -c 'import sys,sqlite3;print(sys.version,sqlite3.sqlite_version);assert sqlite3.sqlite_version_info >= (3,37,0)'
~~~

[PythonAnywhere gratuito](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/) ofrece 512 MiB de disco, 100 segundos de CPU y un trabajador web. Confirmar en Files antes de descargar y después de instalar dependencias. Reservar espacio para Git, dependencias y ruedas temporales, dos copias de SQLite y su diario. No extrapolar espacio libre a partir de los 92 MB históricos.

~~~bash
git fetch origin develop
git log -1 --oneline origin/develop
git diff --stat HEAD origin/develop
git cat-file -e origin/develop:nouri/v10.sql
git merge-base --is-ancestor HEAD origin/develop
export DESTINO=$(git rev-parse origin/develop)
~~~

Confirmar que DESTINO coincide con el merge aprobado.

## 2. Pausa de escrituras

En Web detener temporalmente la aplicación con Disable si está disponible, sin borrar la web. Pausar tareas y consolas que escriban y esperar a que terminen las peticiones. Si no se puede garantizar la pausa, detener el procedimiento. Confirmar que WSGI usa wsgi:application, el virtualenv indicado y las variables privadas de config.sh. No sustituir el WSGI.

## 3. Respaldo privado y consistente

~~~bash
export COPIA="$PRIV/antes-v10-$(date -u +%Y%m%dT%H%M%SZ).sqlite3"
python - <<'PY'
from pathlib import Path
import os,sqlite3
ruta=Path(os.environ["NOURI_DATABASE"])
copia=Path(os.environ["COPIA"])
copia.touch(mode=0o600,exist_ok=False)
with sqlite3.connect(ruta.as_uri()+"?mode=ro",uri=True) as src, sqlite3.connect(copia) as dst:
    assert src.execute("pragma user_version").fetchone()==(9,)
    src.backup(dst)
    assert dst.execute("pragma integrity_check").fetchone()==("ok",)
    assert not dst.execute("pragma foreign_key_check").fetchall()
    assert dst.execute("select count(*) from recetas").fetchone()==(200,)
    print("Respaldo comprobado",copia.name)
PY
git rev-parse HEAD > "$COPIA.revision"
python -m pip freeze > "$COPIA.paquetes"
~~~

## 4. Código y dependencias

~~~bash
git merge --ff-only "$DESTINO"
test "$(git rev-parse HEAD)" = "$DESTINO"
python -m pip install --no-cache-dir -r requirements.txt
python -m pip check
du -sh "$HOME"
~~~

## 5. VAPID privado

Para activar Web Push tras autorización, generar una sola vez. Si ya hay claves conservar las originales. Configurar la misma ruta privada en consola y en el cargador existente de variables del proceso web. El contacto VAPID predeterminado es el origen HTTPS de Nouri. No cambiar las claves en cada despliegue.

~~~bash
export NOURI_VAPID_FILE="${NOURI_VAPID_FILE:-$PRIV/vapid.pem}"
python - <<'PY'
import os
from pathlib import Path
from cryptography.hazmat.primitives import serialization as s
from cryptography.hazmat.primitives.asymmetric import ec
p=Path(os.environ["NOURI_VAPID_FILE"])
assert p.resolve().parent==Path(os.environ["PRIV"])
if not p.exists():
    key=ec.generate_private_key(ec.SECP256R1())
    with p.open("xb") as f:
        f.write(key.private_bytes(s.Encoding.PEM,s.PrivateFormat.PKCS8,s.NoEncryption()))
assert p.stat().st_mode & 0o077 == 0
k=s.load_pem_private_key(p.read_bytes(),password=None)
assert isinstance(k.curve,ec.SECP256R1)
print("Clave VAPID válida")
PY
~~~

Si config.sh todavía no define la ruta y el cargador web acepta export, añadir solo la variable nueva. Si el WSGI lee una lista explícita de variables, incluir NOURI_VAPID_FILE en esa lista privada antes de reiniciar. Nunca pegar la clave privada en el código.

~~~bash
if ! grep -q 'NOURI_VAPID_FILE=' "$PRIV/config.sh"; then
  printf '\nexport NOURI_VAPID_FILE=%q\n' "$NOURI_VAPID_FILE" >> "$PRIV/config.sh"
fi
~~~

## 6. Migración y conservación

La primera importación WSGI aplica v10 y genera su propio respaldo. La verificación compara cada fila anterior en las columnas originales, incluidos usuarios, hashes, pedidos, despensas, preferencias y planes. Si ya se migró y hubo una interrupción, reutilizar COPIA y repetir esta verificación sin crear otro respaldo v9.

~~~bash
python - <<'PY'
import os
from pathlib import Path
assert Path(os.environ["COPIA"]).is_file()
assert Path(os.environ["NOURI_DATABASE"]).is_file()
from wsgi import application
from nouri.db import conexion
with application.app_context():
    db=conexion()
    assert db.execute("pragma user_version").fetchone()[0]==10
    assert db.execute("pragma integrity_check").fetchone()[0]=="ok"
    assert not db.execute("pragma foreign_key_check").fetchall()
    db.execute("ATTACH DATABASE ? AS previa",(os.environ["COPIA"],))
    for (t,) in db.execute("SELECT name FROM previa.sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE 'busqueda%'"):
        assert t.isidentifier()
        cols=",".join('"'+r[1]+'"' for r in db.execute(f'pragma previa.table_info("{t}")'))
        assert not db.execute(f'SELECT {cols} FROM previa."{t}" EXCEPT SELECT {cols} FROM main."{t}"').fetchone(),t
    assert db.execute("SELECT count(*) FROM fichas").fetchone()[0]>=686
    assert db.execute("SELECT count(*) FROM recetas").fetchone()[0]==200
    assert not db.execute("SELECT usuario_id FROM periodos WHERE tipo='Prueba' GROUP BY usuario_id HAVING count(*)>1").fetchone()
    print("v10, integridad y conservación correctas")
PY
~~~

## 7. Imágenes y recetas

~~~bash
python - <<'PY'
import csv,hashlib,pathlib
with open("docs/fotos.csv",encoding="utf-8-sig") as f:
    filas=list(csv.DictReader(f))
assert len(filas)==len({f["sha256"] for f in filas})==886
for f in filas:
    datos=(pathlib.Path("nouri/static")/f["ruta"]).read_bytes()
    assert hashlib.sha256(datos).hexdigest()==f["sha256"], f["ruta"]
print("886 WebP verificados")
PY
python - <<'PY'
from wsgi import application
from nouri.recetas import recomendaciones
from nouri.energia import por_persona
with application.app_context():
    platos=recomendaciones()
    assert len(platos)==200 and all(por_persona(p)>0 for p in platos)
    print("200 recetas con estimación")
PY
~~~

## 8. Procesamiento independiente de la app

El ejecutor materializa renovaciones, avisos y delivery sin sesiones abiertas. La cola guarda un registro por aviso y dispositivo, con reserva de dos minutos y hasta tres intentos. El proveedor puede aceptar sin entregar. La etiqueta reduce repeticiones si el proceso se interrumpe tras enviar. No hay garantía de entrega exactamente una vez.

~~~bash
python -m flask --app wsgi:application procesar-avisos
~~~

Para una prueba supervisada usar este bucle en una consola privada con el entorno anterior. Detener con Ctrl+C. No es un servicio permanente. No mantener el bucle si se agota la CPU.

~~~bash
while true; do
  python -m flask --app wsgi:application procesar-avisos
  sleep 60
done
~~~

Las [cuentas gratuitas recientes](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/) no incluyen tarea diaria. Una diaria heredada tampoco cubre delivery. Los [procesos permanentes](https://help.pythonanywhere.com/pages/AlwaysOnTasks/) son de pago. El [proxy](https://help.pythonanywhere.com/pages/403ForbiddenError/) aplica una [lista](https://www.pythonanywhere.com/whitelist/) que incluye .apple.com, .googleapis.com y .notify.windows.com. Esto no acredita la aceptación de POST Web Push. Medir respuestas reales de Apple, Google y Microsoft antes de dar por válido cada navegador. Ante 403 comprobar el proxy y la configuración VAPID. No desactivar TLS ni reenviar datos a un proxy público.

### Opción sujeta a autorización independiente

No hay servicios externos activados. Para programar sin consola se puede evaluar [Cloudflare Workers Free](https://developers.cloudflare.com/workers/platform/limits/) con [Cron Triggers](https://developers.cloudflare.com/workers/configuration/cron-triggers/). Un disparo por minuto representa 1440 ejecuciones diarias, bajo el límite publicado de 100 000 solicitudes diarias. Comprobar los límites de CPU de ambos proveedores. Un solo trabajador web puede demorarse al enviar. Un intervalo de un minuto no garantiza mostrar todos los hitos del modo demo. No contratar ningún plan. El disparador no soluciona un bloqueo de salida hacia el proveedor push.

Solo con autorización para la conexión externa, generar NOURI_TAREA independiente de VAPID en el servidor. Si ya existe reutilizarla por vía privada. Nunca mostrarla en terminal ni subirla al repositorio.

~~~bash
python - <<'PY'
import os,secrets
from pathlib import Path
p=Path(os.environ["PRIV"])/"config.sh"
assert "NOURI_TAREA=" not in p.read_text()
with p.open("a") as f:
    f.write("\nexport NOURI_TAREA="+secrets.token_urlsafe(48)+"\n")
PY
~~~

Cargar NOURI_TAREA en el proceso WSGI y transferir solo ese valor por un canal privado al secreto NOURI_TAREA del Worker. Configurar Cron `* * * * *` y este controlador sin rutas públicas ni registros de cabeceras. El servidor rechaza llamadas sin HTTPS, sin secreto o separadas menos de 50 segundos. No compartir SQLite, claves VAPID ni cookies.

~~~js
export default {
  async scheduled(event, env, ctx) {
    const r = await fetch("https://rodsaravia.pythonanywhere.com/interno/avisos", {
      method:"POST", redirect:"error",
      headers:{Authorization:"Bearer "+env.NOURI_TAREA}
    });
    if (![204,429].includes(r.status)) throw Error("Estado "+r.status);
  }
};
~~~

## 9. Reinicio y validación física

En Web reactivar la aplicación y pulsar Reload. Verificar HTTPS y el WSGI anterior, sin cambiar dominio ni secretos. Abrir con red la PWA instalada, cerrarla completamente y volver a abrir. El navegador puede tardar en actualizar el manifiesto.

~~~bash
curl -fsS https://rodsaravia.pythonanywhere.com/sw.js | grep nouri-publico-v4
curl -fsS https://rodsaravia.pythonanywhere.com/static/fotos/plato200.webp -o /dev/null
curl -fsS https://rodsaravia.pythonanywhere.com/static/fotos/producto686.webp -o /dev/null
~~~

Ejecutar [pruebas físicas](PWA.md). Con una cuenta de ensayo dar permiso en Perfil, hacer un pedido y ejecutar procesar-avisos. Comprobar recepción real en segundo plano y al bloquear. Revisar la cola sin exponer endpoints.

~~~bash
python - <<'PY'
import os,sqlite3,pathlib
with sqlite3.connect(pathlib.Path(os.environ["NOURI_DATABASE"]).as_uri()+"?mode=ro",uri=True) as db:
    print(db.execute("SELECT estado,count(*) FROM cola_push GROUP BY estado").fetchall())
PY
~~~

Ante una discrepancia mantener las escrituras detenidas, preservar todos los archivos y revisar el registro privado. Preparar recuperación en otra ruta privada con el respaldo verificado y la revisión anotada. No sobrescribir la base, no rebajar user_version ni ignorar escrituras posteriores.
