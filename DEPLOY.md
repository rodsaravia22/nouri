# Actualizar rodsaravia.pythonanywhere.com

Solo después de revisar e integrar el PR en develop. En la pestaña Web confirma que el servidor carga wsgi:application del proyecto y que el virtualenv es el indicado. Antes de migrar, pausa las escrituras y verifica que ningún proceso siga atendiendo peticiones. No ejecutes flask run, no subas instance ni cambies el archivo privado. En una consola Bash ejecuta los bloques en orden en la misma sesión.

## Espacio de la versión 9

El [plan gratuito](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/) dispone de 512 MiB. Los estáticos locales suman 21 582 423 bytes (20,58 MiB), incluidos 11 500 174 bytes de [imágenes asignadas](docs/fotos.csv). El incremento frente a v8 es de 8 731 359 bytes. Esta cifra excluye historial Git, entorno virtual, base, respaldos y otros archivos de la cuenta. No copiar láminas originales, dependencias de Sharp ni el entorno local. Comprobar la cuota antes de descargar cambios y de nuevo antes de migrar.

## 1. Identificar la base y comprobar cuota

```bash
set -eu
umask 077
cd /home/rodsaravia/nouri
source /home/rodsaravia/.virtualenvs/nouri/bin/activate
set -a
source /home/rodsaravia/nouri-private/config.sh
set +a
test -f "${NOURI_DATABASE:?Falta NOURI_DATABASE}"
test "$NOURI_HOST" = rodsaravia.pythonanywhere.com
test "$NOURI_HTTPS" = 1
test -z "$(git status --porcelain)"
git fetch origin develop
git diff --stat HEAD origin/develop
du -sh /home/rodsaravia/nouri /home/rodsaravia/nouri-private
du -h "$NOURI_DATABASE"
du -sh /home/rodsaravia
git ls-tree -r -l origin/develop nouri/static | awk '{n+=$4} END {print n, "bytes estáticos en destino"}'
python -c 'import sqlite3,sys; print(sys.version, sqlite3.sqlite_version); assert sqlite3.sqlite_version_info >= (3,37,0)'
```

Comprueba la cuota real en Files antes de continuar. Reserva espacio para el cambio, una copia manual y una por migración pendiente (v8 y v9), el diario SQLite y las pruebas. Si la configuración no apunta a la base existente o la cuota no alcanza, detente. Ninguna cifra local certifica el espacio remoto.

## 2. Copia consistente privada, antes de importar Flask

```bash
export COPIA="/home/rodsaravia/nouri-private/previa-$(date -u +%Y%m%dT%H%M%SZ).sqlite3"
git rev-parse HEAD > "$COPIA.revision"
python - <<'PY'
import os,sqlite3,pathlib
ruta=pathlib.Path(os.environ["NOURI_DATABASE"])
assert ruta.is_absolute() and ruta.is_file()
copia=pathlib.Path(os.environ["COPIA"])
copia.touch(mode=0o600,exist_ok=False)
with sqlite3.connect(ruta.as_uri()+"?mode=ro",uri=True) as src, sqlite3.connect(copia) as dst:
    version=src.execute("pragma user_version").fetchone()[0]
    assert version in (7,8,9)
    src.backup(dst)
    assert dst.execute("pragma integrity_check").fetchone()==("ok",)
    assert not dst.execute("pragma foreign_key_check").fetchall()
    assert dst.execute("select count(*) from recetas").fetchone()==((60 if version==7 else 200),)
PY
```

## 3. Actualizar y validar

```bash
git switch develop
git pull --ff-only origin develop
test -f nouri/v9.sql
python - <<'PY'
from wsgi import application
from nouri.db import conexion
import os
with application.app_context():
    db=conexion()
    assert db.execute("pragma user_version").fetchone()[0]==9
    assert db.execute("pragma integrity_check").fetchone()[0]=="ok"
    assert not db.execute("pragma foreign_key_check").fetchall()
    db.execute("ATTACH DATABASE ? AS previa",(os.environ["COPIA"],))
    for t in ("usuarios","direcciones","pedidos","lineas_pedido","recepciones","lotes","planes","dias_plan","carrito","fichas","recetas","ingredientes","detalles_receta"):
        cols=",".join(r[1] for r in db.execute("pragma previa.table_info("+t+")"))
        assert not db.execute(f"select {cols} from previa.{t} except select {cols} from main.{t}").fetchone(),t
    assert db.execute("select count(*) from recetas").fetchone()[0]==200
    print("Migración e integridad correctas")
PY
```

En Web pulsa Reload. Verifica HTTPS, inicio de sesión anterior, inventario, pedidos, /plus y /avisos. Abre un alimento en la despensa, comprueba que su caducidad puede quedar vacía y verifica un vencimiento próximo con una cuenta de prueba. La versión 9 conserva los lotes antiguos con fecha nula. Reanuda escrituras tras validar. Si falla, mantén el servicio detenido y conserva todos los archivos. Revisa user_version antes de reintentar. Si ya es 9, repite solo la validación del paso 3. Ante discrepancias restaura en otra ruta privada desde la copia verificada con la revisión anotada y reconcilia cualquier escritura posterior antes de volver a servir. No sobrescribas la base ni rebajes user_version.
