"""Cross-platform launcher, including first install and disconnected restarts."""

import asyncio
import hashlib
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)


def install(prepare=False):
    if sys.version_info[:2] != (3, 11):
        raise SystemExit("Python 3.11 is required.")
    requirements = [
        ROOT / "requirements.txt",
        ROOT / "backend/core-requirements.txt",
        ROOT / "backend/constraints.txt",
        ROOT / "backend/vision-requirements.txt",
    ]
    fingerprint = hashlib.sha256(b"".join(p.read_bytes() for p in requirements)).hexdigest()
    stamp = Path(sys.prefix) / ".klyra-requirements"
    if not prepare and stamp.is_file() and stamp.read_text() == fingerprint:
        return
    print("Preparing Klyra dependencies...", flush=True)
    cmd = [
        sys.executable,
        "-m",
        "pip",
        "install",
        "--quiet",
        "--disable-pip-version-check",
        "--retries",
        "1",
    ]
    if not prepare:
        cmd.append("--no-index")
    elif sys.platform == "win32" and shutil.which("nvidia-smi"):
        # CUDA 12.8 builds support Blackwell. Only this explicit preparation step can download wheels.
        result = subprocess.run(
            cmd
            + [
                "torch==2.11.0+cu128",
                "torchvision==0.26.0+cu128",
                "--index-url",
                "https://download.pytorch.org/whl/cu128",
            ]
        )
        if result.returncode:
            print("CUDA wheels unavailable; trying CPU-compatible installation.")
    for path in [requirements[0], requirements[1]]:
        if subprocess.run(cmd + ["-r", str(path)]).returncode == 0:
            if path == requirements[0]:
                stamp.write_text(fingerprint)
            else:
                print("Vision package unavailable. Starting the core API only.")
            return
    raise SystemExit("Run scripts/prepare_offline.command or scripts/prepare_offline.bat once while connected.")


def ollama_running(url):
    try:
        with urllib.request.urlopen(url + "/api/tags", timeout=1) as r:
            return r.status == 200
    except OSError:
        return False


def ensure_models(cfg, model):
    if cfg.NO_LLM:
        return None
    cli = shutil.which("ollama")
    child = None
    host = cfg.OLLAMA_FALLBACK_URL if cfg.has_remote() else cfg.OLLAMA
    from urllib.parse import urlparse

    if urlparse(host).hostname not in ("localhost", "127.0.0.1", "::1"):
        return None
    if not ollama_running(host) and cli:
        env = dict(
            os.environ, OLLAMA_MAX_LOADED_MODELS="2", OLLAMA_NUM_PARALLEL="1", OLLAMA_NO_CLOUD="1"
        )
        env.setdefault("OLLAMA_HOST", host)
        child = subprocess.Popen(
            [cli, "serve"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        for _ in range(25):
            if ollama_running(host):
                break
            time.sleep(0.25)
    if not ollama_running(host):
        print("Ollama is unavailable. Using verified catalog rules.")
        return child
    return child


def listen(port, host="127.0.0.1"):
    for n in range(port, min(port + 50, 65536)):
        sock = socket.socket()
        try:
            sock.bind((host, n))
            sock.listen(128)
            sock.setblocking(False)
            return sock
        except OSError:
            sock.close()
    raise SystemExit("No free loopback port. Change PORT in backend/.env.")


def main():
    install()
    import uvicorn

    from . import config as cfg
    from . import db, llm
    from .seed import seed

    if not cfg.PASSWORD:
        raise SystemExit("Set DASHBOARD_PASSWORD in backend/.env when DEMO_MODE=false.")
    db.initialize()
    selected = llm.settings()
    model = cfg.LLM_MODEL if selected["provider"] != "ollama" else selected["model"]
    if not cfg.valid_model(model) or "cloud" in model.lower():
        raise SystemExit("Check LLM_MODEL and MAX_MODEL_B in backend/.env.")
    process = None
    try:
        try:
            process = ensure_models(cfg, model)
        except OSError:
            print("Ollama startup failed. Catalog rules are available.")

        async def prepare():
            await seed()
            await llm.prewarm()

        asyncio.run(prepare())
        os.environ["KLYRA_PREWARMED"] = "1"
        with listen(cfg.PORT, cfg.BIND_HOST) as sock:
            port = sock.getsockname()[1]
            if port != cfg.PORT:
                print(f"Port {cfg.PORT} busy, using {port}.")
            cfg.PORT = port
            base = f"http://localhost:{port}"
            if cfg.ALLOW_LAN:
                print("LAN", cfg.network.lan_url(cfg.LAN_IP, port) or "IP unavailable", flush=True)
                print(
                    "LAN uses HTTP. Use a trusted network and a private dashboard password.", flush=True
                )
            print(f"Klyra Business v0.0.1\nDashboard  {base}/?live\nPitch      {base}/pitch", flush=True)
            if not (cfg.ROOT / "static/index.html").is_file():
                print("Dashboard is not merged. API is ready for the frontend.", flush=True)
            server = uvicorn.Server(
                uvicorn.Config("backend.api:app", host=cfg.BIND_HOST, port=port, access_log=False)
            )

            def open_dashboard():
                for _ in range(200):
                    if server.started:
                        webbrowser.open(base + "/?live")
                        break
                    time.sleep(0.1)

            if os.getenv("KLYRA_NO_BROWSER") != "1":
                threading.Thread(target=open_dashboard, daemon=True).start()
            server.run(sockets=[sock])
    finally:
        if process and process.poll() is None:
            process.terminate()
            try:
                process.wait(5)
            except subprocess.TimeoutExpired:
                process.kill()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Klyra stopped.")
