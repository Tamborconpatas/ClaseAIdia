# Copyright 2026 Tamborconpatas (Creador Original)
# Este archivo forma parte del proyecto "Transcriptor de clases (ClaseAIdia)".
# Este software se rige por la Licencia Apache v2.0 sujeta a las condiciones de la "Commons Clause" v1.0.
# Uso comercial restringido para terceros por la Commons Clause v1.0; el titular conserva todos sus derechos.
# Términos completos en el archivo LICENSE de la raíz.

"""Arma el programa portable de Windows (carpeta `dist\\ClaseAIdia\\`, sin instalador ni administrador).

    python -m scripts.construir_exe                            # compila la interfaz si falta, empaqueta y copia ffmpeg
    python -m scripts.construir_exe --ffmpeg C:\\ruta\\ffmpeg.exe  # si ffmpeg no está en el PATH
    python -m scripts.construir_exe --interfaz                 # recompila la interfaz aunque ya exista
    python -m scripts.construir_exe --zip                      # además deja el .zip (con la versión de nucleo/version.py) para el release de GitHub

Hace falta: PyInstaller (`pip install -r requirements-build.txt`), Node (solo para compilar la interfaz), un `ffmpeg.exe` y
internet (para bajar el modelo de Whisper). Los dos se copian junto al programa para que el colegio no tenga que instalar ni
bajar nada de eso. Se arma en una máquina de desarrollo; el colegio
solo recibe la carpeta.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from nucleo.consola import salida_segura
from nucleo.version import VERSION

salida_segura()

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "dist" / "ClaseAIdia"
WINDOWS = sys.platform == "win32"


def compilar_interfaz(forzar: bool) -> None:
    dist = RAIZ / "frontend" / "dist" / "index.html"
    if dist.is_file() and not forzar:
        print("Interfaz ya compilada (usa --interfaz para rehacerla).")
        return
    if shutil.which("npm") is None:
        sys.exit("Falta Node (npm) para compilar la interfaz: ponlo en el PATH o compílala antes con «npm run build» en frontend/.")
    frontend = RAIZ / "frontend"
    print("Compilando la interfaz...")
    if not (frontend / "node_modules").is_dir():
        subprocess.run(["npm", "ci", "--no-audit", "--no-fund"], cwd=frontend, shell=WINDOWS, check=True)
    subprocess.run(["npm", "run", "build"], cwd=frontend, shell=WINDOWS, check=True)


def empaquetar() -> None:
    print("Empaquetando con PyInstaller (tarda varios minutos)...")
    subprocess.run(
        [sys.executable, "-m", "PyInstaller", "ClaseAIdia.spec", "--noconfirm", "--clean", "--log-level", "WARN"], cwd=RAIZ, check=True
    )


def copiar_ffmpeg(ruta: str | None, sin_ffmpeg: bool) -> None:
    ffmpeg = Path(ruta) if ruta else (Path(shutil.which("ffmpeg")) if shutil.which("ffmpeg") else None)
    if ffmpeg is None or not ffmpeg.is_file():
        if sin_ffmpeg:
            print("AVISO: el programa queda SIN ffmpeg: el equipo del colegio tendría que tenerlo instalado.")
            return
        sys.exit("No encuentro ffmpeg.exe: pásalo con --ffmpeg <ruta> (o usa --sin-ffmpeg si el equipo ya lo tiene).")
    shutil.copy2(ffmpeg, SALIDA / "ffmpeg.exe")
    print(f"ffmpeg copiado desde {ffmpeg}")


def copiar_scripts_de_windows() -> None:
    """El supervisor y los .bat quedan dentro de la carpeta, con la misma disposición relativa que en el repositorio."""
    destino = SALIDA / "scripts" / "windows"
    shutil.copytree(RAIZ / "scripts" / "windows", destino, dirs_exist_ok=True)
    print(f"Scripts de Windows copiados a {destino}")


def copiar_modelo_whisper(nombre: str, omitir: bool) -> None:
    """El modelo de Whisper viaja con el programa (`modelos/whisper-<nombre>`): transcribir no depende de internet ni de la caché de
    ningún usuario. Se baja aquí, en la máquina de desarrollo (Systran/faster-whisper-<nombre>, licencia MIT: ver `licencias/`)."""
    if omitir:
        print("AVISO: el programa queda SIN el modelo de Whisper: lo baja de internet la primera vez que se transcribe una clase.")
        return
    from huggingface_hub import snapshot_download

    destino = SALIDA / "modelos" / f"whisper-{nombre}"
    print(f"Bajando el modelo de Whisper «{nombre}» (una vez; queda en la caché de esta máquina)...")
    snapshot_download(f"Systran/faster-whisper-{nombre}", local_dir=destino)
    shutil.rmtree(destino / ".cache", ignore_errors=True)  # lo que deja huggingface_hub para reanudar descargas
    if not (destino / "model.bin").is_file():
        sys.exit(f"El modelo de Whisper no quedó completo en {destino}.")
    mb = sum(f.stat().st_size for f in destino.rglob("*") if f.is_file()) // 2**20
    print(f"Modelo de Whisper copiado: {destino} ({mb} MB)")


def copiar_documentos() -> None:
    """Lo que acompaña al programa: instrucciones para el colegio y las licencias (ffmpeg es LGPL: su texto tiene que ir en la copia)."""
    shutil.copy2(RAIZ / "docs" / "LEEME_portable.txt", SALIDA / "LEEME.txt")
    for archivo in ("LICENSE", "NOTICE", "THIRD_PARTY_LICENSES.md"):
        shutil.copy2(RAIZ / archivo, SALIDA / archivo)
    shutil.copytree(RAIZ / "licencias", SALIDA / "licencias", dirs_exist_ok=True)


def comprimir(version: str) -> Path:
    """`dist\\ClaseAIdia-<version>-windows-x64.zip`, con la carpeta `ClaseAIdia\\` adentro. Es lo que se sube a un release de GitHub."""
    destino = RAIZ / "dist" / f"ClaseAIdia-{version}-windows-x64"
    print("Comprimiendo (tarda un par de minutos)...")
    return Path(shutil.make_archive(str(destino), "zip", root_dir=SALIDA.parent, base_dir=SALIDA.name))


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--zip", action="store_true", help=f"además, dejar dist\\ClaseAIdia-{VERSION}-windows-x64.zip para subirlo a un release (la versión es la de nucleo/version.py)")
    p.add_argument("--ffmpeg", help="ruta de ffmpeg.exe (si no está en el PATH)")
    p.add_argument("--sin-ffmpeg", action="store_true", help="seguir aunque no haya ffmpeg")
    p.add_argument("--interfaz", action="store_true", help="recompilar la interfaz aunque ya exista")
    p.add_argument("--modelo-whisper", default=os.environ.get("MODELO_WHISPER", "small"), help="modelo de Whisper que viaja con el programa (por defecto el mismo que usa la aplicación: small)")
    p.add_argument("--sin-modelo-whisper", action="store_true", help="no incluirlo (se baja de internet la primera vez que se transcribe)")
    args = p.parse_args(argv)
    compilar_interfaz(args.interfaz)
    empaquetar()
    if not (SALIDA / "ClaseAIdia.exe").is_file():
        sys.exit("PyInstaller terminó pero no dejó ClaseAIdia.exe: mira los mensajes de arriba.")
    copiar_ffmpeg(args.ffmpeg, args.sin_ffmpeg)
    copiar_scripts_de_windows()
    copiar_modelo_whisper(args.modelo_whisper, args.sin_modelo_whisper)
    copiar_documentos()
    mb = sum(f.stat().st_size for f in SALIDA.rglob("*") if f.is_file()) // 2**20
    print(f"\nListo: {SALIDA} ({mb} MB). Para probarlo: {SALIDA / 'ClaseAIdia.exe'}")
    if args.zip:
        archivo = comprimir(VERSION)
        print(f"Para el release: {archivo} ({archivo.stat().st_size // 2**20} MB; GitHub admite hasta 2 GB por archivo)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
