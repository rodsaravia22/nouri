from flask import Blueprint, render_template

from .catalogo import para_recetas
from .db import conexion
from .plan import activo
from .recetas import comparar

bp = Blueprint("lista", __name__)


def faltantes():
    db = conexion()
    totales = db.execute("""SELECT i.producto_id,p.nombre,p.unidad_base,p.categoria,
            sum(i.cantidad*d.tandas) cantidad
        FROM planes a JOIN dias_plan d ON a.id=d.plan_id
        JOIN ingredientes i ON i.receta_id=d.receta_id JOIN productos p ON p.id=i.producto_id
        WHERE a.usuario_id=titular() AND a.activo=1 GROUP BY i.producto_id ORDER BY p.categoria,p.nombre""")
    filas = [p for p in comparar(totales, para_recetas()) if p["falta"]]
    por_id = {p["producto_id"]: p for p in filas}
    for p in filas:
        p["opciones"] = []
    for f in db.execute("""SELECT id,producto_id,nombre,marca,formato,contenido,precio_centavos FROM comerciales
            WHERE disponible AND apto AND NOT alcohol ORDER BY contenido,id"""):
        p = por_id.get(f["producto_id"])
        if p:
            envases = (p["falta"] + f["contenido"] - 1) // f["contenido"]
            p["opciones"].append(dict(f, envases=envases))
    from .plus import vigente
    if vigente():
        for p in filas:
            p["opciones"].sort(key=lambda f: f["precio_centavos"]*f["envases"])
    return filas


def para_carrito(actual):
    """Propuesta en unidades base, sin escribir en carrito."""
    resultado = dict(actual)
    for p in faltantes():
        pid = p["producto_id"]
        resultado[pid] = max(actual.get(pid, 0), p["falta"])
    return resultado


@bp.get("/lista")
def lista():
    plan = activo()
    total = conexion().execute("""SELECT count(*) FROM dias_plan d JOIN planes p
                                  ON p.id=d.plan_id WHERE p.usuario_id=titular() AND p.activo=1""").fetchone()[0]
    return render_template("lista.html", activo="planificador", titulo="Lista de compras",
                           plan=plan, total=total, filas=faltantes())
