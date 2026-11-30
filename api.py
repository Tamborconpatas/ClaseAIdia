# Copyright 2026 Tamborconpatas (Creador Original)
# Este archivo forma parte del proyecto "Transcriptor de clases (ClaseAIdia)".
# Este software se rige por la Licencia Apache v2.0 sujeta a las condiciones de la "Commons Clause" v1.0.
# Uso comercial restringido para terceros por la Commons Clause v1.0; el titular conserva todos sus derechos.
# Términos completos en el archivo LICENSE de la raíz.

from nucleo.autoria import anunciar_autoria
from nucleo.consola import salida_segura

salida_segura()  # antes que cualquier otra cosa: con la salida redirigida un print con ✓ o emoji tumbaba el arranque
anunciar_autoria()

from nucleo.configuracion import cargar_env  # noqa: E402

# Antes de importar la app: infraestructura/seguridad.py lee JWT_SECRET_KEY al importarse.
cargar_env()

from pathlib import Path  # noqa: E402
import os  # noqa: E402

from interfaz.api.aplicacion import crear_app  # noqa: E402

# La interfaz compilada (`npm run build` en frontend/), si está: se sirve desde este mismo servidor, sin Node ni nginx. En desarrollo no existe y Vite la sirve.
_web = Path(os.environ.get("CARPETA_WEB", Path(__file__).parent / "frontend" / "dist"))

app = crear_app(vigilar=True, carpeta_web=_web if (_web / "index.html").is_file() else None)
