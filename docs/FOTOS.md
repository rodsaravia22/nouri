# Imágenes del catálogo y del recetario

[Registro por ficha](fotos.csv) generado con `python -m tools.auditar --registro > docs/fotos.csv` desde la raíz, en una consola con redirección UTF-8. La auditoría inicializa SQLite en un directorio temporal. Cada fila identifica tipo, ID, nombre, ruta dentro de nouri/static, procedencia, condiciones, bytes y SHA-256. Los identificadores de receta y ficha pertenecen a series independientes.

Las 686 fotografías de productos y 200 de recetas tienen 886 huellas SHA-256 distintas. La [validación](../VALIDATION.md) compara el registro sin sobrescribirlo.

## Procedencia y permisos

- 743 archivos asignados en fotos/ son ilustraciones fotorrealistas generadas con OpenAI ImageGen para Nouri. Su uso está sujeto a las condiciones de la cuenta de generación. No se incorporaron bancos de fotos externos ni se declara una licencia Creative Commons.
- 143 asignaciones conservan imágenes de IA del proyecto anterior según README. No consta una licencia individual externa para esos archivos. Conservar esta procedencia al distribuir el proyecto.
- Las marcas pertenecen a sus titulares. Los envases ilustran los productos y pueden diferir de los reales. Ningún fabricante certificó las imágenes. Verificar permisos de marca y materiales heredados antes de explotación comercial.

## Revisión y preparación

Se cotejaron visualmente las láminas con los nombres del catálogo y de los platos. Entre las correcciones están el locoto, la tucumana, la bebida de castaña y el tojorí. Los datos de la ficha prevalecen sobre el texto ilustrativo del envase. El control automático detecta rutas vacías y contenido idéntico, pero no puede validar ingredientes ocultos, marcas o porciones.

Para preparar otra lámina ordenada por filas, usar Sharp solo en desarrollo. Ejemplo con dos celdas y códigos explícitos, `node tools/fotos.cjs lamina.png producto 632 632,638 2 1`. Un cero omite la celda. La herramienta rechaza sobrescrituras. Revisar el recorte, ejecutar la auditoría y regenerar el registro tras cualquier cambio. Nouri sirve los WebP locales sin consultar APIs de imágenes.
