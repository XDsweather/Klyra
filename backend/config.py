"""Configuration is local to this checkout; test instances can isolate all state."""

import logging
import os
import re
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv, set_key

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
STATE = Path(os.getenv("KLYRA_STATE", BASE / "runtime")).resolve()
ENV = (STATE if "KLYRA_STATE" in os.environ else BASE) / ".env"
load_dotenv(ENV)
DATA = Path(os.getenv("KLYRA_DATA", ROOT / "data"))
SNAPSHOTS = STATE / "snapshots" if "KLYRA_STATE" in os.environ else BASE / "snapshots"
DB = STATE / "klyra.sqlite"


def integer_env(name, default):
    try:
        return int(os.getenv(name) or default)
    except ValueError:
        logging.warning("Invalid integer setting: %s", name)
        return default


PORT = integer_env("PORT", 8000)
if not 1 <= PORT <= 65535:
    PORT = 8000
from . import network

ALLOW_LAN = os.getenv("ALLOW_LAN") == "1"
LAN_IP = network.local_ip() if ALLOW_LAN else None
BIND_HOST = "0.0.0.0" if ALLOW_LAN else "127.0.0.1"
DEMO_MODE = os.getenv("DEMO_MODE", "true").lower() in ("true", "1", "yes")
PASSWORD = os.getenv("DASHBOARD_PASSWORD", "klyra2026" if DEMO_MODE else "")
OFFLINE = os.getenv("KLYRA_OFFLINE") == "1"
TG_TOKEN = "" if OFFLINE else os.getenv("TG_TOKEN", "")
OWNER_CHAT_ID = integer_env("OWNER_CHAT_ID", 0)
CAMERA = os.getenv("CAMERA_SOURCE", "off")
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
VOICE_DIR = BASE / "models/voice"
VOICE = os.getenv("KLYRA_VOICE", "1") == "1" and all(
    (VOICE_DIR / f).is_file() for f in ("ctc.int8.onnx","features.onnx","ovoz-tts-v1.onnx"))
MINI_APP_URL = os.getenv("MINI_APP_URL","https://clyra.zyronlab.org/shop/")
DEMO_PASSWORD = "Klyra2026"
ZONES = {"warehouse": [[0.08, 0.12], [0.94, 0.12], [0.94, 0.98], [0.08, 0.98]]}
RULES = ("no_helmet", "no_vest", "restricted_zone", "after_hours")
COOLDOWN = 30
LOOPBACK = "http://127.0.0.1:11434"


def endpoint(name, default):
    value = os.getenv(name, default).strip().rstrip("/")
    try:
        url = urlparse(value)
        if (
            url.scheme not in ("http", "https")
            or not url.hostname
            or url.username
            or url.password
            or url.path
            or url.query
            or url.fragment
            or url.port == 0
        ):
            return default
        if OFFLINE and url.hostname not in {"127.0.0.1", "localhost", "::1"}:
            return default
        return value
    except ValueError:
        return default


OLLAMA_FALLBACK_URL = endpoint("OLLAMA_FALLBACK_URL", LOOPBACK)
OLLAMA = endpoint("OLLAMA_URL", OLLAMA_FALLBACK_URL)
OLLAMA_URL = OLLAMA
LLM_FALLBACK_MODEL = os.getenv("LLM_FALLBACK_MODEL", "qwen2.5:7b")
MAX_MODEL_B = max(1, min(32, integer_env("MAX_MODEL_B", 8)))
LLM_MODEL = os.getenv("LLM_MODEL", "qwen2.5:7b")
OFFLINE_REMOTE = OFFLINE and os.getenv("OLLAMA_URL", OLLAMA).strip().rstrip("/") != OLLAMA
if OFFLINE_REMOTE:
    LLM_MODEL = LLM_FALLBACK_MODEL
    MAX_MODEL_B = min(MAX_MODEL_B, 8)


def has_remote():
    return OLLAMA.rstrip("/") != OLLAMA_FALLBACK_URL.rstrip("/") and not OFFLINE


EMBED = os.getenv("EMBED_MODEL", "nomic-embed-text")
EMBED_URL = endpoint("EMBED_URL", OLLAMA)
ROUTED = any(os.getenv(f"LLM_{role}_URL") for role in ("MAIN", "FAST", "FAST2", "FALLBACK"))
HOSTS = {
    role: (endpoint(f"LLM_{role}_URL", OLLAMA_FALLBACK_URL if role == "FALLBACK" else OLLAMA),
           os.getenv(f"LLM_{role}_MODEL") or model)
    for role, model in (("MAIN", "qwen3:8b"), ("FAST", "qwen3:4b-instruct"),
                        ("FAST2", "qwen3:4b-instruct"), ("FALLBACK", "qwen3:4b"))
}
if ROUTED:
    LLM_MODEL = HOSTS["MAIN"][1]
elif not os.getenv("OLLAMA_URL") and not OFFLINE_REMOTE:
    LLM_MODEL = os.getenv("LLM_MODEL", "qwen3:8b")
NO_LLM = os.getenv("KLYRA_NO_LLM") == "1"
PROVIDERS = {"ollama", "openai", "deepseek", "claude", "gemini", "compatible"}
ROLES = {"owner", "manager", "warehouse", "staff"}
ICONS = {
    "manager": "crown",
    "sales": "message-circle",
    "marketing": "megaphone",
    "vision": "cctv",
    "warehouse": "package",
    "archive": "library",
    "reporter": "bar-chart-3",
    "guard": "shield",
}
RISKY = {"publish_post", "discount", "refund", "change_price", "bulk_message", "draft_document"}
os.environ.setdefault("YOLO_CONFIG_DIR", str(STATE / "yolo"))
os.environ.setdefault("MPLCONFIGDIR", str(STATE / "mpl"))
os.environ.setdefault("YOLO_OFFLINE", "true")
os.environ.setdefault("YOLO_AUTOINSTALL", "false")


def valid_model(name: str, limit=None) -> bool:
    limit = MAX_MODEL_B if limit is None else min(32, limit)
    if not re.fullmatch(r"[a-zA-Z0-9_][\w./:-]{0,119}", name) or ".." in name:
        return False
    return not any(float(n) > limit for n in re.findall(r"(\d+(?:\.\d+)?)b", name.lower()))


def key(provider: str) -> str:
    return os.getenv(provider.upper() + "_API_KEY", "") if provider != "ollama" else ""


def save_key(provider: str, value: str):
    if provider not in PROVIDERS - {"ollama"} or not value.isprintable():
        raise ValueError("Invalid credential")
    name = provider.upper() + "_API_KEY"
    write_env(name, value)


def write_env(name, value):
    ENV.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    ENV.touch(mode=0o600, exist_ok=True)
    set_key(str(ENV), name, value)
    ENV.chmod(0o600)
    os.environ[name] = value
