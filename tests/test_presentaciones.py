import csv
import json
import sqlite3
from pathlib import Path

import pytest

from tests import create_app
from nouri.catalogo import buscar, para_recetas, recibir_linea, saldos
from nouri.db import conexion
from nouri.importar import importar
from nouri.medidas import calcular, mostrar, normalizar


@pytest.fixture
def app(tmp_path):
    return create_app(dict(DATABASE=tmp_path / "prueba.db", DEMO=False, TESTING=True))


@pytest.fixture
def enviar(app):
    cliente = app.test_client()
    cliente.get("/despensa")
    with cliente.session_transaction() as sesion:
        token = sesion["csrf"]

    def post(accion="agregar", **datos):
        valores = dict(csrf=token, producto=7, cantidad=3, formato="Paquete",
                       contenido=1, unidad="L", resto=250, unidad_resto="ml", confirmar="si")
        valores.update(datos)
        return cliente.post("/despensa/" + accion, data=valores)
    return post


@pytest.mark.parametrize("numero,unidad,base,resultado", [
    ("3,25","L","ml",3250), ("1.5","kg","g",1500), ("0,001","kg","g",1),
    ("0.029","L","ml",29), ("12","unidad","unidad",12)])
def test_conversion(numero, unidad, base, resultado):
    assert normalizar(numero, unidad, base) == resultado


@pytest.mark.parametrize("nombre,forma,n,neto,unidad,total", [
    ("Leche","Paquete",6,1,"L","6 L"), ("Aceite","Botella",3,900,"ml","2,7 L"),
    ("Arroz","Bolsa",2,5,"kg","10 kg"), ("Huevos","Bandeja",2,30,"unidad","60 unidades"),
    ("Huevos","Docena",2,12,"unidad","24 unidades"), ("Atún","Lata",5,170,"g","850 g"),
    ("Coca-Cola sabor original","Botella",4,2,"L","8 L"),
    ("Galletas","Paquete",4,150,"g","600 g"), ("Pechuga de pollo","Paquete",2,500,"g","1 kg"),
    ("Tomate","Kilogramo","1,5",1,"kg","1,5 kg")])
def test_compras(app, nombre, forma, n, neto, unidad, total):
    with app.app_context():
        item = conexion().execute("SELECT * FROM comerciales WHERE nombre=?", (nombre,)).fetchone()
        _, contenido, cantidad, resto = calcular(dict(cantidad=n, formato=forma,
                                                      contenido=neto, unidad=unidad), item)
        assert mostrar(contenido*cantidad+resto, item["unidad_base"]) == total


def test_lotes(app, enviar):
    assert enviar().status_code == 303
    assert enviar(contenido=900, unidad="ml", cantidad=1, resto=0).status_code == 303
    with app.app_context():
        assert saldos() == {7:4150}
        assert conexion().execute("SELECT count(*) FROM lotes").fetchone()[0] == 2
    assert enviar("editar", lote=1, cantidad=0).status_code == 303
    with app.app_context():
        assert saldos()[7] == 1150
    assert enviar("eliminar", lote=2).status_code == 303
    with app.app_context():
        assert saldos()[7] == 250


@pytest.mark.parametrize("datos", [dict(cantidad=-3),dict(cantidad="1.2"),dict(unidad="kg"),
    dict(formato="Docena"),dict(resto=1000),dict(resto=-2),dict(contenido=0),
    dict(unidad_resto="g"),dict(contenido="0.0001")])
def test_rechazo(enviar, datos):
    assert enviar(**datos).status_code == 400


def test_migrar(tmp_path):
    archivo = tmp_path/"v1.db"
    carpeta = Path(__file__).parents[1]/"nouri"
    with sqlite3.connect(archivo) as db:
        for nombre in ["schema.sql","seed.sql"]:
            db.executescript((carpeta/nombre).read_text(encoding="utf8"))
        db.executescript("INSERT INTO despensa VALUES(7,225),(12,0); PRAGMA user_version=1;")
    db.close()
    for _ in range(2):
        with create_app({"DATABASE":archivo}).app_context():
            assert saldos() == {7:225,12:0}
            assert not conexion().execute("PRAGMA foreign_key_check").fetchall()


@pytest.mark.parametrize("extension", ["csv","json"])
def test_importacion(tmp_path, app, extension):
    ruta = tmp_path / ("datos." + extension)
    fila = dict(sku="TEST-1", nombre="Leche de prueba", marca="Marca Ácida", ingrediente="Leche",
                categoria="Lácteos y huevos", subcategoria="Leche", formato="Bolsa", contenido=900,
                unidad="ml", unidad_base="ml", precio_centavos=750, fuente="prueba", fecha="2026-12-14")
    with ruta.open("w",encoding="utf8",newline="") as salida:
        if extension=="csv":
            escritor = csv.DictWriter(salida, fieldnames=fila.keys())
            escritor.writeheader()
            escritor.writerow(fila)
        else:
            json.dump([fila],salida)
    with app.app_context():
        db = conexion()
        assert importar(db,ruta) == 1
        assert importar(db,ruta) == 0
        assert saldos() == {}
        resultado, _ = buscar({"q":"acida", "marca":"Marca Ácida"})
        assert resultado[0]["producto_id"] == 7
        assert resultado[0]["contenido"] == 900


def test_busqueda(app):
    cliente = app.test_client()
    def pagina(**datos):
        return cliente.get("/despensa/catalogo",query_string=datos).json
    a, b = pagina(), pagina(pagina=2)
    assert len(a["productos"]) == 12 and a["mas"]
    assert not {p["id"] for p in a["productos"]} & {p["id"] for p in b["productos"]}
    assert pagina(q="platano")["productos"][0]["nombre"] == "Plátano"
    assert pagina(q="pil",categoria="Lácteos y huevos",subcategoria="Leche")["productos"][0]["marca"] == "PIL"
    assert not pagina(q="leche",categoria="Carnes y pescados")["productos"]


def test_reversion_de_importacion(app, tmp_path):
    ruta = tmp_path/"prueba.json"
    fila = dict(sku="PRUEBA", nombre="Leche especial", marca="", ingrediente="LECHE",
                categoria="Lácteos y huevos", subcategoria="Leche", formato="Bolsa", contenido=800,
                unidad="ml", unidad_base="ml", precio_centavos=600, fuente="Prueba", fecha="2026-12-14")
    ruta.write_text(json.dumps([fila,dict(fila,contenido=750)]),encoding="utf8")
    with app.app_context():
        db = conexion()
        with pytest.raises(ValueError):
            importar(db,ruta)
        assert not db.execute("SELECT 1 FROM fichas WHERE sku='PRUEBA'").fetchone()


def test_catalogo_sin_cargar_despensa(app):
    with app.app_context():
        db = conexion()
        assert not saldos()
        assert db.execute("SELECT count(DISTINCT producto_id) FROM fichas").fetchone()[0] >= 500
        assert db.execute("SELECT count(DISTINCT categoria) FROM comerciales").fetchone()[0] == 11
        assert db.execute("SELECT count(*) FROM comerciales WHERE alcohol AND apto").fetchone()[0] == 0
        filas, _ = buscar({"q": "leche"})
        assert [p["contenido"] for p in filas[:2]] == [1000,900]
        assert filas[0]["id"] != filas[1]["id"]
        assert filas[0]["producto_id"] == filas[1]["producto_id"]


def test_recursos_y_paginacion_completa(app):
    cliente = app.test_client()
    codigos = set()
    fotos = set()
    pagina = 1
    while True:
        datos = cliente.get("/despensa/catalogo", query_string={"pagina": pagina}).json
        assert len(datos["productos"]) <= 12
        for p in datos["productos"]:
            assert p["sku"] not in codigos
            codigos.add(p["sku"])
            if p["imagen"]:
                fotos.add(p["imagen"])
        if not datos["mas"]:
            break
        pagina += 1
    assert len(codigos) == 686
    assert "catalogo/NOU-MANDARINA.webp" in fotos
    for foto in fotos:
        with cliente.get("/static/" + foto) as respuesta:
            assert respuesta.status_code == 200
            assert respuesta.data[8:12] == b"WEBP"


def test_contratos(app,enviar):
    enviar()
    with app.app_context():
        db = conexion()
        pil = buscar({"marca":"PIL"})[0][0]
        db.execute("INSERT INTO pedidos(fecha,direccion,estado,total_centavos) VALUES('2026-12-14','Demo','recibido',1800)")
        with db:
            assert recibir_linea(db,1,pil["id"],1)
            assert not recibir_linea(db,1,pil["id"],1)
        assert para_recetas() == {7:4250}
        vino = buscar({"q":"vino tinto"})[0][0]
        assert vino["alcohol"] and not vino["apto"]
        with pytest.raises(ValueError):
            recibir_linea(db,1,vino["id"],1)
    enviar(producto=vino["id"],formato="Botella",resto=0)
    with app.app_context():
        assert len(saldos()) == 2
        assert para_recetas() == {7:4250}
