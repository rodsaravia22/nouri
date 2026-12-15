CREATE TABLE periodos (
 id INTEGER PRIMARY KEY, usuario_id INTEGER NOT NULL REFERENCES usuarios,
 tipo TEXT NOT NULL CHECK(tipo IN ('Prueba','Plus')), inicio INTEGER NOT NULL,
 fin INTEGER NOT NULL CHECK(fin>inicio), renovar INTEGER NOT NULL DEFAULT 0,
 UNIQUE(usuario_id,inicio)
) STRICT;
CREATE UNIQUE INDEX prueba_unica ON periodos(usuario_id) WHERE tipo='Prueba';
ALTER TABLE pedidos ADD COLUMN cancelado INTEGER;
CREATE TABLE avisos (
 id INTEGER PRIMARY KEY, usuario_id INTEGER NOT NULL REFERENCES usuarios,
 evento TEXT NOT NULL, mensaje TEXT NOT NULL, instante INTEGER NOT NULL,
 leido INTEGER NOT NULL DEFAULT 0, UNIQUE(usuario_id,evento)
) STRICT;
CREATE INDEX bandeja ON avisos(usuario_id,leido,id);
CREATE TRIGGER aviso_pedido AFTER INSERT ON historial_pedido BEGIN
 INSERT OR IGNORE INTO avisos(usuario_id,evento,mensaje,instante)
 SELECT usuario_id,'pedido-'||id||'-'||NEW.paso,'Pedido #'||id||' · '||
 CASE NEW.paso WHEN 0 THEN 'Confirmado' WHEN 1 THEN 'En preparación'
 WHEN 2 THEN 'En camino' WHEN 3 THEN 'Entregado' ELSE 'Recepción confirmada' END,NEW.instante
 FROM pedidos WHERE id=NEW.pedido_id;
END;
CREATE TRIGGER aviso_cancelado AFTER UPDATE OF cancelado ON pedidos WHEN NEW.cancelado IS NOT NULL BEGIN
 INSERT OR IGNORE INTO avisos(usuario_id,evento,mensaje,instante)
 VALUES(NEW.usuario_id,'cancelado-'||NEW.id,'Pedido #'||NEW.id||' · Cancelado',NEW.cancelado);
END;
