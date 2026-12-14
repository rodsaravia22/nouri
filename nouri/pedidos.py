from datetime import datetime, timedelta, timezone

from flask import Blueprint, abort, flash, redirect, render_template, request

from .db import conexion
from .catalogo import recibir_linea
from .mercado import resumen

bp = Blueprint("pedidos", __name__)
ETAPAS = ("Pedido confirmado", "En preparación", "En camino", "Entregado")
PAGOS = ("Efectivo al recibir", "QR simulado")


def ahora():
    return datetime.now(timezone(timedelta(hours=-4))).strftime("%Y-%m-%d %H:%M")


@bp.route("/checkout", methods=["GET", "POST"])
def checkout():
    db = conexion()
    with db:
        if request.method == "POST":
            db.execute("BEGIN IMMEDIATE")
        compra = resumen()
        if not compra["filas"]:
            if request.method == "POST":
                abort(400, "Carrito vacío")
            return redirect("/carrito")
        if any(not p["disponible"] or p["alcohol"] for p in compra["filas"]):
            abort(409, "Retira los productos no disponibles del carrito")
        campos = ("destinatario", "ciudad", "direccion", "referencia", "pago")
        datos = {k: request.form.get(k, "").strip() for k in campos}
        valido = all(len(v) <= 150 and (v or k == "referencia") for k, v in datos.items())
        if request.method == "GET" or not valido or datos["pago"] not in PAGOS:
            return render_template("checkout.html", activo="mercado", titulo="Confirmar compra",
                                   pagos=PAGOS, datos=datos, **compra), 400 if request.method == "POST" else 200
        pedido = db.execute("""INSERT INTO pedidos(fecha,destinatario,ciudad,direccion,referencia,
            pago,envio_centavos,total_centavos,estado,etapa)
            VALUES(?,?,?,?,?,?,?,?,'en_camino',0)""",
            (ahora(), *datos.values(), compra["envio"], compra["total"])).lastrowid
        for p in compra["filas"]:
            nombre = f"{p['nombre']} {p['marca']}".strip() + " · " + p["formato"]
            db.execute("""INSERT INTO lineas_pedido VALUES(?,?,?,?,?,?,?,?)""",
                       (pedido, p["id"], nombre, p["unidad_base"], p["cantidad"],
                        p["contenido"], p["precio_centavos"], p["subtotal"]))
        db.execute("DELETE FROM carrito")
    return redirect(f"/pedidos/{pedido}", 303)


@bp.get("/pedidos")
def historial():
    pedidos = conexion().execute("SELECT * FROM pedidos ORDER BY id DESC").fetchall()
    return render_template("pedidos.html", activo="mercado", titulo="Mis pedidos",
                           pedidos=pedidos, etapas=ETAPAS)


def consultar(pid):
    if not 1 <= pid <= 2**63 - 1:
        abort(404)
    p = conexion().execute("SELECT * FROM pedidos WHERE id=?", (pid,)).fetchone()
    if not p:
        abort(404)
    return p


@bp.get("/pedidos/<int:pid>")
def seguimiento(pid):
    p = consultar(pid)
    filas = conexion().execute("SELECT * FROM lineas_pedido WHERE pedido_id=?", (pid,)).fetchall()
    return render_template("seguimiento.html", activo="mercado", titulo=f"Pedido #{pid}",
                           p=p, filas=filas, etapas=ETAPAS)


@bp.post("/pedidos/<int:pid>")
def avanzar(pid):
    db = conexion()
    with db:
        db.execute("BEGIN IMMEDIATE")
        p = consultar(pid)
        etapa = request.form.get("etapa", type=int)
        if p["etapa"] == 3 and etapa == 2:
            flash("El pedido ya fue recibido")
            return redirect(f"/pedidos/{pid}", 303)
        if etapa != p["etapa"] or etapa not in (0, 1, 2) or p["estado"] != "en_camino":
            abort(409, "Actualiza el seguimiento")
        if etapa == 2:
            lineas = db.execute("""SELECT l.*,f.contenido FROM lineas_pedido l
                JOIN fichas f ON f.id=l.ficha_id WHERE pedido_id=?""", (pid,)).fetchall()
            if not lineas:
                abort(409, "Pedido sin productos")
            try:
                for linea in lineas:
                    if linea["contenido"] != linea["referencia"] or not recibir_linea(
                            db, pid, linea["ficha_id"], linea["cantidad"]):
                        abort(409, "Revisa las presentaciones del pedido")
            except ValueError as error:
                abort(409, str(error))
            db.execute("""UPDATE pedidos SET estado='recibido', recibido_en=?, etapa=3
                          WHERE id=?""", (ahora(), pid))
            flash("Pedido recibido. Tu despensa está actualizada")
        else:
            db.execute("UPDATE pedidos SET etapa=etapa+1 WHERE id=?", (pid,))
    return redirect(f"/pedidos/{pid}", 303)
