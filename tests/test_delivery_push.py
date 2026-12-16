import pytest
import requests
from nouri import delivery, push
from nouri.db import conexion
from tests.test_beta import beta, cuenta, enviar
from tests.test_cierre import configurado


def test_tarifa_en_el_instante_de_activacion(beta, monkeypatch):
    t = 1800000000
    monkeypatch.setattr(delivery, "reloj", lambda: t)
    c = cuenta(beta)
    enviar(c, "/plus", accion="pagar")
    t += 7*86400-1
    for esperado in (15, 5):
        enviar(c, "/carrito", accion="agregar", id=7, cantidad=1)
        for ruta in ("/mercado", "/carrito", "/checkout"):
            assert f"Bs {esperado},00" in c.get(ruta).text
        r = enviar(c, "/checkout", destinatario="Ana", ciudad="La Paz", direccion="Demo",
                   pago="QR simulado", envio=0, envio_centavos=1, total=0, plan="Plus")
        assert r.status_code == 303
        t += 1
    with beta.app_context():
        filas = conexion().execute("SELECT envio_centavos,total_centavos FROM pedidos ORDER BY id")
        assert list(map(tuple, filas)) == [(1500,2300),(500,1300)]
    assert "Bs 15,00" in c.get("/pedidos/1").text
    assert "Bs 5,00" in c.get("/pedidos/2").text


def test_tarifa_reactivacion(beta,monkeypatch):
    t = 1800000000
    monkeypatch.setattr(delivery,"reloj",lambda:t)
    c = cuenta(beta)
    t += 7*86400
    assert enviar(c,"/checkout",plan="Plus").status_code == 403
    enviar(c,"/plus",accion="pagar")
    enviar(c,"/plus",accion="cancelar")
    assert "Envío por pedido · Bs 5,00" in c.get("/mercado").text


def test_prueba_solo_dispositivo_actual(beta,configurado,monkeypatch,caplog):
    a,b = cuenta(beta), cuenta(beta,"otra@example.test")
    for sufijo in ("","b"):
        enviar(a,"/push",**dict(configurado,endpoint=configurado["endpoint"]+sufijo))
    assert "Enviar notificación de prueba" in a.get("/perfil").text
    llamadas = []
    def proveedor(fila,canal,texto):
        llamadas.append((fila["dispositivo"],canal,texto))
        return 201
    monkeypatch.setattr(push,"enviar",proveedor)
    datos = dict(configurado,accion="prueba")
    assert a.post("/push",data=datos).status_code == 400
    assert enviar(b,"/push",**datos).status_code == 409
    assert not enviar(a,"/push",**dict(datos,accion="estado",auth="A"*22)).json["activo"]
    assert enviar(a,"/push",**dict(datos,auth="A"*22)).status_code == 409
    assert enviar(a,"/push",**datos).json["estado"] == "aceptado"
    assert enviar(a,"/push",**datos).status_code == 429
    assert llamadas == [(1,"prueba","¡Tus notificaciones están funcionando correctamente!")]
    assert datos["endpoint"] not in caplog.text and datos["auth"] not in caplog.text


@pytest.mark.parametrize("codigo,estado", [(403,"proveedor"),(410,"desactivado"),(0,"proxy")])
def test_respuesta_segura(beta,configurado,monkeypatch,codigo,estado,caplog):
    c = cuenta(beta)
    enviar(c,"/push",**configurado)
    def transporte(self,url,**kwargs):
        assert kwargs["headers"]["authorization"].startswith("vapid ")
        assert kwargs["data"] and b"notificaciones" not in kwargs["data"]
        if not codigo:
            raise requests.exceptions.ProxyError(url)
        r = requests.Response()
        r.status_code = codigo
        r._content = url.encode()
        return r
    monkeypatch.setattr(push.Transporte,"post",transporte)
    r = enviar(c,"/push",**dict(configurado,accion="prueba"))
    assert r.json == {"estado":estado}
    assert configurado["endpoint"] not in r.text+caplog.text
    with beta.app_context():
        assert conexion().execute("SELECT count(*) FROM dispositivos").fetchone()[0] == int(codigo!=410)
