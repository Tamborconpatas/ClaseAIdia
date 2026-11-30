# -*- mode: python ; coding: utf-8 -*-
# Receta de PyInstaller del programa portable de ClaseAIdia (carpeta, no un solo archivo: torch y los modelos pesan demasiado
# para descomprimirse en cada arranque). No se corre a mano: `python -m scripts.construir_exe` compila la interfaz, corre esto y
# arma la carpeta final. Resultado: dist\ClaseAIdia\ClaseAIdia.exe
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules

raiz = Path(SPECPATH)
sys.path.insert(0, str(raiz))

from nucleo.autoria import AUTOR  # noqa: E402
from nucleo.version import VERSION  # noqa: E402
from PyInstaller.utils.win32.versioninfo import (  # noqa: E402
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct, VSVersionInfo,
)

# Lo que Windows muestra en Propiedades -> Detalles del .exe: autor, copyright, descripción y versión.
_numeros = ([int(n) for n in VERSION.split(".")] + [0, 0, 0, 0])[:4]
_info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=tuple(_numeros), prodvers=tuple(_numeros), mask=0x3F, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
    kids=[
        StringFileInfo([StringTable("340A04B0", [  # español de Chile, Unicode
            StringStruct("CompanyName", AUTOR),
            StringStruct("FileDescription", "ClaseAIdia - transcriptor y sintetizador de clases"),
            StringStruct("FileVersion", VERSION),
            StringStruct("InternalName", "ClaseAIdia"),
            StringStruct("LegalCopyright", f"Copyright 2026 {AUTOR} (Creador Original)"),
            StringStruct("OriginalFilename", "ClaseAIdia.exe"),
            StringStruct("ProductName", "ClaseAIdia"),
            StringStruct("ProductVersion", VERSION),
            StringStruct("Comments", "Licencia Apache 2.0 con Commons Clause v1.0"),
        ])]),
        VarFileInfo([VarStruct("Translation", [0x340A, 1200])]),
    ],
)
(raiz / "build").mkdir(exist_ok=True)
_archivo_de_version = raiz / "build" / "version_info.txt"
_archivo_de_version.write_text(str(_info), encoding="utf-8")

datas = [
    (str(raiz / "alembic"), "alembic"),  # migraciones de la base (las lee Alembic como archivos, no como módulos)
    (str(raiz / "frontend" / "dist"), "web"),  # la interfaz ya compilada
    (str(raiz / ".env.example"), "."),
]
datas += collect_data_files("faster_whisper")  # silero_vad.onnx, que usa el filtro de silencios

binaries = collect_dynamic_libs("ctranslate2") + collect_dynamic_libs("av") + collect_dynamic_libs("soundfile")

# El runtime de Visual C++ (msvcp140 y compañía) va dentro del paquete: un Windows limpio no lo trae y sin él torch y ctranslate2 no
# cargan («Microsoft Visual C++ Redistributable is not installed», comprobado el 2026-11-30 en un Windows 11 recién instalado). Se toma de
# System32 de la máquina que arma el paquete (la instala vc_redist.x64.exe); Microsoft permite repartir estas DLL junto a la aplicación.
_sistema = Path(r"C:\Windows\System32")
_vc = [d for patron in ("msvcp140*.dll", "vcruntime140*.dll", "concrt140.dll", "vcomp140.dll") for d in sorted(_sistema.glob(patron))
       if "_clr" not in d.name]  # las *_clr0400 son de .NET, no del runtime de C++
if sys.platform == "win32":
    if not (_sistema / "msvcp140.dll").is_file():
        raise SystemExit("Falta el runtime de Visual C++ en esta máquina: instala https://aka.ms/vs/17/release/vc_redist.x64.exe y vuelve a armar.")
    binaries += [(str(d), ".") for d in _vc]

# Lo que se importa por nombre en tiempo de ejecución o por carga perezosa: PyInstaller no lo ve solo.
hiddenimports = []
for paquete in ("interfaz", "servicios", "infraestructura", "nucleo", "alembic", "uvicorn", "argon2", "faster_whisper", "librosa"):
    hiddenimports += collect_submodules(paquete)
hiddenimports += ["sqlalchemy.dialects.sqlite", "scipy.signal", "noisereduce"]
# Los comandos de administración (`ClaseAIdia.exe restaurar-respaldo`, `certificado`, ...) son scripts de `scripts/`; solo esos,
# no todo el paquete (otros, como sembrar_demo, tienen efectos al importarse).
hiddenimports += ["scripts", "scripts.restaurar_respaldo", "scripts.restablecer_utp", "scripts.generar_certificado", "scripts.prueba_de_humo"]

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
    version=str(_archivo_de_version),
    console=True,  # el servidor corre oculto por el supervisor y deja su salida en logs\; una consola sirve para probarlo a mano
    upx=False,  # UPX tarda y los antivirus lo miran con recelo
)
coll = COLLECT(exe, a.binaries, a.datas, name="ClaseAIdia", upx=False)
