"""Suscripciones web por dispositivo y entrega fuera del ciclo de navegación."""
import base64
import hashlib
import json
import os
import re
import secrets
from pathlib import Path
from urllib.parse import urlsplit

import click
import requests
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from flask import Blueprint, abort, current_app, g, request
from py_vapid import VapidException
from pywebpush import WebPushException, webpush

from . import delivery, plus
from .db import conexion

bp = Blueprint("push", __name__)
CANALES = ("pedidos", "despensa", "planificacion", "suscripcion")
DESTINOS = dict(pedidos="/pedidos", despensa="/despensa", planificacion="/lista", suscripcion="/plus", prueba="/perfil")
PROVEEDORES = re.compile(
    r"https://(?:fcm\.googleapis\.com/(?:fcm/send|wp)/|web\.push\.apple\.com/|"
    r"(?:[a-z0-9-]+\.)*notify\.windows\.com/|updates\.push\.services\.mozilla\.com/wpush/)"
    r"[a-zA-Z0-9_./~%?=&:+-]+"
)


def validar(endpoint, clave, auth):
    if not 32 <= len(endpoint) <= 2048 or not PROVEEDORES.fullmatch(endpoint):
        raise ValueError
    if ".." in urlsplit(endpoint).path or "%2e" in endpoint.lower():
        raise ValueError
    if not re.fullmatch(r"[\w-]{87}", clave, re.ASCII) or not re.fullmatch(r"[\w-]{22}", auth, re.ASCII):
        raise ValueError
    ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), base64.urlsafe_b64decode(clave+"="))


def publica():
    ruta = current_app.config.get("VAPID_FILE")
    if not ruta:
        return ""
    try:
        key = serialization.load_pem_private_key(Path(ruta).read_bytes(), password=None)
        if not isinstance(key,ec.EllipticCurvePrivateKey) or not isinstance(key.curve,ec.SECP256R1):
            return ""
        raw = key.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    except (OSError,ValueError,TypeError):
        return ""
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


@bp.app_context_processor
def ajustes():
    if not g.get("usuario"):
        return {}
    prefs = conexion().execute("SELECT * FROM preferencias_push WHERE usuario_id=titular()").fetchone()
    return dict(preferencias=prefs, vapid=publica(), canales=CANALES)


def registrado(db, endpoint):
    # Nunca enviar a una URL recibida sin verificar la asociación y ambas claves.
    return db.execute("""SELECT *, id AS dispositivo FROM dispositivos
        WHERE usuario_id=titular() AND endpoint=? AND clave=? AND auth=?""",
        (endpoint,request.form.get("clave",""),request.form.get("auth",""))).fetchone()


def probar(db, endpoint):
    if not publica():
        return {"estado":"configuracion"}, 503
    with db:
        db.execute("BEGIN IMMEDIATE")
        fila = registrado(db,endpoint)
        if not fila:
            return {"estado":"desactivado"}, 409
        # Mismo límite para todas las sesiones del titular. No bloquear la cola durante HTTP.
        t = delivery.reloj()
        if not db.execute("""INSERT INTO intentos VALUES(?,?,1)
                ON CONFLICT(clave) DO UPDATE SET desde=excluded.desde
                WHERE desde<=excluded.desde-60""",(f"push-test-{g.usuario['id']}",t)).rowcount:
            return {"estado":"espera"}, 429
    codigo, motivo = transmitir(dict(fila,aviso=secrets.token_hex(12)), "prueba",
                                 "¡Tus notificaciones están funcionando correctamente!")
    if codigo in (404,410):
        with db:
            db.execute("DELETE FROM dispositivos WHERE id=? AND usuario_id=titular()", (fila["id"],))
        return {"estado":"desactivado"}, 410
    if 200 <= codigo < 300:
        return {"estado":"aceptado"}, 202
    return {"estado":motivo}, 502


@bp.post("/push")
def dispositivo():
    db = conexion()
    accion = request.form.get("accion")
    endpoint = request.form.get("endpoint", "")
    if accion == "prueba":
        return probar(db,endpoint)
    with db:
        db.execute("BEGIN IMMEDIATE")
        if accion == "preferencias":
            db.execute("INSERT OR REPLACE INTO preferencias_push VALUES(titular(),?,?,?,?)",
                       tuple(int(c in request.form) for c in CANALES))
            return "", 204
        if accion == "baja":
            db.execute("DELETE FROM dispositivos WHERE usuario_id=titular() AND endpoint=?", (endpoint,))
            return "", 204
        if accion == "estado":
            return {"activo": bool(registrado(db,endpoint))}
        if accion != "alta" or not publica():
            abort(400)
        clave, auth = request.form.get("clave",""), request.form.get("auth","")
        try:
            validar(endpoint, clave, auth)
        except ValueError:
            abort(400)
        anterior = db.execute("SELECT * FROM dispositivos WHERE endpoint=?", (endpoint,)).fetchone()
        if anterior:
            if (anterior["usuario_id"],anterior["clave"],anterior["auth"]) != (g.usuario["id"],clave,auth):
                abort(409)
            return "", 204
        if db.execute("SELECT count(*) FROM dispositivos WHERE usuario_id=titular()").fetchone()[0] >= 8:
            abort(429)
        t = delivery.reloj()
        db.execute("""INSERT INTO limites_push VALUES(titular(),?,1)
                      ON CONFLICT(usuario_id) DO UPDATE SET
                      veces=CASE WHEN desde<=?-3600 THEN 1 ELSE veces+1 END,
                      desde=CASE WHEN desde<=?-3600 THEN ? ELSE desde END""",(t,t,t,t))
        if db.execute("SELECT veces FROM limites_push WHERE usuario_id=titular()").fetchone()[0]>12:
            abort(429)
        did = db.execute("INSERT INTO dispositivos VALUES(NULL,titular(),?,?,?,?)",
                         (endpoint,clave,auth,t)).lastrowid
        db.execute("""INSERT OR IGNORE INTO cola_push SELECT id,?,?,?,? FROM avisos
            WHERE usuario_id=titular() AND evento='plan-prueba' AND instante>=? AND leido=0""",
            (did,0,t,"pendiente",t-600))
    return "", 204


def mensaje(evento):
    if evento.startswith("pedido-"):
        estado = evento.split("-")[-1]
        return "pedidos", {"0":"Pedido confirmado.", "1":"Tu pedido está en preparación.",
            "2":"Tu pedido está en camino.", "3":"Tu compra ha llegado. Confirma la recepción.",
            "4":"Recepción confirmada.", "cerca":"Tu pedido está por llegar."}.get(estado,"Tu pedido se actualizó.")
    if evento.startswith("cancelado-"):
        return "pedidos", "Pedido cancelado."
    if evento.startswith("faltan-"):
        return "planificacion", "Revisa los ingredientes de tu plan."
    if evento.startswith("plan-"):
        return "suscripcion", {"dia":"Tu prueba gratuita termina mañana.", "tres":"Tu prueba está por terminar.",
            "prueba":"Tu prueba gratuita está activa.", "alta":"Nouri Plus está activo.",
            "cuenta":"Revisa el estado de tu cuenta."}.get(evento.split("-")[1],"Consulta tu suscripción.")
    if evento.startswith(("fecha-","bajo-","agotado-")):
        return "despensa", "Revisa la caducidad de tus alimentos." if evento.startswith("fecha-") else "Revisa las existencias de tu despensa."
    return None, None


class Transporte(requests.Session):
    def post(self, url, **kwargs):
        return super().post(url, allow_redirects=False, **kwargs)


def enviar(fila, canal, texto):
    validar(fila["endpoint"],fila["clave"],fila["auth"])
    tag = hashlib.sha256(f"{fila['aviso']}-{fila['dispositivo']}".encode()).hexdigest()[:24]
    with Transporte() as transporte:
        respuesta = webpush(
            subscription_info={"endpoint":fila["endpoint"],"keys":{"p256dh":fila["clave"],"auth":fila["auth"]}},
            data=json.dumps(dict(texto=texto,ruta=DESTINOS[canal],tag=tag)),
            vapid_private_key=current_app.config["VAPID_FILE"],
            vapid_claims={"sub":current_app.config["VAPID_SUBJECT"]},
            requests_session=transporte, timeout=4, ttl=120 if canal=="prueba" else 1800,
            headers={"Topic":tag, "Urgency":"high" if canal=="prueba" else "normal"})
    return respuesta.status_code


def transmitir(fila, canal, texto):
    motivo = "proveedor"
    try:
        codigo = enviar(fila,canal,texto)
    except WebPushException as exc:
        codigo = exc.response.status_code if exc.response is not None else 503
    except requests.exceptions.ProxyError:
        codigo, motivo = 503, "proxy"
    except (ValueError,VapidException):
        codigo, motivo = 400, "configuracion"
    except (OSError,requests.RequestException):
        codigo, motivo = 503, "conexion"
    # Las excepciones HTTP pueden incluir la URL privada y material de autenticación.
    proveedor = "apple" if fila["endpoint"].startswith("https://web.push.apple.com/") else "otro"
    current_app.logger.warning("webpush canal=%s destino=%s resultado=%s codigo=%d",
                               canal, proveedor, motivo, codigo)
    return codigo, motivo


def entregar(limite=10):
    if not publica():
        return 0
    db = conexion()
    enviados = 0
    for _ in range(limite):
        t = delivery.reloj()
        with db:
            db.execute("BEGIN IMMEDIATE")
            fila = db.execute("""SELECT q.*,d.endpoint,d.clave,d.auth,a.evento,a.instante,a.leido,
                p.pedidos,p.despensa,p.planificacion,p.suscripcion FROM cola_push q
                JOIN dispositivos d ON d.id=q.dispositivo
                JOIN avisos a ON a.id=q.aviso AND a.usuario_id=d.usuario_id
                JOIN usuarios u ON u.id=d.usuario_id AND u.activo=1
                LEFT JOIN preferencias_push p ON p.usuario_id=d.usuario_id
                WHERE q.estado='pendiente' AND q.proximo<=? ORDER BY q.proximo,q.aviso LIMIT 1""",(t,)).fetchone()
            if not fila:
                break
            ids = fila["aviso"],fila["dispositivo"]
            canal,texto = mensaje(fila["evento"])
            # Tras un corte de red solo enviar el último hito de cada pedido.
            antiguo = False
            if fila["evento"].startswith("pedido-"):
                pid = fila["evento"].split("-")[1]
                antiguo = db.execute("""SELECT 1 FROM avisos a JOIN dispositivos d ON d.usuario_id=a.usuario_id
                    WHERE d.id=? AND a.id>? AND (a.evento LIKE ? OR a.evento=?) LIMIT 1""",
                    (ids[1],ids[0],f"pedido-{pid}-%",f"cancelado-{pid}")).fetchone()
            if antiguo or not canal or fila[canal]==0 or fila["leido"] or t-fila["instante"]>86400 or fila["intentos"]>=3:
                db.execute("UPDATE cola_push SET estado='omitido' WHERE aviso=? AND dispositivo=?",ids)
                continue
            db.execute("UPDATE cola_push SET proximo=?,intentos=intentos+1 WHERE aviso=? AND dispositivo=?",(t+120,*ids))
        codigo, _ = transmitir(fila,canal,texto)
        with db:
            if codigo in (404,410):
                db.execute("DELETE FROM dispositivos WHERE id=?", (ids[1],))
                continue
            if 200 <= codigo < 300:
                estado = "enviado"
                enviados += 1
            elif (codigo in (408,429) or codigo>=500) and fila["intentos"]<2:
                estado = "pendiente"
            else:
                estado = "fallido"
            db.execute("""UPDATE cola_push SET estado=?,proximo=? WHERE aviso=? AND dispositivo=?""",
                       (estado,t+60*(fila["intentos"]+1),*ids))
    return enviados


def ciclo():
    db = conexion()
    for usuario in db.execute("SELECT id FROM usuarios WHERE activo=1").fetchall():
        g.usuario = usuario
        plus.procesar()
    g.usuario = None
    return entregar()


def instalar(app):
    app.config.setdefault("VAPID_FILE",os.getenv("NOURI_VAPID_FILE"))
    app.config.setdefault("VAPID_SUBJECT",os.getenv("NOURI_VAPID_SUBJECT","https://rodsaravia.pythonanywhere.com"))
    app.register_blueprint(bp)

    @app.cli.command("procesar-avisos")
    def procesar_avisos():
        click.echo(f"Entregas aceptadas por proveedor: {ciclo()}")

    @app.post("/interno/avisos")
    def tarea():
        return "", 204

    @app.before_request
    def programado():
        if request.endpoint!="tarea":
            return
        secreto = os.getenv("NOURI_TAREA","")
        if not request.is_secure or len(secreto)<40 or not secrets.compare_digest(
                request.headers.get("Authorization","").encode(), ("Bearer "+secreto).encode()):
            abort(403)
        db = conexion()
        t = delivery.reloj()
        with db:
            if not db.execute("UPDATE reloj_push SET ultimo=? WHERE id=1 AND ultimo<=?",(t,t-50)).rowcount:
                abort(429)
        ciclo()
        return "",204
