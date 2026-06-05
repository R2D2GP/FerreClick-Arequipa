from __future__ import annotations

import configparser
import os


def _read() -> configparser.ConfigParser:
    cfg = configparser.ConfigParser()
    ini_path = os.path.join(os.path.dirname(__file__), "..", "config.ini")
    if os.path.isfile(ini_path):
        cfg.read(ini_path)
    return cfg


_cfg = _read()
HOST: str = _cfg.get("HOST", "ip", fallback="").strip()


def service_url(port_key: str, default_port: int) -> str:
    if not HOST:
        return f"http://localhost:{default_port}"
    port = _cfg.get(port_key, "port", fallback=str(default_port))
    return f"http://{HOST}:{port}"
