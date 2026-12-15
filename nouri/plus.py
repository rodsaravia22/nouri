import calendar
from datetime import datetime
from flask import Blueprint, abort, flash, g, redirect, render_template, request

from . import delivery
from .db import conexion

bp = Blueprint("plus", __name__)
DIA = 86400


def mes(t):
    d = datetime.fromtimestamp(t, delivery.BOLIVIA)
    m = d.month % 12 + 1
    y = d.year + int(m == 1)
    return int(d.replace(year=y, month=m, day=min(d.day,calendar.monthrange(y,m)[1])).timestamp())


def avisar(evento, texto):
    conexion().execute("""INSERT OR IGNORE INTO avisos(usuario_id,evento,mensaje,instante)
        VALUES(titular(),?,?,?)""", (evento,texto,delivery.reloj()))


def vigente():
    ahora = delivery.reloj()
    return conexion().execute("""SELECT * FROM periodos WHERE usuario_id=titular()
        AND inicio<=? AND fin>? ORDER BY inicio DESC LIMIT 1""",
        (ahora,ahora)).fetchone()


def revisar():
    if not g.get("usuario"):
        return
    db = conexion()
    t = delivery.reloj()
    with db:
        p = db.execute("SELECT * FROM periodos WHERE usuario_id=titular() ORDER BY inicio DESC LIMIT 1").fetchone()
        while p and p["renovar"] and p["fin"] <= t:
            fin = p["fin"]
            if not db.execute("UPDATE periodos SET renovar=0 WHERE id=? AND renovar=1",(p["id"],)).rowcount:
                break
            db.execute("INSERT INTO periodos VALUES(NULL,titular(),'Plus',?,?,1)",(fin,mes(fin)))
            p = db.execute("SELECT * FROM periodos WHERE id=last_insert_rowid()").fetchone()
        g.plus = vigente()
        if request.method == "GET":
            caducidades(db, t)
        if g.plus and g.plus["fin"]-t <= 2*DIA:
            avisar(f"fin-{g.plus['id']}",g.plus["tipo"]+" · El período termina en menos de dos días.")
        if request.method == "GET" and db.execute("SELECT 1 FROM pedidos WHERE usuario_id=titular() AND cancelado IS NULL AND etapa<3 AND inicio_utc IS NOT NULL").fetchone():
            delivery.actualizar(db)


@bp.route("/plus", methods=["GET","POST"])
def planes():
    db = conexion()
    t = delivery.reloj()
    if request.method == "POST":
        with db:
            db.execute("BEGIN IMMEDIATE")
            p = vigente()
            accion = request.form.get("accion")
            if accion == "cancelar" and p and p["renovar"]:
                db.execute("UPDATE periodos SET renovar=0 WHERE id=?",(p["id"],))
                flash("Renovación cancelada. Conservas Plus hasta el vencimiento.")
            elif not p and accion in ("prueba","pagar"):
                prueba = accion == "prueba"
                if prueba and db.execute("SELECT 1 FROM periodos WHERE usuario_id=titular()").fetchone():
                    abort(409,"Prueba ya utilizada o plan contratado.")
                db.execute("INSERT INTO periodos VALUES(NULL,titular(),?,?,?,?)",
                           ("Prueba" if prueba else "Plus",t,t+7*DIA if prueba else mes(t),int(not prueba)))
                flash("Nouri Plus activo")
            else:
                abort(409,"Actualiza el estado de tu plan.")
        return redirect("/plus",303)
    filas = db.execute("SELECT * FROM periodos WHERE usuario_id=titular() ORDER BY inicio DESC").fetchall()
    return render_template("plus.html",activo="perfil",titulo="Nouri Plus",periodos=filas,
        dias=(g.plus["fin"]-t+DIA-1)//DIA if g.plus else 0, fecha_plan=fecha_plan)


def fecha_plan(t):
    return datetime.fromtimestamp(t,delivery.BOLIVIA).strftime("%d/%m/%Y · %H:%M")


@bp.route("/avisos",methods=["GET","POST"])
def avisos():
    db = conexion()
    if request.method == "POST":
        with db:
            if request.form.get("id") == "todos":
                db.execute("UPDATE avisos SET leido=1 WHERE usuario_id=titular()")
            else:
                db.execute("UPDATE avisos SET leido=1 WHERE usuario_id=titular() AND id=?", (request.form.get("id"),))
        return redirect("/avisos",303)
    return render_template("avisos.html",activo="perfil",titulo="Notificaciones",fecha_plan=fecha_plan,
        filas=db.execute("SELECT * FROM avisos WHERE usuario_id=titular() ORDER BY id DESC"))


def inventario(modificado=None):
    from .lista import faltantes
    from .catalogo import saldos
    import secrets
    evento = secrets.token_hex(12)
    avisar(evento,"Despensa actualizada")
    if not vigente():
        return
    db = conexion()
    stock = saldos()
    for pid,nombre,unidad in db.execute("""SELECT DISTINCT producto_id,ingrediente,unidad_base
        FROM comerciales WHERE id IN (SELECT ficha_id FROM lotes WHERE usuario_id=titular())"""):
        if pid == modificado and stock.get(pid,0) <= (1 if unidad=="unidad" else 100):
            avisar(f"bajo-{pid}-{delivery.reloj()//DIA}",nombre+" · Queda poco")
    recordar_lista(faltantes())


def recordar_lista(filas):
    if filas and vigente():
        avisar(f"faltan-{delivery.reloj()//DIA}","Faltan ingredientes del plan. Consulta tu lista de compras.")


def caducidades(db, t):
    hoy = datetime.fromtimestamp(t, delivery.BOLIVIA).date()
    limite = min(hoy.toordinal()+3, hoy.max.toordinal())
    for lote,nombre,fecha in db.execute("""SELECT l.id, f.nombre, l.caducidad
        FROM lotes l JOIN fichas f ON l.ficha_id=f.id
        WHERE l.usuario_id=titular() AND l.total>0 AND l.caducidad<=?""",
        (hoy.fromordinal(limite).isoformat(),)):
        estado = "Venció" if fecha < hoy.isoformat() else "Vence"
        clave = f"fecha-{lote}-{fecha}-{estado}"
        if not db.execute("SELECT 1 FROM avisos WHERE usuario_id=titular() AND evento=?", (clave,)).fetchone():
            avisar(clave, f"{nombre} · {estado} el {fecha}")
