-- Precios ilustrativos en centavos por kg, litro o pieza. Foto indica la celda del mosaico.
INSERT INTO productos VALUES
(1,'Tomate','Frutas y verduras','g',1000,800,0),
(2,'Palta','Frutas y verduras','unidad',1,500,1),
(3,'Plátano','Frutas y verduras','unidad',1,100,2),
(4,'Espinaca','Frutas y verduras','g',1000,1400,3),
(5,'Pechuga de pollo','Carnes','g',1000,3000,4),
(6,'Carne de res','Carnes','g',1000,5200,5),
(7,'Leche','Lácteos','ml',1000,800,6),
(8,'Queso fresco','Lácteos','g',1000,3600,7),
(9,'Arroz','Cereales y granos','g',1000,2000,8),
(10,'Quinua','Cereales y granos','g',1000,2400,9),
(11,'Avena','Cereales y granos','g',1000,1800,10),
(12,'Huevos','Otros','unidad',1,120,11),
(13,'Papa','Frutas y verduras','g',1000,600,12),
(14,'Aceite','Abarrotes','ml',1000,1500,13),
(15,'Cebolla morada','Frutas y verduras','g',1000,750,14),
(16,'Zanahoria','Frutas y verduras','g',1000,650,15)
ON CONFLICT(id) DO NOTHING;

INSERT INTO recetas VALUES
(1,'Ensalada de quinua','1. Lava y cocina la quinua. 2. Enfría y mezcla con tomate y palta en cubos.',0),
(2,'Pollo con papas','1. Corta las papas y úntalas con aceite. 2. Hornea junto con el pollo hasta que esté completamente cocido.',1),
(3,'Palta con huevo','1. Cocina el huevo en sartén con aceite. 2. Sirve sobre palta en láminas.',2),
(4,'Arroz con huevo','1. Cocina el arroz. 2. Añade los huevos batidos y remueve hasta que cuajen.',NULL),
(5,'Arroz con verduras','1. Cocina el arroz. 2. Saltea la zanahoria y la cebolla en aceite y mezcla con el arroz.',NULL)
ON CONFLICT(id) DO NOTHING;

INSERT INTO ingredientes VALUES
(1,10,150),(1,1,100),(1,2,1),
(2,5,250),(2,13,200),(2,14,10),
(3,2,1),(3,12,1),(3,14,5),
(4,9,200),(4,12,2),
(5,9,200),(5,16,100),(5,15,50),(5,14,10)
ON CONFLICT(receta_id,producto_id) DO NOTHING;
