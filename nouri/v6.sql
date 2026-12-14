ALTER TABLE pedidos ADD COLUMN inicio_utc INTEGER;
ALTER TABLE pedidos ADD COLUMN duracion INTEGER CHECK(duracion IN(60,2100));
CREATE TABLE historial_pedido (
 pedido_id INTEGER REFERENCES pedidos,
 paso INTEGER CHECK(paso BETWEEN 0 AND 4),
 instante INTEGER NOT NULL,
 PRIMARY KEY(pedido_id,paso)
) STRICT;
-- No inventar tiempos para transiciones anteriores. Guardar sólo el dato conocido.
INSERT INTO historial_pedido
SELECT id,0,unixepoch(fecha,'+4 hours') FROM pedidos WHERE unixepoch(fecha,'+4 hours') IS NOT NULL;
INSERT INTO historial_pedido
SELECT id,4,unixepoch(recibido_en,'+4 hours') FROM pedidos
WHERE estado='recibido' AND unixepoch(recibido_en,'+4 hours') IS NOT NULL;
CREATE INDEX entregas_abiertas ON pedidos(usuario_id,etapa) WHERE etapa<3;
