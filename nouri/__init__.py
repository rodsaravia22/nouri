import os
import secrets
from datetime import timedelta
import click
from pathlib import Path

from flask import Flask, abort, request, session

from . import plus, pwa, admin, perfil, auth, migraciones, pedidos, mercado, db, inicio, despensa, recetas, plan, lista


def create_app(config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.getenv("NOURI_SECRET"),
        SESSION_COOKIE_NAME="nouri_beta", SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=os.getenv("NOURI_HTTPS")=="1",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=12), SESSION_REFRESH_EACH_REQUEST=False,
        DATABASE=Path(os.getenv("NOURI_DATABASE", Path(app.instance_path) / "beta.sqlite3")),
        NOMBRE=os.getenv("NOURI_NOMBRE", "Alejandro"),
        DEMO=True,
        MAX_CONTENT_LENGTH=16384,
    )
    if config:
        app.config.update(config)
    if Path(app.config["DATABASE"]).parent == Path(app.instance_path):
        Path(app.instance_path).mkdir(exist_ok=True)
    if not app.secret_key:
        clave = Path(app.config["DATABASE"]).with_suffix(".secret")
        if not clave.exists():
            with clave.open("x") as archivo:
                archivo.write(secrets.token_hex(48))
        app.secret_key = clave.read_text().strip()
        if len(app.secret_key) < 32:
            raise RuntimeError("Configura una clave segura")
    app.teardown_appcontext(db.cerrar)
    with app.app_context():
        base = db.conexion()
        if base.execute("PRAGMA user_version").fetchone()[0] in (1, 2, 3):
            migraciones.respaldar(base, app.config["DATABASE"])
        db.inicializar()
        recetas.migrar(db.conexion())
        mercado.migrar(db.conexion())
        migraciones.migrar(base, app.config["DATABASE"])

    from . import push
    push.instalar(app)

    @app.before_request
    def proteger_formularios():
        # Flask resuelve el host antes de ejecutar los filtros de sesión.
        if app.config.get("TRUSTED_HOSTS") and request.routing_exception:
            raise request.routing_exception
        if app.config["SESSION_COOKIE_SECURE"] and not request.is_secure:
            abort(403, "Usa una conexión HTTPS.")
        if request.endpoint == "static" or request.blueprint == "pwa":
            return
        if request.method == "POST":
            if not session.get("csrf") or request.form.get("csrf") != session["csrf"]:
                abort(400, "Sesión vencida. Recarga la página antes de continuar.")
        elif "csrf" not in session:
            session["csrf"] = secrets.token_urlsafe()

    app.register_blueprint(pwa.bp)
    auth.instalar(app)
    app.register_blueprint(plus.bp)
    app.before_request(plus.revisar)
    app.register_blueprint(admin.bp)
    app.register_blueprint(perfil.bp)
    app.register_blueprint(inicio.bp)
    app.register_blueprint(mercado.bp)
    app.register_blueprint(pedidos.bp)
    app.register_blueprint(recetas.bp)
    app.register_blueprint(plan.bp)
    app.register_blueprint(lista.bp)
    app.register_blueprint(despensa.bp)

    @app.errorhandler(401)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(429)
    @app.errorhandler(400)
    @app.errorhandler(409)
    def error_formulario(error):
        from flask import render_template, g
        if request.blueprint not in ("recetas", "plan") or not g.get("usuario") or error.code not in (400,409):
            mensajes = {401:"Inicia sesión para continuar.",403:"Tu cuenta no tiene acceso a esta sección.",
                        404:"No encontramos lo que buscabas.",429:"Espera cinco minutos e inténtalo de nuevo."}
            texto = mensajes.get(error.code, error.description)
            if texto.startswith("The "):
                texto = "Revisa los datos e inténtalo de nuevo."
            return render_template("aviso.html", texto=texto, codigo=error.code), error.code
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
