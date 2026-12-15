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
        AND inicio<=? AND fin>? ORDER BY tipo='Plus' DESC,inicio DESC LIMIT 1""",
        (ahora,ahora)).fetchone()


def procesar(actualizar=True):
    db = conexion()
    t = delivery.reloj()
    with db:
        p = db.execute("SELECT * FROM periodos WHERE usuario_id=titular() AND tipo='Plus' ORDER BY inicio DESC LIMIT 1").fetchone()
        while p and p["renovar"] and p["fin"] <= t:
            fin = p["fin"]
            if not db.execute("UPDATE periodos SET renovar=0 WHERE id=? AND renovar=1",(p["id"],)).rowcount:
                break
            db.execute("INSERT INTO periodos VALUES(NULL,titular(),'Plus',?,?,1)",(fin,mes(fin)))
            p = db.execute("SELECT * FROM periodos WHERE id=last_insert_rowid()").fetchone()
        g.plus = vigente()
        if actualizar:
            caducidades(db,t)
        if g.plus:
            plan = g.plus
            quedan = plan["fin"]-t
            if plan["tipo"]=="Prueba":
                if quedan<=DIA:
                    avisar(f"plan-dia-{plan['id']}", "Tu prueba gratuita termina mañana.")
                elif quedan<=3*DIA:
                    avisar(f"plan-tres-{plan['id']}", "Quedan tres días o menos de prueba gratuita.")
            elif quedan<=2*DIA:
                avisar(f"plan-fin-{plan['id']}", "Tu renovación está próxima." if plan["renovar"] else "Tu suscripción vence pronto.")
            if p and p["inicio"]<=t and p["fin"]>t:
                avisar(f"plan-alta-{p['id']}","Tu suscripción Nouri Plus está activa.")
        anterior = db.execute("""SELECT * FROM periodos WHERE usuario_id=titular()
                               AND fin<=? ORDER BY fin DESC LIMIT 1""",(t,)).fetchone()
        if anterior:
            if not g.plus:
                texto = "Tu prueba ha finalizado." if anterior["tipo"]=="Prueba" else "Tu suscripción venció."
                avisar(f"plan-cuenta-{anterior['id']}",texto+" Cuenta congelada. Tus datos están guardados.")
            elif anterior["tipo"]=="Prueba" and anterior["fin"]==g.plus["inicio"]:
                avisar(f"plan-final-{anterior['id']}","Tu prueba ha finalizado.")
        if not actualizar:
            return
        delivery.actualizar(db)
        for pedido in db.execute("""SELECT id FROM pedidos WHERE usuario_id=titular()
                AND cancelado IS NULL AND etapa=2 AND inicio_utc+duracion BETWEEN ? AND
                ? + CASE duracion WHEN 60 THEN 10 ELSE 300 END""",(t+1,t)):
            avisar(f"pedido-{pedido[0]}-cerca","Tu pedido está por llegar.")


def revisar():
    if not g.get("usuario"):
        return
    procesar(request.method=="GET")
    if g.plus or request.blueprint in {"auth","perfil","plus","admin","push"}:
        return
    if request.endpoint in {"pedidos.historial","pedidos.seguimiento","pedidos.avanzar"}:
        return
    if request.method != "GET" or request.endpoint=="despensa.catalogo_json" or request.accept_mimetypes.best=="application/json":
        abort(403)
    return redirect("/plus",303)


@bp.post("/datos/solicitar")
def solicitar():
    tipo=request.form.get("tipo")
    if tipo not in ("exportacion","eliminacion"):
        abort(400)
    db=conexion()
    with db:
        db.execute("INSERT OR IGNORE INTO solicitudes_datos VALUES(titular(),?,?)",(tipo,delivery.reloj()))
    flash("Solicitud registrada para revisión manual.")
    return redirect("/perfil",303)


@bp.route("/plus", methods=["GET","POST"])
def planes():
    db = conexion()
    t = delivery.reloj()
    if request.method == "POST":
        with db:
            db.execute("BEGIN IMMEDIATE")
            p = vigente()
            accion = request.form.get("accion")
            pago = db.execute("""SELECT * FROM periodos WHERE usuario_id=titular()
                                AND tipo='Plus' AND fin>? ORDER BY fin DESC LIMIT 1""",(t,)).fetchone()
            if accion in ("cancelar","renovar") and pago:
                renovar = int(accion=="renovar")
                db.execute("UPDATE periodos SET renovar=? WHERE id=?",(renovar,pago["id"]))
                flash("Renovación activada." if renovar else "Renovación cancelada. Conservas Plus hasta el vencimiento.")
            elif accion=="pagar" and not pago:
                inicio = p["fin"] if p else t
                nuevo = db.execute("INSERT INTO periodos VALUES(NULL,titular(),'Plus',?,?,1)",(inicio,mes(inicio)))
                if p:
                    avisar(f"plan-programado-{inicio}","Nouri Plus comenzará al finalizar tu prueba.")
                else:
                    avisar(f"plan-alta-{nuevo.lastrowid}","Cuenta reactivada. Tu suscripción Nouri Plus está activa.")
                flash("Nouri Plus programado." if p else "Cuenta reactivada.")
            else:
                abort(409,"Actualiza el estado de tu plan.")
        return redirect("/plus",303)
    filas = db.execute("SELECT * FROM periodos WHERE usuario_id=titular() ORDER BY inicio DESC").fetchall()
    return render_template("plus.html",activo="perfil",titulo="Nouri Plus",periodos=filas,
        pago=next((p for p in filas if p["tipo"]=="Plus" and p["fin"]>t),None),
        horas=max(0,(g.plus["fin"]-t+3599)//3600) if g.plus else 0, fecha_plan=fecha_plan)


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
        if pid == modificado and 0 < stock.get(pid,0) <= (1 if unidad=="unidad" else 100):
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
