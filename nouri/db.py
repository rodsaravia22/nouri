import sqlite3
from pathlib import Path

from flask import current_app, g


def conexion():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def cerrar(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def inicializar():
    db = conexion()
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
