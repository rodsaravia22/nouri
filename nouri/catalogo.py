from .db import conexion


def productos():
    return conexion().execute("""
        SELECT p.*, d.cantidad FROM productos p
        LEFT JOIN despensa d ON d.producto_id = p.id ORDER BY p.nombre
    """).fetchall()


def producto(identificador):
    return conexion().execute("SELECT * FROM productos WHERE id=?", (identificador,)).fetchone()


def saldos():
    return dict(conexion().execute("SELECT producto_id, cantidad FROM despensa"))


def sumar(db, producto_id, cantidad):
    """El llamador confirma o revierte la operación completa, incluido un futuro pedido."""
    if type(cantidad) is not int or not 0 < cantidad <= 999999999:
        raise ValueError("Cantidad fuera de rango")
    db.execute("""
        INSERT INTO despensa VALUES (?, ?)
        ON CONFLICT(producto_id) DO UPDATE SET cantidad=cantidad+excluded.cantidad
    """, (producto_id, cantidad))
    return db.execute("SELECT cantidad FROM despensa WHERE producto_id=?", (producto_id,)).fetchone()[0]
