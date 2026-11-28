# Copyright 2026 Tamborconpatas (Creador Original)
# Este archivo forma parte del proyecto "Transcriptor de clases (ClaseAIdia)".
# Este software se rige por la Licencia Apache v2.0 sujeta a las condiciones de la "Commons Clause" v1.0.
# Uso comercial restringido para terceros por la Commons Clause v1.0; el titular conserva todos sus derechos.
# Términos completos en el archivo LICENSE de la raíz.

"""Genera `THIRD_PARTY_LICENSES.md`: las licencias de lo que usa la aplicación, tomadas de lo que está instalado (Python) y de `frontend/node_modules`
(solo lo que llega al navegador, sin las dependencias de desarrollo). Correrlo con el entorno del proyecto tras cambiar dependencias:

    python -m scripts.licencias_de_terceros
"""
import importlib.metadata as md
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
# La metadata de algunos paquetes viene vacía en la instalación local: se declara lo que publica el proyecto (verificar al subir de versión).
DECLARADAS = {"torch": "BSD-3-Clause (declarada por PyTorch; la metadata local viene vacía)"}
DECLARADAS_NPM = {"khroma": "MIT (según su archivo LICENSE; su package.json no lo declara)"}


# Lo que se da por permisivo se nombra; todo lo demás (propietaria, «SEE LICENSE IN…», CC-BY-SA, EUPL, SSPL, BUSL…) va a «revisar» para que no pase sin que alguien lo mire.
_PERMISIVA = re.compile(r"\b(MIT|BSD|APACHE|ISC|PSF|PYTHON|ZLIB|UNLICENSE|CC0|0BSD|HPND|BLUEOAK|PUBLIC DOMAIN|WTFPL|ARTISTIC)\b")


def _familia(licencia: str) -> str:
    u = licencia.upper()
    if "DESCONOCIDA" in u:
        return "revisar"
    elegible = bool(_PERMISIVA.search(u)) and " OR " in u  # doble licencia con una opción permisiva: se usa esa
    if "AGPL" in u or "AFFERO" in u:
        return "AGPL"
    if re.search(r"\bGPL|GNU GENERAL", u) and "LGPL" not in u and not elegible:
        return "GPL"
    if "LGPL" in u or "LESSER" in u:
        return "LGPL"
    if "MPL" in u or "MOZILLA" in u:
        return "MPL"
    return "permisiva" if _PERMISIVA.search(u) else "revisar"


def _licencia_python(d: md.Distribution) -> str:
    nombre = d.metadata["Name"]
    m = d.metadata
    lic = (m.get("License-Expression") or m.get("License") or "").strip().replace("\n", " ")
    clasif = [c.split("::")[-1].strip() for c in m.get_all("Classifier") or [] if c.startswith("License ::")]
    if len(lic) > 80 or not lic:
        lic = ""
    return DECLARADAS.get(nombre.lower()) or lic or "; ".join(clasif) or "DESCONOCIDA"


def python() -> tuple[list[tuple[str, str, str]], list[tuple[str, str, str]]]:
    """(directas, no permisivas de todo lo instalado)."""
    todos = {d.metadata["Name"].lower(): (d.metadata["Name"], d.version, _licencia_python(d)) for d in md.distributions()}
    nombres = []
    for archivo in ("requirements.txt", "requirements-deepfilter.txt"):
        nombres += re.findall(r"^([A-Za-z0-9_.-]+)==", (RAIZ / archivo).read_text(encoding="utf-8"), re.M)
    directas = [todos.get(n.lower(), (n, "—", "no instalada en este entorno (opcional)")) for n in nombres]
    return sorted(directas, key=lambda x: x[0].lower()), sorted((v for v in todos.values() if _familia(v[2]) != "permisiva"), key=lambda x: x[0].lower())


def npm() -> tuple[list[tuple[str, str, str]], list[tuple[str, str, str]]]:
    frontend = RAIZ / "frontend"
    ejecutable = shutil.which("npm")  # en Windows es npm.cmd: sin `which` el proceso no lo encuentra
    if not ejecutable:
        sys.exit("No se encontró npm: hace falta para leer las licencias de la interfaz.")
    r = subprocess.run([ejecutable, "ls", "--omit=dev", "--all", "--parseable"], cwd=frontend, capture_output=True, text=True)
    if r.returncode != 0 or not (frontend / "node_modules").is_dir():  # sin node_modules todo saldría «DESCONOCIDA» y se pisaría el archivo bueno
        sys.exit(f"`npm ls` falló (¿falta `npm install` en frontend/?): {r.stderr.strip()[:300]}")
    salida = r.stdout.splitlines()
    todos: dict[str, tuple[str, str, str]] = {}
    for ruta in salida:
        archivo = Path(ruta) / "package.json"
        if ruta.strip() and archivo.is_file():
            d = json.loads(archivo.read_text(encoding="utf-8"))
            lic = d.get("license") or d.get("licenses") or "DESCONOCIDA"
            if isinstance(lic, dict):
                lic = lic.get("type", "?")
            if isinstance(lic, list):
                lic = " OR ".join(x.get("type", "?") if isinstance(x, dict) else str(x) for x in lic)
            todos[d["name"]] = (d["name"], d.get("version", "?"), DECLARADAS_NPM.get(d["name"]) or str(lic))
    propia = json.loads((frontend / "package.json").read_text(encoding="utf-8"))
    directas = [todos.get(n, (n, "—", "DESCONOCIDA")) for n in propia["dependencies"]]
    no_permisivas = [v for n, v in todos.items() if n != "frontend" and _familia(v[2]) != "permisiva"]
    return sorted(directas, key=lambda x: x[0].lower()), sorted(set(no_permisivas), key=lambda x: x[0].lower())


FIJO = """# Licencias de terceros

Este programa (ClaseAIdia) se publica con la licencia Apache 2.0 sujeta a la Commons Clause v1.0 (ver `LICENSE` y `NOTICE`). Esa licencia es **solo de nuestro
código**: cada biblioteca, modelo y programa que usamos conserva la suya, y esta lista las reúne. **No es asesoría legal**; para un uso comercial o una
distribución, que un abogado la revise.

Las tablas de bibliotecas las genera `python -m scripts.licencias_de_terceros` (Python: lo instalado en el entorno; interfaz: solo lo que llega al navegador).
Las secciones de modelos y programas son a mano y se verificaron el 2026-11-28.

## Modelos de IA (los baja el colegio con Ollama; no viajan con el programa)

| Modelo | Uso | Licencia | Lo que exige o limita |
|---|---|---|---|
| `gemma4:e2b` (Google) | resúmenes por defecto sin GPU | Apache 2.0 | Nada especial (conservar el aviso de licencia) |
| `llama3.2:3b` y `llama3.2:1b` (Meta) | resúmenes con GPU o con poca memoria | Llama 3.2 Community License | Mostrar «Built with Llama» y respetar su política de uso aceptable; el umbral de 700 millones de usuarios mensuales no aplica a un colegio. La aplicación muestra el aviso en «Ajustes» |
| `qwen3-vl:4b-instruct` (Alibaba Cloud) | **opcional**: leer fotos de la pizarra (el modelo por defecto desde el 2026-11-28) | Apache 2.0 | Nada especial. Se eligió por medirlo con fotos reales (ver `QA.md`). Usar siempre la etiqueta `-instruct` (la de `qwen3-vl:4b` a secas razona y devuelve respuestas vacías) |
| `qwen2.5vl:3b` (Alibaba Cloud) | el anterior; solo si quien administra el servidor lo fija con `MODELO_VISION` | **Qwen Research License** (declarada por los autores en Hugging Face; el archivo que Ollama empaqueta dice Apache y no coincide) | **Solo investigación o evaluación; para un uso comercial hay que pedir licencia a Alibaba Cloud.** «Ajustes» lo avisa si se usa |
| Whisper `small` vía `faster-whisper-small` (Systran) | transcripción | MIT (tarjeta del modelo; el original de OpenAI figura como Apache 2.0 o MIT según el repositorio) | Permisiva |

## Programas externos (no viajan con el programa)

| Programa | Licencia | Nota |
|---|---|---|
| Ollama | MIT | Lo instala el colegio. No se volvió a verificar el 2026-11-28 |
| `ffmpeg` | LGPL o GPL según la compilación (las de Gyan.dev son GPL) | Se ejecuta como programa aparte, así que no afecta la licencia de nuestro código. **Si algún día se incluye dentro del paquete que se reparte, hay que cumplir su licencia** (aviso y oferta del código fuente), o dejar que el colegio lo instale |

## Cosas que hay que tener presentes al repartir el programa

- **PyAV (`av`) trae dentro `libx264` y `libx265`**, bibliotecas con licencia GPL (así las conocemos; no se reverificó en sus repositorios). Si cada colegio instala con `pip`, las baja él desde PyPI y no
  las repartimos nosotros. **Si armamos un paquete (por ejemplo con PyInstaller) que las incluya, hay que cumplir la GPL para esas partes** o armarlo de otra forma.
- **`mathml2omml` (LGPL-3.0 o posterior)** va dentro de la interfaz, en el trozo que arma el Word. Se puede usar; al repartir hay que incluir su licencia y su aviso y permitir que se reemplace
  (la interfaz se puede reconstruir desde este repositorio).
- **`soxr` (LGPL-2.1 o posterior)** lo usa `librosa` para cambiar la frecuencia del audio: misma lógica que el punto anterior si se reparte empaquetado.
- **Copyleft de archivo (MPL-2.0)**: `certifi`, `tqdm`, DOMPurify (se usa bajo Apache 2.0, que elige su doble licencia) y `lightningcss` (herramienta de compilación, no llega al navegador). Basta con no modificarlos y citarlos.
- **Copyleft de archivo (EPL-2.0)**: `elkjs`, que la interfaz trae por Mermaid (calcula la posición de los diagramas). Se puede usar; al repartir hay que incluir su licencia y, si alguien modifica sus archivos, esos cambios siguen bajo EPL-2.0. No afecta la licencia de nuestro código (no se reverificó en su repositorio). Lo detectó la clasificación estricta del generador.
- **Doble licencia**: `jszip` (MIT o GPL-3.0) se usa bajo MIT.
- **Tipografía**: Geist (OFL-1.1) se reparte con su licencia, que permite usarla y empaquetarla.
"""


def tabla(filas: list[tuple[str, str, str]]) -> str:
    return "| Paquete | Versión | Licencia |\n|---|---|---|\n" + "\n".join(f"| {n} | {v} | {l} |" for n, v, l in filas) + "\n"


def generar() -> str:
    py_dir, py_raras = python()
    js_dir, js_raras = npm()
    return (
        FIJO
        + "\n## Bibliotecas de Python (las que pide `requirements.txt`)\n\n" + tabla(py_dir)
        + "\nDe todo lo instalado en el entorno (incluidas las dependencias de estas), lo que **no** es permisivo:\n\n" + tabla(py_raras)
        + "\n## Bibliotecas de la interfaz (producción, directas)\n\n" + tabla(js_dir)
        + "\nDe todo lo que llega al navegador (con subdependencias), lo que **no** es permisivo:\n\n" + tabla(js_raras)
    )


if __name__ == "__main__":
    (RAIZ / "THIRD_PARTY_LICENSES.md").write_text(generar(), encoding="utf-8")
    print("THIRD_PARTY_LICENSES.md al día")
