import re
import secrets
import sqlite3
import time

import click
from flask import Blueprint, abort, flash, g, redirect, render_template, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from .db import conexion
from . import delivery

bp = Blueprint("auth", __name__)


def proteger(clave):
    if not 15 <= len(clave) <= 128 or not clave.strip():
        raise ValueError("Usa entre 15 y 128 caracteres para tu contraseña.")
    return generate_password_hash(clave, method="scrypt:32768:8:3")


def identidad(nombre, correo):
    nombre = nombre.strip()
    correo = correo.strip().casefold()
    if not 1 <= len(nombre) <= 60 or len(correo) > 254 or not re.fullmatch(
            r"[\w%+\-]+(?:\.[\w%+\-]+)*@(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", correo):
        raise ValueError("Revisa tu nombre y correo electrónico.")
    return nombre, correo


def prueba(db, uid):
    inicio = delivery.reloj()
    db.execute("""INSERT OR IGNORE INTO periodos(usuario_id,tipo,inicio,fin)
                  VALUES(?,'Prueba',?,?)""", (uid,inicio,inicio+7*86400))


def iniciar(uid, version):
    session.clear()
    session.permanent = True
    session.update(uid=uid, version=version, csrf=secrets.token_urlsafe())


def acceso():
    g.usuario = None
    if request.endpoint == "static" or request.blueprint == "pwa":
        return
    if "uid" in session:
        g.usuario = conexion().execute("""SELECT id,nombre,correo,rol,version FROM usuarios
            WHERE id=? AND version=? AND activo=1""", (session["uid"], session.get("version"))).fetchone()
        if not g.usuario:
            session.clear()
            return redirect("/login", 303)
    if request.endpoint in ("auth.login", "auth.registro") or request.blueprint == "pwa":
        return
    if not g.usuario:
        if request.method != "GET" or request.endpoint == "despensa.catalogo_json":
            abort(401)
        return redirect("/login?abrir=1" if "abrir" in request.args else "/login")
    if request.blueprint == "admin" and g.usuario["rol"] != "admin":
        abort(403)


def limitar(db):
    ahora = int(time.time())
    origen = request.remote_addr or "local"
    with db:
        db.execute("DELETE FROM intentos WHERE desde<=?", (ahora-300,))
        db.execute("""INSERT INTO intentos VALUES(?,?,1)
                      ON CONFLICT(clave) DO UPDATE SET cantidad=cantidad+1""", (origen, ahora))
        n = db.execute("SELECT cantidad FROM intentos WHERE clave=?", (origen,)).fetchone()[0]
    if n > 15:
        abort(429, "Espera cinco minutos antes de volver a intentarlo.")


@bp.route("/registro", methods=["GET","POST"])
def registro():
    if g.usuario:
        return redirect("/")
    if request.method == "POST":
        db = conexion()
        limitar(db)
        try:
            nombre, correo = identidad(request.form.get("nombre",""), request.form.get("correo",""))
            clave = request.form.get("clave","")
            if clave != request.form.get("repetir"):
                raise ValueError("Las contraseñas no coinciden.")
            with db:
                uid = db.execute("INSERT INTO usuarios(nombre,correo,hash) VALUES(?,?,?)",
                                 (nombre, correo, proteger(clave))).lastrowid
                prueba(db,uid)
            iniciar(uid, 1)
            flash("Bienvenido a Nouri. Disfruta de siete días de acceso completo totalmente gratis.")
            return redirect("/", 303)
        except ValueError as error:
            flash(str(error))
        except sqlite3.IntegrityError:
            flash("No se pudo registrar el correo. Prueba iniciar sesión.")
        return render_template("acceso.html", registro=True), 400
    return render_template("acceso.html", registro=True)


@bp.route("/login", methods=["GET","POST"])
def login():
    if g.usuario:
        return redirect("/")
    if request.method == "POST":
        db = conexion()
        limitar(db)
        correo = request.form.get("correo","").strip().casefold()
        usuario = db.execute("SELECT * FROM usuarios WHERE correo=?", (correo,)).fetchone()
        clave = request.form.get("clave","")[:129]
        if usuario and usuario["hash"]:
            correcto = check_password_hash(usuario["hash"], clave) and usuario["activo"]
        else:
            generate_password_hash(clave, method="scrypt:32768:8:3")
            correcto = False
        if correcto:
            iniciar(usuario["id"], usuario["version"])
            return redirect("/", 303)
        flash("No pudimos iniciar sesión. Revisa tus datos.")
        return render_template("acceso.html"), 401
    return render_template("acceso.html")


@bp.post("/salir")
def salir():
    db = conexion()
    with db:
        db.execute("UPDATE usuarios SET version=version+1 WHERE id=titular()")
    session.clear()
    return redirect("/login", 303)


def instalar(app):
    app.register_blueprint(bp)
    app.before_request(acceso)

    @app.after_request
    def privacidad(response):
        if request.endpoint == "static" and request.path.endswith(".js"):
            response.mimetype = "text/javascript"
        if request.endpoint == "static" and request.path.endswith(".webmanifest"):
            response.mimetype = "application/manifest+json"
        if request.is_secure and app.config["SESSION_COOKIE_SECURE"]:
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; "
            "base-uri 'self'; frame-ancestors 'none'; form-action 'self'")
        return response

    @app.cli.command("crear-cuenta")
    @click.option("--nombre", prompt=True)
    @click.option("--correo", prompt=True)
    @click.option("--admin", is_flag=True)
    @click.option("--hogar-anterior", is_flag=True)
    @click.password_option()
    def crear_cuenta(nombre, correo, admin, hogar_anterior, password):
        db = conexion()
        try:
            nombre, correo = identidad(nombre, correo)
            valores = (nombre, correo, proteger(password), "admin" if admin else "usuario")
            with db:
                if hogar_anterior:
                    fila = db.execute("""UPDATE usuarios SET nombre=?,correo=?,hash=?,rol=?,activo=1
                                     WHERE id=1 AND correo IS NULL""", valores)
                    if not fila.rowcount:
                        raise click.ClickException("Hogar ya vinculado")
                else:
                    fila = db.execute("INSERT INTO usuarios(nombre,correo,hash,rol) VALUES(?,?,?,?)", valores)
                prueba(db,1 if hogar_anterior else fila.lastrowid)
        except (ValueError, sqlite3.IntegrityError) as error:
            raise click.ClickException(str(error)) from error
        click.echo("Cuenta creada")
