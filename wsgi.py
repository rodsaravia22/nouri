"""Punto de entrada de producción para un servidor WSGI con TLS en el frontal."""
import os
import sqlite3
from pathlib import Path

from nouri import create_app


def produccion():
    ruta = Path(os.environ.get("NOURI_DATABASE", ""))
    host = os.environ.get("NOURI_HOST", "").strip()
    if not ruta.is_absolute() or not ruta.parent.is_dir():
        raise RuntimeError("NOURI_DATABASE requiere una ruta absoluta en un directorio persistente existente")
    if ruta.resolve().is_relative_to(Path(__file__).resolve().parent / "nouri" / "static"):
        raise RuntimeError("La base no puede estar en archivos públicos")
    if not host or any(c in host for c in "/:, *") or host.startswith("."):
        raise RuntimeError("Define NOURI_HOST con el dominio exacto")
    if len(os.environ.get("NOURI_SECRET", "").strip()) < 32 or os.getenv("NOURI_HTTPS") != "1":
        raise RuntimeError("Configura NOURI_SECRET y NOURI_HTTPS=1 antes de iniciar")
    if sqlite3.sqlite_version_info < (3, 37, 0):
        raise RuntimeError("Se requiere SQLite 3.37 o posterior para tablas STRICT")
    return create_app({"TRUSTED_HOSTS": [host], "DEMO": False, "DEBUG": False})


application = produccion()
