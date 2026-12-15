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
    import csv,sys,hashlib
    sys.stdout.reconfigure(encoding="utf-8")
    with TemporaryDirectory() as carpeta:
        with create_app({"DATABASE":Path(carpeta)/"audit.db"}).app_context():
            filas=list(auditar(conexion()))
            salida=csv.writer(sys.stdout,lineterminator="\n")
            if "--registro" in sys.argv:
                salida.writerow(["tipo","id","nombre","ruta","fuente","licencia","bytes","sha256"])
                for tipo,codigo,nombre,ruta in filas:
                    if not ruta:
                        salida.writerow([tipo,codigo,nombre,"","pendiente","","",""])
                        continue
                    datos=(Path("nouri/static")/ruta).read_bytes()
                    origen="OpenAI ImageGen" if ruta.startswith("fotos/") else "IA heredada según README"
                    salida.writerow([tipo,codigo,nombre,ruta,origen,"Ilustración del proyecto, ver FOTOS.md",
                                     len(datos),hashlib.sha256(datos).hexdigest()])
            else:
                salida.writerows(filas)
