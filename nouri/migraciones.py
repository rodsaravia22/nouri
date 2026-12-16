"""Respaldo consistente de SQLite y cambios atómicos por versión."""
import sqlite3
from pathlib import Path
from datetime import datetime


def copia(origen, destino):
    if destino.exists():
        raise FileExistsError(destino)
    db = sqlite3.connect(destino)
    try:
        origen.backup(db)
        verificar(db)
    finally:
        db.close()


def verificar(db):
    if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or db.execute(
            "PRAGMA foreign_key_check").fetchone():
        raise RuntimeError("SQLite no superó la comprobación de integridad")


def respaldar(db, ruta):
    ruta = Path(ruta)
    fecha = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    version = db.execute("PRAGMA user_version").fetchone()[0]
    copia(db, ruta.with_name(f"{ruta.stem}-antes-v{version+1}-{fecha}.sqlite3"))


def migrar(db, ruta, objetivo=10):
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version > objetivo:
        raise RuntimeError("Base más reciente que la aplicación")
    for numero in range(version + 1, objetivo + 1):
        respaldar(db, ruta)
        sql = Path(__file__).with_name(f"v{numero}.sql").read_text("utf8")
        # SQLite no admite ADD COLUMN REFERENCES con un valor inicial no nulo
        # sobre tablas pobladas. Comprobar todas las referencias antes del commit.
        db.execute("PRAGMA foreign_keys=OFF")
        try:
            with db:
                db.execute("BEGIN IMMEDIATE")
                actual = db.execute("PRAGMA user_version").fetchone()[0]
                if actual >= numero:
                    continue
                if actual != numero-1:
                    raise RuntimeError("La versión cambió durante la migración")
                # executescript confirmaría la transacción abierta. Conservar los triggers completos.
                sentencia = ""
                for linea in sql.splitlines(keepends=True):
                    sentencia += linea
                    if sqlite3.complete_statement(sentencia):
                        db.execute(sentencia)
                        sentencia = ""
                if sentencia.strip():
                    raise RuntimeError("Migración incompleta")
                if numero == 8:
                    from .ampliacion import ampliar
                    ampliar(db)
                verificar(db)
                db.execute(f"PRAGMA user_version={numero}")
        finally:
            db.execute("PRAGMA foreign_keys=ON")
