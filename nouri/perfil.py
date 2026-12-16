import sqlite3
from flask import Blueprint, abort, flash, g, redirect, render_template, request
from werkzeug.security import check_password_hash

from .auth import identidad, iniciar, proteger
from .db import conexion

bp = Blueprint("perfil", __name__)


def direcciones():
    return conexion().execute("""SELECT * FROM direcciones WHERE usuario_id=titular()
        ORDER BY principal DESC,id DESC""").fetchall()


def direccion(did):
    if not did or not 0 < did < 2**63:
        abort(404)
    fila = conexion().execute("SELECT * FROM direcciones WHERE id=? AND usuario_id=titular()",
                              (did,)).fetchone()
    if not fila:
        abort(404)
    return fila


@bp.route("/perfil", methods=["GET", "POST"])
def perfil():
    if request.method == "GET":
        return render_template("perfil.html", titulo="Mi perfil", activo="perfil", lugares=direcciones())
    db = conexion()
    datos = request.form
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            nombre, correo = identidad(datos.get("nombre",""), datos.get("correo",""))
            nueva = datos.get("nueva","")
            renovar = nueva or correo != g.usuario["correo"]
            if renovar:
                anterior = db.execute("SELECT hash FROM usuarios WHERE id=titular()").fetchone()[0]
                if not check_password_hash(anterior, datos.get("actual","")):
                    raise ValueError("Revisa la contraseña actual.")
                if nueva != datos.get("repetir",""):
                    raise ValueError("Las contraseñas no coinciden.")
                db.execute("""UPDATE usuarios SET hash=?,version=version+1 WHERE id=titular()""",
                           (proteger(nueva) if nueva else anterior,))
            db.execute("UPDATE usuarios SET nombre=?,correo=?,actualizado=CURRENT_TIMESTAMP WHERE id=titular()",
                       (nombre,correo))
        if renovar:
            iniciar(g.usuario["id"], g.usuario["version"]+1)
    except (ValueError, sqlite3.IntegrityError) as error:
        mensaje = str(error) if isinstance(error, ValueError) else "Correo no disponible."
        return render_template("perfil.html", titulo="Mi perfil", activo="perfil",
                               lugares=direcciones(), error=mensaje), 400
    flash("Perfil actualizado")
    return redirect("/perfil", 303)


@bp.post("/direcciones")
def guardar():
    datos = request.form
    db = conexion()
    with db:
        db.execute("BEGIN IMMEDIATE")
        did = direccion(datos.get("id",type=int))["id"] if datos.get("id") else None
        if datos.get("accion") == "eliminar" and did:
            db.execute("DELETE FROM direcciones WHERE id=? AND usuario_id=titular()", (did,))
        else:
            campos = [datos.get(k,"").strip() for k in ("alias","destinatario","ciudad","direccion","referencia")]
            if not all(campos[:-1]) or any(len(v)>150 for v in campos):
                abort(400, "Revisa los campos de la dirección.")
            principal = int("principal" in datos)
            if principal:
                db.execute("UPDATE direcciones SET principal=0 WHERE usuario_id=titular()")
            if did:
                db.execute("""UPDATE direcciones SET alias=?,destinatario=?,ciudad=?,direccion=?,
                    referencia=?,principal=? WHERE id=? AND usuario_id=titular()""", (*campos,principal,did))
            else:
                db.execute("""INSERT INTO direcciones(usuario_id,alias,destinatario,ciudad,direccion,
                    referencia,principal) VALUES(titular(),?,?,?,?,?,?)""", (*campos,principal))
        filas = direcciones()
        if filas and not filas[0]["principal"]:
            db.execute("UPDATE direcciones SET principal=1 WHERE id=?", (filas[0]["id"],))
    flash("Direcciones actualizadas")
    return redirect("/perfil#direcciones", 303)
