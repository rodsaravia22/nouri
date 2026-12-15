import re
from pathlib import Path
from .db import conexion
from .importar import clave
from .medidas import BASE, MAXIMO, opciones, mostrar

# Resolver por SKU también en instalaciones existentes, sin reescribir el inventario.
FOTOS_SKU = {p.stem: "catalogo/" + p.name
             for p in (Path(__file__).parent / "static" / "catalogo").glob("NOU-*.webp")}


FOTOS_ID = {int(p.stem[8:]): "fotos/"+p.name
            for p in (Path(__file__).parent/"static"/"fotos").glob("producto*.webp")}


def producto(identificador):
    return conexion().execute("SELECT * FROM productos WHERE id=?", (identificador,)).fetchone()


def ficha(identificador):
    return conexion().execute("SELECT * FROM comerciales WHERE id=?", (identificador,)).fetchone()


def productos():
    return conexion().execute("SELECT * FROM productos ORDER BY nombre").fetchall()


def saldos():
    return dict(conexion().execute("SELECT producto_id, cantidad FROM despensa WHERE usuario_id=titular()"))


def para_recetas():
    return dict(conexion().execute("""
        SELECT f.producto_id,sum(l.total) FROM lotes l JOIN fichas f ON f.id=l.ficha_id
        WHERE l.usuario_id=titular() AND f.tipo='ingrediente' GROUP BY f.producto_id
    """))


def guardar(db, ficha_id, formato, contenido, cantidad, resto, lote=None, caducidad=None):
    """Dentro de una transacción. Cada envase abierto conserva su propio remanente."""
    if cantidad * contenido + resto > MAXIMO:
        raise ValueError("El total supera nueve cifras.")
    if lote is not None:
        cambio = db.execute("""UPDATE lotes SET caducidad=?,formato=?,contenido=?,cantidad=?,resto=?
                            WHERE usuario_id=titular() AND id=? AND ficha_id=?""",
                            (caducidad, formato, contenido, cantidad, resto, lote, ficha_id))
        if not cambio.rowcount:
            raise ValueError("Ese registro ya no existe.")
    else:
        igual = db.execute("""SELECT id,cantidad FROM lotes
            WHERE usuario_id=titular() AND ficha_id=? AND formato=? AND contenido=? AND resto=0 AND caducidad IS ? LIMIT 1""",
                           (ficha_id, formato, contenido, caducidad)).fetchone()
        if igual and (igual["cantidad"] + cantidad) * contenido + resto <= MAXIMO:
            db.execute("UPDATE lotes SET cantidad=cantidad+?,resto=? WHERE usuario_id=titular() AND id=?",
                       (cantidad, resto, igual["id"]))
        else:
            db.execute("""INSERT INTO lotes(usuario_id,ficha_id,formato,contenido,cantidad,resto,caducidad)
                          VALUES(titular(),?,?,?,?,?,?)""", (ficha_id, formato, contenido, cantidad, resto, caducidad))
    total = db.execute("""SELECT cantidad FROM despensa WHERE usuario_id=titular() AND producto_id=(
        SELECT producto_id FROM fichas WHERE id=?)""", (ficha_id,)).fetchone()[0]
    if total > MAXIMO:
        raise ValueError("El saldo del ingrediente supera nueve cifras.")
    return total


def sumar(db, producto_id, cantidad):
    if type(cantidad) is not int or not 0 < cantidad <= MAXIMO:
        raise ValueError("Cantidad fuera de rango")
    fila = db.execute("""SELECT unidad_base,id FROM comerciales WHERE producto_id=?
                       ORDER BY marca<>'',id LIMIT 1""",
                      (producto_id,)).fetchone()
    if not fila:
        import sqlite3
        raise sqlite3.IntegrityError("Producto inexistente")
    return guardar(db, fila["id"], BASE[fila["unidad_base"]], 1, cantidad, 0)


def recibir_linea(db, pedido, ficha_id, cantidad):
    """Una llamada por ficha consolidada del pedido, en la transacción del llamador."""
    item = db.execute("SELECT * FROM comerciales WHERE id=?", (ficha_id,)).fetchone()
    if not item or item["alcohol"] or type(cantidad) is not int or not 0 < cantidad <= MAXIMO:
        raise ValueError("Línea de recepción inválida")
    if not db.execute("SELECT 1 FROM pedidos WHERE id=? AND usuario_id=titular()", (pedido,)).fetchone():
        raise ValueError("Pedido ajeno")
    nuevo = db.execute("INSERT OR IGNORE INTO recepciones VALUES(?,?)", (pedido, ficha_id))
    if nuevo.rowcount:
        guardar(db, ficha_id, item["formato"], item["contenido"], cantidad, 0)
    return bool(nuevo.rowcount)


def buscar(filtros, inventario=False, limite=12, tienda=False, gestion=False):
    campos = "c.*"
    origen = "comerciales c"
    condiciones = ["l.usuario_id=titular()" if inventario else ("1" if gestion else "c.disponible=1")]
    parametros = []
    if inventario:
        campos += ",l.id lote,l.formato envase,l.contenido neto,l.cantidad,l.resto,l.total,l.caducidad"
        origen += " JOIN lotes l ON l.ficha_id=c.id"
    palabras = re.findall(r"\w+", clave(filtros.get("q", "")[:120]))
    if palabras:
        condiciones.append("c.id IN (SELECT rowid FROM busqueda WHERE busqueda MATCH ?)")
        parametros.append(" AND ".join(f'"{palabra}"*' for palabra in palabras))
    for campo in ("categoria", "subcategoria", "marca"):
        if filtros.get(campo):
            condiciones.append("c." + campo + "=?")
            parametros.append(filtros[campo])
    if tienda and filtros.get("formato"):
        condiciones.append("c.formato=?")
        parametros.append(filtros["formato"])
    pagina = int(filtros.get("pagina", 1))
    pagina = max(1, min(pagina, 10**12))
    orden = "c.clave,c.id" + (",l.id" if inventario else "")
    if tienda:
        orden = {"menor": "c.precio_centavos,c.clave", "mayor": "c.precio_centavos DESC,c.clave",
                 "nombre": "c.clave"}.get(filtros.get("orden"), "c.alcohol,c.id>16,c.foto_local IS NULL,c.id") + ",c.id"
    elif palabras:
        orden = "(c.clave=?) DESC," + orden
        parametros.append(clave(filtros["q"].strip()[:120]))
    sql = f"SELECT {campos} FROM {origen} WHERE {' AND '.join(condiciones)} ORDER BY {orden} LIMIT ? OFFSET ?"
    filas = conexion().execute(sql, (*parametros, limite+1, (pagina-1)*limite)).fetchall()
    resultados = [presentar(p) for p in filas[:limite]]
    if inventario:
        for p in resultados:
            suma = conexion().execute("""SELECT sum(l.total) FROM lotes l JOIN fichas f
                ON l.ficha_id=f.id WHERE l.usuario_id=titular() AND f.producto_id=?""", (p["producto_id"],)).fetchone()[0]
            if suma != p["total"]:
                p["conjunto"] = mostrar(suma, p["unidad_base"])
    return resultados, len(filas) > limite


def presentar(fila):
    p = dict(fila)
    p["opciones"] = opciones(p["unidad_base"], p["subcategoria"])
    foto = p["foto_local"]
    # Las dos fichas de marca heredaban la foto de su ingrediente genérico.
    if (p["sku"], foto) in {("NOU-PIL-1L", "e0.webp"), ("NOU-COLA-2L", "e5.webp")}:
        foto = FOTOS_ID.get(p["id"], foto)
    p["imagen"] = foto or FOTOS_ID.get(p["id"]) or FOTOS_SKU.get(p["sku"])
    if p["foto"] >= 0 and (not p["imagen"] and p["id"] == p["producto_id"]
                          or p.get("envase") == BASE[p["unidad_base"]]):
        p["imagen"] = f"p{p['foto']}.webp"
    if "lote" in p:
        p["medida"] = mostrar(p["total"], p["unidad_base"])
        p["suelto"] = p["envase"] in (*BASE.values(), "Kilogramo", "Litro")
    return p
