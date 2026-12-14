import os
import secrets
import click
from pathlib import Path

from flask import Flask, abort, request, session

from . import pedidos, mercado, db, inicio, despensa, recetas, plan, lista


def create_app(config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=secrets.token_hex(32),
        DATABASE=Path(app.instance_path) / "nouri.sqlite3",
        NOMBRE=os.getenv("NOURI_NOMBRE", "Alejandro"),
        DEMO=True,
        MAX_CONTENT_LENGTH=16384,
    )
    if config:
        app.config.update(config)
    Path(app.instance_path).mkdir(exist_ok=True)
    app.teardown_appcontext(db.cerrar)
    with app.app_context():
        db.inicializar()
        recetas.migrar(db.conexion())
        mercado.migrar(db.conexion())

    @app.before_request
    def proteger_formularios():
        if request.endpoint == "static":
            return
        if request.method == "POST":
            if not session.get("csrf") or request.form.get("csrf") != session["csrf"]:
                abort(400, "Sesión vencida. Recarga la página antes de continuar.")
        elif "csrf" not in session:
            session["csrf"] = secrets.token_urlsafe()

    app.register_blueprint(inicio.bp)
    app.register_blueprint(mercado.bp)
    app.register_blueprint(pedidos.bp)
    app.register_blueprint(recetas.bp)
    app.register_blueprint(plan.bp)
    app.register_blueprint(lista.bp)
    app.register_blueprint(despensa.bp)

    @app.errorhandler(400)
    @app.errorhandler(409)
    def error_formulario(error):
        if request.blueprint not in ("recetas", "plan"):
            return error
        from flask import render_template
        seccion = "recetas" if request.blueprint == "recetas" else "planificador"
        return render_template("error_cocina.html", activo=seccion, mensaje=error.description), error.code

    @app.cli.command("importar")
    @click.argument("archivo", type=click.Path(exists=True))
    def importar_catalogo(archivo):
        from .importar import importar
        try:
            click.echo(f"Fichas nuevas: {importar(db.conexion(), archivo)}")
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            raise click.ClickException(f"Importación cancelada: {error}") from error

    return app
