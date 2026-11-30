# Copyright 2026 Tamborconpatas (Creador Original)
# Este archivo forma parte del proyecto "Transcriptor de clases (ClaseAIdia)".
# Este software se rige por la Licencia Apache v2.0 sujeta a las condiciones de la "Commons Clause" v1.0.
# Uso comercial restringido para terceros por la Commons Clause v1.0; el titular conserva todos sus derechos.
# Términos completos en el archivo LICENSE de la raíz.

"""Punto de entrada del programa portable (`ClaseAIdia.exe`, hecho con PyInstaller). Sin instalador ni administrador: el colegio
no escribe comandos ni edita archivos, así que acá se prepara todo solo.

    ClaseAIdia.exe                              el servidor (con la interfaz incluida)
    ClaseAIdia.exe trabajador clase <id>        lo lanza el propio servidor para procesar una clase en un proceso aparte
    ClaseAIdia.exe trabajador generacion <id>   ídem, solo para volver a generar el material

Para quien administra el servidor (el colegio no corre comandos; son lo que antes pedía Python):

    ClaseAIdia.exe restaurar-respaldo [archivo] [--si]   restaura la base desde un respaldo (con el servidor apagado)
    ClaseAIdia.exe certificado [direcciones...]          crea el certificado https propio (grabar con el celular por la red local)
    ClaseAIdia.exe restablecer-utp <RUT>                 cambia la contraseña de un UTP (último recurso)
    ClaseAIdia.exe prueba-de-humo [--audio clase.wav]    procesa una clase de mentira para comprobar la instalación

También sirve con el código fuente (`python lanzador.py`), útil para probar lo mismo que hace el `.exe`.
"""
import multiprocessing
import os
import sys
from pathlib import Path

from nucleo.consola import salida_segura
from nucleo.empaquetado import EMPAQUETADO, carpeta_de_datos, carpeta_de_recursos
from nucleo.version import VERSION

PUERTO_HTTP, PUERTO_HTTPS = 8000, 8443  # los mismos que usa scripts\windows\servidor.ps1


def preparar_entorno() -> None:
    """Trabaja desde la carpeta del programa (todas las rutas del proyecto son relativas a ella: base, .env, logs, certs, respaldos)
    y deja a la vista el ffmpeg que viene al lado, para que no dependa de que el equipo lo tenga instalado."""
    datos = carpeta_de_datos()
    os.chdir(datos)
    junto = [str(c) for c in (datos, datos / "ffmpeg") if (c / "ffmpeg.exe").is_file()]
    if junto:
        os.environ["PATH"] = os.pathsep.join([*junto, os.environ.get("PATH", "")])


def migrar_base() -> None:
    """Pone la base al día (crea la primera vez, aplica las migraciones nuevas tras actualizar el programa)."""
    from alembic import command
    from alembic.config import Config

    cfg = Config()
    cfg.set_main_option("script_location", str(carpeta_de_recursos() / "alembic"))
    cfg.set_main_option("sqlalchemy.url", os.environ.get("DATABASE_URL", "sqlite:///./escuela.db").replace("%", "%%"))
    command.upgrade(cfg, "head")


def servir() -> int:
    from nucleo.configuracion import asegurar_env, cargar_env

    if asegurar_env(Path(".env"), carpeta_de_recursos() / ".env.example"):
        print("Se preparó el archivo .env con una clave de sesión nueva.", flush=True)
    cargar_env()  # antes de importar la app: infraestructura/seguridad.py lee JWT_SECRET_KEY al importarse
    print("Poniendo la base de datos al día...", flush=True)
    migrar_base()

    import uvicorn

    import api  # noqa: E402  (después del .env)

    con_https = Path("certs/cert.pem").is_file() and Path("certs/key.pem").is_file()
    puerto = int(os.environ.get("PUERTO_SERVIDOR") or (PUERTO_HTTPS if con_https else PUERTO_HTTP))  # la variable es para pruebas
    esquema = "https" if con_https else "http"
    print(f"ClaseAIdia {VERSION} lista en {esquema}://localhost:{puerto}", flush=True)
    opciones = {"ssl_keyfile": "certs/key.pem", "ssl_certfile": "certs/cert.pem"} if con_https else {}
    uvicorn.run(api.app, host="0.0.0.0", port=puerto, access_log=False, **opciones)
    return 0


def herramienta(nombre: str, argumentos: list[str]) -> int:
    """Los comandos de administración: los mismos scripts de `scripts/`, para que el programa portable no dependa de tener Python."""
    from nucleo.configuracion import cargar_env

    cargar_env()  # la base (DATABASE_URL) y las carpetas se leen del .env junto al programa
    if nombre == "restaurar-respaldo":
        from scripts.restaurar_respaldo import main as restaurar

        return restaurar(argumentos)
    if nombre == "certificado":
        from scripts.generar_certificado import main as certificado

        return certificado(argumentos)
    if nombre == "restablecer-utp":
        from scripts.restablecer_utp import main as restablecer

        sys.argv = ["restablecer-utp", *argumentos]  # ese script lee sus argumentos de sys.argv
        return restablecer()
    from scripts.prueba_de_humo import main as humo

    if EMPAQUETADO and "--exe" not in argumentos:
        argumentos = [*argumentos, "--exe", sys.executable]  # probar este mismo programa, no un Python que no está
    return humo(argumentos)


HERRAMIENTAS = ("restaurar-respaldo", "certificado", "restablecer-utp", "prueba-de-humo")


def main(argv: list[str]) -> int:
    multiprocessing.freeze_support()  # en el .exe, una librería que lance procesos con `multiprocessing` no relanzaría el servidor
    salida_segura()  # con la salida redirigida a un archivo, Python usa cp1252 y un print con ✓ o emoji tumba el programa
    preparar_entorno()
    if argv[:1] == ["trabajador"]:
        from servicios.trabajador import main as trabajador

        return trabajador(argv[1:])
    if argv[:1] and argv[0] in HERRAMIENTAS:
        return herramienta(argv[0], argv[1:])
    if argv:
        print(__doc__)
        return 2
    return servir()  # el aviso de autoría lo da `api.py` al importarse


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
