import pytest

from tests import create_app
from nouri.catalogo import guardar, saldos, sumar
from nouri.db import conexion
from nouri.lista import faltantes, para_carrito
from nouri.recetas import recomendaciones


@pytest.fixture
def app(tmp_path):
    return create_app(dict(DATABASE=tmp_path / "plan.db", TESTING=True, DEMO=False))


@pytest.fixture
def enviar(app):
    cliente = app.test_client()
    cliente.get("/planificador")
    with cliente.session_transaction() as sesion:
        csrf = sesion["csrf"]

    def post(**campos):
        datos = dict(inicio="2026-04-01", dias=7, plan=0, accion="guardar",
                     fecha="2026-04-02", receta=4, tandas=1, csrf=csrf)
        datos.update(campos)
        return cliente.post("/planificador", data=datos).status_code
    return post


def test_orden_y_recalculo(app):
    with app.app_context():
        db = conexion()
        assert all(r["porcentaje"] == 0 for r in recomendaciones())
        sumar(db, 9, 199)
        sumar(db, 12, 2)
        r = recomendaciones(4)[0]
        assert r["porcentaje"] == 50 and r["faltan"][0]["falta"] == 1
        sumar(db, 9, 1)
        platos = recomendaciones()
        assert platos[0]["id"] == 4 and platos[0]["porcentaje"] == 100
        assert [p["porcentaje"] for p in platos] == sorted(
            (p["porcentaje"] for p in platos), reverse=True)
        assert recomendaciones(4, 2)[0]["porcentaje"] == 0
        assert saldos() == {9: 200, 12: 2}


def test_leche(app):
    with app.app_context():
        guardar(conexion(), 7, "Litro", 1000, 3, 0)
        leche = next(p for p in recomendaciones(50)[0]["items_receta"] if p["producto_id"] == 7)
        assert (leche["necesario"], leche["disponible"], leche["falta"]) == (500, 3000, 0)


def test_catalogo(app):
    with app.app_context():
        db = conexion()
        assert db.execute("SELECT count(*) FROM fichas").fetchone()[0] == 686
        assert not db.execute("""SELECT producto_id FROM ingredientes EXCEPT
                              SELECT producto_id FROM comerciales WHERE apto AND NOT alcohol""").fetchall()
        assert all(r["items_receta"] and len(r["pasos"]) >= 2 for r in recomendaciones())
        assert db.execute("PRAGMA user_version").fetchone()[0] == 10
    cliente = app.test_client()
    assert "Ensalada de quinua" in cliente.get("/recetas?q=QUINUA&categoria=Ensaladas").text
    assert "Ensalada de quinua" not in cliente.get("/recetas?tiempo=15").text
    assert "Sin coincidencias" in cliente.get("/recetas?minimo=100").text
    assert cliente.get("/recetas/4?tandas=-1").status_code == 400


def test_guardar_cambiar_reabrir_quitar(app, enviar):
    assert enviar() == 303
    assert enviar(plan=1, receta=5, tandas=2) == 303
    reinicio = create_app(dict(DATABASE=app.config["DATABASE"]))
    with reinicio.app_context():
        assert [tuple(r) for r in conexion().execute("SELECT * FROM dias_plan")] == [
            (1, "2026-04-02", 5, 2)]
        assert para_carrito({})[9] == 400
    assert enviar(plan=1, accion="quitar") == 303
    with app.app_context():
        assert faltantes() == []


@pytest.mark.parametrize("dias,ultimo,fuera", [(7, "04-07", "04-08"), (30, "04-30", "05-01")])
def test_intervalo(enviar, dias, ultimo, fuera):
    assert enviar(dias=dias, fecha="2026-" + fuera) == 400
    assert enviar(dias=dias, fecha="2026-" + ultimo) == 303
    assert enviar(plan=0) == 409


@pytest.mark.parametrize("datos", [dict(tandas=-1), dict(tandas=0), dict(dias=8),
                                    dict(receta=999), dict(inicio="2026-02-30")])
def test_datos_invalidos(app, enviar, datos):
    assert enviar(**datos) == 400
    with app.app_context():
        assert not conexion().execute("SELECT * FROM planes").fetchall()


def test_lista_y_contrato(app, enviar):
    assert enviar() == enviar(plan=1, fecha="2026-04-04") == 303
    with app.app_context():
        db = conexion()
        sumar(db, 9, 300)
        arroz = next(p for p in faltantes() if p["producto_id"] == 9)
        assert (arroz["necesario"], arroz["disponible"], arroz["falta"]) == (400, 300, 100)
        assert all(f["envases"] == 1 for f in arroz["opciones"] if f["contenido"] >= 100)
        propuesta = para_carrito({1: 25})
        assert propuesta == {1: 25, 9: 100, 12: 4}
        assert para_carrito(propuesta) == propuesta
        assert para_carrito({9: 150})[9] == 150
        assert saldos() == {9: 300}
        sumar(db, 9, 100)
        assert 9 not in para_carrito({})
        assert not db.execute("SELECT ficha_id,cantidad FROM carrito").fetchall()


def test_planes_anteriores(app, enviar):
    assert enviar() == 303
    assert enviar(plan=1, dias=30, accion="activar") == 303
    with app.app_context():
        assert not faltantes()
    assert enviar(plan=2, accion="activar") == 303
    with app.app_context():
        assert para_carrito({}) == {9: 200, 12: 2}
