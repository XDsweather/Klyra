"""Entry point for offline preparation and rehearsal launchers."""

import asyncio
import sys
from pathlib import Path


def main():
    task, *args = sys.argv[1:]
    if task == "merge_frontend":
        from .merge_frontend import input_path, merge

        path = args[0] if args else input("Drop the frontend folder or .zip here and press Enter: ")
        merge(input_path(path), Path(__file__).resolve().parents[2])
        print("Verified static/index.html, pitch/index.html and data/. Restart Klyra.")
        return
    from ..launch import install

    install(prepare=task in ("prepare_offline", "setup_gpu_server"))
    if task == "prepare_offline":
        from .. import config as cfg
        from ..launch import ensure_models
        from .gpu import pull

        process = ensure_models(cfg, cfg.LLM_MODEL)
        try:
            pull([cfg.LLM_FALLBACK_MODEL if cfg.has_remote() else cfg.LLM_MODEL, cfg.EMBED])
        finally:
            if process and process.poll() is None:
                process.terminate()
        print("Ready for offline use.")
    elif task == "setup_gpu_server":
        from .gpu import setup

        setup()
    elif task == "set_gpu_host":
        from .set_gpu_host import main as connect

        connect()
    elif task == "setup_telegram":
        from .telegram_setup import main as setup

        setup()
    elif task == "reset_demo":
        from .. import config as cfg
        from .. import db
        from ..seed import seed

        if not cfg.DEMO_MODE:
            raise ValueError("Reset disabled outside demo mode")
        asyncio.run(seed(reset=True))
        print(
            f"Demo ready. {db.business()['name']} · {len(db.products(db.business()['id']))} products. Refresh the dashboard."
        )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Cancelled.")
        sys.exit(130)
    except Exception as exc:
        print(
            "Setup failed:",
            str(exc)
            if not sys.argv[1] == "setup_telegram"
            or type(exc) in (RuntimeError, TimeoutError, ValueError)
            else type(exc).__name__,
        )
        sys.exit(1)
