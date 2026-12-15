# Actualizar desde la producción v10 integrada en 5185285

Solo con revisión, merge y autorización de despliegue. No hay migración de esquema, cambio de dependencias ni rotación de VAPID. Conservar el Worker nouri-notificaciones, su secreto y su programación. Usar una misma consola Bash sin trazas de credenciales. Detenerse ante cualquier error.

## 1. Verificar destino y cuota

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
test -r "$NOURI_VAPID_FILE"
test "${#NOURI_TAREA}" -ge 40
test "$(git branch --show-current)" = develop
test -z "$(git status --porcelain)"
git fetch origin develop
export DESTINO=$(git rev-parse origin/develop)
git merge-base --is-ancestor HEAD "$DESTINO"
git log -1 --oneline "$DESTINO"
git diff --stat HEAD "$DESTINO"
du -sh "$HOME"
du -h "$NOURI_DATABASE"
python -m pip check
~~~

Confirmar el commit aprobado y el espacio libre en Files para Git, respaldo y diario SQLite. Si las variables solo se inyectan desde el WSGI, utilizar el cargador privado existente antes de ejecutar estos bloques. No imprimir valores ni crear claves.

## 2. Diagnóstico de solo lectura antes y después

~~~bash
python - <<'PY'
import os,sqlite3,pathlib,time
ruta=pathlib.Path(os.environ["NOURI_DATABASE"])
with sqlite3.connect(ruta.as_uri()+"?mode=ro",uri=True) as db:
    assert db.execute("pragma user_version").fetchone()==(10,)
    print("Dispositivos, Apple",db.execute("SELECT count(*),count(CASE WHEN endpoint LIKE 'https://web.push.apple.com/%' THEN 1 END) FROM dispositivos").fetchone())
    print("Cola",db.execute("SELECT estado,intentos,count(*) FROM cola_push GROUP BY estado,intentos").fetchall())
    ultimo=db.execute("SELECT ultimo FROM reloj_push WHERE id=1").fetchone()[0]
    print("Segundos desde último inicio autenticado",int(time.time())-ultimo if ultimo else "nunca")
    print("Pendientes vencidos",db.execute("SELECT count(*) FROM cola_push WHERE estado='pendiente' AND proximo<=?",(int(time.time()),)).fetchone()[0])
PY
~~~

Repetir tras dos minutos. En Cloudflare revisar las ejecuciones programadas de nouri-notificaciones y en el access log de PythonAnywhere los POST a /interno/avisos. Un 204 indica que terminó el ciclo, un 429 indica intervalo inferior a 50 segundos y un 403 requiere revisar HTTPS, el encabezado Authorization y la carga del mismo secreto en ambos procesos. El reloj se actualiza al iniciar, no prueba entrega. No copiar cabeceras ni URLs privadas a logs.

## 3. Pausar y respaldar

Pausar el disparador y otras escrituras, deshabilitar temporalmente la aplicación desde Web si está disponible y esperar a que terminen las solicitudes. No borrar la configuración WSGI. Si no se puede garantizar la pausa, detenerse.

~~~bash
export COPIA="$PRIV/pre-delivery-$(date -u +%Y%m%dT%H%M%SZ).sqlite3"
python - <<'PY'
import os,pathlib,sqlite3
p=pathlib.Path(os.environ["COPIA"])
p.touch(mode=0o600,exist_ok=False)
with sqlite3.connect(pathlib.Path(os.environ["NOURI_DATABASE"]).as_uri()+"?mode=ro",uri=True) as db, sqlite3.connect(p) as copia:
    db.backup(copia)
    assert copia.execute("PRAGMA user_version").fetchone()==(10,)
    assert copia.execute("PRAGMA integrity_check").fetchone()==("ok",)
    assert not copia.execute("PRAGMA foreign_key_check").fetchall()
    print("Respaldo íntegro",p.name)
PY
git rev-parse HEAD > "$COPIA.revision"
~~~

## 4. Actualizar y validar sin tocar recibos

~~~bash
git merge --ff-only "$DESTINO"
test "$(git rev-parse HEAD)" = "$DESTINO"
git status --short
python - <<'PY'
import csv,hashlib,pathlib,os
from wsgi import application
from nouri.db import conexion
from nouri.push import publica
with application.app_context():
    assert publica(), "Revisar carga de VAPID existente"
    db=conexion()
    assert db.execute("PRAGMA user_version").fetchone()[0]==10
    assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
    assert not db.execute("PRAGMA foreign_key_check").fetchall()
    db.execute("ATTACH DATABASE ? AS previa",(os.environ["COPIA"],))
    for t in ("usuarios","pedidos","lineas_pedido","recepciones","lotes","periodos","direcciones","dispositivos","preferencias_push","cola_push"):
        for a,b in (("previa","main"),("main","previa")):
            assert not db.execute(f"SELECT * FROM {a}.{t} EXCEPT SELECT * FROM {b}.{t}").fetchone(),t
    assert db.execute("SELECT count(*) FROM fichas").fetchone()[0]>=686
    assert db.execute("SELECT count(*) FROM recetas").fetchone()[0]==200
with open("docs/fotos.csv",encoding="utf-8-sig") as f:
    filas=list(csv.DictReader(f))
assert len(filas)==886
for f in filas:
    assert hashlib.sha256((pathlib.Path("nouri/static")/f["ruta"]).read_bytes()).hexdigest()==f["sha256"]
print("v10, datos y 886 imágenes correctos")
PY
~~~

## 5. Reinicio y prueba real

Reactivar Web y pulsar Reload. Reanudar el cron por minuto. Conservar la configuración privada. Si algo falla mantener la pausa, conservar ambas bases y usar la revisión anotada para preparar una recuperación separada.

~~~bash
curl -fsS https://rodsaravia.pythonanywhere.com/sw.js | grep nouri-publico-v5
curl -fsS 'https://rodsaravia.pythonanywhere.com/static/push.js?v=5' | grep probar-push
~~~

Repetir el diagnóstico del paso 2 y seguir [la verificación de iPhone](PWA.md). Probar en cuentas de ensayo el envío de Bs 15 durante la prueba y Bs 5 desde el período pagado, sin cambiar fechas de producción. Los comprobantes anteriores conservan sus valores. No publicar una release por el solo hecho de obtener HTTP 2xx.
