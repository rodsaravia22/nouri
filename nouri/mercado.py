from pathlib import Path
from urllib.parse import urlencode

from flask import Blueprint, abort, flash, redirect, render_template, request

from . import catalogo, lista, plus
from .db import conexion
from .medidas import MAXIMO, mostrar

bp = Blueprint("mercado", __name__)



def migrar(db):
    if db.execute("PRAGMA user_version").fetchone()[0] == 3:
        with db:
            db.executescript("BEGIN IMMEDIATE;\n" + Path(__file__).with_name("v4.sql").read_text("utf8"))


@bp.app_template_filter("bs")
def bs(centavos):
    return f"Bs {centavos // 100},{centavos % 100:02}"


@bp.app_context_processor
def medidas():
    return dict(medir=mostrar)


@bp.get("/mercado")
def mercado():
    filtros = request.args.to_dict()
    pagina = max(1, request.args.get("pagina", 1, type=int))
    filtros["pagina"] = pagina
    filas, mas = catalogo.buscar(filtros, tienda=True)
    opciones = {}
    for campo in ("categoria", "subcategoria", "formato"):
        opciones[campo] = [r[0] for r in conexion().execute(
            f"SELECT DISTINCT {campo} FROM comerciales WHERE disponible ORDER BY 1")]

    def enlace(n):
        return "?" + urlencode(dict(filtros, pagina=n))

    return render_template("mercado.html", activo="mercado", titulo="Mercado", envio=tarifa(), filas=filas,
                           opciones=opciones, pagina=pagina, mas=mas, enlace=enlace)


def tarifa():
    periodo = plus.vigente()
    if not periodo:
        abort(403)
    return 500 if periodo["tipo"] == "Plus" else 1500


def resumen():
    filas = []
    for r in conexion().execute("""SELECT c.*,a.cantidad FROM carrito a
            JOIN comerciales c ON c.id=a.ficha_id WHERE a.usuario_id=titular() ORDER BY c.clave"""):
        p = catalogo.presentar(r)
        p["subtotal"] = p["cantidad"] * p["precio_centavos"]
        filas.append(p)
    subtotal = sum(p["subtotal"] for p in filas)
    envio = tarifa() if filas else 0
    return dict(filas=filas, subtotal=subtotal, envio=envio, total=subtotal+envio)


def guardar(fid, cantidad):
    p = catalogo.ficha(fid)
    if not p or not p["disponible"] or p["alcohol"] or not 0 < cantidad * p["contenido"] <= MAXIMO:
        abort(400, "Presentación o cantidad no disponible")
    conexion().execute("""INSERT INTO carrito VALUES(titular(),?,?) ON CONFLICT(usuario_id,ficha_id)
                        DO UPDATE SET cantidad=excluded.cantidad""", (fid, cantidad))


def transferir():
    actuales = dict(conexion().execute("""SELECT producto_id,sum(cantidad*contenido)
        FROM carrito JOIN comerciales ON id=ficha_id WHERE usuario_id=titular() AND apto AND disponible GROUP BY producto_id"""))
    for p in lista.faltantes():
        pid = p["producto_id"]
        falta = p["falta"] - actuales.get(pid, 0)
        if falta <= 0 or not p["opciones"]:
            continue
        elegido = request.form.get(str(pid))
        if elegido == "omitir":
            continue
        f = next((x for x in p["opciones"] if str(x["id"]) == elegido), None)
        if not f:
            abort(409, "Actualiza la lista de compras")
        extra = (falta + f["contenido"] - 1) // f["contenido"]
        guardar(f["id"], cantidad_actual(f["id"]) + extra)


def cantidad_actual(fid):
    fila = conexion().execute("SELECT cantidad FROM carrito WHERE usuario_id=titular() AND ficha_id=?", (fid,)).fetchone()
    return fila[0] if fila else 0


@bp.route("/carrito", methods=["GET", "POST"])
def carrito():
    if request.method == "GET":
        return render_template("carrito.html", activo="mercado", titulo="Mi carrito", **resumen())
    accion = request.form["accion"]
    db = conexion()
    with db:
        db.execute("BEGIN IMMEDIATE")
        if accion == "lista":
            transferir()
        elif accion == "vaciar" and request.form.get("confirmar") == "si":
            db.execute("DELETE FROM carrito WHERE usuario_id=titular()")
        else:
            fid = request.form.get("id", type=int)
            if not fid or not 0 < fid <= MAXIMO:
                abort(400)
            n = cantidad_actual(fid)
            if accion == "quitar":
                db.execute("DELETE FROM carrito WHERE usuario_id=titular() AND ficha_id=?", (fid,))
            elif accion == "agregar":
                delta = request.form.get("cantidad", 0, type=int)
                if delta <= 0:
                    abort(400)
                guardar(fid, n+delta)
            elif accion in ("mas", "menos") and n:
                guardar(fid, n + (1 if accion == "mas" else -1))
            else:
                abort(400)
    flash("Carrito actualizado")
    if accion == "agregar":
        return redirect("/mercado?" + urlencode(request.args), 303)
    return redirect("/carrito", 303)
