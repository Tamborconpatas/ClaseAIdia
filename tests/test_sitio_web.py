# Copyright 2026 Tamborconpatas (Creador Original)
# Este archivo forma parte del proyecto "Transcriptor de clases (ClaseAIdia)".
# Este software se rige por la Licencia Apache v2.0 sujeta a las condiciones de la "Commons Clause" v1.0.
# Uso comercial restringido para terceros por la Commons Clause v1.0; el titular conserva todos sus derechos.
# Términos completos en el archivo LICENSE de la raíz.

"""La interfaz compilada se sirve desde el mismo servidor que la API (sin Node ni nginx), y detrás de un túnel de Cloudflare el servidor ve la dirección real de
quien pide y nunca confunde a un visitante de internet con alguien de la red del colegio."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from infraestructura.basedatos import obtener_db
from interfaz.api import limites
from interfaz.api.aplicacion import crear_app
from test_ataques import CLAVE  # noqa: F401

from conftest import _crear_motor_prueba


@pytest.fixture()
def web(tmp_path):
    carpeta = tmp_path / "dist"
    (carpeta / "assets").mkdir(parents=True)
    (carpeta / "index.html").write_text("<!doctype html><title>ClaseAIdia</title>", encoding="utf-8")
    (carpeta / "assets" / "app-abc123.js").write_text("console.log(1)", encoding="utf-8")
    (carpeta / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="utf-8")
    (tmp_path / "secreto.txt").write_text("no se sirve", encoding="utf-8")  # fuera de la carpeta compilada

    SesionPrueba = sessionmaker(autocommit=False, autoflush=False, bind=_crear_motor_prueba())

    def _db():
        db = SesionPrueba()
        try:
            yield db
        finally:
            db.close()

    app = crear_app(carpeta_web=carpeta)
    app.dependency_overrides[obtener_db] = _db
    with TestClient(app, client=("127.0.0.1", 50000)) as c:
        yield c


def test_la_pagina_de_entrada_se_sirve_sin_cache_y_lo_compilado_se_guarda_un_ano(web):
    r = web.get("/")
    assert r.status_code == 200 and "ClaseAIdia" in r.text and r.headers["cache-control"] == "no-cache"
    assert r.headers["x-content-type-options"] == "nosniff"
    a = web.get("/assets/app-abc123.js")
    assert a.status_code == 200 and a.headers["cache-control"] == "public, max-age=31536000, immutable"
    assert "Disallow: /" in web.get("/robots.txt").text  # la app es privada: no se indexa


def test_el_prefijo_api_llega_a_la_api_y_la_ruta_sin_prefijo_tambien(web):
    assert web.get("/api/salud").json() == {"status": "ok"}
    assert web.get("/salud").json() == {"status": "ok"}
    assert web.get("/api/auth/estado").status_code == 200  # una ruta con base de datos, por el prefijo
    assert web.get("/apisalud").status_code == 404 and web.get("/api").status_code == 404  # solo se recorta «/api/»


def test_lo_que_no_existe_da_404_y_nunca_se_sale_de_la_carpeta(web):
    assert web.get("/api/no-existe").status_code == 404
    assert web.get("/no-existe.js").status_code == 404
    for malo in ("/../secreto.txt", "/assets/../../secreto.txt", "/%2e%2e/secreto.txt", "/assets/%2e%2e/%2e%2e/secreto.txt", "/..%2fsecreto.txt"):
        r = web.get(malo)
        assert r.status_code in (400, 404) and "no se sirve" not in r.text, malo


def test_los_limites_siguen_viendo_la_ruta_sin_prefijo(web):
    """El límite de intentos mira la ruta: pasar por «/api/» no debe saltárselo."""
    cuerpo = {"rut": "23112233-8", "password": "equivocada-123"}
    estados = [web.post("/api/auth/login/staff", json=cuerpo).status_code for _ in range(7)]
    assert 429 in estados or 423 in estados, estados  # tras varios intentos fallidos, se bloquea igual que sin prefijo


def test_la_api_sola_sin_carpeta_web_no_sirve_la_interfaz(cliente):
    assert cliente.get("/").status_code == 404  # en desarrollo la sirve Vite


def test_detras_de_un_tunel_de_cloudflare_se_ve_la_direccion_real_y_no_cuenta_como_red_local(cliente, monkeypatch):
    """cloudflared se conecta desde este mismo equipo (127.0.0.1) y agrega CF-Connecting-IP y X-Forwarded-For: con la cabecera configurada, el límite de intentos
    usa la dirección real del visitante, y la grabación de clases (solo red local) sigue cerrada para él."""
    monkeypatch.setenv("CABECERA_IP_CLIENTE", "cf-connecting-ip")
    visitante_a = {"cf-connecting-ip": "203.0.113.10", "x-forwarded-for": "203.0.113.10"}
    visitante_b = {"cf-connecting-ip": "203.0.113.20", "x-forwarded-for": "203.0.113.20"}
    def intento(rut, cabeceras):  # un RUT distinto en cada intento: aquí se mide el límite por dirección, no el bloqueo de una cuenta
        return cliente.post("/auth/login/staff", json={"rut": rut, "password": "equivocada-123"}, headers=cabeceras).status_code

    for i in range(40):
        intento(f"{10000000 + i * 7}-{'K' if i % 2 else '0'}", visitante_a)
    assert intento("12345678-5", visitante_a) == 429  # A quedó fuera por su propia dirección...
    assert intento("12345678-5", visitante_b) != 429  # ...y B, que viene del mismo túnel (127.0.0.1) pero de otra dirección, no
    r = cliente.get("/grabaciones/hoy", headers=visitante_b)
    assert r.status_code in (401, 403)  # nunca se atiende como si estuviera en la red del colegio


def test_con_el_tunel_configurado_los_equipos_del_colegio_que_se_conectan_directo_siguen_siendo_red_local(cliente, monkeypatch):
    """Con CABECERA_IP_CLIENTE=cf-connecting-ip y CONEXION_DIRECTA_ES_LOCAL=1, un PC de la sala que llega directo (sin pasar por cloudflared, así sin esa cabecera) debe seguir contando como red
    local; si no, nadie podría grabar clases en el propio colegio (lo encontró la prueba con un túnel real)."""
    from fastapi import Request

    from interfaz.api import ip_cliente
    from interfaz.api.red_local import es_red_local

    monkeypatch.setenv("CABECERA_IP_CLIENTE", "cf-connecting-ip")
    monkeypatch.setenv("CONEXION_DIRECTA_ES_LOCAL", "1")  # servidor portable con túnel: los PC de la sala llegan directo

    def pedido(ip, **cabeceras):
        return Request({"type": "http", "client": (ip, 50000), "headers": [(k.replace("_", "-").lower().encode(), v.encode()) for k, v in cabeceras.items()]})

    assert es_red_local(pedido("192.168.1.50")) is True  # un PC de la sala, directo
    assert es_red_local(pedido("127.0.0.1")) is True  # el propio servidor
    assert es_red_local(pedido("127.0.0.1", cf_connecting_ip="203.0.113.10", x_forwarded_for="203.0.113.10")) is False  # internet, por el túnel
    assert str(ip_cliente.ip_del_cliente(pedido("127.0.0.1", cf_connecting_ip="203.0.113.10"))) == "203.0.113.10"  # el límite de intentos ve la dirección real
    assert ip_cliente.ip_del_cliente(pedido("127.0.0.1", cf_connecting_ip="no-es-una-ip")) is None  # ilegible: desconocida, nunca local
    assert es_red_local(pedido("127.0.0.1", cf_connecting_ip="no-es-una-ip")) is False
    assert str(ip_cliente.ip_del_cliente(pedido("93.184.216.34", cf_connecting_ip="192.168.1.9"))) == "93.184.216.34"  # directo desde internet: la cabecera inventada no vale
    # un equipo de la red del colegio no puede inventar la cabecera para cambiar de dirección y saltarse el límite de intentos
    assert str(ip_cliente.ip_del_cliente(pedido("192.168.1.77", cf_connecting_ip="203.0.113.99"))) == "192.168.1.77"
    assert es_red_local(pedido("192.168.1.77", cf_connecting_ip="203.0.113.99")) is True  # sigue siendo un equipo del colegio


def test_sin_declarar_la_conexion_directa_una_conexion_sin_cabecera_sigue_cerrada(monkeypatch):
    """El caso de Docker: nginx siempre escribe la cabecera, así que si falta algo falló y no se da por local (no cambia con el túnel)."""
    from fastapi import Request

    from interfaz.api.red_local import es_red_local

    monkeypatch.setenv("CABECERA_IP_CLIENTE", "x-ip-cliente")
    monkeypatch.delenv("CONEXION_DIRECTA_ES_LOCAL", raising=False)
    assert es_red_local(Request({"type": "http", "client": ("172.18.0.3", 50000), "headers": []})) is False
