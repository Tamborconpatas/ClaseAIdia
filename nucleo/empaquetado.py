# Copyright 2026 Tamborconpatas (Creador Original)
# Este archivo forma parte del proyecto "Transcriptor de clases (ClaseAIdia)".
# Este software se rige por la Licencia Apache v2.0 sujeta a las condiciones de la "Commons Clause" v1.0.
# Uso comercial restringido para terceros por la Commons Clause v1.0; el titular conserva todos sus derechos.
# Términos completos en el archivo LICENSE de la raíz.

"""Dónde está cada cosa, tanto con el código fuente como empaquetado en un `.exe` (PyInstaller, carpeta portable).

- **Datos** (base, `.env`, `logs\\`, `certs\\`, respaldos, copia de seguridad del año): junto al `.exe`, nunca dentro del
  paquete, que se reemplaza al actualizar. Con el código fuente, la raíz del proyecto.
- **Recursos** (migraciones de la base y la interfaz ya compilada): dentro del paquete (`_internal`).
"""
import os
import sys
from pathlib import Path

EMPAQUETADO = bool(getattr(sys, "frozen", False))


def carpeta_de_datos() -> Path:
    return Path(sys.executable).resolve().parent if EMPAQUETADO else Path(__file__).resolve().parent.parent


def carpeta_de_recursos() -> Path:
    return Path(getattr(sys, "_MEIPASS", carpeta_de_datos()))


def carpeta_web() -> Path | None:
    """La interfaz compilada (`npm run build`), si existe: la de `CARPETA_WEB` (si se pide otra), la empaquetada en `web\\` o, con el
    código fuente, `frontend/dist`."""
    pedida = os.environ.get("CARPETA_WEB", "").strip()
    for carpeta in ([Path(pedida)] if pedida else []) + [carpeta_de_recursos() / "web", carpeta_de_datos() / "frontend" / "dist"]:
        if (carpeta / "index.html").is_file():
            return carpeta
    return None


def comando_del_trabajador() -> list[str]:
    """Cómo se lanza el proceso que procesa una clase. El `.exe` es el mismo programa del servidor y se lo pide con `trabajador`."""
    return [sys.executable, "trabajador"] if EMPAQUETADO else [sys.executable, "-m", "servicios.trabajador"]


def modelo_whisper(nombre: str) -> str:
    """Lo que se le pasa a faster-whisper: la carpeta `modelos/whisper-<nombre>` junto al programa si viaja con él (así transcribir no
    depende de internet ni de la caché de un usuario), o el nombre del modelo, que faster-whisper baja la primera vez."""
    local = carpeta_de_datos() / "modelos" / f"whisper-{nombre}"
    return str(local) if (local / "model.bin").is_file() else nombre
