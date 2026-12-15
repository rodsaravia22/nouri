import pytest

from tests import create_app
from nouri.catalogo import guardar, saldos
from nouri.db import conexion
from nouri.mercado import resumen
from nouri.recetas import recomendaciones


@pytest.fixture
def app(tmp_path):
    return create_app(dict(TESTING=True, DEMO=False, DATABASE=tmp_path / "tienda.db"))


@pytest.fixture
def cliente(app, monkeypatch):
    from nouri import delivery
    c = app.test_client()
    c.tiempo = 1800000000
    monkeypatch.setattr(delivery, "reloj", lambda: c.tiempo)
    c.get("/")
    with c.session_transaction() as sesion:
        token = sesion["csrf"]
    c.enviar = lambda ruta, **datos: c.post(ruta, data=dict(csrf=token, **datos))
    c.agregar = lambda fid, n: c.enviar("/carrito", accion="agregar", id=fid, cantidad=n)
    return c


DATOS = dict(destinatario="Diego", direccion="Calle de prueba 123", ciudad="La Paz", pago="QR simulado")


def test_catalogo(app, cliente):
    with app.app_context():
        db = conexion()
        assert db.execute("SELECT count(*) FROM comerciales").fetchone()[0] == 686
        assert db.execute("SELECT count(*) FROM recetas").fetchone()[0] == 200
        alcohol = db.execute("SELECT id FROM comerciales WHERE alcohol").fetchone()[0]
    assert cliente.agregar(alcohol, 1).status_code == 400
    assert "Leche natural" in cliente.get("/mercado?q=PIL&formato=Tetra+Pak").text
    assert "Sin resultados" in cliente.get("/mercado?q=PIL&formato=Bolsa").text
    assert "Sin resultados" in cliente.get("/mercado?q=Tomate&categoria=Congelados").text
    assert "Página 2" in cliente.get("/mercado?pagina=2&orden=mayor").text


def test_carrito(app, cliente):
    assert cliente.agregar(7, -1).status_code == 400
    assert cliente.agregar(7, 2).status_code == 303
    cliente.agregar(684, 1)
    cliente.enviar("/carrito", accion="mas", id=7)
    assert "3 L" in cliente.get("/carrito").text
    cliente.enviar("/carrito", accion="menos", id=7)
    cliente.enviar("/carrito", accion="quitar", id=684)
    with app.app_context():
        assert resumen()["total"] == 3100
    assert cliente.enviar("/carrito", accion="vaciar").status_code == 400
    cliente.enviar("/carrito", accion="vaciar", confirmar="si")
    assert "vacío" in cliente.get("/carrito").text


def test_checkout(app, cliente):
    assert cliente.enviar("/checkout", **DATOS).status_code == 400
    cliente.agregar(7, 4)
    for campo in ("ciudad", "direccion", "destinatario", "pago"):
        assert cliente.enviar("/checkout", **{**DATOS, campo: " "}).status_code == 400
    assert cliente.enviar("/checkout", total=1, **DATOS).status_code == 303
    with app.app_context():
        db = conexion()
        db.execute("UPDATE fichas SET precio_centavos=1 WHERE id=7")
        db.commit()
        assert not resumen()["filas"]
    nuevo = create_app(dict(DATABASE=app.config["DATABASE"])).test_client()
    assert "Bs 47,00" in nuevo.get("/pedidos/1").text
    assert "Bs 8,00" in nuevo.get("/pedidos/1").text


def avanzar(c, etapa):
    if etapa in (0,1):
        c.tiempo += [300,900][etapa]
        return c.get("/pedidos/1").status_code
    return c.enviar("/pedidos/1", etapa=3).status_code


def test_recibir(app, cliente):
    with app.app_context():
        db = conexion()
        guardar(db, 7, "Paquete", 1000, 2, 0)
        db.commit()
    cliente.agregar(7, 4)
    cliente.enviar("/checkout", **DATOS)
    assert avanzar(cliente, 2) == 409
    assert avanzar(cliente, 0) == 200
    assert cliente.enviar("/pedidos/1",etapa=0).status_code == 409
    assert avanzar(cliente, 1) == 200
    with app.app_context():
        assert saldos()[7] == 2000
    cliente.tiempo += 900
    assert avanzar(cliente, 2) == avanzar(cliente, 2) == 303
    with app.app_context():
        assert saldos()[7] == 6000
        assert conexion().execute("SELECT cantidad FROM lotes").fetchone()[0] == 6


def test_reversion(app, cliente):
    cliente.agregar(7, 1)
    cliente.agregar(9, 1)
    cliente.enviar("/checkout", **DATOS)
    avanzar(cliente, 0)
    avanzar(cliente, 1)
    with app.app_context():
        db = conexion()
        db.execute("UPDATE fichas SET contenido=2 WHERE id=9")
        db.commit()
    cliente.tiempo += 900
    assert avanzar(cliente, 2) == 409
    with app.app_context():
        assert not saldos()
        assert not conexion().execute("SELECT * FROM recepciones").fetchall()
        assert conexion().execute("SELECT etapa FROM pedidos").fetchone()[0] == 2


def test_plan_a_despensa(app, cliente):
    for ruta in ("/despensa", "/recetas/4", "/planificador"):
        assert cliente.get(ruta).status_code == 200
    assert cliente.enviar("/planificador", inicio="2026-04-01", dias=7, plan=0,
                          accion="guardar", fecha="2026-04-02", receta=4, tandas=1).status_code == 303
    assert "Añadir faltantes" in cliente.get("/lista").text
    for _ in range(2):
        assert cliente.enviar("/carrito", accion="lista", **{"9":9, "12":12}).status_code == 303
    with app.app_context():
        assert dict(conexion().execute("SELECT ficha_id,cantidad FROM carrito")) == {9:1, 12:1}
        assert recomendaciones(4)[0]["porcentaje"] == 0
    cliente.enviar("/checkout", **DATOS)
    cliente.tiempo += 2100
    assert avanzar(cliente, 2) == 303
    with app.app_context():
        assert recomendaciones(4)[0]["porcentaje"] == 100
    assert "Tienes todo" in cliente.get("/lista").text


def test_leche_y_variantes(app, cliente):
    cliente.enviar("/planificador", inicio="2026-04-01", dias=7, plan=0,
                   accion="guardar", fecha="2026-04-02", receta=50, tandas=3)
    from nouri.lista import faltantes
    with app.app_context():
        filas = faltantes()
        leche = next(p for p in filas if p["producto_id"] == 7)
        assert leche["falta"] == 1500
        assert next(f for f in leche["opciones"] if f["id"] == 7)["envases"] == 2
        datos = {str(p["producto_id"]): "omitir" for p in filas}
    for fid in (7, 685):
        datos["7"] = fid
        assert cliente.enviar("/carrito", accion="lista", **datos).status_code == 303
    with app.app_context():
        assert dict(conexion().execute("SELECT ficha_id,cantidad FROM carrito")) == {7: 2}


def test_filtros_precio_y_persistencia(app, cliente):
    with app.app_context():
        from nouri.catalogo import buscar
        for orden in ("menor", "mayor"):
            filas, mas = buscar(dict(orden=orden), tienda=True)
            precios = [f["precio_centavos"] for f in filas]
            assert mas and precios == sorted(precios, reverse=orden=="mayor")
        filas, _ = buscar(dict(subcategoria="Hortalizas", categoria="Frutas y verduras"), tienda=True)
        assert filas and all(f["subcategoria"] == "Hortalizas" for f in filas)
    cliente.agregar(7, 3)
    nuevo = create_app(dict(DATABASE=app.config["DATABASE"])).test_client()
    assert "Bs 39,00" in nuevo.get("/carrito").text


@pytest.mark.parametrize("pid", [0, 999, 2**63])
def test_pedido_inexistente(cliente, pid):
    assert cliente.get(f"/pedidos/{pid}").status_code == 404
    assert cliente.enviar(f"/pedidos/{pid}", etapa=2).status_code == 404


def test_catalogo_completo(app):
    from nouri.catalogo import buscar

    with app.app_context():
        ids = []
        for pagina in range(1, 59):
            filas, mas = buscar(dict(pagina=pagina), tienda=True)
            ids.extend(p["id"] for p in filas)
            assert mas == (pagina < 58)
        assert len(ids) == len(set(ids)) == 686
        assert set(ids) == {r[0] for r in conexion().execute("SELECT id FROM fichas")}


def test_precio_y_recepcion_concurrente(app, cliente):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    with app.app_context():
        db = conexion()
        # Presentación de ensayo de 500 g a Bs 20/kg para M01 y M04.
        db.execute("UPDATE fichas SET precio_centavos=1000 WHERE id=5 AND contenido=500")
        guardar(db, 5, "Gramo", 1, 100, 0)
        db.commit()
    cliente.agregar(5, 1)
    assert cliente.enviar("/checkout", **DATOS).status_code == 303
    assert avanzar(cliente, 0) == avanzar(cliente, 1) == 200
    cliente.tiempo += 900
    with app.app_context():
        assert saldos()[5] == 100
        assert conexion().execute("SELECT total_centavos FROM pedidos").fetchone()[0] == 2500
    salida = Barrier(2, timeout=10)

    def recibir():
        with app.test_client() as c:
            c.get("/pedidos/1")
            with c.session_transaction() as sesion:
                token = sesion["csrf"]
            salida.wait()
            return c.post("/pedidos/1", data=dict(etapa=3, csrf=token)).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        respuestas = [pool.submit(recibir) for _ in range(2)]
        assert [r.result() for r in respuestas] == [303, 303]
    with app.app_context():
        assert saldos()[5] == 600
        assert conexion().execute("SELECT count(*) FROM recepciones").fetchone()[0] == 1
