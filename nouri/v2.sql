ALTER TABLE despensa RENAME TO respaldo_v1;
ALTER TABLE productos ADD COLUMN nombre_normalizado TEXT;
CREATE UNIQUE INDEX por_generico ON productos(nombre_normalizado);
CREATE TABLE fichas (
    id INTEGER PRIMARY KEY,
    sku TEXT NOT NULL UNIQUE,
    producto_id INTEGER NOT NULL REFERENCES productos,
    nombre TEXT NOT NULL,
    marca TEXT NOT NULL,
    subcategoria TEXT NOT NULL,
    formato TEXT NOT NULL,
    contenido INTEGER NOT NULL CHECK(contenido>0),
    precio_centavos INTEGER NOT NULL CHECK(precio_centavos>=0),
    fuente TEXT NOT NULL,
    fecha TEXT NOT NULL,
    tipo TEXT NOT NULL CHECK(tipo IN ('ingrediente','directo','bebida','alcohol')),
    disponible INTEGER NOT NULL DEFAULT 1 CHECK(disponible IN (0,1)),
    foto_local TEXT,
    clave TEXT NOT NULL,
    UNIQUE(producto_id,clave,formato,contenido)
) STRICT;
CREATE INDEX por_ingrediente ON fichas(producto_id);
CREATE INDEX por_nombre ON fichas(clave,id);
CREATE INDEX por_marca ON fichas(marca,clave);
CREATE INDEX por_sub ON fichas(subcategoria,clave);
CREATE INDEX por_categoria ON productos(categoria);
CREATE VIRTUAL TABLE busqueda USING fts5(texto, tokenize='unicode61 remove_diacritics 2', prefix='2 3');
CREATE TRIGGER indexar AFTER INSERT ON fichas BEGIN
    INSERT INTO busqueda(rowid,texto) VALUES(new.id,new.clave);
END;
CREATE TABLE lotes (
    id INTEGER PRIMARY KEY,
    ficha_id INTEGER NOT NULL REFERENCES fichas,
    formato TEXT NOT NULL,
    contenido INTEGER NOT NULL CHECK(contenido BETWEEN 1 AND 999999999),
    cantidad INTEGER NOT NULL CHECK(cantidad BETWEEN 0 AND 999999999),
    resto INTEGER NOT NULL CHECK(resto>=0 AND resto<contenido),
    total INTEGER GENERATED ALWAYS AS (cantidad*contenido+resto) STORED CHECK(total<=999999999)
) STRICT;
CREATE INDEX por_ficha ON lotes(ficha_id);
CREATE VIEW despensa AS
    SELECT f.producto_id, sum(l.total) cantidad FROM lotes l
    JOIN fichas f ON f.id=l.ficha_id GROUP BY f.producto_id;
CREATE TABLE recepciones (
    pedido_id INTEGER NOT NULL REFERENCES pedidos,
    ficha_id INTEGER NOT NULL REFERENCES fichas,
    PRIMARY KEY(pedido_id,ficha_id)
) STRICT;
ALTER TABLE lineas_pedido ADD COLUMN ficha_id INTEGER REFERENCES fichas;
ALTER TABLE carrito ADD COLUMN ficha_id INTEGER REFERENCES fichas;
CREATE VIEW comerciales AS
    SELECT f.*,p.nombre ingrediente,p.unidad_base,p.categoria,p.foto,
           f.tipo='alcohol' alcohol,f.tipo='ingrediente' apto
    FROM fichas f JOIN productos p ON p.id=f.producto_id;
