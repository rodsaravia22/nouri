from nouri import delivery
from nouri.db import conexion
from tests.test_beta import beta, cuenta, enviar
from tools.auditar import auditar


def pedido(c):
    assert enviar(c,"/carrito",accion="agregar",id=7,cantidad=1).status_code==303
    assert enviar(c,"/checkout",modo="demo",destinatario="Ana",ciudad="La Paz",
                  direccion="Demo",pago="QR simulado").status_code==303


def test_periodos(beta,monkeypatch):
    t=1800000000
    monkeypatch.setattr(delivery,"reloj",lambda:t)
    c=cuenta(beta)
    assert enviar(c,"/plus",accion="prueba").status_code==303
    assert enviar(c,"/plus",accion="prueba").status_code==409
    pedido(c)
    assert "Bs 5,00" in c.get("/pedidos/1").text
    t+=6*86400
    for _ in range(2):
        assert c.get("/avisos").text.count("El período termina")==1
    t+=86400
    assert "Nouri Normal" in c.get("/plus").text
    assert enviar(c,"/plus",accion="prueba").status_code==409
    pedido(c)
    assert "Bs 15,00" in c.get("/pedidos/2").text
    assert "Bs 5,00" in c.get("/pedidos/1").text
    assert enviar(c,"/plus",accion="pagar").status_code==303
    t+=32*86400
    assert "Renovación automática" in c.get("/plus").text
    assert enviar(c,"/plus",accion="cancelar").status_code==303
    assert "Sin renovación" in c.get("/plus").text
    t+=32*86400
    assert "Nouri Normal" in c.get("/plus").text


def test_cancelacion(beta,monkeypatch):
    t=1800000000
    monkeypatch.setattr(delivery,"reloj",lambda:t)
    a,b=cuenta(beta),cuenta(beta,"b@example.test")
    pedido(a)
    assert enviar(b,"/pedidos/1",accion="cancelar").status_code==404
    t+=11
    assert enviar(a,"/pedidos/1",accion="cancelar").status_code==303
    assert enviar(a,"/pedidos/1",accion="cancelar").status_code==409
    t+=80
    assert enviar(a,"/pedidos/1",etapa=3).status_code==409
    assert "vacía" in a.get("/despensa").text
    assert "data-restante" not in a.get("/pedidos/1").text
    assert "Cancelado" not in b.get("/avisos").text
    enviar(b,"/avisos",id=1)
    assert a.get("/avisos").text.count("Pedido #1 · Cancelado")==1
    enviar(a,"/avisos",id="todos")
    assert "Marcar todas" not in a.get("/avisos").text
    pedido(a)
    for transcurso in (35,25):
        t+=transcurso
        assert enviar(a,"/pedidos/2",accion="cancelar").status_code==409
    for _ in range(2):
        assert enviar(a,"/pedidos/2",etapa=3).status_code==303
    assert a.get("/avisos").text.count("Pedido #2 · Recepción confirmada")==1
    with beta.app_context():
        assert conexion().execute("SELECT count(*) FROM recepciones").fetchone()[0]==1


def test_mensual(beta):
    c=cuenta(beta)
    plan=dict(accion="completar",inicio="2027-01-01",dias=30,plan=0)
    assert enviar(c,"/planificador",**plan).status_code==403
    enviar(c,"/plus",accion="prueba")
    assert enviar(c,"/planificador",**plan).status_code==303
    assert "30 de 30" in c.get("/planificador").text
    assert "Faltan ingredientes" in c.get("/avisos").text
    enviar(c,"/despensa/agregar",producto=9,cantidad=50)
    assert "Queda poco" in c.get("/avisos").text
    enviar(c,"/despensa/eliminar",producto=9,confirmar="si")
    assert "Agotado" in c.get("/avisos").text


def test_ampliacion(beta):
    with beta.app_context():
        db=conexion()
        assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        filas=list(auditar(db))
        from pathlib import Path
        from hashlib import sha256
        for tipo,n in [("plato",200),("producto",686)]:
            grupo=[x for x in filas if x[0]==tipo]
            assert len(grupo)==n
            assert all(x[3] for x in grupo)
        hashes = {sha256((Path("nouri/static")/ruta).read_bytes()).digest()
                  for _,_,_,ruta in filas}
        assert len(hashes)==886


def test_migracion_v7(tmp_path):
    import sqlite3
    from nouri import create_app
    from nouri.migraciones import migrar
    import pytest

    create_app({"TESTING": True, "DATABASE": tmp_path/"inicio.db"})
    ruta=next(tmp_path.glob("*antes-v8-*"))
    with sqlite3.connect(ruta) as db:
        db.execute("UPDATE usuarios SET nombre='Antes',hash='prueba' WHERE id=1")
        db.execute("INSERT INTO pedidos(fecha,direccion,estado,total_centavos) VALUES('2026-01-01','Demo','recibido',1900)")
        db.commit()
        db.set_authorizer(lambda a,t,*_: sqlite3.SQLITE_DENY if a==sqlite3.SQLITE_INSERT and t=="recetas" else sqlite3.SQLITE_OK)
        with pytest.raises(sqlite3.DatabaseError):
            migrar(db,ruta)
        db.set_authorizer(None)
        assert db.execute("PRAGMA user_version").fetchone()==(7,)
        assert not db.execute("SELECT 1 FROM sqlite_master WHERE name='avisos'").fetchone()
        migrar(db,ruta)
        migrar(db,ruta)
        assert db.execute("SELECT nombre,hash FROM usuarios WHERE id=1").fetchone()==("Antes","prueba")
        assert db.execute("SELECT total_centavos,envio_centavos FROM pedidos").fetchone()==(1900,1000)
        assert db.execute("SELECT count(*) FROM recetas").fetchone()==(200,)
