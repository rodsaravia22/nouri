ALTER TABLE carrito RENAME TO carrito_v3;
CREATE TABLE carrito (
    ficha_id INTEGER PRIMARY KEY REFERENCES fichas,
    cantidad INTEGER NOT NULL CHECK(cantidad BETWEEN 1 AND 999999999)
) STRICT;
-- El carrito anterior expresaba cantidades en unidades base.
INSERT INTO carrito
SELECT f.id,(a.cantidad+f.contenido-1)/f.contenido
FROM carrito_v3 a LEFT JOIN fichas f ON f.id=coalesce(a.ficha_id,
    (SELECT min(id) FROM fichas WHERE producto_id=a.producto_id));

ALTER TABLE pedidos ADD COLUMN destinatario TEXT NOT NULL DEFAULT '';
ALTER TABLE pedidos ADD COLUMN ciudad TEXT NOT NULL DEFAULT '';
ALTER TABLE pedidos ADD COLUMN referencia TEXT NOT NULL DEFAULT '';
ALTER TABLE pedidos ADD COLUMN pago TEXT NOT NULL DEFAULT '';
ALTER TABLE pedidos ADD COLUMN etapa INTEGER NOT NULL DEFAULT 2 CHECK(etapa BETWEEN 0 AND 3);
UPDATE pedidos SET etapa=3 WHERE estado='recibido';
ALTER TABLE lineas_pedido RENAME TO lineas_v3;
CREATE TABLE lineas_pedido (
    pedido_id INTEGER REFERENCES pedidos,
    ficha_id INTEGER REFERENCES fichas,
    nombre TEXT NOT NULL,
    unidad TEXT NOT NULL,
    cantidad INTEGER NOT NULL CHECK(cantidad>0),
    referencia INTEGER NOT NULL CHECK(referencia>0),
    precio_centavos INTEGER NOT NULL CHECK(precio_centavos>=0),
    subtotal_centavos INTEGER NOT NULL CHECK(subtotal_centavos>=0),
    PRIMARY KEY(pedido_id,ficha_id)
) STRICT;
INSERT INTO lineas_pedido
SELECT pedido_id,coalesce(ficha_id,(SELECT min(id) FROM fichas WHERE producto_id=l.producto_id)),
       nombre,unidad,(cantidad+referencia-1)/referencia,referencia,precio_centavos,subtotal_centavos
FROM lineas_v3 l;
PRAGMA user_version=4;
