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
SELECT id,0,CAST(strftime('%s',fecha,'+4 hours') AS INTEGER) FROM pedidos WHERE CAST(strftime('%s',fecha,'+4 hours') AS INTEGER) IS NOT NULL;
INSERT INTO historial_pedido
SELECT id,4,CAST(strftime('%s',recibido_en,'+4 hours') AS INTEGER) FROM pedidos
WHERE estado='recibido' AND CAST(strftime('%s',recibido_en,'+4 hours') AS INTEGER) IS NOT NULL;
CREATE INDEX entregas_abiertas ON pedidos(usuario_id,etapa) WHERE etapa<3;
