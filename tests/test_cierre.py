import base64
import json
import sqlite3
from pathlib import Path

import pytest
import requests
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec

from nouri import delivery, plus, push
from nouri.db import conexion
from nouri.migraciones import migrar
from tests.test_beta import beta, cuenta, enviar, CLAVE
from tests.test_enhancements import pedido


def test_congelacion_y_retorno(beta,monkeypatch):
    t=1800000000
    monkeypatch.setattr(delivery,"reloj",lambda:t)
    c=cuenta(beta)
    assert "Bienvenido a Nouri" in c.get("/").text
    assert enviar(c,"/despensa/agregar",producto=9,cantidad=100).status_code==303
    t+=4*86400
    assert "Quedan tres días" in c.get("/avisos").text
    t+=3*86400-1
    pedido(c)
    t+=1
    for ruta in ["/","/recetas","/despensa","/mercado","/carrito","/planificador","/lista","/checkout"]:
        assert c.get(ruta).location=="/plus"
        assert c.get(ruta,headers={"Accept":"application/json"}).status_code==403
    for ruta in ["/despensa/agregar","/checkout","/carrito","/planificador"]:
        assert enviar(c,ruta).status_code==403
    for ruta in ["/pedidos","/pedidos/1","/avisos","/perfil","/plus"]:
        assert c.get(ruta).status_code==200
    t+=61
    assert enviar(c,"/pedidos/1",etapa=3).status_code==303
    enviar(c,"/salir")
    c.get("/login")
    enviar(c,"/login",correo="persona@example.test",clave=CLAVE)
    assert c.get("/").location=="/plus"
    assert enviar(c,"/datos/solicitar",tipo="exportacion").status_code==303
    assert enviar(c,"/plus",accion="pagar").status_code==303
    assert c.get("/despensa").status_code==200
    with beta.app_context():
        db=conexion()
        assert db.execute("SELECT count(*) FROM periodos WHERE tipo='Prueba'").fetchone()[0]==1
        assert db.execute("SELECT count(*) FROM lotes WHERE usuario_id=2").fetchone()[0]==2
        assert db.execute("SELECT envio_centavos FROM pedidos").fetchone()[0]==1500


def test_pago_anticipado(beta,monkeypatch):
    t=1800000000
    monkeypatch.setattr(delivery,"reloj",lambda:t)
    c=cuenta(beta)
    assert enviar(c,"/plus",accion="pagar").status_code==303
    assert enviar(c,"/plus",accion="pagar").status_code==409
    assert enviar(c,"/plus",accion="cancelar").status_code==303
    t+=7*86400
    assert "Suscripción activa" in c.get("/plus").text
    t=plus.mes(t)
    assert c.get("/recetas").location=="/plus"


def test_actualizar_hogares(beta):
    ruta=next(Path(beta.config['DATABASE']).parent.glob('*antes-v10*'))
    with sqlite3.connect(ruta) as db:
        for i in range(2,6):
            db.execute("INSERT INTO usuarios(id,nombre,correo,hash) VALUES(?,?,?,?)",(i,"Ana",f"{i}@example.test","test"))
        t=delivery.reloj()
        db.execute("INSERT INTO periodos VALUES(NULL,3,'Prueba',?,?,0)",(t-100,t+222))
        db.execute("INSERT INTO periodos VALUES(NULL,4,'Prueba',1,2,0)")
        db.execute("INSERT INTO periodos VALUES(NULL,5,'Plus',?,?,1)",(t-300,t+1000))
        db.commit()
        antes=db.execute("SELECT * FROM usuarios").fetchall()
        migrar(db,ruta)
        migrar(db,ruta)
        assert db.execute("SELECT * FROM usuarios").fetchall()==antes
        assert db.execute("SELECT fin-inicio FROM periodos WHERE usuario_id=2").fetchone()==(604800,)
        assert db.execute("SELECT fin FROM periodos WHERE usuario_id=3").fetchall()==[(t+222,)]
        assert db.execute("SELECT fin FROM periodos WHERE usuario_id=4").fetchall()==[(2,)]
        assert db.execute("SELECT fin,renovar FROM periodos WHERE usuario_id=5 AND tipo='Plus'").fetchone()==(t+1000,1)
        assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)


def b64(data):
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


@pytest.fixture
def configurado(beta,tmp_path):
    key=ec.generate_private_key(ec.SECP256R1())
    pem=tmp_path/'privada.pem'
    pem.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
    beta.config['VAPID_FILE']=str(pem)
    datos=dict(accion="alta",endpoint="https://web.push.apple.com/"+'a'*40,
               clave=b64(key.public_key().public_bytes(serialization.Encoding.X962,serialization.PublicFormat.UncompressedPoint)),
               auth=b64(bytes(range(16))))
    return datos


def test_dispositivos(beta,configurado,monkeypatch):
    a,b=cuenta(beta),cuenta(beta,"otra@example.test")
    assert 'PRIVATE KEY' not in a.get("/perfil").text
    assert a.post('/push',data=configurado).status_code==400
    for url in ["http://localhost/a","https://web.push.apple.com.evil.test/endpoint","https://web.push.apple.com@localhost/abc","https://fcm.googleapis.com/admin/test"]:
        assert enviar(a,"/push",**dict(configurado,endpoint=url)).status_code==400
    for _ in range(2):
        assert enviar(a,"/push",**configurado).status_code==204
    assert enviar(b,"/push",**configurado).status_code==409
    assert enviar(b,"/push",accion="baja",endpoint=configurado["endpoint"]).status_code==204
    assert enviar(a,"/push",**dict(configurado,endpoint=configurado["endpoint"]+"b")).status_code==204
    entregas=[]
    def proveedor(self,url,**kwargs):
        assert kwargs['headers']['authorization'].startswith('vapid ')
        assert kwargs['data'] and b'persona@example' not in kwargs['data']
        entregas.append(url)
        r=requests.Response()
        r.status_code=201
        return r
    monkeypatch.setattr(push.Transporte,"post",proveedor)
    with beta.app_context():
        assert push.ciclo()==2
        assert push.ciclo()==0
        assert len(set(entregas))==2
    assert enviar(a,"/salir").status_code==303
    with beta.app_context():
        assert not conexion().execute("SELECT * FROM dispositivos").fetchall()


def test_cola_y_reintento(beta,configurado,monkeypatch):
    t=1800000000
    monkeypatch.setattr(delivery,"reloj",lambda:t)
    c=cuenta(beta)
    enviar(c,"/push",**configurado)
    def sin_red(*args):
        raise requests.Timeout()
    monkeypatch.setattr(push,"enviar",sin_red)
    with beta.app_context():
        push.ciclo()
        push.ciclo()
        db=conexion()
        assert db.execute("SELECT intentos FROM cola_push").fetchone()[0]==1
        t+=60
        monkeypatch.setattr(push,"enviar",lambda *args:410)
        push.ciclo()
        assert db.execute("SELECT count(*) FROM dispositivos").fetchone()[0]==0
    enviar(c,"/push",**configurado)
    enviar(c,"/push",accion="preferencias",pedidos="on")
    monkeypatch.setattr(push,"enviar",lambda *args:pytest.fail("Canal desactivado"))
    with beta.app_context():
        push.ciclo()


def test_reloj_seguro(beta,monkeypatch):
    t=1800000000
    monkeypatch.setattr(delivery,"reloj",lambda:t)
    c=cuenta(beta)
    pedido(c)
    monkeypatch.setenv("NOURI_TAREA","a"*48)
    tarea="/interno/avisos"
    headers={"Authorization":"Bearer "+"a"*48}
    worker=beta.test_client()
    assert worker.post(tarea,headers=headers).status_code==403
    assert worker.post(tarea,base_url="https://localhost").status_code==403
    t+=52
    def tick():
        return worker.post(tarea,base_url="https://localhost",headers=headers)
    assert tick().status_code==204
    assert tick().status_code==429
    with beta.app_context():
        assert conexion().execute("SELECT etapa FROM pedidos").fetchone()[0]==2
        assert conexion().execute("SELECT count(*) FROM avisos WHERE evento LIKE '%-cerca'").fetchone()[0]==1
    t+=7*86400
    assert tick().status_code==204
    with beta.app_context():
        assert conexion().execute("SELECT count(*) FROM avisos WHERE mensaje LIKE '%congelada%'").fetchone()[0]==1


def test_inicio_pwa(beta):
    c=beta.test_client()
    assert c.get('/?abrir=1').location=='/login?abrir=1'
    assert 'id="apertura"' in c.get('/login').text
    sw=c.get('/sw.js').text
    assert 'nouri-publico-v5' in sw and "notificationclick" in sw and "showNotification" in sw
    assert 'caches.delete' in sw and 'skipWaiting' in sw
    assert c.get('/perfil').headers['Cache-Control']=='private, no-store'
    assert json.loads(c.get('/static/manifest.webmanifest').data)['start_url']=='/?abrir=1'


def test_reintentos_limitados(beta,configurado,monkeypatch):
    t=1800000000
    monkeypatch.setattr(delivery,"reloj",lambda:t)
    c=cuenta(beta)
    enviar(c,"/push",**configurado)
    monkeypatch.setattr(push,"enviar",lambda *args:503)
    with beta.app_context():
        for _ in range(5):
            push.ciclo()
            t+=180
        assert tuple(conexion().execute("SELECT estado,intentos FROM cola_push").fetchone())==("fallido",3)


def test_admin_congelado(beta,monkeypatch):
    t=1800000000
    monkeypatch.setattr(delivery,"reloj",lambda:t)
    c=cuenta(beta)
    with beta.app_context():
        db=conexion()
        db.execute("UPDATE usuarios SET rol='admin' WHERE id=2")
        db.commit()
    t+=7*86400
    assert c.get("/admin").status_code==200
    assert c.get("/mercado").location=="/plus"
