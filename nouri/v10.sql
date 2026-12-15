CREATE TABLE dispositivos (
 id INTEGER PRIMARY KEY AUTOINCREMENT, usuario_id INTEGER NOT NULL REFERENCES usuarios,
 endpoint TEXT NOT NULL UNIQUE, clave TEXT NOT NULL, auth TEXT NOT NULL,
 creado INTEGER NOT NULL
) STRICT;
CREATE INDEX por_usuario_push ON dispositivos(usuario_id);
CREATE TABLE preferencias_push (
 usuario_id INTEGER PRIMARY KEY REFERENCES usuarios, pedidos INTEGER NOT NULL,
 despensa INTEGER NOT NULL, planificacion INTEGER NOT NULL, suscripcion INTEGER NOT NULL
) STRICT;
CREATE TABLE cola_push (
 aviso INTEGER NOT NULL REFERENCES avisos, dispositivo INTEGER NOT NULL REFERENCES dispositivos ON DELETE CASCADE,
 intentos INTEGER NOT NULL DEFAULT 0, proximo INTEGER NOT NULL, estado TEXT NOT NULL DEFAULT 'pendiente',
 PRIMARY KEY(aviso,dispositivo)
) STRICT;
CREATE INDEX cola_pendiente ON cola_push(estado,proximo);
CREATE TRIGGER encolar AFTER INSERT ON avisos WHEN NEW.mensaje<>'Despensa actualizada' BEGIN
 INSERT OR IGNORE INTO cola_push(aviso,dispositivo,proximo)
 SELECT NEW.id,id,NEW.instante FROM dispositivos WHERE usuario_id=NEW.usuario_id;
END;
CREATE TRIGGER desvincular AFTER UPDATE OF activo,version ON usuarios
WHEN NEW.activo=0 OR NEW.version<>OLD.version BEGIN
 DELETE FROM dispositivos WHERE usuario_id=NEW.id;
END;
CREATE TABLE solicitudes_datos (
 usuario_id INTEGER NOT NULL REFERENCES usuarios, tipo TEXT NOT NULL, instante INTEGER NOT NULL,
 PRIMARY KEY(usuario_id,tipo)
) STRICT;
CREATE TABLE limites_push (usuario_id INTEGER PRIMARY KEY REFERENCES usuarios, desde INTEGER NOT NULL, veces INTEGER NOT NULL) STRICT;
CREATE TABLE reloj_push (id INTEGER PRIMARY KEY, ultimo INTEGER NOT NULL) STRICT;
INSERT INTO reloj_push VALUES(1,0);
CREATE TRIGGER alta_prueba AFTER INSERT ON periodos WHEN NEW.tipo='Prueba' BEGIN
 INSERT OR IGNORE INTO avisos(usuario_id,evento,mensaje,instante)
 VALUES(NEW.usuario_id,'plan-prueba','Bienvenido a Nouri. Disfruta de siete días de acceso completo totalmente gratis.',NEW.inicio);
END;
INSERT INTO periodos(usuario_id,tipo,inicio,fin)
 SELECT id,'Prueba',CAST(strftime('%s','now') AS INTEGER),CAST(strftime('%s','now') AS INTEGER)+604800
 FROM usuarios u WHERE correo IS NOT NULL AND NOT EXISTS
 (SELECT 1 FROM periodos p WHERE p.usuario_id=u.id AND p.tipo='Prueba');
