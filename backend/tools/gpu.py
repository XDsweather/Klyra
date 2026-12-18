"""Preparation-time helpers. No firewall or model downloads during normal startup."""

import json
import os
import subprocess
import sys


def vram_mib():
    result = subprocess.check_output(
        ["nvidia-smi", "--id=0", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
        text=True,
        timeout=15,
    )
    return int(result.strip().splitlines()[0])


def choices(memory):
    if memory >= 15000:
        return ("qwen2.5:14b", "qwen3:14b")
    if memory >= 7300:
        return ("qwen3:8b",)
    raise ValueError("Klyra GPU setup expects at least 8 GB of VRAM on device 0")


def pull(names):
    import httpx

    from backend import config as cfg

    lock = json.loads((cfg.BASE / "models" / "ollama-lock.json").read_text())

    def installed():
        with httpx.Client(trust_env=False, timeout=4) as client:
            rows = client.get(cfg.LOOPBACK + "/api/tags").json()["models"]
        return {r["name"]: r["digest"] for r in rows}

    for name in dict.fromkeys(names):
        if not cfg.valid_model(name) or "cloud" in name.lower():
            raise ValueError("Invalid model choice")
        tag = name if ":" in name else name + ":latest"
        models = installed()
        if tag not in models:
            subprocess.run(
                ["ollama", "pull", tag], check=True, env=dict(os.environ, OLLAMA_HOST="127.0.0.1:11434")
            )
            models = installed()
        if tag not in models or (tag in lock and models[tag] != lock[tag]):
            raise ValueError(f"Model digest mismatch for {tag}. Review backend/models/ollama-lock.json.")
        print("Model ready:", tag, models[tag][:12])


def setup():
    memory = vram_mib()
    models = choices(memory)
    print(f"GPU 0 · {memory} MiB VRAM · testing {', '.join(models)}", flush=True)
    from backend import config as cfg
    from backend import db, network
    from backend.tools.bench_uz import benchmark

    cfg.MAX_MODEL_B = 14 if memory >= 15000 else 8
    cfg.write_env("MAX_MODEL_B", str(cfg.MAX_MODEL_B))
    cfg.write_env("OLLAMA_URL", cfg.LOOPBACK)
    cfg.write_env("OLLAMA_FALLBACK_URL", cfg.LOOPBACK)
    # Keep the PC backend on local inference, even if it is also serving another machine.
    os.environ["OLLAMA_HOST"] = "127.0.0.1:11434"
    pull([*models, cfg.EMBED])
    ranked = benchmark([("GPU", cfg.LOOPBACK, cfg.MAX_MODEL_B)], only=set(models))
    if not ranked:
        raise RuntimeError("No GPU candidate completed the benchmark")
    best = max(ranked, key=lambda r: (r["score"], -r["latency"], r["speed"]))["name"]
    cfg.write_env("LLM_MODEL", best)
    if cfg.DB.exists():
        db.initialize()
        db.set_setting("llm", dict(provider="ollama", model=best))
    ip = os.getenv("KLYRA_PC_IP") or network.local_ip()
    if not ip:
        raise RuntimeError("Connect to a private LAN and run setup again")
    print(f"Selected {best}. PC address {ip}. Copy to Mac backend/.env or run scripts/set_gpu_host.command")
    print(f"OLLAMA_URL=http://{ip}:11434\nLLM_MODEL={best}\nMAX_MODEL_B={cfg.MAX_MODEL_B}")
    print("OLLAMA_FALLBACK_URL=http://127.0.0.1:11434\nLLM_FALLBACK_MODEL=qwen2.5:7b")
    import torch

    print("YOLO device:", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU fallback")
    subprocess.run([sys.executable, "backend/tests/vision_test.py"], check=True)
    subprocess.run(
        [sys.executable, "backend/tests/smoke_test.py", "--ollama"],
        env=dict(os.environ, LLM_MODEL=best, MAX_MODEL_B=str(cfg.MAX_MODEL_B), OLLAMA_URL=cfg.LOOPBACK),
        check=True,
    )
