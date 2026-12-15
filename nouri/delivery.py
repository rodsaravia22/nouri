from datetime import datetime, timedelta, timezone
import time
from .db import conexion

ETAPAS = ("Pedido confirmado", "En preparación", "En camino", "Entregado", "Recepción confirmada")
BOLIVIA = timezone(timedelta(hours=-4))


def reloj():
    return int(time.time())


def hora(segundos):
    return datetime.fromtimestamp(segundos, BOLIVIA).strftime("%d/%m · %H:%M:%S")


def programar(db, pid, demo):
    inicio = reloj()
    db.execute("UPDATE pedidos SET inicio_utc=?,duracion=? WHERE id=? AND usuario_id=titular()",
               (inicio, 60 if demo else 2100, pid))
    db.execute("INSERT INTO historial_pedido VALUES(?,0,?)", (pid, inicio))


def actualizar(db, admin=False):
    """Materializar únicamente los hitos vencidos, conservando la hora programada."""
    alcance = "" if admin else " AND usuario_id=titular()"
    pendientes = db.execute("""SELECT id,etapa,inicio_utc,duracion FROM pedidos
        WHERE cancelado IS NULL AND etapa<3 AND inicio_utc IS NOT NULL""" + alcance).fetchall()
    ahora = reloj()
    for p in pendientes:
        tiempos = (0,10,35,60) if p["duracion"] == 60 else (0,300,1200,2100)
        for paso in range(p["etapa"]+1,4):
            instante = p["inicio_utc"]+tiempos[paso]
            if instante > ahora:
                break
            db.execute("INSERT OR IGNORE INTO historial_pedido VALUES(?,?,?)", (p["id"],paso,instante))
            db.execute("UPDATE pedidos SET etapa=? WHERE id=? AND etapa<?", (paso,p["id"],paso))


def sincronizar(admin=False):
    db = conexion()
    with db:
        db.execute("BEGIN IMMEDIATE")
        actualizar(db,admin)


def historial(pid):
    return [(ETAPAS[r["paso"]],hora(r["instante"])) for r in conexion().execute(
        "SELECT * FROM historial_pedido WHERE pedido_id=? ORDER BY paso", (pid,))]
