# Copyright 2026 Tamborconpatas (Creador Original)
# Este archivo forma parte del proyecto "Transcriptor de clases (ClaseAIdia)".
# Este software se rige por la Licencia Apache v2.0 sujeta a las condiciones de la "Commons Clause" v1.0.
# Uso comercial restringido para terceros por la Commons Clause v1.0; el titular conserva todos sus derechos.
# Términos completos en el archivo LICENSE de la raíz.

import os
import json
import secrets
from pathlib import Path

CONFIG_FILE = "transcriber_config.json"


def asegurar_env(env: Path, ejemplo: Path) -> bool:
    """Deja un `.env` con `JWT_SECRET_KEY` (sin ella las sesiones se cierran en cada reinicio). True si hubo que crearlo o completarlo."""
    lineas = (env if env.exists() else ejemplo).read_text(encoding="utf-8").splitlines()
    for i, linea in enumerate(lineas):
        if linea.split("=", 1)[0].strip() == "JWT_SECRET_KEY":
            if linea.split("=", 1)[1].strip().strip("\"'"):
                return False
            lineas[i] = f"JWT_SECRET_KEY={secrets.token_hex(32)}"
            break
    else:
        lineas.append(f"JWT_SECRET_KEY={secrets.token_hex(32)}")
    env.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return True


def cargar_env(ruta=".env"):
    """Carga KEY=valor de `.env` (ver .env.example) a os.environ, sin pisar
    variables ya definidas en el sistema. Sin .env no hace nada."""
    if not os.path.exists(ruta):
        return
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            linea = linea.strip()
            if linea and not linea.startswith("#") and "=" in linea:
                clave, valor = linea.split("=", 1)
                os.environ.setdefault(clave.strip(), valor.strip().strip("\"'"))

DEFAULT_CONFIG = {
    "language": "es",
    "beam_size": 5,
    "vad_filter": True,
    "compute_type": "default", # "default", "int8", "float16", "int8_float16"
    "ollama_model": "auto", # "auto" elige gemma4:e2b (CPU) o llama3.2:3b (GPU); o un modelo explícito
    "ollama_max_tokens": 2048,
    "ollama_url": "http://localhost:11434",
    "ollama_chunk_chars": 6000
}

def load_config():
    if not os.path.exists(CONFIG_FILE):
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG

    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return DEFAULT_CONFIG

def save_config(config_dict):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config_dict, f, indent=4)

def get_param(key):
    config = load_config()
    return config.get(key, DEFAULT_CONFIG.get(key))

def set_param(key, value):
    config = load_config()
    config[key] = value
    save_config(config)
