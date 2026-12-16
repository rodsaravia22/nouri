from datetime import datetime, timedelta, timezone

from flask import Blueprint, abort, flash, redirect, render_template, request

from .db import conexion
from . import delivery
from .catalogo import recibir_linea
from .mercado import resumen
from .perfil import direccion, direcciones

bp = Blueprint("pedidos", __name__)
ETAPAS = delivery.ETAPAS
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
        lugares = direcciones()
        if request.method == "GET":
            if "ubicacion" in request.args:
                datos = direccion(request.args.get("ubicacion",type=int))
            elif lugares:
                datos = lugares[0]
        valido = request.method == "POST" and all(len(v) <= 150 and (v or k == "referencia") for k, v in datos.items())
        if request.method == "GET" or not valido or datos["pago"] not in PAGOS:
            return render_template("checkout.html", activo="mercado", titulo="Confirmar compra",
                                   pagos=PAGOS, lugares=lugares, datos=datos, **compra), 400 if request.method == "POST" else 200
        pedido = db.execute("""INSERT INTO pedidos(usuario_id,fecha,destinatario,ciudad,direccion,referencia,
            pago,envio_centavos,total_centavos,estado,etapa)
            VALUES(titular(),?,?,?,?,?,?,?,?,'en_camino',0)""",
            (ahora(), *datos.values(), compra["envio"], compra["total"])).lastrowid
        delivery.programar(db, pedido, request.form.get("modo") == "demo")
        for p in compra["filas"]:
            nombre = f"{p['nombre']} {p['marca']}".strip() + " · " + p["formato"]
            db.execute("""INSERT INTO lineas_pedido VALUES(?,?,?,?,?,?,?,?)""",
                       (pedido, p["id"], nombre, p["unidad_base"], p["cantidad"],
                        p["contenido"], p["precio_centavos"], p["subtotal"]))
        db.execute("DELETE FROM carrito WHERE usuario_id=titular()")
    return redirect(f"/pedidos/{pedido}", 303)


@bp.get("/pedidos")
def historial():
    delivery.sincronizar()
    pedidos = conexion().execute("SELECT * FROM pedidos WHERE usuario_id=titular() ORDER BY id DESC").fetchall()
    return render_template("pedidos.html", activo="mercado", titulo="Mis pedidos",
                           pedidos=pedidos, etapas=ETAPAS)


def consultar(pid):
    if not 1 <= pid <= 2**63 - 1:
        abort(404)
    p = conexion().execute("SELECT * FROM pedidos WHERE usuario_id=titular() AND id=?", (pid,)).fetchone()
    if not p:
        abort(404)
    return p


@bp.get("/pedidos/<int:pid>")
def seguimiento(pid):
    delivery.sincronizar()
    p = consultar(pid)
    filas = conexion().execute("SELECT * FROM lineas_pedido WHERE pedido_id=?", (pid,)).fetchall()
    return render_template("seguimiento.html", activo="mercado", titulo=f"Pedido #{pid}",
                           p=p, filas=filas, etapas=ETAPAS[:4], eventos=delivery.historial(pid),
                           fin=(p["inicio_utc"] or 0)+(p["duracion"] or 0),
                           hora=delivery.hora, ahora=delivery.reloj())


@bp.post("/pedidos/<int:pid>")
def avanzar(pid):
    db = conexion()
    with db:
        db.execute("BEGIN IMMEDIATE")
        delivery.actualizar(db)
        p = consultar(pid)
        if p["cancelado"] is not None:
            abort(409,"El pedido ya está cancelado.")
        if request.form.get("accion") == "cancelar":
            if p["etapa"] >= 2 or p["estado"] == "recibido":
                abort(409,"Este pedido ya no se puede cancelar.")
            db.execute("UPDATE pedidos SET cancelado=? WHERE id=? AND usuario_id=titular()",
                       (delivery.reloj(),pid))
            flash("Pedido cancelado")
            return redirect(f"/pedidos/{pid}",303)
        etapa = request.form.get("etapa", type=int)
        if p["estado"] == "recibido" and etapa in (2,3):
            flash("El pedido ya fue recibido")
            return redirect(f"/pedidos/{pid}", 303)
        manual = p["inicio_utc"] is None
        if etapa != p["etapa"] or (not manual and etapa != 3) or p["estado"] != "en_camino":
            abort(409, "Actualiza el seguimiento")
        if etapa in (2, 3):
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
                          WHERE usuario_id=titular() AND id=?""", (ahora(), pid))
            db.execute("INSERT INTO historial_pedido VALUES(?,4,?)", (pid,delivery.reloj()))
            from .plus import inventario
            inventario()
            flash("Pedido recibido. Tu despensa está actualizada")
        else:
            db.execute("UPDATE pedidos SET etapa=etapa+1 WHERE usuario_id=titular() AND id=?", (pid,))
    return redirect(f"/pedidos/{pid}", 303)
