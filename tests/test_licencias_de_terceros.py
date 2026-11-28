# Copyright 2026 Tamborconpatas (Creador Original)
# Este archivo forma parte del proyecto "Transcriptor de clases (ClaseAIdia)".
# Este software se rige por la Licencia Apache v2.0 sujeta a las condiciones de la "Commons Clause" v1.0.
# Uso comercial restringido para terceros por la Commons Clause v1.0; el titular conserva todos sus derechos.
# Términos completos en el archivo LICENSE de la raíz.

"""`THIRD_PARTY_LICENSES.md` no se queda atrás: toda dependencia directa (Python y de la interfaz) aparece en él, y siguen estando los avisos que importan."""
import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TEXTO = (RAIZ / "THIRD_PARTY_LICENSES.md").read_text(encoding="utf-8").lower()


def _norm(nombre: str) -> str:
    return re.sub(r"[-_.]+", "-", nombre.lower())


def test_toda_dependencia_de_python_esta_en_la_lista_de_licencias():
    pedidas = []
    for archivo in ("requirements.txt", "requirements-deepfilter.txt"):
        pedidas += re.findall(r"^([A-Za-z0-9_.-]+)==", (RAIZ / archivo).read_text(encoding="utf-8"), re.M)
    texto = _norm(TEXTO)
    faltan = [n for n in pedidas if f"| {_norm(n)} |" not in texto]
    assert not faltan, f"Faltan en THIRD_PARTY_LICENSES.md: {faltan}. Correr `python -m scripts.licencias_de_terceros`."


def test_toda_dependencia_de_la_interfaz_esta_en_la_lista_de_licencias():
    pedidas = json.loads((RAIZ / "frontend" / "package.json").read_text(encoding="utf-8"))["dependencies"]
    faltan = [n for n in pedidas if f"| {n.lower()} |" not in TEXTO]
    assert not faltan, f"Faltan en THIRD_PARTY_LICENSES.md: {faltan}. Correr `python -m scripts.licencias_de_terceros`."


def test_siguen_los_avisos_que_importan_al_repartir_el_programa():
    for aviso in ("qwen research license", "built with llama", "libx264", "mathml2omml", "lgpl", "commons clause"):
        assert aviso in TEXTO, aviso


def test_la_clasificacion_no_da_por_permisiva_una_licencia_que_no_conoce():
    from scripts.licencias_de_terceros import _familia

    for lic in ("GNU Affero General Public License v3", "GPL-2.0-only OR GPL-3.0-only", "SEE LICENSE IN LICENSE.txt", "UNLICENSED", "CC-BY-SA-4.0", "EPL-2.0"):
        assert _familia(lic) != "permisiva", lic
    for lic in ("MIT", "BSD-3-Clause", "Apache Software License", "(MIT OR GPL-3.0-or-later)"):  # la doble licencia con una opción permisiva se usa por esa
        assert _familia(lic) == "permisiva", lic
