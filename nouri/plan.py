from . import plus
from datetime import date, datetime, timedelta, timezone

from flask import Blueprint, abort, flash, redirect, render_template, request

from .db import conexion
from .recetas import entero

bp = Blueprint("plan", __name__)


def activo():
    return conexion().execute("SELECT * FROM planes WHERE usuario_id=titular() AND activo=1").fetchone()


def fecha(valor):
    try:
        dia = date.fromisoformat(valor)
        if dia.isoformat() == valor and dia <= date.max - timedelta(days=30):
            return dia
    except (ValueError, TypeError):
        pass
    abort(400, "Elige una fecha de inicio válida.")


def duracion(valor):
    if valor not in ("7", "30"):
        abort(400, "Elige un periodo de 7 o 30 días.")
    return int(valor)


def calendario(inicio, dias):
    nombres = "Lun Mar Mié Jue Vie Sáb Dom".split()
    meses = "ene feb mar abr may jun jul ago sep oct nov dic".split()
    for i in range(dias):
        dia = inicio + timedelta(days=i)
        yield dia.isoformat(), f"{nombres[dia.weekday()]} {dia.day} {meses[dia.month-1]}"


@bp.route("/planificador", methods=["GET", "POST"])
def planificador():
    db = conexion()
    if request.method == "POST":
        datos = request.form
        inicio = fecha(datos.get("inicio"))
        dias = duracion(datos.get("dias"))
        with db:
            db.execute("BEGIN IMMEDIATE")
            anterior = activo()
            if str(anterior["id"] if anterior else 0) != datos.get("plan"):
                abort(409, "Cambió el plan. Recarga la página.")
            plan = db.execute("SELECT id FROM planes WHERE usuario_id=titular() AND inicio=? AND duracion=?",
                              (inicio.isoformat(), dias)).fetchone()
            db.execute("UPDATE planes SET activo=0 WHERE usuario_id=titular() AND activo=1")
            if plan:
                pid = plan["id"]
                db.execute("UPDATE planes SET activo=1 WHERE usuario_id=titular() AND id=?", (pid,))
            else:
                pid = db.execute("INSERT INTO planes(usuario_id,inicio,duracion,activo) VALUES (titular(),?,?,1)",
                                 (inicio.isoformat(), dias)).lastrowid
            accion = datos.get("accion")
            mensaje = "Plan activo actualizado."
            if accion in ("guardar", "quitar"):
                dia = datos.get("fecha")
                if dia not in dict(calendario(inicio, dias)):
                    abort(400, "La fecha no pertenece al plan.")
                if accion == "quitar":
                    if not plan or not plan["id"] == (anterior["id"] if anterior else None):
                        abort(409, "Activa el plan antes de retirar comidas.")
                    db.execute("DELETE FROM dias_plan WHERE plan_id=? AND fecha=?", (pid, dia))
                    mensaje = "Comida retirada del plan."
                else:
                    rid = entero(datos.get("receta"), 1, 999999999)
                    if not db.execute("SELECT 1 FROM ingredientes WHERE receta_id=?", (rid,)).fetchone():
                        abort(400, "Elige una receta con ingredientes.")
                    db.execute("""INSERT INTO dias_plan VALUES (?,?,?,?)
                        ON CONFLICT(plan_id,fecha) DO UPDATE SET
                        receta_id=excluded.receta_id,tandas=excluded.tandas""",
                               (pid, dia, rid, entero(datos.get("tandas"))))
                    mensaje = "Comida guardada en tu plan."
            elif accion == "completar":
                if dias != 30 or not plus.vigente():
                    abort(403)
                from .recetas import recomendaciones
                opciones = recomendaciones()
                for i,(dia,_) in enumerate(calendario(inicio,dias)):
                    db.execute("INSERT OR IGNORE INTO dias_plan VALUES (?,?,?,1)",
                               (pid,dia,opciones[i]["id"]))
                mensaje = "Mes completado según tu despensa."
            elif accion != "activar":
                abort(400, "Acción desconocida.")
            if plus.vigente():
                from .lista import faltantes
                plus.recordar_lista(faltantes())
        flash(mensaje)
        return redirect("/planificador", 303)

    actual = activo()
    hoy = datetime.now(timezone(timedelta(hours=-4))).date()
    inicio = fecha(request.args.get("inicio", actual["inicio"] if actual else hoy.isoformat()))
    dias = duracion(request.args.get("dias", str(actual["duracion"]) if actual else "7"))
    plan = db.execute("SELECT * FROM planes WHERE usuario_id=titular() AND inicio=? AND duracion=?",
                      (inicio.isoformat(), dias)).fetchone()
    comidas = {p["fecha"]: p for p in db.execute("""SELECT d.*,r.nombre,m.icono,m.porciones
        FROM dias_plan d JOIN recetas r ON r.id=d.receta_id
        JOIN detalles_receta m USING(receta_id) WHERE plan_id=?""", (plan["id"] if plan else None,))}
    fechas = dict(calendario(inicio, dias))
    seleccion = request.args.get("fecha", next((d for d in fechas if d not in comidas), next(iter(fechas))))
    if seleccion not in fechas:
        abort(400, "Fecha fuera del plan.")
    previa = dict(comidas.get(seleccion, {}))
    recetas = db.execute("""SELECT r.id,r.nombre,m.porciones FROM recetas r
        JOIN detalles_receta m ON m.receta_id=r.id ORDER BY r.nombre""").fetchall()
    rid = entero(request.args.get("receta", previa.get("receta_id", 0)), 0, 999999999)
    tandas = entero(request.args.get("tandas", previa.get("tandas", 1)))
    return render_template("plan.html", activo="planificador", dias=dias, inicio=inicio,
                           actual=actual, plan=plan, comidas=comidas, fechas=fechas,
                           seleccion=seleccion, recetas=recetas, rid=rid, tandas=tandas,
                           guardados=db.execute("SELECT * FROM planes WHERE usuario_id=titular() ORDER BY id DESC").fetchall())
