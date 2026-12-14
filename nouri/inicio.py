from datetime import datetime, timedelta, timezone

from flask import Blueprint, abort, render_template, request

from .db import conexion

bp = Blueprint("inicio", __name__)
PENDIENTES = {
    "recetas": ("Recetas", "Descubre qué cocinar según los ingredientes de tu despensa.", "chef"),
    "planificador": ("Planificador", "Organiza tus comidas para 7 o 30 días.", "calendar"),
    "mercado": ("Mercado", "Encuentra los ingredientes que te faltan para la semana.", "bag"),
    "carrito": ("Mi carrito", "Revisa tus productos antes de hacer un pedido simulado.", "cart"),
    "pedidos": ("Mis pedidos", "Consulta tus entregas simuladas y confirma su recepción.", "box"),
}


@bp.app_context_processor
def contexto():
    fecha = datetime.now(timezone(timedelta(hours=-4)))
    dias = "lunes martes miércoles jueves viernes sábado domingo".split()
    meses = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
    return dict(fecha=f"{dias[fecha.weekday()].capitalize()}, {fecha.day} de {meses[fecha.month-1]}",
                carrito=conexion().execute("SELECT count(*) FROM carrito").fetchone()[0])


@bp.get("/")
def inicio():
    resumen = conexion().execute("""
        SELECT count(*) AS total, count(DISTINCT categoria) AS categorias
        FROM despensa JOIN productos ON productos.id=producto_id WHERE cantidad>0
    """).fetchone()
    platos = conexion().execute("SELECT * FROM recetas WHERE foto IS NOT NULL ORDER BY id").fetchall()
    return render_template("inicio.html", activo="inicio", resumen=resumen, platos=platos)


@bp.get("/<seccion>")
def pendiente(seccion):
    if seccion not in PENDIENTES:
        abort(404)
    titulo, texto, icono = PENDIENTES[seccion]
    if seccion == "planificador" and request.args.get("dias") in ("7", "30"):
        titulo = "Plan semanal" if request.args["dias"] == "7" else "Plan mensual"
    return render_template("pendiente.html", activo=seccion, titulo=titulo, texto=texto, icono=icono)
