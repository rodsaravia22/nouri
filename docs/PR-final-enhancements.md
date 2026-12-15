# feat: Nouri Plus, cancelaciones, notificaciones y 200 recetas

Origen `feature/final-enhancements` → destino `develop`. Borrador para revisión humana.

- Migraciones v8 y v9 con respaldo y prueba de reversión. Mantiene tarifas históricas y datos de usuario.
- Nouri Plus simulado, beneficios por cuenta, envío de Bs 5 o Bs 15, cancelación antes de salida y bandeja privada.
- 200 recetas con estimación energética, caducidad opcional por lote, 886 asignaciones WebP y caché pública v3.
- SQLite 3.37.2, 103 pruebas aprobadas. Ver VALIDATION.md para capturas y limitaciones.

Revisar el reintento v7 → v8 → v9 en una copia, dos titulares, vencimiento de Plus, restricciones de cancelación y recepción única. Verificar el registro docs/fotos.csv, dispositivos físicos y espacio en PythonAnywhere. No desplegar antes de revisar DEPLOY.md.
