CREATE TABLE auditoria (
 id INTEGER PRIMARY KEY, autor INTEGER NOT NULL REFERENCES usuarios,
 accion TEXT NOT NULL, destino TEXT NOT NULL, instante TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
) STRICT;
CREATE TRIGGER actualizar_busqueda AFTER UPDATE OF clave ON fichas BEGIN
 DELETE FROM busqueda WHERE rowid=old.id;
 INSERT INTO busqueda(rowid,texto) VALUES(new.id,new.clave);
END;
