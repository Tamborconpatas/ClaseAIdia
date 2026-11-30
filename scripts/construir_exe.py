# Copyright 2026 Tamborconpatas (Creador Original)
# Este archivo forma parte del proyecto "Transcriptor de clases (ClaseAIdia)".
# Este software se rige por la Licencia Apache v2.0 sujeta a las condiciones de la "Commons Clause" v1.0.
# Uso comercial restringido para terceros por la Commons Clause v1.0; el titular conserva todos sus derechos.
# Términos completos en el archivo LICENSE de la raíz.

"""Arma el programa portable de Windows (carpeta `dist\\ClaseAIdia\\`, sin instalador ni administrador).

    python -m scripts.construir_exe                            # compila la interfaz si falta, empaqueta y copia ffmpeg
    python -m scripts.construir_exe --ffmpeg C:\\ruta\\ffmpeg.exe  # si ffmpeg no está en el PATH
    python -m scripts.construir_exe --interfaz                 # recompila la interfaz aunque ya exista
    python -m scripts.construir_exe --zip 0.1.0                # además deja el .zip para subirlo a un release de GitHub

Hace falta: PyInstaller (`pip install -r requirements-build.txt`), Node (solo para compilar la interfaz) y un `ffmpeg.exe`
(se copia junto al programa para que el colegio no tenga que instalarlo). Se arma en una máquina de desarrollo; el colegio
solo recibe la carpeta.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from nucleo.consola import salida_segura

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


def copiar_documentos() -> None:
    """Lo que acompaña al programa: instrucciones para el colegio y las licencias (ffmpeg es LGPL: su texto tiene que ir en la copia)."""
    shutil.copy2(RAIZ / "docs" / "LEEME_portable.txt", SALIDA / "LEEME.txt")
    for archivo in ("LICENSE", "NOTICE"):
        shutil.copy2(RAIZ / archivo, SALIDA / archivo)
    shutil.copytree(RAIZ / "licencias", SALIDA / "licencias", dirs_exist_ok=True)


def comprimir(version: str) -> Path:
    """`dist\\ClaseAIdia-<version>-windows-x64.zip`, con la carpeta `ClaseAIdia\\` adentro. Es lo que se sube a un release de GitHub."""
    destino = RAIZ / "dist" / f"ClaseAIdia-{version}-windows-x64"
    print("Comprimiendo (tarda un par de minutos)...")
    return Path(shutil.make_archive(str(destino), "zip", root_dir=SALIDA.parent, base_dir=SALIDA.name))


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--zip", metavar="VERSION", help="además, dejar dist\\ClaseAIdia-<VERSION>-windows-x64.zip para subirlo a un release")
    p.add_argument("--ffmpeg", help="ruta de ffmpeg.exe (si no está en el PATH)")
    p.add_argument("--sin-ffmpeg", action="store_true", help="seguir aunque no haya ffmpeg")
    p.add_argument("--interfaz", action="store_true", help="recompilar la interfaz aunque ya exista")
    args = p.parse_args(argv)
    compilar_interfaz(args.interfaz)
    empaquetar()
    if not (SALIDA / "ClaseAIdia.exe").is_file():
        sys.exit("PyInstaller terminó pero no dejó ClaseAIdia.exe: mira los mensajes de arriba.")
    copiar_ffmpeg(args.ffmpeg, args.sin_ffmpeg)
    copiar_scripts_de_windows()
    copiar_documentos()
    mb = sum(f.stat().st_size for f in SALIDA.rglob("*") if f.is_file()) // 2**20
    print(f"\nListo: {SALIDA} ({mb} MB). Para probarlo: {SALIDA / 'ClaseAIdia.exe'}")
    if args.zip:
        archivo = comprimir(args.zip)
        print(f"Para el release: {archivo} ({archivo.stat().st_size // 2**20} MB; GitHub admite hasta 2 GB por archivo)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
