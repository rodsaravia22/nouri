CREATE TABLE usuarios (
    id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, correo TEXT UNIQUE,
    hash TEXT, rol TEXT NOT NULL DEFAULT 'usuario' CHECK(rol IN ('usuario','admin')),
    activo INTEGER NOT NULL DEFAULT 1 CHECK(activo IN (0,1)),
    version INTEGER NOT NULL DEFAULT 1, creado TEXT DEFAULT CURRENT_TIMESTAMP,
    actualizado TEXT DEFAULT CURRENT_TIMESTAMP
) STRICT;
-- Sólo una orden local puede vincular el hogar anterior.
INSERT INTO usuarios(id,nombre,activo) VALUES(1,'Hogar anterior',0);
CREATE TABLE intentos (clave TEXT PRIMARY KEY, desde INTEGER NOT NULL, cantidad INTEGER NOT NULL) STRICT;
CREATE TABLE direcciones (
    id INTEGER PRIMARY KEY, usuario_id INTEGER NOT NULL REFERENCES usuarios,
    alias TEXT NOT NULL, destinatario TEXT NOT NULL, ciudad TEXT NOT NULL,
    direccion TEXT NOT NULL, referencia TEXT NOT NULL, principal INTEGER NOT NULL CHECK(principal IN(0,1))
) STRICT;
CREATE UNIQUE INDEX principal ON direcciones(usuario_id) WHERE principal=1;
ALTER TABLE lotes ADD COLUMN usuario_id INTEGER NOT NULL DEFAULT 1 REFERENCES usuarios;
CREATE INDEX mis_lotes ON lotes(usuario_id,ficha_id);
DROP VIEW despensa;
CREATE VIEW despensa AS SELECT l.usuario_id, f.producto_id, sum(l.total) cantidad
 FROM lotes l JOIN fichas f ON f.id=l.ficha_id GROUP BY l.usuario_id,f.producto_id;
ALTER TABLE planes ADD COLUMN usuario_id INTEGER NOT NULL DEFAULT 1 REFERENCES usuarios;
DROP INDEX plan_actual;
CREATE UNIQUE INDEX plan_actual ON planes(usuario_id) WHERE activo=1;
CREATE INDEX mis_planes ON planes(usuario_id,inicio,duracion);
ALTER TABLE pedidos ADD COLUMN usuario_id INTEGER NOT NULL DEFAULT 1 REFERENCES usuarios;
CREATE INDEX mis_pedidos ON pedidos(usuario_id,id);
ALTER TABLE carrito RENAME TO carrito_v4;
CREATE TABLE carrito (
    usuario_id INTEGER NOT NULL REFERENCES usuarios,
    ficha_id INTEGER NOT NULL REFERENCES fichas,
    cantidad INTEGER NOT NULL CHECK(cantidad BETWEEN 1 AND 999999999),
    PRIMARY KEY(usuario_id,ficha_id)
) STRICT;
INSERT INTO carrito SELECT 1,ficha_id,cantidad FROM carrito_v4;
