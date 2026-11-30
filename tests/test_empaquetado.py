# Copyright 2026 Tamborconpatas (Creador Original)
# Este archivo forma parte del proyecto "Transcriptor de clases (ClaseAIdia)".
# Este software se rige por la Licencia Apache v2.0 sujeta a las condiciones de la "Commons Clause" v1.0.
# Uso comercial restringido para terceros por la Commons Clause v1.0; el titular conserva todos sus derechos.
# Términos completos en el archivo LICENSE de la raíz.

"""El programa portable (`ClaseAIdia.exe`): el servidor entrega la interfaz, y el punto de entrada prepara todo solo."""
import sqlite3
import sys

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
