import sqlite3

import pytest

from nouri import create_app
from nouri.catalogo import productos, saldos, sumar
from nouri.db import conexion, inicializar


@pytest.fixture
def app(tmp_path):
    return create_app({"DATABASE": tmp_path / "test.sqlite3", "TESTING": True, "DEMO": False})


@pytest.fixture
def cliente(app):
    navegador = app.test_client()
    navegador.get("/despensa")
    return navegador


def enviar(cliente, accion, cantidad="", producto=9, confirmar="si"):
    with cliente.session_transaction() as sesion:
        csrf = sesion["csrf"]
    return cliente.post("/despensa/" + accion, data={
        "csrf": csrf, "producto": producto, "cantidad": cantidad, "confirmar": confirmar,
    })


def test_inicio(cliente):
    pagina = cliente.get("/")
    assert pagina.status_code == 200
    assert "Tu semana" in pagina.text
    assert "0 alimentos" in pagina.text
    assert "Tu despensa está vacía" in cliente.get("/despensa").text


def test_inicializacion(app):
    with app.app_context():
        inicializar()
        db = conexion()
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        assert len(productos()) >= 500
        assert len({p["categoria"] for p in productos()}) == 11
        assert db.execute("SELECT COUNT(DISTINCT receta_id) FROM ingredientes").fetchone()[0] == 60
        assert db.execute("SELECT COUNT(*) FROM recetas").fetchone()[0] == 60


def test_agregar_y_sumar(cliente, app):
    assert enviar(cliente, "agregar", 300).status_code == 303
    assert enviar(cliente, "agregar", 200).status_code == 303
    with app.app_context():
        assert saldos() == {9: 500}
    assert "1 alimento" in cliente.get("/").text
    assert "500 g" in cliente.get("/despensa").text


def test_editar_y_persistir(cliente, app):
    enviar(cliente, "agregar", 300)
    assert enviar(cliente, "editar", 100).status_code == 303
    reinicio = create_app({"DATABASE": app.config["DATABASE"], "TESTING": True})
    with reinicio.app_context():
        assert saldos() == {9: 100}
    enviar(cliente, "editar", 0)
    assert "0 alimentos" in cliente.get("/").text


def test_borrar_con_confirmacion(cliente, app):
    enviar(cliente, "agregar", 300)
    assert enviar(cliente, "eliminar", confirmar="").status_code == 400
    assert "300 g" in cliente.get("/despensa").text
    assert enviar(cliente, "eliminar").status_code == 303
    with app.app_context():
        inicializar()
        assert saldos() == {}
        assert len(productos()) >= 500
        assert any(p["nombre"] == "Arroz" for p in productos())


@pytest.mark.parametrize("valor", ["", "-1", "0.5", "1e2", "arroz", "1000000000", "1; DROP TABLE productos"])
@pytest.mark.parametrize("accion", ["agregar", "editar"])
def test_cantidad_invalida(cliente, app, accion, valor):
    enviar(cliente, "agregar", 10)
    assert enviar(cliente, accion, valor).status_code == 400
    with app.app_context():
        assert saldos() == {9: 10}


def test_limites(cliente):
    assert enviar(cliente, "agregar", 0).status_code == 400
    enviar(cliente, "agregar", 999999999)
    assert enviar(cliente, "agregar", 1).status_code == 400
    assert "999999999 g" in cliente.get("/despensa").text


def test_producto_y_sesion(cliente):
    assert enviar(cliente, "agregar", 2, producto=999).status_code == 404
    assert enviar(cliente, "agregar", 2, producto="x").status_code == 400
    assert enviar(cliente, "editar", 10).status_code == 404
    assert cliente.post("/despensa/agregar", data={"producto": 1, "cantidad": 1}).status_code == 400


def test_busqueda(cliente):
    enviar(cliente, "agregar", 2, producto=3)
    enviar(cliente, "agregar", 40)
    lista = cliente.get("/despensa?q=PLATANO").text
    assert "2 unidades" in lista and "40 g" not in lista
    assert "Sin resultados" in cliente.get("/despensa?q=arroz&categoria=Carnes").text
    assert "40 g" in cliente.get("/despensa?categoria=Cereales+y+granos").text


def test_reversion(app):
    with app.app_context():
        db = conexion()
        assert saldos().get(9, 0) == 0
        with pytest.raises(sqlite3.IntegrityError), db:
            assert sumar(db, 9, 200) == 200
            sumar(db, 999, 1)
        assert saldos() == {}


@pytest.mark.parametrize("ruta", ["recetas", "mercado", "planificador", "pedidos", "carrito"])
def test_navegacion(cliente, ruta):
    assert f'href="/{ruta}"' in cliente.get("/").text
    pagina = cliente.get("/" + ruta)
    assert pagina.status_code == 200
    assert ("En desarrollo" in pagina.text) == (ruta not in {"recetas", "planificador"})
    assert 'href="/despensa"' in pagina.text
    assert 'href="/"' in pagina.text
