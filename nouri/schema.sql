CREATE TABLE IF NOT EXISTS productos (
    id INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL UNIQUE,
    categoria TEXT NOT NULL,
    unidad_base TEXT NOT NULL CHECK(unidad_base IN ('g','ml','unidad')),
    referencia INTEGER NOT NULL CHECK(referencia > 0),
    precio_centavos INTEGER NOT NULL CHECK(precio_centavos >= 0),
    foto INTEGER NOT NULL
) STRICT;

CREATE TABLE IF NOT EXISTS despensa (
    producto_id INTEGER PRIMARY KEY REFERENCES productos,
    cantidad INTEGER NOT NULL CHECK(cantidad BETWEEN 0 AND 999999999)
) STRICT;

CREATE TABLE IF NOT EXISTS recetas (
    id INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL UNIQUE,
    preparacion TEXT NOT NULL,
    foto INTEGER
) STRICT;

CREATE TABLE IF NOT EXISTS ingredientes (
    receta_id INTEGER REFERENCES recetas,
    producto_id INTEGER REFERENCES productos,
    cantidad INTEGER NOT NULL CHECK(cantidad > 0),
    PRIMARY KEY (receta_id, producto_id)
) STRICT;

CREATE TABLE IF NOT EXISTS planes (
    id INTEGER PRIMARY KEY,
    inicio TEXT NOT NULL,
    duracion INTEGER NOT NULL CHECK(duracion IN (7,30)),
    activo INTEGER NOT NULL CHECK(activo IN (0,1))
) STRICT;
CREATE UNIQUE INDEX IF NOT EXISTS plan_actual ON planes(activo) WHERE activo=1;

CREATE TABLE IF NOT EXISTS dias_plan (
    plan_id INTEGER REFERENCES planes,
    fecha TEXT NOT NULL,
    receta_id INTEGER NOT NULL REFERENCES recetas,
    PRIMARY KEY (plan_id, fecha)
) STRICT;

CREATE TABLE IF NOT EXISTS carrito (
    producto_id INTEGER PRIMARY KEY REFERENCES productos,
    cantidad INTEGER NOT NULL CHECK(cantidad > 0)
) STRICT;

CREATE TABLE IF NOT EXISTS pedidos (
    id INTEGER PRIMARY KEY,
    fecha TEXT NOT NULL,
    direccion TEXT NOT NULL CHECK(length(trim(direccion)) > 0),
    estado TEXT NOT NULL CHECK(estado IN ('en_camino','recibido')),
    envio_centavos INTEGER NOT NULL DEFAULT 1000 CHECK(envio_centavos >= 0),
    total_centavos INTEGER NOT NULL CHECK(total_centavos >= 0),
    recibido_en TEXT
) STRICT;

CREATE TABLE IF NOT EXISTS lineas_pedido (
    pedido_id INTEGER REFERENCES pedidos,
    producto_id INTEGER REFERENCES productos,
    nombre TEXT NOT NULL,
    unidad TEXT NOT NULL CHECK(unidad IN ('g','ml','unidad')),
    cantidad INTEGER NOT NULL CHECK(cantidad > 0),
    referencia INTEGER NOT NULL CHECK(referencia > 0),
    precio_centavos INTEGER NOT NULL CHECK(precio_centavos >= 0),
    subtotal_centavos INTEGER NOT NULL CHECK(subtotal_centavos >= 0),
    PRIMARY KEY (pedido_id, producto_id)
) STRICT;
