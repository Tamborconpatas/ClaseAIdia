# Copyright 2026 Tamborconpatas (Creador Original)
# Este archivo forma parte del proyecto "Transcriptor de clases (ClaseAIdia)".
# Este software se rige por la Licencia Apache v2.0 sujeta a las condiciones de la "Commons Clause" v1.0.
# Uso comercial restringido para terceros por la Commons Clause v1.0; el titular conserva todos sus derechos.
# Términos completos en el archivo LICENSE de la raíz.

"""La interfaz (React ya compilada en `frontend/dist`) servida por el mismo servidor que la API, en un solo puerto y un solo proceso.

Así el colegio no necesita Node, nginx ni Docker: basta con el servidor. El navegador llama a `/api/...` y el servidor, igual que el proxy de desarrollo
y el nginx del despliegue con Docker, le quita ese prefijo antes de enrutar (por eso va por fuera de los demás límites, que miran la ruta). Todo lo que no
es de la API sale de la carpeta compilada; una ruta que no existe responde 404 en JSON y nunca se sale de la carpeta.
"""
from pathlib import Path

from starlette.staticfiles import StaticFiles
from starlette.types import ASGIApp, Receive, Scope, Send

PREFIJO = "/api"


class QuitarPrefijoApi:
    """ASGI puro: `/api/cursos` pasa a ser `/cursos`. `/api` a secas y rutas como `/apifoo` no se tocan."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in ("http", "websocket") and scope["path"].startswith(PREFIJO + "/"):
            scope = {**scope, "path": scope["path"][len(PREFIJO):]}
            if scope.get("raw_path", b"").startswith(PREFIJO.encode() + b"/"):
                scope["raw_path"] = scope["raw_path"][len(PREFIJO):]
        await self.app(scope, receive, send)


class _Sitio(StaticFiles):
    """Lo compilado por Vite lleva el hash en el nombre (`assets/`): se guarda un año. La página de entrada nunca, para que una actualización se vea al abrir."""

    def file_response(self, full_path, stat_result, scope, status_code=200):
        r = super().file_response(full_path, stat_result, scope, status_code)
        r.headers["X-Content-Type-Options"] = "nosniff"
        r.headers["Cache-Control"] = "public, max-age=31536000, immutable" if scope["path"].startswith("/assets/") else "no-cache"
        return r


def montar(app, carpeta: Path) -> None:
    """Sirve `carpeta` en la raíz (al final, para que las rutas de la API tengan prioridad) y acepta el prefijo `/api`."""
    app.mount("/", _Sitio(directory=carpeta, html=True), name="sitio")
    app.add_middleware(QuitarPrefijoApi)  # lo último que se agrega es lo más externo: ve la ruta antes que los límites
