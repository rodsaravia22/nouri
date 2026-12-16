from datetime import datetime, timedelta, timezone

from flask import g, Blueprint, render_template

from .db import conexion

bp = Blueprint("inicio", __name__)


@bp.app_context_processor
def contexto():
    fecha = datetime.now(timezone(timedelta(hours=-4)))
    dias = "lunes martes miércoles jueves viernes sábado domingo".split()
    meses = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
    pendientes = conexion().execute("SELECT count(*) FROM avisos WHERE usuario_id=titular() AND leido=0").fetchone()[0]
    ultimo = conexion().execute("SELECT id,mensaje FROM avisos WHERE usuario_id=titular() AND leido=0 ORDER BY id DESC LIMIT 1").fetchone() if pendientes else None
    return dict(pendientes=pendientes,ultimo=ultimo,fecha=f"{dias[fecha.weekday()].capitalize()}, {fecha.day} de {meses[fecha.month-1]}",
                carrito=conexion().execute("SELECT count(*) FROM carrito WHERE usuario_id=titular()").fetchone()[0])


@bp.get("/")
def inicio():
    resumen = conexion().execute("""
        SELECT count(*) AS total, count(DISTINCT categoria) AS categorias
        FROM despensa JOIN productos ON productos.id=producto_id WHERE usuario_id=titular() AND cantidad>0
    """).fetchone()
    platos = conexion().execute("SELECT * FROM recetas WHERE foto IS NOT NULL ORDER BY id").fetchall()
    from .recetas import recomendaciones
    sugerencia = next((p for p in recomendaciones() if p["porcentaje"]>0),None) if g.get("plus") else None
    return render_template("inicio.html", sugerencia=sugerencia, activo="inicio", resumen=resumen, platos=platos)
