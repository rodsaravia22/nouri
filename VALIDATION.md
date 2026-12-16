# Validación de Nouri · 15 de diciembre de 2026

## Regresión de v1.0.0

**118 pruebas aprobadas, 0 fallidas en 147,27 s.** Ejecución completa en Windows sobre `6a6c59a` de [release/v1.0.0](https://github.com/rodsaravia22/nouri/pull/9). El código funcional corresponde a `5845a9b` de develop. Las correcciones posteriores son documentales.

| Control repetido | Resultado observado |
|---|---|
| Entorno virtual nuevo y aislado | Python 3.12.0 con SQLite 3.42.0. Instalación desde requirements.txt de Flask 3.1.2, pytest 8.4.2 y pywebpush 2.5.0. pip check sin conflictos. |
| Base temporal creada por la fábrica | user_version 10, integrity_check ok y foreign_key_check sin filas. |
| Fotografías ilustrativas | 686 productos y 200 recetas. Firma RIFF/WebP correcta, 886 hashes SHA-256 distintos y coincidencia de todas las columnas con [fotos.csv](docs/fotos.csv). |
| [PythonAnywhere](https://rodsaravia.pythonanywhere.com/) | La petición HTTPS pública finalizó con HTTP 200. No se inspeccionó la base remota ni el Worker privado. |

## Control documental

En la revisión previa al PR documental se revisaron los 14 Markdown versionados y se comprobaron los 62 enlaces locales, incluidas las anclas. La matriz conserva 23 tareas identificadas con responsable, dependencias y verificación. La diferencia respecto de develop se limita a documentación.

## Reproducción

Crear un entorno como indica el [README](README.md#ejecutar-en-windows). Desde la raíz, con la ruta del entorno correspondiente, ejecutar en PowerShell los siguientes controles sin sobrescribir el registro.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q --tb=short -o tmp_path_retention_policy=failed
@'
import csv, subprocess, sys
data = subprocess.check_output([sys.executable, "-m", "tools.auditar", "--registro"])
rows = list(csv.reader(data.decode("utf-8").splitlines()))
with open("docs/fotos.csv", encoding="utf-8-sig", newline="") as f:
    assert rows == list(csv.reader(f))
assert len(rows) == 887 and len({r[-1] for r in rows[1:]}) == 886
assert all(r[3] and r[-1] for r in rows[1:])
print("886 WebP OK")
'@ | .\.venv\Scripts\python.exe -
```

## Validación reportada por el usuario

El usuario confirmó que Nouri funciona en iPhone y laptop y que las notificaciones automáticas llegaron físicamente al iPhone sin ejecutar comandos manuales. Reportó ejecución de Cloudflare Workers cada minuto con HTTP 204. Ese código indica que terminó el ciclo, incluso con la cola vacía. La recepción en el teléfono es una observación independiente. No se repitió la prueba física en esta revisión ni se extrapola a Android. [Protocolo PWA](PWA.md) · [Operación](DEPLOY.md#cloudflare).

## Cobertura y trazabilidad

| Requisitos y tareas | Pruebas en [tests](tests/) | Verificación |
|---|---|---|
| RF01–02, RF10, P01–05 · A01–A11 | test_nouri, test_presentaciones | Inicio, catálogo, importación, lotes, conversiones, persistencia y reversión. |
| RF03–06 · J01–J04 | test_recetas | Coincidencias, tandas, ventanas de 7 y 30 días, faltantes y reapertura. |
| RF07–10 · M01–M05 | test_mercado | Transferencia repetida, precios, pedidos inexistentes, recepción concurrente y reversión. |
| RF11–RF32 · F401–452 | test_beta, test_sqlite | Aislamiento, permisos, perfil, historial, temporizadores, PWA y migración. |
| RF33–RF40, RNF18 | test_enhancements, test_caducidad, test_cierre, test_delivery_push | Tarifas, cancelación, energía, avisos, congelación y reactivación, arranque y transporte simulado. |

## Evidencias previas conservadas

La ejecución registrada en [6a6c59a](https://github.com/rodsaravia22/nouri/blob/6a6c59a/VALIDATION.md) obtuvo 118 aprobadas y 0 fallidas en 235,58 s con SQLite 3.37.2 precargado en Windows. La compatibilidad con esa versión se sustenta en esa ejecución. También constan la decodificación completa de los WebP con Sharp, pruebas con reloj controlado y un recorrido de Chrome desde el registro hasta la recepción. Las capturas ilustran recorridos anteriores y pueden mostrar otras tarifas.

- Se ejecutó en Node el [ejemplo del Worker](DEPLOY.md#cloudflare) con fetch simulado, sin conexiones externas. Pasaron nueve casos con secreto ausente y respuestas 204, 301, 302, 307, 308, 403, 429 y 500. Se verificó POST, destino HTTPS, autorización y redirección manual.
- Antes del cierre se revisaron por patrones los 78 commits y 1.266 objetos de archivo alcanzables desde las referencias Git locales. Las coincidencias revisadas correspondían a valores de prueba y un ejemplo de generación aleatoria. No se identificaron credenciales reales ni archivos SQLite privados. El análisis no certifica ausencia absoluta de secretos.

[Acceso](docs/beta/acceso-1440.jpg) · [Despensa](docs/beta/despensa-390.jpg) · [Plan](docs/mejoras/planes-390.jpg) · [Cancelación](docs/mejoras/cancelado-390.jpg) · [Avisos](docs/mejoras/avisos-390.jpg) · [Carga](docs/mejoras/splash390.jpg) · [Plus](docs/mejoras/plus390.jpg)

Las fotografías son ilustrativas. El cotejo binario no certifica la apariencia de los productos. Las estimaciones energéticas carecen de validación nutricional independiente. Los pagos y entregas son simulados con fines académicos.
