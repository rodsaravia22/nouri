from datetime import datetime, timedelta
from nouri import delivery
from nouri.db import conexion
from nouri.energia import por_persona
from nouri.recetas import recomendaciones
from tests.test_beta import beta, cuenta, enviar


def test_fechas_por_lote(beta,monkeypatch):
    hoy = datetime(2027,1,2,12,tzinfo=delivery.BOLIVIA)
    monkeypatch.setattr(delivery,"reloj",lambda:int(hoy.timestamp()))
    a,b = cuenta(beta),cuenta(beta,"b@example.test")
    def alta(fecha):
        return enviar(a,"/despensa/agregar",producto=9,cantidad=100,caducidad=fecha)
    assert alta("2027-02-29").status_code==400
    for fecha in ("","2027-01-05","2027-01-05","2027-01-10"):
        assert alta(fecha).status_code==303
    with beta.app_context():
        db=conexion()
        assert db.execute("PRAGMA user_version").fetchone()[0]==10
        assert tuple(db.execute("SELECT count(*),sum(total) FROM lotes WHERE usuario_id=2").fetchone())==(3,400)
        assert not db.execute("SELECT 1 FROM lotes WHERE usuario_id=1 AND caducidad IS NOT NULL").fetchone()
    for _ in range(2):
        assert a.get("/avisos").text.count("Vence el 2027-01-05")==1
    assert "2027-01-10" not in a.get("/avisos").text
    assert "2027-01-05" not in b.get("/avisos").text
    hoy += timedelta(days=4)
    assert "Venció el 2027-01-05" in a.get("/avisos").text
    assert "2027-01-10" in a.get("/despensa").text


def test_energia_completa(beta):
    with beta.app_context():
        platos=recomendaciones()
        assert len(platos)==200
        assert all(por_persona(p)>0 for p in platos)
