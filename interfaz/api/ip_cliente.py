# Copyright 2026 Tamborconpatas (Creador Original)
# Este archivo forma parte del proyecto "Transcriptor de clases (ClaseAIdia)".
# Este software se rige por la Licencia Apache v2.0 sujeta a las condiciones de la "Commons Clause" v1.0.
# Uso comercial restringido para terceros por la Commons Clause v1.0; el titular conserva todos sus derechos.
# Términos completos en el archivo LICENSE de la raíz.

"""Dirección real de quien hace la petición.

Con el servidor a la vista (sin proxy delante), es la de la conexión. Detrás del nginx del despliegue con Docker toda
conexión llega desde el contenedor del proxy; ahí `CABECERA_IP_CLIENTE` nombra la cabecera donde el proxy escribe la
dirección real (y la sobrescribe siempre, nunca la copia del cliente). Esa cabecera solo se cree si la conexión viene de
una dirección privada o local, es decir, del proxy (con `CONEXION_DIRECTA_ES_LOCAL=1`, solo si viene de loopback, donde corre el túnel). Una conexión local que NO trae la cabecera se trata como desconocida (con Docker nginx siempre la escribe) salvo que
se declare `CONEXION_DIRECTA_ES_LOCAL=1` (servidor portable con túnel: los PC de la sala llegan directo). Nada de esto se configura si el servidor es
alcanzable desde internet sin pasar por el proxy.
"""
import ipaddress
import os

from fastapi import Request


def cabecera_configurada() -> str:
    return os.environ.get("CABECERA_IP_CLIENTE", "").strip().lower()


def conexion_directa_es_local() -> bool:
    """`CONEXION_DIRECTA_ES_LOCAL=1`: hay equipos del colegio que se conectan directo al servidor, sin pasar por el proxy o el túnel que escribe la cabecera."""
    return os.environ.get("CONEXION_DIRECTA_ES_LOCAL", "").strip() == "1"


def _ip(valor: str | None):
    try:
        ip = ipaddress.ip_address((valor or "").strip())
    except ValueError:
        return None
    return getattr(ip, "ipv4_mapped", None) or ip


def ip_del_cliente(request: Request):
    """La dirección (objeto `ipaddress`) de quien pide, o None si no se puede saber."""
    directa = _ip(request.client.host if request.client else None)
    cabecera = cabecera_configurada()
    if not cabecera:
        return directa
    if directa is None or not (directa.is_private or directa.is_loopback or directa.is_link_local):
        return directa  # no viene del proxy: la cabecera sería inventada por el cliente
    if conexion_directa_es_local() and not directa.is_loopback:
        # Servidor portable con túnel: cloudflared corre en el mismo equipo y llega por loopback. Un PC o teléfono de la red del colegio llega desde su propia dirección privada y
        # podría escribir la cabecera a mano (para saltarse el límite de intentos de login): su cabecera no se cree.
        return directa
    crudo = request.headers.get(cabecera)
    if crudo is None:
        # Con Docker todo pasa por nginx, que siempre escribe la cabecera: si falta, algo falló y no se sabe quién es (se cierra). Con el servidor portable y un
        # túnel (cloudflared) los PC de la sala se conectan directo, sin cabecera: ahí se declara con CONEXION_DIRECTA_ES_LOCAL=1 y se usa su dirección directa.
        return directa if conexion_directa_es_local() else None
    return _ip(crudo)  # presente pero ilegible: dirección desconocida
