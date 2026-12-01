# Copyright 2026 Tamborconpatas (Creador Original)
# Este archivo forma parte del proyecto "Transcriptor de clases (ClaseAIdia)".
# Este software se rige por la Licencia Apache v2.0 sujeta a las condiciones de la "Commons Clause" v1.0.
# Uso comercial restringido para terceros por la Commons Clause v1.0; el titular conserva todos sus derechos.
# Términos completos en el archivo LICENSE de la raíz.

"""El programa portable (`ClaseAIdia.exe`): el servidor entrega la interfaz, y el punto de entrada prepara todo solo."""
import datetime
import sqlite3
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import lanzador
from interfaz.api.aplicacion import crear_app
from nucleo import empaquetado


@pytest.fixture
def web(tmp_path):
    carpeta = tmp_path / "web"
    (carpeta / "assets").mkdir(parents=True)
    (carpeta / "index.html").write_text("<!doctype html><title>ClaseAIdia</title>", encoding="utf-8")
    (carpeta / "assets" / "app-abc123.js").write_text("console.log(1)", encoding="utf-8")
    return carpeta


def test_el_servidor_entrega_la_interfaz_y_la_api_responde_tambien_detras_de_api(web):
    cliente = TestClient(crear_app(carpeta_web=web))
    assert cliente.get("/salud").json() == {"status": "ok"}
    assert cliente.get("/api/salud").json() == {"status": "ok"}  # como la llama la interfaz
    inicio = cliente.get("/")
    assert inicio.status_code == 200 and "ClaseAIdia" in inicio.text


def test_el_inicio_se_revisa_siempre_y_lo_compilado_se_guarda(web):
    cliente = TestClient(crear_app(carpeta_web=web))
    assert cliente.get("/").headers["cache-control"] == "no-cache"
    assert "immutable" in cliente.get("/assets/app-abc123.js").headers["cache-control"]


def test_solo_se_quita_el_prefijo_api_completo(web):
    cliente = TestClient(crear_app(carpeta_web=web))
    assert cliente.get("/apix/salud").status_code == 404  # no es /api/...: no llega a la API
    assert cliente.get("/api/no-existe").status_code == 404


def test_sin_interfaz_compilada_el_servidor_es_el_de_siempre():
    cliente = TestClient(crear_app())
    assert cliente.get("/salud").status_code == 200
    assert cliente.get("/api/salud").status_code == 404  # sin interfaz no hay prefijo (en desarrollo lo quita Vite)
    assert cliente.get("/").status_code == 404


def test_los_limites_por_ruta_ven_la_ruta_sin_api(web, monkeypatch):
    """El límite de intentos de login mira la ruta: si el prefijo llegara puesto, /api/auth/login/staff se saltaría el límite."""
    from interfaz.api import limites

    consultadas = []

    class Espia(set):
        def __contains__(self, item):
            consultadas.append(item)
            return super().__contains__(item)

    monkeypatch.setattr(limites, "RUTAS_VIGILADAS", Espia(limites.RUTAS_VIGILADAS))
    TestClient(crear_app(carpeta_web=web)).post("/api/auth/login/staff", json={})
    assert ("POST", "/auth/login/staff") in consultadas


def test_con_codigo_fuente_los_datos_estan_en_la_raiz_y_el_trabajador_se_lanza_con_python():
    assert (empaquetado.carpeta_de_datos() / "api.py").is_file()
    assert empaquetado.comando_del_trabajador() == [sys.executable, "-m", "servicios.trabajador"]


def test_empaquetado_los_datos_van_junto_al_exe_y_el_trabajador_es_el_mismo_exe(monkeypatch, tmp_path):
    exe = tmp_path / "ClaseAIdia" / "ClaseAIdia.exe"
    exe.parent.mkdir()
    exe.write_bytes(b"")
    monkeypatch.setattr(empaquetado, "EMPAQUETADO", True)
    monkeypatch.setattr(sys, "executable", str(exe))
    monkeypatch.setattr(sys, "_MEIPASS", str(exe.parent / "_internal"), raising=False)
    assert empaquetado.carpeta_de_datos() == exe.parent
    assert empaquetado.carpeta_de_recursos() == exe.parent / "_internal"
    assert empaquetado.comando_del_trabajador() == [str(exe), "trabajador"]


def test_la_interfaz_se_busca_empaquetada_o_compilada_en_frontend(monkeypatch, tmp_path):
    monkeypatch.delenv("CARPETA_WEB", raising=False)
    monkeypatch.setattr(empaquetado, "carpeta_de_datos", lambda: tmp_path)
    monkeypatch.setattr(empaquetado, "carpeta_de_recursos", lambda: tmp_path / "_internal")
    assert empaquetado.carpeta_web() is None
    (tmp_path / "frontend" / "dist").mkdir(parents=True)
    (tmp_path / "frontend" / "dist" / "index.html").write_text("x")
    assert empaquetado.carpeta_web() == tmp_path / "frontend" / "dist"
    (tmp_path / "_internal" / "web").mkdir(parents=True)
    (tmp_path / "_internal" / "web" / "index.html").write_text("x")
    assert empaquetado.carpeta_web() == tmp_path / "_internal" / "web"  # lo empaquetado manda
    otra = tmp_path / "otra"
    otra.mkdir()
    (otra / "index.html").write_text("x")
    monkeypatch.setenv("CARPETA_WEB", str(otra))
    assert empaquetado.carpeta_web() == otra  # lo que pide quien administra el servidor manda sobre todo


def test_el_arranque_crea_la_base_con_todas_las_migraciones(monkeypatch, tmp_path):
    base = tmp_path / "escuela.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{base.as_posix()}")
    lanzador.migrar_base()
    tablas = {f[0] for f in sqlite3.connect(base).execute("select name from sqlite_master where type='table'")}
    assert {"usuarios", "colegios", "cursos", "bloques", "clases", "grabaciones", "ajustes_servidor"} <= tablas
    lanzador.migrar_base()  # al día: una segunda vez no hace nada ni falla


def test_el_arranque_trabaja_desde_la_carpeta_del_programa_y_ve_el_ffmpeg_que_viene_al_lado(monkeypatch, tmp_path):
    (tmp_path / "ffmpeg").mkdir()
    (tmp_path / "ffmpeg" / "ffmpeg.exe").write_bytes(b"")
    monkeypatch.setattr(lanzador, "carpeta_de_datos", lambda: tmp_path)
    monkeypatch.chdir(tmp_path.parent)
    monkeypatch.setenv("PATH", "C:\\otra")
    lanzador.preparar_entorno()
    import os

    assert os.getcwd() == str(tmp_path)
    assert os.environ["PATH"].split(os.pathsep)[0] == str(tmp_path / "ffmpeg")


# --- Comandos de administración dentro del programa (antes pedían Python) y el modelo de Whisper que viaja con él ---


@pytest.fixture
def carpeta_del_programa(monkeypatch, tmp_path):
    """El programa trabaja desde su carpeta (chdir): se usa una temporal para no tocar el repositorio."""
    monkeypatch.setattr(lanzador, "carpeta_de_datos", lambda: tmp_path)
    monkeypatch.setattr(lanzador, "salida_segura", lambda: None)  # no tocar la salida de pytest
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    return tmp_path


def test_el_modelo_de_whisper_que_viaja_con_el_programa_se_usa_y_si_no_se_pide_por_nombre(monkeypatch, tmp_path):
    monkeypatch.setattr(empaquetado, "carpeta_de_datos", lambda: tmp_path)
    assert empaquetado.modelo_whisper("small") == "small"  # sin modelos\: faster-whisper lo baja la primera vez
    carpeta = tmp_path / "modelos" / "whisper-small"
    carpeta.mkdir(parents=True)
    assert empaquetado.modelo_whisper("small") == "small"  # una carpeta a medias no cuenta
    (carpeta / "model.bin").write_bytes(b"x")
    assert empaquetado.modelo_whisper("small") == str(carpeta)
    assert empaquetado.modelo_whisper("medium") == "medium"  # otro modelo: no hay copia local


def test_la_transcripcion_carga_el_modelo_local(monkeypatch, tmp_path):
    from servicios import servicio_grabacion as sg

    cargados = []

    class Servicio:
        engine = type("E", (), {"current_model": None})()
        load_model = lambda self, m: cargados.append(m)  # noqa: E731
        set_enhancement_config = lambda self, c: None  # noqa: E731
        transcribe_file = lambda self, r: iter([])  # noqa: E731

    monkeypatch.setattr(sg, "_servicio", Servicio())
    monkeypatch.setattr(sg, "modelo_whisper", lambda nombre: f"LOCAL:{nombre}")
    with pytest.raises(Exception):
        sg.transcribir("audio.wav")  # no hay audio de verdad: solo importa con qué modelo se cargó
    assert cargados == [f"LOCAL:{sg.MODELO_WHISPER}"]


def test_certificado_crea_el_certificado_en_la_carpeta_del_programa(carpeta_del_programa, capsys):
    assert lanzador.main(["certificado", "192.168.1.50"]) == 0
    assert (carpeta_del_programa / "certs" / "cert.pem").is_file() and (carpeta_del_programa / "certs" / "key.pem").is_file()
    assert "192.168.1.50" in capsys.readouterr().out


def test_restaurar_respaldo_sin_respaldos_avisa_y_no_toca_nada(carpeta_del_programa, capsys):
    assert lanzador.main(["restaurar-respaldo"]) == 1
    assert "No hay respaldos" in capsys.readouterr().out
    assert not (carpeta_del_programa / "escuela.db").exists()


def test_restaurar_respaldo_deja_la_base_al_dia_con_las_migraciones_del_programa(carpeta_del_programa, monkeypatch, capsys):
    """De punta a punta: un respaldo real (una base migrada) se restaura sobre una base distinta y queda en la versión actual."""
    from servicios import servicio_respaldo as sr

    base = carpeta_del_programa / "escuela.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{base.as_posix()}")
    lanzador.migrar_base()
    copia = sr.respaldar_si_toca(base, carpeta_del_programa / "respaldos", datetime.datetime.now())  # el respaldo en caliente de verdad
    assert copia is not None
    base.unlink()  # se «perdió» la base
    assert lanzador.main(["restaurar-respaldo", str(copia), "--si"]) == 0
    salida = capsys.readouterr().out
    assert "la base se restauró" in salida
    versiones = sqlite3.connect(carpeta_del_programa / "escuela.db").execute("select version_num from alembic_version").fetchall()
    assert len(versiones) == 1


def test_restablecer_utp_le_pasa_el_rut_al_script(carpeta_del_programa, monkeypatch):
    import scripts.restablecer_utp as ru

    vistos = []
    monkeypatch.setattr(ru, "main", lambda: vistos.append(list(sys.argv)) or 0)
    assert lanzador.main(["restablecer-utp", "12345678-5"]) == 0
    assert vistos == [["restablecer-utp", "12345678-5"]]


def test_la_prueba_de_humo_del_programa_prueba_el_propio_exe(carpeta_del_programa, monkeypatch):
    import scripts.prueba_de_humo as ph

    vistos = []
    monkeypatch.setattr(ph, "main", lambda args: vistos.append(args) or 0)
    monkeypatch.setattr(lanzador, "EMPAQUETADO", True)
    assert lanzador.main(["prueba-de-humo", "--audio", "clase.wav"]) == 0
    assert vistos == [["--audio", "clase.wav", "--exe", sys.executable]]
    vistos.clear()
    assert lanzador.main(["prueba-de-humo", "--exe", "otro.exe"]) == 0  # lo que se pide a mano no se pisa
    assert vistos == [["--exe", "otro.exe"]]


def test_un_comando_que_no_existe_muestra_la_ayuda(carpeta_del_programa, capsys):
    assert lanzador.main(["hazlo-solo"]) == 2
    assert "restaurar-respaldo" in capsys.readouterr().out


def test_la_version_es_una_sola_y_tiene_forma_de_version():
    import re

    from nucleo.version import VERSION

    assert re.fullmatch(r"\d+\.\d+\.\d+", VERSION)
    spec = (empaquetado.carpeta_de_datos() / "ClaseAIdia.spec").read_text(encoding="utf-8")
    assert "from nucleo.version import VERSION" in spec and "from nucleo.autoria import AUTOR" in spec  # el .exe lleva autor y versión de ahí
    assert 'StringStruct("CompanyName", AUTOR)' in spec


def test_las_licencias_gpl_que_van_en_el_paquete_estan_y_la_oferta_nombra_las_dos_bibliotecas():
    carpeta = Path(__file__).resolve().parent.parent / "licencias"
    assert "GNU GENERAL PUBLIC LICENSE" in (carpeta / "GPL-2.0.txt").read_text(encoding="utf-8")
    assert "GNU GENERAL PUBLIC LICENSE" in (carpeta / "GPL-3.0.txt").read_text(encoding="utf-8")
    oferta = (carpeta / "CODIGO_FUENTE_GPL.txt").read_text(encoding="utf-8")
    for pieza in ("libx264", "libx265", "videolan/x264", "videolan/x265", "OFERTA POR ESCRITO"):
        assert pieza in oferta


def test_las_licencias_lgpl_y_epl_que_van_en_el_paquete_estan_y_el_programa_arma_el_resumen_de_terceros():
    raiz = Path(__file__).resolve().parent.parent
    carpeta = raiz / "licencias"
    textos = {"soxr-LGPL-2.1.txt": "GNU LESSER GENERAL PUBLIC LICENSE", "mathml2omml-LGPL-3.0.txt": "GNU LESSER GENERAL PUBLIC LICENSE", "elkjs-EPL-2.0.txt": "Eclipse Public License"}
    leeme = (carpeta / "LEEME.txt").read_text(encoding="utf-8")
    for archivo, frase in textos.items():
        assert frase in (carpeta / archivo).read_text(encoding="utf-8")
        assert archivo in leeme  # el LEEME dice dónde está cada texto
    assert "THIRD_PARTY_LICENSES.md" in (raiz / "scripts" / "construir_exe.py").read_text(encoding="utf-8") and (raiz / "THIRD_PARTY_LICENSES.md").exists()


def test_el_instalador_del_servidor_crea_la_regla_del_cortafuegos_y_el_script_va_en_el_paquete():
    carpeta = Path(__file__).resolve().parent.parent / "scripts" / "windows"
    instalar = (carpeta / "instalar.ps1").read_text(encoding="utf-8")
    regla = (carpeta / "cortafuegos.ps1").read_text(encoding="utf-8")
    assert "cortafuegos.ps1" in instalar
    assert instalar.index("Cortafuegos\n") < instalar.index("Start-ScheduledTask")  # antes de arrancar: si no, Windows deja un bloqueo
    assert "Action Block" in regla or "'Block'" in regla  # borra los bloqueos, que ganan sobre cualquier permitir
    assert "New-NetFirewallRule" in regla and "-Action Allow" in regla
