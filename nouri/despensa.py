from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from . import catalogo
from .db import conexion
from .importar import TAXONOMIA
from .medidas import calcular, mostrar

bp = Blueprint("despensa", __name__, url_prefix="/despensa")


def filtros():
    datos = {campo: request.args.get(campo, "").strip()[:120]
             for campo in ("q", "categoria", "subcategoria", "marca")}
    if datos["categoria"] == "Cereales y granos":
        datos["categoria"] = "Cereales, granos y pastas"
    pagina = request.args.get("pagina", 1, type=int)
    datos["pagina"] = max(1, min(pagina, 10**12))
    return datos


@bp.get("/catalogo")
def catalogo_json():
    datos = filtros()
    filas, mas = catalogo.buscar(datos)
    return dict(productos=filas, mas=mas)


@bp.get("")
def lista():
    db = conexion()
    datos = filtros()
    filas, mas = catalogo.buscar(datos, inventario=True)
    marcas = [r[0] for r in db.execute("SELECT DISTINCT marca FROM fichas WHERE marca<>'' ORDER BY marca")]
    total = db.execute("SELECT count(*) FROM lotes WHERE usuario_id=titular()").fetchone()[0]
    categorias = sorted({cat for cat, sub in TAXONOMIA})
    pagina = datos.pop("pagina")
    return render_template("despensa.html", activo="despensa", visibles=filas, total=total,
                           marcas=marcas, categorias=categorias, grupos=sorted(TAXONOMIA),
                           pagina=pagina, mas=mas, filtros=datos, mostrar=mostrar)


@bp.post("/<accion>")
def modificar(accion):
    if accion not in ("agregar", "editar", "eliminar"):
        abort(404)
    identificador = request.form.get("producto", "")
    if not identificador.isdecimal() or len(identificador) > 18:
        abort(400)
    item = catalogo.ficha(int(identificador))
    if item is None or not item["disponible"] and accion == "agregar":
        abort(404)
    codigo = item["id"]
    db = conexion()
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            lote = None
            if accion != "agregar":
                lote = request.form.get("lote", type=int)
                if "lote" not in request.form:
                    # Las antiguas solicitudes por producto sólo son inequívocas con una fila.
                    filas = db.execute("SELECT id FROM lotes WHERE usuario_id=titular() AND ficha_id=?", (codigo,)).fetchmany(2)
                    if len(filas) == 1:
                        lote = filas[0][0]
                if not lote or not 0 < lote < 2**63 or not db.execute(
                        "SELECT 1 FROM lotes WHERE usuario_id=titular() AND id=? AND ficha_id=?", (lote, codigo)).fetchone():
                    abort(404)
            if accion == "eliminar":
                if request.form.get("confirmar") != "si":
                    abort(400)
                db.execute("DELETE FROM lotes WHERE usuario_id=titular() AND id=?", (lote,))
                mensaje = "Presentación eliminada"
            else:
                medidas = calcular(request.form, item)
                if accion == "agregar" and not any(medidas[2:]):
                    raise ValueError("Agrega una cantidad mayor que cero.")
                from datetime import date
                valor = request.form.get("caducidad")
                if valor is None and lote:
                    valor = db.execute("SELECT caducidad FROM lotes WHERE usuario_id=titular() AND id=?", (lote,)).fetchone()[0]
                if valor:
                    try:
                        if date.fromisoformat(valor).isoformat() != valor:
                            raise ValueError
                    except ValueError:
                        raise ValueError("Revisa la fecha de caducidad.") from None
                catalogo.guardar(db, codigo, *medidas, lote=lote, caducidad=valor or None)
                mensaje = "Cantidad agregada" if accion == "agregar" else "Cantidad actualizada"
            from . import plus
            plus.inventario(item["producto_id"])
            if plus.vigente() and not catalogo.saldos().get(item["producto_id"]):
                plus.avisar(f"agotado-{codigo}-{lote}",item["nombre"]+" · Agotado")
    except ValueError as error:
        if request.headers.get("Accept") == "application/json":
            return {"error": str(error)}, 400
        abort(400, str(error))
    flash(f"{mensaje} · {item['nombre']}")
    if request.headers.get("Accept") == "application/json":
        return {"ok": True}
    return redirect(url_for("despensa.lista"), code=303)
