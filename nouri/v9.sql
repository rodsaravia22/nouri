ALTER TABLE lotes ADD COLUMN caducidad TEXT CHECK(caducidad IS NULL OR (length(caducidad)=10 AND date(caducidad,'+0 days') IS caducidad));
CREATE INDEX lotes_caducidad ON lotes(usuario_id,caducidad) WHERE caducidad IS NOT NULL;
