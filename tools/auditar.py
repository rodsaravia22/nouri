"""Ejecutar desde la raíz con python -m tools.auditar. No abre la base privada."""
from pathlib import Path
from tempfile import TemporaryDirectory
from nouri import create_app, catalogo
from nouri.db import conexion


def auditar(db):
    raiz = Path("nouri/static")
    for tipo, filas in (
        ("producto", ((p["id"],p["nombre"],catalogo.presentar(p)["imagen"]) for p in db.execute("SELECT * FROM comerciales ORDER BY id"))),
        ("plato", ((p["id"],p["nombre"],f"fotos/plato{p['id']}.webp") for p in db.execute("SELECT * FROM recetas ORDER BY id")))):
        for codigo,nombre,ruta in filas:
            archivo = raiz/ruta if ruta else None
            if archivo and archivo.is_file():
                datos = archivo.read_bytes()
                assert datos[:4]==b"RIFF" and datos[8:12]==b"WEBP", archivo
                yield tipo,codigo,nombre,ruta
            else:
                yield tipo,codigo,nombre,""


if __name__ == "__main__":
    import csv,sys
    with TemporaryDirectory() as carpeta:
        with create_app({"DATABASE":Path(carpeta)/"audit.db"}).app_context():
            csv.writer(sys.stdout).writerows(auditar(conexion()))
