import re
from collections import defaultdict
from pathlib import Path

from flask import Blueprint, abort, render_template, request

from . import catalogo
from .db import conexion
from .importar import clave

bp = Blueprint("recetas", __name__)


def migrar(db):
    with db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("PRAGMA user_version").fetchone()[0] != 2:
            return
        db.execute("""CREATE TABLE detalles_receta (
            receta_id INTEGER PRIMARY KEY REFERENCES recetas,
            categoria TEXT NOT NULL, minutos INTEGER NOT NULL CHECK(minutos>0),
            icono TEXT NOT NULL, descripcion TEXT NOT NULL,
            porciones INTEGER NOT NULL CHECK(porciones>0), dificultad TEXT NOT NULL
        ) STRICT""")
        db.execute("""ALTER TABLE dias_plan ADD COLUMN tandas INTEGER NOT NULL
                      DEFAULT 1 CHECK(tandas BETWEEN 1 AND 6)""")
        productos = {(p["nombre_normalizado"], p["unidad_base"]): p["id"]
                     for p in db.execute("SELECT * FROM productos")}
        for linea in Path(__file__).with_name("recetario.txt").read_text(encoding="utf8").splitlines():
            categoria, minutos, icono, nombre, texto, ingredientes, *pasos = linea.split("|")
            if ingredientes == "-":
                rid = db.execute("SELECT id FROM recetas WHERE nombre=?", (nombre,)).fetchone()[0]
            else:
                rid = db.execute("INSERT INTO recetas(nombre,preparacion) VALUES (?,?)",
                                 (nombre, "\n".join(pasos))).lastrowid
                for item in ingredientes.split(";"):
                    producto, cantidad, unidad = item.split(":")
                    pid = productos[clave(producto), unidad]
                    db.execute("INSERT INTO ingredientes VALUES (?,?,?)", (rid, pid, cantidad))
            nivel = "Media" if nombre.startswith(("Silpancho", "Risotto", "Albóndigas", "Macarrones")) else "Fácil"
            db.execute("INSERT INTO detalles_receta VALUES (?,?,?,?,?,?,?)",
                       (rid, categoria, minutos, icono, texto, 1 if rid == 3 else 2, nivel))
        db.execute("PRAGMA user_version = 3")


def entero(valor, minimo=1, maximo=6):
    if not re.fullmatch(r"[0-9]{1,9}", str(valor)) or not minimo <= int(valor) <= maximo:
        abort(400, "Cantidad fuera de rango.")
    return int(valor)


def comparar(filas, saldos, tandas=1):
    resultado = []
    for p in filas:
        necesario = p["cantidad"] * tandas
        disponible = saldos.get(p["producto_id"], 0)
        resultado.append(dict(p, necesario=necesario, disponible=disponible,
                              falta=max(0, necesario - disponible)))
    return resultado


FOTOS = {int(p.stem[5:]):p.name for p in (Path(__file__).parent/"static"/"fotos").glob("plato*.webp")}


def recomendaciones(rid=None, tandas=1):
    db = conexion()
    saldos = catalogo.para_recetas()
    grupos = defaultdict(list)
    for p in db.execute("""SELECT i.*,p.nombre,p.unidad_base FROM ingredientes i
            JOIN productos p ON p.id=i.producto_id WHERE ? IS NULL OR receta_id=?
            ORDER BY i.receta_id,p.nombre""", (rid, rid)):
        grupos[p["receta_id"]].append(p)
    fotos = {}
    for f in db.execute("""SELECT * FROM comerciales WHERE apto AND producto_id IN
                           (SELECT producto_id FROM ingredientes) ORDER BY id"""):
        imagen = catalogo.presentar(f)["imagen"]
        if imagen:
            fotos.setdefault(f["producto_id"], imagen)
    platos = []
    for r in db.execute("""SELECT r.*,d.* FROM recetas r JOIN detalles_receta d ON r.id=d.receta_id
                           WHERE ? IS NULL OR r.id=?""", (rid, rid)):
        items = comparar(grupos[r["id"]], saldos, tandas)
        if not items:
            continue
        faltan = [p for p in items if p["falta"]]
        porcentaje = 100 * (len(items) - len(faltan)) / len(items)
        pasos = re.split(r"\n|(?:^| )\d+\. ", r["preparacion"])
        if tandas > 1:
            pasos = [re.sub(r"(\d+) ml", lambda m: f"{int(m[1]) * tandas} ml", paso) for paso in pasos]
        principales = sorted(items, key=lambda p: p["nombre"] in ("Aceite", "Ajo", "Cebolla morada"))
        imagenes = [fotos[p["producto_id"]] for p in principales if p["producto_id"] in fotos][:3]
        platos.append(dict(r, plato=FOTOS.get(r["id"]), imagenes=imagenes, items_receta=items, faltan=faltan, porcentaje=porcentaje,
                           porcentaje_texto=f"{porcentaje:.1f}".replace(".", ","),
                           pasos=list(filter(None, pasos)), personas=r["porciones"] * tandas))
    return sorted(platos, key=lambda r: (-r["porcentaje"], clave(r["nombre"])))


@bp.get("/recetas")
def indice():
    platos = recomendaciones()
    categorias = sorted({r["categoria"] for r in platos})
    q = clave(request.args.get("q", ""))
    categoria = request.args.get("categoria")
    tiempo = entero(request.args.get("tiempo") or 999, 1, 999)
    minimo = entero(request.args.get("minimo") or 0, 0, 100)
    resultado = [r for r in platos if (not categoria or categoria == r["categoria"])
                 and r["minutos"] <= tiempo and r["porcentaje"] >= minimo
                 and q in clave(r["nombre"] + " " + " ".join(p["nombre"] for p in r["items_receta"]))]
    return render_template("recetas.html", activo="recetas", platos=resultado, categorias=categorias)


@bp.get("/recetas/<int:rid>")
def detalle(rid):
    tandas = entero(request.args.get("tandas", 1))
    platos = recomendaciones(entero(rid, 1, 999999999), tandas)
    if not platos:
        abort(404)
    from .energia import por_persona
    return render_template("detalle.html", energia=por_persona(platos[0]), activo="recetas", titulo=platos[0]["nombre"],
                           r=platos[0], tandas=tandas)
