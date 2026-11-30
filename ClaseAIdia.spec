# -*- mode: python ; coding: utf-8 -*-
# Receta de PyInstaller del programa portable de ClaseAIdia (carpeta, no un solo archivo: torch y los modelos pesan demasiado
# para descomprimirse en cada arranque). No se corre a mano: `python -m scripts.construir_exe` compila la interfaz, corre esto y
# arma la carpeta final. Resultado: dist\ClaseAIdia\ClaseAIdia.exe
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules

raiz = Path(SPECPATH)

datas = [
    (str(raiz / "alembic"), "alembic"),  # migraciones de la base (las lee Alembic como archivos, no como módulos)
    (str(raiz / "frontend" / "dist"), "web"),  # la interfaz ya compilada
    (str(raiz / ".env.example"), "."),
]
datas += collect_data_files("faster_whisper")  # silero_vad.onnx, que usa el filtro de silencios

binaries = collect_dynamic_libs("ctranslate2") + collect_dynamic_libs("av") + collect_dynamic_libs("soundfile")

# Lo que se importa por nombre en tiempo de ejecución o por carga perezosa: PyInstaller no lo ve solo.
hiddenimports = []
for paquete in ("interfaz", "servicios", "infraestructura", "nucleo", "alembic", "uvicorn", "argon2", "faster_whisper", "librosa"):
    hiddenimports += collect_submodules(paquete)
hiddenimports += ["sqlalchemy.dialects.sqlite", "scipy.signal", "noisereduce"]

# `transformers` solo se usa con GPU AMD (ROCm, solo Linux): en Windows no se usa y pesa cientos de MB.
excludes = ["transformers", "tkinter", "pytest", "matplotlib", "IPython", "notebook", "sphinx", "pandas.tests"]

a = Analysis(
    [str(raiz / "lanzador.py")],
    pathex=[str(raiz)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=excludes,
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,  # carpeta (onedir)
    name="ClaseAIdia",
    console=True,  # el servidor corre oculto por el supervisor y deja su salida en logs\; una consola sirve para probarlo a mano
    upx=False,  # UPX tarda y los antivirus lo miran con recelo
)
coll = COLLECT(exe, a.binaries, a.datas, name="ClaseAIdia", upx=False)
