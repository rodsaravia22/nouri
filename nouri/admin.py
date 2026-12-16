from datetime import date
import re
import sqlite3

from flask import Blueprint, abort, flash, redirect, render_template, request

from . import catalogo, delivery, importar
from .db import conexion

bp = Blueprint("admin", __name__, url_prefix="/admin")
SECCIONES = {"resumen":"Resumen", "usuarios":"Usuarios", "productos":"Productos", "pedidos":"Pedidos"}


def registrar(accion, destino):
    conexion().execute("INSERT INTO auditoria(autor,accion,destino) VALUES(titular(),?,?)",
                       (accion,str(destino)))


def estadisticas(db):
    ventas = db.execute("""SELECT count(*) pedidos,coalesce(sum(total_centavos),0) importe,
        coalesce(round(avg(total_centavos)),0) promedio,sum(etapa<3) abiertos,
        sum(etapa=3) entregados,sum(estado='recibido') recibidos FROM pedidos WHERE cancelado IS NULL""").fetchone()
    usuarios = db.execute("""SELECT count(*) total, sum(activo) activos FROM usuarios
                           WHERE correo IS NOT NULL""").fetchone()
    productos = db.execute("SELECT count(*) total,sum(disponible AND NOT alcohol) activos FROM comerciales").fetchone()
    top = db.execute("""SELECT nombre,sum(cantidad) n FROM lineas_pedido WHERE pedido_id IN (SELECT id FROM pedidos WHERE cancelado IS NULL)
                      GROUP BY nombre ORDER BY n DESC,nombre LIMIT 5""").fetchall()
    cambios = db.execute("""SELECT a.*,u.nombre FROM auditoria a JOIN usuarios u ON u.id=a.autor
                          ORDER BY a.id DESC LIMIT 8""").fetchall()
    return dict(ventas=ventas, usuarios=usuarios, productos=productos, top=top, cambios=cambios)


@bp.get("")
@bp.get("/<seccion>")
def panel(seccion="resumen"):
    if seccion not in SECCIONES:
        abort(404)
    db = conexion()
    delivery.sincronizar(admin=True)
    q = request.args.get("q","").strip()[:100]
    pagina = max(1,min(10**9,request.args.get("pagina",1,type=int)))
    params = (f"%{q}%",(pagina-1)*12)
    datos = {}
    filas = []
    if seccion == "resumen":
        datos = estadisticas(db)
    if seccion == "usuarios":
        filas = db.execute("""SELECT id,nombre,correo,rol,activo,creado FROM usuarios
            WHERE correo IS NOT NULL AND (nombre||' '||correo) LIKE ?
            ORDER BY id DESC LIMIT 13 OFFSET ?""",params).fetchall()
    if seccion == "productos":
        filas, mas = catalogo.buscar(dict(q=q,pagina=pagina), gestion=True)
    if seccion == "pedidos":
        filas = db.execute("""SELECT p.*,u.nombre FROM pedidos p JOIN usuarios u ON u.id=p.usuario_id
            WHERE (p.id||' '||u.nombre||' '||p.ciudad) LIKE ?
            ORDER BY p.id DESC LIMIT 13 OFFSET ?""",params).fetchall()
        datos["historial"] = delivery.historial
        datos["etapas"] = delivery.ETAPAS
        datos["lineas"] = lambda pid: db.execute("SELECT * FROM lineas_pedido WHERE pedido_id=?", (pid,))
    return render_template("admin.html", activo="admin", titulo="Administración", seccion=seccion,
                           secciones=SECCIONES, q=q, filas=filas[:12], pagina=pagina,
                           mas=mas if seccion=="productos" else len(filas)>12, **datos)


@bp.post("/usuarios/<int:uid>")
def estado(uid):
    if not 0 < uid < 2**63:
        abort(404)
    db = conexion()
    valor = request.form.get("activo")
    if valor not in ("0","1"):
        abort(400)
    with db:
        resultado = db.execute("""UPDATE usuarios SET activo=?,version=version+1,actualizado=CURRENT_TIMESTAMP
            WHERE id=? AND rol='usuario' AND correo IS NOT NULL AND activo!=?""", (int(valor),uid,int(valor)))
        if not resultado.rowcount:
            abort(409, "Cuenta protegida o estado desactualizado.")
        registrar("Activar cuenta" if valor=="1" else "Suspender cuenta",uid)
    flash("Estado de la cuenta actualizado")
    return redirect("/admin/usuarios",303)


@bp.post("/productos/<int:fid>")
def editar(fid):
    if not 0 < fid < 2**63:
        abort(404)
    db = conexion()
    d = request.form
    precio = d.get("precio","").replace(",",".")
    if not re.fullmatch(r"[0-9]{1,7}(\.[0-9]{1,2})?",precio):
        abort(400,"Indica el precio en Bs con hasta dos decimales.")
    entero, _, decimal = precio.partition(".")
    centavos = int(entero)*100+int(decimal.ljust(2,"0"))
    nombre = d.get("nombre","").strip()
    marca = d.get("marca","").strip()
    if not 1 <= len(nombre) <= 100 or len(marca)>60 or centavos<=0:
        abort(400,"Revisa el nombre, la marca y el precio.")
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            f = catalogo.ficha(fid)
            if not f:
                abort(404)
            disponible = int("disponible" in d)
            foto = d.get("foto_local","").strip() or None
            if foto and (not re.fullmatch(r"[\w-]+\.webp",foto) or not
                         (importar.CARPETA/"static"/foto).is_file()):
                abort(400,"Usa una foto WebP autorizada del directorio static.")
            if d.get("accion") == "variante":
                fila = dict(f, nombre=nombre,marca=marca,precio_centavos=centavos,sku=d.get("sku",""),
                            formato=d.get("formato",""),contenido=d.get("contenido",""),foto_local=foto,
                            unidad=f["unidad_base"],disponible=disponible,fecha=date.today().isoformat(),
                            fuente="Nouri · variante de demostración")
                if not importar.registrar(db,fila):
                    raise ValueError("Esa presentación ya existe.")
                registrar("Crear variante",fila["sku"])
            else:
                db.execute("""UPDATE fichas SET nombre=?,marca=?,clave=?,precio_centavos=?,
                         disponible=?,foto_local=? WHERE id=?""",
                         (nombre,marca,importar.clave(nombre+" "+marca),centavos,disponible,foto,fid))
                registrar(f"Editar ficha · {centavos} ctvs · disponible {disponible}",fid)
    except (ValueError,sqlite3.IntegrityError):
        abort(409,"Revisa la presentación, el contenido y el SKU. Puede existir un duplicado.")
    flash("Catálogo actualizado")
    return redirect("/admin/productos",303)
