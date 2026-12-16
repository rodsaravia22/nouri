"""Contexto del hogar anterior para las pruebas históricas de las fases 1–3."""
from flask import g
from flask.testing import FlaskClient
from nouri import create_app as fabrica
from nouri.db import conexion


class ClienteHogar(FlaskClient):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        with self.session_transaction() as sesion:
            sesion.update(uid=1, version=1)


def create_app(config):
    app = fabrica(config)
    with app.app_context():
        db = conexion()
        db.execute("UPDATE usuarios SET activo=1 WHERE id=1")
        db.execute("INSERT OR IGNORE INTO periodos VALUES(NULL,1,'Plus',1,4102444800,0)")
        db.commit()
    app.test_client_class = ClienteHogar
    contexto = app.app_context

    def hogar():
        ctx = contexto()
        ctx.g.usuario = {"id": 1}
        return ctx

    app.app_context = hogar
    return app
