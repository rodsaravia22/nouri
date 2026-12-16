import sqlite3

import pytest

from nouri import create_app
from nouri.migraciones import migrar, verificar


def test_reanudar_v6(tmp_path):
    ruta = tmp_path / "beta.db"
    create_app({"DATABASE": ruta, "TESTING": True})
    # Partir del respaldo real que deja la migración al entrar en v6.
    anterior = next(tmp_path.glob("*antes-v6-*"))
    with sqlite3.connect(anterior) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.executemany("""INSERT INTO pedidos
            (fecha, recibido_en, estado, direccion, total_centavos)
            VALUES (?, ?, 'recibido', 'Prueba', 1000)""", [
                ("1969-12-31 19:59:59", "1969-12-31 20:00"),
                ("sin fecha", None),
                ("2024-02-29 20:00", "inválida"),
            ])
        db.commit()

        def interrumpir(accion, nombre, *_):
            if accion == sqlite3.SQLITE_CREATE_INDEX and nombre == "entregas_abiertas":
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        db.set_authorizer(interrumpir)
        with pytest.raises(sqlite3.DatabaseError, match="authorized"):
            migrar(db, anterior)
        db.set_authorizer(None)
        assert db.execute("PRAGMA user_version").fetchone() == (5,)
        assert db.execute("PRAGMA foreign_keys").fetchone() == (1,)
        assert not db.execute("SELECT 1 FROM sqlite_master WHERE name='historial_pedido'").fetchone()
        assert "inicio_utc" not in [r[1] for r in db.execute("PRAGMA table_info(pedidos)")]

    with sqlite3.connect(anterior) as db:
        migrar(db, anterior)
        migrar(db, anterior)
        verificar(db)
        assert db.execute("PRAGMA user_version").fetchone() == (10,)
        assert db.execute("SELECT count(*) FROM pedidos").fetchone() == (3,)
        assert db.execute("SELECT * FROM historial_pedido ORDER BY 1,2").fetchall() == [
            (1, 0, -1), (1, 4, 0), (3, 0, 1709251200)]
