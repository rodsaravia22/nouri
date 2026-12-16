"""Carga local de fichas de alimentos revisadas por el responsable del catálogo."""
import csv
import json
import re
import unicodedata
from datetime import date
from pathlib import Path

from .medidas import FIJAS, normalizar, opciones

CARPETA = Path(__file__).parent
DEMO = "Nouri · ilustrativo"
FOTOS = {"Leche": 0, "Aceite": 1, "Arroz": 2, "Huevos": 3, "Atún": 4,
         "Gaseosa de cola": 5, "Galletas": 6, "Pechuga de pollo": 7, "Tomate": 8}


def clave(texto):
    limpio = unicodedata.normalize("NFD", texto.casefold())
    return " ".join("".join(c for c in limpio if not unicodedata.combining(c)).split())


def grupos():
    for linea in (CARPETA / "alimentos.txt").read_text(encoding="utf8").splitlines():
        if linea.startswith("# "):
            categoria = linea[2:]
        elif linea:
            sub, base, forma, contenido, nombres = linea.split("|")
            yield categoria, sub, base, forma, int(contenido), nombres.split(";")


TAXONOMIA = {(cat, sub) for cat, sub, *_ in grupos()}


def tipo_para(cat, sub):
    if cat == "Bebidas alcohólicas":
        return "alcohol"
    if cat == "Bebidas sin alcohol":
        return "bebida"
    if cat in ("Snacks y dulces", "Congelados y alimentos preparados",
               "Alimentos saludables y especiales", "Panadería y repostería") or sub in (
               "Cereales de desayuno", "Yogures", "Sopas instantáneas", "Hamburguesas"):
        return "directo"
    return "ingrediente"


def registrar(db, fila, interno=False, principal=False):
    nombre = fila["nombre"].strip()
    ingrediente = fila["ingrediente"].strip()
    marca = fila.get("marca", "").strip()
    sku = fila["sku"].strip().upper()
    cat, sub = fila["categoria"], fila["subcategoria"]
    if not (sku and nombre and ingrediente and fila["fuente"].strip()) or (cat, sub) not in TAXONOMIA:
        raise ValueError("Faltan datos o la categoría no está autorizada.")
    fecha = date.fromisoformat(fila["fecha"]).isoformat() if not interno else fila["fecha"]
    base, forma = fila["unidad_base"], fila["formato"]
    contenido = normalizar(fila["contenido"], fila["unidad"], base)
    if not contenido or forma not in opciones(base, sub) or (
            forma in FIJAS and FIJAS[forma][1] != contenido):
        raise ValueError(f"Presentación incompatible para {nombre}")
    tipo = tipo_para(cat, sub)
    if fila.get("tipo") == "directo" and tipo == "ingrediente":
        tipo = "directo"
    precio = normalizar(fila["precio_centavos"], "unidad", "unidad")
    foto = fila.get("foto_local") or None
    if foto and (not re.fullmatch(r"[\w-]+[.]webp", foto) or not (CARPETA/"static"/foto).is_file()):
        raise ValueError("Foto local no válida")
    existente = db.execute("SELECT * FROM productos WHERE nombre=?", (ingrediente,)).fetchone()
    if not interno and not existente:
        existente = db.execute("SELECT * FROM productos WHERE nombre_normalizado=?",
                               (clave(ingrediente),)).fetchone()
    if existente:
        pid = existente["id"]
        if existente["unidad_base"] != base:
            raise ValueError("El ingrediente utiliza otra unidad")
        if interno:
            db.execute("UPDATE productos SET categoria=? WHERE id=?", (cat, pid))
        elif existente["categoria"] != cat:
            raise ValueError("El ingrediente pertenece a otra categoría")
    else:
        pid = db.execute("""INSERT INTO productos
            (nombre,categoria,unidad_base,referencia,precio_centavos,foto,nombre_normalizado)
            VALUES(?,?,?,?,?,-1,?)""",
                         (ingrediente, cat, base, contenido, precio, clave(ingrediente))).lastrowid
    llave = clave(nombre + " " + marca)
    anterior = db.execute("SELECT * FROM fichas WHERE sku=?", (sku,)).fetchone()
    if anterior:
        if (anterior["producto_id"], anterior["clave"], anterior["formato"], anterior["contenido"]) != (
                pid, llave, forma, contenido):
            raise ValueError("SKU ocupado por otro producto")
        return False
    disponible = int(str(fila.get("disponible", 1)))
    db.execute("""INSERT INTO fichas
        (id,sku,producto_id,nombre,marca,subcategoria,formato,contenido,precio_centavos,
         fuente,fecha,tipo,disponible,foto_local,clave) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(producto_id,clave,formato,contenido) DO NOTHING""",
               (pid if principal else None, sku, pid, nombre, marca, sub, forma,
                contenido, precio, fila["fuente"], fecha, tipo, disponible, foto, llave))
    return bool(db.execute("SELECT changes()").fetchone()[0])


def poblar(db):
    for fila in db.execute("SELECT id,nombre FROM productos").fetchall():
        db.execute("UPDATE productos SET nombre_normalizado=? WHERE id=?",
                   (clave(fila["nombre"]), fila["id"]))
    ejemplos = {}
    for cat, sub, base, forma, contenido, nombres in grupos():
        for nombre in nombres:
            foto = f"e{FOTOS[nombre]}.webp" if nombre in FOTOS else None
            fila = dict(nombre=nombre, ingrediente=nombre, marca="", categoria=cat, subcategoria=sub,
                        unidad_base=base, unidad=base, contenido=contenido, formato=forma,
                        sku="NOU-" + clave(nombre).replace(" ", "-"), precio_centavos=1200,
                        fuente=DEMO, fecha="", foto_local=foto)
            registrar(db, fila, interno=True, principal=True)
            ejemplos[nombre] = fila
    # Precios por presentación derivados de los precios ilustrativos de la primera versión.
    db.execute("""UPDATE fichas SET precio_centavos=(
        SELECT (p.precio_centavos*fichas.contenido+p.referencia/2)/p.referencia
        FROM productos p WHERE p.id=fichas.producto_id)""")
    registrar(db, dict(ejemplos["Leche"], formato="Bolsa", contenido=900,
                       sku="NOU-LECHE-900", precio_centavos=720, foto_local=None), True)
    registrar(db, dict(ejemplos["Leche"], nombre="Leche natural", marca="PIL", formato="Tetra Pak",
                       sku="NOU-PIL-1L", fecha="2026-12-13", precio_centavos=800,
                       fuente="https://farmacorp.com/collections/leches/products/7771259753599"), True)
    registrar(db, dict(ejemplos["Gaseosa de cola"], nombre="Coca-Cola sabor original",
                       marca="Coca-Cola", sku="NOU-COLA-2L", fecha="2026-12-13",
                       fuente="https://www.coca-cola.com/bo/es/brands/coca-cola"), True)


def importar(db, archivo):
    ruta = Path(archivo)
    if ruta.suffix.lower() not in (".json", ".csv"):
        raise ValueError("Usa CSV o JSON")
    with ruta.open(encoding="utf-8-sig", newline="") as entrada, db:
        filas = csv.DictReader(entrada) if ruta.suffix.lower() == ".csv" else json.load(entrada)
        db.execute("BEGIN IMMEDIATE")
        return sum(registrar(db, fila) for fila in filas)
