# Copyright 2026 Tamborconpatas (Creador Original)
# Este archivo forma parte del proyecto "Transcriptor de clases (ClaseAIdia)".
# Este software se rige por la Licencia Apache v2.0 sujeta a las condiciones de la "Commons Clause" v1.0.
# Uso comercial restringido para terceros por la Commons Clause v1.0; el titular conserva todos sus derechos.
# Términos completos en el archivo LICENSE de la raíz.

"""El propio servidor entrega la interfaz (sin nginx ni Vite): el `.exe` portable no tiene nada más.

La interfaz llama a `/api/...` y las rutas del backend no llevan ese prefijo (en desarrollo Vite lo quita; con Docker, nginx).
Acá lo quita este middleware, que tiene que ser el más externo para que los límites por ruta (intentos de login, tamaño de
las subidas) vean la ruta ya sin `/api`.
"""
from pathlib import Path

from starlette.staticfiles import StaticFiles

PREFIJO = "/api"


class QuitarPrefijoApi:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] in ("http", "websocket"):
            ruta = scope["path"]
            if ruta == PREFIJO or ruta.startswith(PREFIJO + "/"):
                scope = {**scope, "path": ruta[len(PREFIJO):] or "/"}
                crudo = scope.get("raw_path")
                if crudo and crudo.startswith(PREFIJO.encode()):
                    scope["raw_path"] = crudo[len(PREFIJO):] or b"/"
        await self.app(scope, receive, send)


class ArchivosDeLaInterfaz(StaticFiles):
    """Lo compilado lleva hash en el nombre (`assets/`): se puede guardar para siempre. El resto (`index.html`) se revisa cada vez,
    para que una actualización del servidor llegue sin que nadie tenga que vaciar el caché."""

    async def get_response(self, path, scope):
        respuesta = await super().get_response(path, scope)
        compilado = path.replace("\\", "/").startswith("assets/")  # en Windows Starlette entrega la ruta con «\»
        respuesta.headers["Cache-Control"] = "public, max-age=31536000, immutable" if compilado else "no-cache"
        return respuesta


def servir_interfaz(app, carpeta: Path) -> None:
    """Monta la interfaz compilada en `/` y deja la API también detrás de `/api`. Llamar al final de `crear_app`: ni las rutas de la API
    ni sus middlewares quedan por delante de esto."""
    app.mount("/", ArchivosDeLaInterfaz(directory=carpeta, html=True), name="interfaz")
    app.add_middleware(QuitarPrefijoApi)
