import sqlite3
from pathlib import Path

from flask import current_app, g
from .importar import poblar


def conexion():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        # El titular lo resuelve Flask, nunca un campo del formulario.
        g.db.create_function("titular", 0, lambda: g.usuario["id"] if g.get("usuario") else None)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def cerrar(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def inicializar():
    db = conexion()
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version >= 2:
        return
    carpeta = Path(__file__).parent
    esquema = (carpeta / "schema.sql").read_text(encoding="utf8")
    datos = (carpeta / "seed.sql").read_text(encoding="utf8")
    with db:
        db.executescript("BEGIN IMMEDIATE;\n" + esquema + "\n" + datos)
        # Solo el primer arranque carga el ejemplo. Una despensa vaciada sigue vacía.
        if db.execute("PRAGMA user_version").fetchone()[0] == 0:
            if current_app.config["DEMO"]:
                db.execute("""INSERT OR IGNORE INTO despensa VALUES
                            (1,500),(2,2),(5,400),(7,750),(9,300),(12,6),(14,200),(16,250)""")
            db.execute("PRAGMA user_version = 1")

    # Sólo se sustituye la tabla antigua si coinciden todos los saldos.
    with db:
        db.executescript("BEGIN IMMEDIATE;\n" + (carpeta / "v2.sql").read_text(encoding="utf8"))
        poblar(db)
        db.execute("""INSERT INTO lotes(ficha_id,formato,contenido,cantidad,resto)
            SELECT r.producto_id, CASE p.unidad_base WHEN 'ml' THEN 'Mililitro'
                   WHEN 'g' THEN 'Gramo' ELSE 'Unidad' END,1,r.cantidad,0
            FROM respaldo_v1 r JOIN productos p ON p.id=r.producto_id""")
        if dict(db.execute("SELECT * FROM respaldo_v1")) != dict(db.execute("SELECT * FROM despensa")):
            raise ValueError("Migración cancelada por diferencia de inventario")
        db.execute("PRAGMA user_version = 2")
