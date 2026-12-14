import unicodedata

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from . import catalogo
from .db import conexion

bp = Blueprint("despensa", __name__, url_prefix="/despensa")


def normalizar(texto):
    letras = unicodedata.normalize("NFD", texto.casefold())
    return "".join(c for c in letras if not unicodedata.combining(c))


@bp.get("")
def lista():
    todos = catalogo.productos()
    inventario = [p for p in todos if p["cantidad"] is not None]
    categoria = request.args.get("categoria", "")
    busqueda = request.args.get("q", "").strip()
    visibles = [p for p in inventario
                if (not categoria or p["categoria"] == categoria)
                and normalizar(busqueda) in normalizar(p["nombre"])]
    return render_template("despensa.html", activo="despensa", productos=todos,
                           total=len(inventario), visibles=visibles, q=busqueda,
                           categorias=sorted({p["categoria"] for p in todos}), categoria=categoria)


@bp.post("/<accion>")
def modificar(accion):
    if accion not in ("agregar", "editar", "eliminar"):
        abort(404)
    identificador = request.form.get("producto", "")
    if not identificador.isdecimal() or len(identificador) > 9:
        abort(400)
    producto = catalogo.producto(int(identificador))
    if producto is None:
        abort(404)
    codigo = producto["id"]
    db = conexion()
    with db:
        if accion == "eliminar":
            if request.form.get("confirmar") != "si":
                abort(400)
            resultado = db.execute("DELETE FROM despensa WHERE producto_id=?", (codigo,))
            if not resultado.rowcount:
                abort(404)
            mensaje = "Alimento eliminado"
        else:
            valor = request.form.get("cantidad", "").strip()
            if not valor.isdecimal() or len(valor) > 9:
                abort(400, "Usa un número entero de hasta nueve cifras.")
            cantidad = int(valor)
            if accion == "agregar":
                if cantidad == 0:
                    abort(400, "Agrega una cantidad mayor que cero.")
                db.execute("BEGIN IMMEDIATE")
                if catalogo.saldos().get(codigo, 0) + cantidad > 999999999:
                    abort(400, "La cantidad total supera el máximo permitido.")
                catalogo.sumar(db, codigo, cantidad)
                mensaje = "Cantidad agregada"
            else:
                resultado = db.execute("UPDATE despensa SET cantidad=? WHERE producto_id=?",
                                       (cantidad, codigo))
                if not resultado.rowcount:
                    abort(404)
                mensaje = "Cantidad actualizada"
    flash(f"{mensaje} · {producto['nombre']}")
    return redirect(url_for("despensa.lista"), code=303)
