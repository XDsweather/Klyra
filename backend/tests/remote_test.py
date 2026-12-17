"""Run a delayed primary on loopback and use real local Ollama for recovery testing."""

import json
import os
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


class Primary(BaseHTTPRequestHandler):
    slow = False

    def log_message(self, *_):
        pass

    def reply(self, value):
        body = json.dumps(value).encode()
        try:
            self.send_response(200)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (ConnectionResetError, BrokenPipeError):
            pass

    def do_GET(self):
        self.reply({"models": [{"name": "qwen3:14b"}]})

    def do_POST(self):
        self.rfile.read(int(self.headers.get("content-length", "0")))
        if self.slow:
            time.sleep(4.5)
        if self.path == "/api/embed":
            self.reply({"embeddings": [[1, 0]]})
        else:
            self.reply({"message": {"content": '{"ok":true,"reason":""}'}})


def run_remote(folder, port):
    os.environ.update(
        OLLAMA_URL=f"http://127.0.0.1:{port}",
        OLLAMA_FALLBACK_URL="http://127.0.0.1:11434",
        MAX_MODEL_B="14",
        LLM_MODEL="qwen3:14b",
        LLM_FALLBACK_MODEL="qwen2.5:7b",
        KLYRA_STATE=folder,
        KLYRA_DATA=folder + "/none",
        KLYRA_OFFLINE="0",
        DEMO_MODE="true",
        KLYRA_NO_CAMERA="1",
        KLYRA_NO_LLM="0",
        KLYRA_PREWARMED="1",
        TG_TOKEN="",
        DASHBOARD_PASSWORD="rehearsal",
    )
    from fastapi.testclient import TestClient

    from backend import db, llm
    from backend.api import app

    with TestClient(app) as client:
        assert client.post("/api/login", json={"password": "rehearsal"}).is_success
        client.portal.call(llm.prewarm)

        def health():
            return client.get("/api/health").json()

        assert health()["llm"] == "ok"
        Primary.slow = True
        start = time.monotonic()
        r = client.post("/api/chat", json={"session_id": "manual", "text": "Qora kurtka bormi?"}).json()
        elapsed = time.monotonic() - start
        degraded = health()
        assert "350 000" in r["reply"] and elapsed >= 2.9
        assert degraded["llm"] == "fallback" and degraded["model"] == "qwen2.5:7b", degraded
        assert any(r["status"] == "fallback" for r in client.get("/api/feed").json())
        assert (
            db.rows("SELECT verify_reason FROM tasks WHERE id=?", r["task_id"])[0]["verify_reason"]
            == "code + critic"
        )
        print(
            f"PASS delayed primary, real Mac fallback, verified response in {elapsed:.2f} s", flush=True
        )
        Primary.slow = False
        restored = time.monotonic()
        while time.monotonic() - restored < 15:
            if health()["llm"] == "ok":
                break
            time.sleep(0.2)
        assert health()["llm"] == "ok" and health()["model"] == "qwen3:14b", health()
        print(f"PASS watchdog returned to simulated primary after {time.monotonic() - restored:.2f} s")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, ThreadingHTTPServer(("127.0.0.1", 0), Primary) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            run_remote(tmp, server.server_port)
        finally:
            server.shutdown()
