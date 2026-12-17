"""Manually pair the Mac with an Ollama server on a private network, without requiring it online."""

import ipaddress
import re
from urllib.parse import urlsplit

from backend import config as cfg
from backend import db


def parse_host(value):
    value = value.strip()
    if not value or value.lower() == "local":
        return cfg.LOOPBACK
    address = urlsplit(value if "://" in value else "http://" + value)
    ip = ipaddress.IPv4Address(address.hostname)
    private = any(
        ip in ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
    )
    if (
        not private
        or address.username
        or address.password
        or address.path not in ("", "/")
        or address.query
        or address.fragment
        or address.scheme != "http"
        or address.port == 0
    ):
        raise ValueError("Use a private IPv4 address and optional port, or 'local'")
    return f"http://{ip}:{address.port or 11434}"


def configure_host(value, model):
    host = parse_host(value)
    if host == cfg.LOOPBACK:
        model = cfg.LLM_FALLBACK_MODEL
    family = re.search(r"(\d+)(?:\.\d+)?b", model.lower())
    limit = max(8, int(family[1]) if family else 8)
    if not cfg.valid_model(model, limit=min(limit, 32)) or "cloud" in model.lower() or limit > 32:
        raise ValueError("Expected a local Ollama model up to 32B")
    if host == cfg.LOOPBACK and limit > 8:
        raise ValueError("Choose a Mac fallback up to 8B")
    for name, entry in dict(
        OLLAMA_URL=host,
        OLLAMA_FALLBACK_URL=cfg.LOOPBACK,
        LLM_MODEL=model,
        LLM_FALLBACK_MODEL=cfg.LLM_FALLBACK_MODEL,
        MAX_MODEL_B=str(limit),
    ).items():
        cfg.write_env(name, entry)
    if cfg.DB.is_file():
        db.initialize()
        db.set_setting("llm", dict(provider="ollama", model=model))
    return host


def main():
    value = input("GPU PC private IP or URL ('local' for this Mac): ").strip()
    if not value:
        raise ValueError("No change made")
    model = (
        input("Model printed by the GPU setup (for example qwen3:8b): ").strip()
        if value.lower() != "local"
        else ""
    )
    print("OLLAMA_URL=" + configure_host(value, model))
    if cfg.OFFLINE:
        print("KLYRA_OFFLINE=1 disables remote hosts. Unset it for the LAN demo.")
    print("Saved. Restart Klyra.")
