import sqlite3

from nouri.migraciones import migrar


def test_migracion_con_respaldo(tmp_path):
    from nouri import create_app
    ruta = tmp_path / "fase.db"
    app = create_app({"DATABASE": ruta, "TESTING": True})
    with app.app_context():
        from nouri.db import conexion
        db = conexion()
        migrar(db, ruta)
        assert db.execute("SELECT count(*) FROM lotes WHERE usuario_id=1").fetchone()[0] == 8
        assert db.execute("SELECT activo FROM usuarios WHERE id=1").fetchone()[0] == 0
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        with sqlite3.connect(next(tmp_path.glob("*antes-v5*"))) as copia:
            assert copia.execute("PRAGMA user_version").fetchone()[0] == 4
            assert copia.execute("SELECT count(*) FROM lotes").fetchone()[0] == 8

import pytest
from nouri import create_app


@pytest.fixture
def beta(tmp_path):
    return create_app({"DATABASE": tmp_path / "beta.db", "TESTING": True})


CLAVE = "una clave de prueba larga"


def enviar(c, ruta, **datos):
    with c.session_transaction() as sesion:
        datos["csrf"] = sesion["csrf"]
    return c.post(ruta, data=datos)


def cuenta(app, correo="persona@example.test"):
    c = app.test_client()
    c.get("/registro")
    assert enviar(c, "/registro", correo=correo, nombre="Andrea", clave=CLAVE,
                  repetir=CLAVE, rol="admin").status_code == 303
    return c


def test_acceso(beta):
    c = beta.test_client()
    assert c.get("/").location == "/login"
    c.get("/login")
    assert c.post("/registro").status_code == 400
    assert enviar(c, "/registro", correo="abc").status_code == 400
    c = cuenta(beta)
    assert "Andrea" in c.get("/").text
    assert "vacía" in c.get("/despensa").text
    with beta.app_context():
        from nouri.db import conexion
        u = conexion().execute("SELECT * FROM usuarios WHERE id=2").fetchone()
        assert u["rol"] == "usuario" and CLAVE not in u["hash"]
    assert enviar(c, "/salir").status_code == 303
    c.get("/login")
    assert enviar(c, "/login", correo="persona@example.test", clave="mala").status_code == 401
    assert enviar(c, "/login", correo="persona@example.test", clave=CLAVE).status_code == 303
    otro = beta.test_client()
    otro.get("/registro")
    assert enviar(otro, "/registro", correo="PERSONA@example.test", nombre="Otro",
                  clave=CLAVE, repetir=CLAVE).status_code == 400


def test_separacion(beta):
    a, b = cuenta(beta), cuenta(beta,"otro@example.test")
    assert enviar(a,"/despensa/agregar",producto=9,cantidad=850).status_code == 303
    assert "850 g" not in b.get("/despensa").text
    assert enviar(b,"/despensa/eliminar",producto=9,lote=9,confirmar="si").status_code == 404
    enviar(a,"/planificador",inicio="2026-12-01",dias=7,plan=0,accion="guardar",
           fecha="2026-12-01",receta=4,tandas=1)
    assert "Añadir faltantes" in a.get("/lista").text
    assert "Añadir faltantes" not in b.get("/lista").text
    for cliente in (a,b):
        enviar(cliente,"/carrito",accion="agregar",id=7,cantidad=2)
    assert enviar(a,"/checkout",destinatario="Prueba",ciudad="La Paz",direccion="Demo",
                  pago="QR simulado").status_code == 303
    assert b.get("/pedidos/1").status_code == 404
    assert enviar(b,"/pedidos/1",etapa=0).status_code == 404
    assert "2 L" in b.get("/carrito").text
    assert "850 g" in a.get("/despensa").text

def test_perfil(beta):
    a,b = cuenta(beta), cuenta(beta,"b@example.test")
    assert a.get("/perfil").status_code == 200
    assert enviar(a,"/perfil",nombre="Ana",correo="ana@example.test",actual="error").status_code==400
    assert enviar(a,"/perfil",nombre="Ana",correo="ana@example.test",actual=CLAVE,
                  nueva=CLAVE+"2",repetir=CLAVE+"2").status_code==303
    assert "Ana" in a.get("/").text
    assert enviar(a,"/direcciones",alias="Casa",ciudad="La Paz",direccion="Calle Sol",destinatario="Ana").status_code==303
    assert "Calle Sol" in a.get("/perfil").text
    assert enviar(b,"/direcciones",accion="eliminar",id=1).status_code==404
    for c in a,b:
        enviar(c,"/carrito",accion="agregar",id=7,cantidad=1)
    assert "Calle Sol" in a.get("/checkout").text
    assert b.get("/checkout?ubicacion=1").status_code==404
    assert enviar(a,"/direcciones",accion="eliminar",id=1).status_code==303
    assert "Calle Sol" not in a.get("/perfil").text

def test_demo(beta,monkeypatch):
    from nouri import delivery
    monkeypatch.setattr(delivery,"reloj",lambda:1800000000)
    c = cuenta(beta)
    enviar(c,"/carrito",accion="agregar",id=7,cantidad=2)
    enviar(c,"/checkout",modo="demo",destinatario="Demo",ciudad="La Paz",direccion="Demo",pago="QR simulado")
    for t, etapa in ((0,0),(10,1),(35,2),(59,2)):
        monkeypatch.setattr(delivery,"reloj",lambda:1800000000+t)
        assert f'data-etapa="{etapa}"' in c.get("/pedidos/1").text
        assert enviar(c,"/pedidos/1",etapa=3).status_code==409
    monkeypatch.setattr(delivery,"reloj",lambda:1800000060)
    assert "Tu pedido llegó" in c.get("/pedidos/1").text
    assert "vacía" in c.get("/despensa").text
    for _ in range(2):
        assert enviar(c,"/pedidos/1",etapa=3).status_code==303
    assert "Total: 2 L" in c.get("/despensa").text
    assert "Recepción confirmada" in c.get("/pedidos/1").text

def test_admin(beta):
    from nouri.db import conexion
    a = cuenta(beta)
    assert a.get("/admin").status_code == 403
    assert enviar(a,"/admin/usuarios/2",activo=0).status_code==403
    assert enviar(a,"/admin/productos/7",nombre="X",precio="1").status_code==403
    b = cuenta(beta,"admin@example.test")
    with beta.app_context():
        db=conexion()
        db.execute("UPDATE usuarios SET rol='admin' WHERE id=3")
        db.commit()
    enviar(a,"/carrito",accion="agregar",id=7,cantidad=1)
    enviar(a,"/checkout",destinatario="A",ciudad="La Paz",direccion="Demo",pago="QR simulado")
    assert "Bs 23,00" in b.get("/admin").text
    for ruta in ("usuarios","productos","pedidos"):
        pagina=b.get("/admin/"+ruta)
        assert pagina.status_code==200 and "scrypt:" not in pagina.text
    assert enviar(b,"/admin/productos/7",nombre="Leche",precio="10,50").status_code==303
    assert "Bs 23,00" in a.get("/pedidos/1").text
    assert enviar(a,"/carrito",accion="agregar",id=7,cantidad=1).status_code==400
    assert enviar(b,"/admin/productos/7",accion="variante",nombre="Leche especial",
                  precio="12",formato="Bolsa",contenido=600,sku="TEST-600",disponible="on").status_code==303
    assert "Leche especial" in a.get("/mercado?q=especial").text
    assert enviar(b,"/admin/usuarios/3",activo=0).status_code==409
    assert enviar(b,"/admin/usuarios/2",activo=0).status_code==303
    assert a.get("/perfil").location=="/login"
    with beta.app_context():
        assert conexion().execute("SELECT count(*) FROM auditoria").fetchone()[0]==3


def test_pwa_y_https(beta):
    import json
    import struct
    c = beta.test_client()
    sw = c.get("/sw.js")
    assert sw.mimetype == "text/javascript" and "Set-Cookie" not in sw.headers
    assert c.get("/static/delivery.js").mimetype == "text/javascript"
    manifest = c.get("/static/manifest.webmanifest")
    assert manifest.mimetype == "application/manifest+json"
    datos = json.loads(manifest.data)
    assert datos["display"] == "standalone" and datos["start_url"] == "/?abrir=1"
    for icono in datos["icons"]:
        w,h = struct.unpack(">II", c.get(icono["src"]).data[16:24])
        assert f"{w}x{h}" == icono["sizes"]
    beta.config["SESSION_COOKIE_SECURE"] = True
    assert c.get("/login").status_code == 403
    pagina = c.get("/login", base_url="https://localhost")
    assert pagina.status_code == 200
    assert all(x in pagina.headers["Set-Cookie"] for x in ("Secure","HttpOnly","SameSite=Lax"))
    assert "no-store" in pagina.headers["Cache-Control"]
    assert "Strict-Transport-Security" in pagina.headers


def test_wsgi_persistencia(tmp_path, monkeypatch):
    import runpy
    import secrets
    from pathlib import Path

    archivo = Path(__file__).resolve().parents[1] / "wsgi.py"
    ruta = tmp_path / "persistente.sqlite3"
    monkeypatch.setenv("NOURI_DATABASE", str(ruta))
    monkeypatch.setenv("NOURI_HTTPS", "1")
    monkeypatch.setenv("NOURI_HOST", "beta.example.test")
    monkeypatch.delenv("NOURI_SECRET", raising=False)
    with pytest.raises(RuntimeError, match="NOURI_SECRET"):
        runpy.run_path(str(archivo))
    assert not ruta.exists()
    monkeypatch.setenv("NOURI_SECRET", secrets.token_urlsafe(48))
    app = runpy.run_path(str(archivo))["application"]
    base = "https://beta.example.test"
    c = app.test_client()
    assert c.get("/login", base_url="http://beta.example.test").status_code == 403
    assert c.get("/login", base_url="https://otro.example.test").status_code == 400
    assert c.get("/registro", base_url=base).status_code == 200
    with c.session_transaction(base_url=base) as sesion:
        csrf = sesion["csrf"]
    datos = dict(nombre="Eva", correo="eva@example.test", clave=CLAVE, repetir=CLAVE, csrf=csrf)
    assert c.post("/registro", base_url=base, data=datos).status_code == 303
    assert ruta.exists()
    reinicio = runpy.run_path(str(archivo))["application"]
    with sqlite3.connect(reinicio.config["DATABASE"]) as db:
        assert db.execute("SELECT nombre FROM usuarios WHERE correo=?", (datos["correo"],)).fetchone() == ("Eva",)
        assert db.execute("SELECT count(*) FROM fichas").fetchone() == (686,)
        assert db.execute("SELECT count(*) FROM recetas").fetchone() == (200,)
