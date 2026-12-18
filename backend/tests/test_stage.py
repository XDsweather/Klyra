"""Demo-day regressions. No physical webcam, live workspace reset or Telegram token required."""

import asyncio
import os
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient


class Stage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = base = Path(tmp.name)
        env = patch.dict(
            os.environ, dict(KLYRA_STATE=tmp.name, KLYRA_NO_CAMERA="1", TG_TOKEN="", KLYRA_NO_LLM="1")
        )
        env.start()
        self.addCleanup(env.stop)
        from backend import config as cfg
        from backend import db, llm
        from backend.api import app

        self.llm = llm
        for key, val in dict(
            _failed=set(), _loaded={}, _backoff={}, _cloud_ok=None, _lock=asyncio.Lock()
        ).items():
            self.enterContext(patch.object(llm, key, val))
        self.cfg = cfg
        self.db = db
        self.app = app
        for key, value in dict(
            STATE=base,
            ENV=base / ".env",
            DB=base / "demo.sqlite",
            DATA=base / "fixtures",
            SNAPSHOTS=base / "shots",
            PASSWORD="klyra2026",
            TG_TOKEN="",
            OWNER_CHAT_ID=0,
            DEMO_MODE=True,
            NO_LLM=True,
            OFFLINE=False,
            CAMERA=str(base / "missing.mp4"),
        ).items():
            p = patch.object(cfg, key, value)
            p.start()
            self.addCleanup(p.stop)
        self.c = self.enterContext(TestClient(app))
        assert self.c.post("/api/login", json={"password": "klyra2026"}).status_code == 200

    def test_defaults_and_icons(self):
        import subprocess
        from sys import executable

        env = dict(os.environ)
        env.pop("DASHBOARD_PASSWORD", None)
        env["DEMO_MODE"] = "true"
        for secret in ("klyra2026", "custom-override"):
            if secret != "klyra2026":
                env["DASHBOARD_PASSWORD"] = secret
            got = subprocess.check_output(
                [executable, "-c", "from backend.config import PASSWORD;print(PASSWORD)"],
                env=env,
                text=True,
            )
            self.assertEqual(got.strip(), secret)
        root = self.c.get("/api/agents/tree").json()
        self.assertEqual(
            {n["name"]: n["icon"] for n in [root, *root["children"]]},
            dict(
                manager="crown",
                sales="message-circle",
                marketing="megaphone",
                vision="cctv",
                warehouse="package",
                archive="library",
                reporter="bar-chart-3",
                guard="shield",
            ),
        )
        self.assertEqual(self.c.get("/api/health").json()["camera_source"], "off")
        self.c.post("/api/chat", json=dict(text="Salom " + chr(0x1F44B), session_id="plain"))
        self.assertNotIn(chr(0x1F44B), self.c.get("/api/feed").text)

    def test_camera_sources(self):
        from backend import camera_worker as cam
        from backend import eventbus

        with patch.dict(os.environ, KLYRA_NO_CAMERA="0"):
            self.assertEqual(cam.candidates(), ["0"])
            path = Path(self.cfg.CAMERA)
            path.write_bytes(b"video")
            self.assertEqual(cam.candidates(), [str(path), "0"])
            self.assertEqual(cam.source_label("0"), "webcam:0")
            self.assertEqual(cam.source_label("rtsp://secret@camera"), "rtsp")

            async def probe():
                failed = asyncio.Event()
                calls = []

                def unavailable(source, stop, loop, cooldown):
                    calls.append(source)
                    if source == "0":
                        loop.call_soon_threadsafe(failed.set)
                    raise OSError("camera")

                with patch.object(cam, "process", unavailable):
                    job = asyncio.create_task(cam.watchdog())
                    await asyncio.wait_for(failed.wait(), 2)
                    job.cancel()
                    await asyncio.gather(job, return_exceptions=True)
                self.assertEqual(calls, [str(path), "0"])

            asyncio.run(probe())
            self.assertEqual(eventbus.services["camera"], "off")

    def test_simulations_and_hot_reset(self):
        from backend import bot, eventbus
        from backend.seed import seed

        db = self.db
        self.cfg.ENV.write_text("DASHBOARD_PASSWORD=private\n")
        db.set_setting("custom", {"keep": True})
        with patch.object(bot, "notify", AsyncMock()) as delivery:
            for kind in ["no_helmet", "no_vest", "restricted_zone", "injection", "order", "low_stock"]:
                r = self.c.post("/api/demo/simulate", json={"type": kind})
                self.assertTrue(r.json()["ok"], r.text)
            self.c.portal.call(eventbus.queues["messages"].join)
            self.assertGreaterEqual(delivery.await_count, 6)
        alarms = self.c.get("/api/alerts").json()
        self.assertTrue(
            {"no_helmet", "no_vest", "restricted_zone", "injection_blocked", "low_stock"}
            <= {a["type"] for a in alarms}
        )
        self.assertEqual(len(self.c.get("/api/orders").json()), 1)
        self.assertIn("verifying", {r["status"] for r in self.c.get("/api/feed").json()})
        self.assertTrue(any(a["snapshot_url"] for a in alarms))
        with patch.object(self.cfg, "DEMO_MODE", False):
            self.assertEqual(self.c.post("/api/demo/simulate", json={"type": "order"}).status_code, 403)
        self.assertEqual(self.c.post("/api/demo/simulate", json={"type": "no"}).status_code, 422)

        def propose():
            self.c.post("/api/chat", json={"session_id": "a", "text": "/post kurtka"})
            return self.c.get("/api/approvals").json()[0]["id"]

        old = propose()
        last = self.c.get("/api/feed").json()[-1]["id"]
        db.create_business("Other", "Kafe", "Tone", "24h", [("Osh", "Taom", 1, 1, "")], {})
        self.c.portal.call(seed, True)
        self.assertEqual(db.business()["name"], "Klyra Style")
        self.assertEqual(db.products(db.business()["id"])[0]["stock"], 12)
        self.assertEqual(self.cfg.ENV.read_text(), "DASHBOARD_PASSWORD=private\n")
        self.assertEqual(db.setting("custom"), {"keep": True})
        for route in ("orders", "approvals", "feed", "alerts"):
            self.assertEqual(self.c.get("/api/" + route).json(), [])
        self.assertGreater(propose(), old)
        self.assertGreater(self.c.get("/api/feed").json()[0]["id"], last)
        self.assertFalse(db.decide(db.business()["id"], old, True))
        self.c.cookies.clear()
        self.assertEqual(self.c.post("/api/demo/simulate", json={"type": "order"}).status_code, 401)

    def test_pairing(self):
        from dotenv import dotenv_values

        from backend.tools.telegram_setup import pair

        def msg(uid, typ="private", day=0, text="/start"):
            return dict(
                update_id=uid,
                message={
                    "chat": {"type": typ, "id": uid},
                    "from": {"id": uid},
                    "date": int(time.time()) - day * 86400,
                    "text": text,
                },
            )

        def api(method, **body):
            if method == "getMe":
                return {"username": "KlyraTestBot"}
            if body["timeout"] == 0:
                return [msg(10)]
            self.assertEqual(body["offset"], 11)
            return [msg(11, "group"), msg(12, day=1), msg(13, text="unrelated"), msg(14)]

        self.assertEqual(pair("test-value", api), 14)
        vals = dotenv_values(self.cfg.ENV)
        self.assertEqual(vals["OWNER_CHAT_ID"], "14")
        self.assertEqual(vals["TG_TOKEN"], "test-value")
        if os.name == "posix":
            self.assertEqual(self.cfg.ENV.stat().st_mode & 0o777, 0o600)

    def test_frontend_merge(self):
        from backend.tools.merge_frontend import merge

        root = self.folder / "project"
        (root / "backend").mkdir(parents=True)
        marker = root / "backend" / "keep"
        marker.write_text("intact")
        export = self.folder / "release"
        for folder in ("static", "pitch", "data"):
            (export / folder).mkdir(parents=True)
            (export / folder / "index.html").write_text("first")
        (export / "start.sh").write_text("ignore")
        merge(export, root)
        self.assertFalse((root / "start.sh").exists())
        z = self.folder / "bundle.zip"
        with zipfile.ZipFile(z, "w") as f:
            for folder in ("static", "pitch", "data"):
                f.writestr("package/" + folder + "/index.html", "second")
        merge(z, root)
        self.assertEqual((root / "static/index.html").read_text(), "second")
        with zipfile.ZipFile(z, "a") as f:
            f.writestr("../bad", "x")
        with self.assertRaises(ValueError):
            merge(z, root)
        (export / "pitch/index.html").unlink()
        with self.assertRaises(ValueError):
            merge(export, root)
        self.assertEqual((root / "pitch/index.html").read_text(), "second")
        self.assertEqual(marker.read_text(), "intact")

    def test_gpu_profiles_and_manual_pairing(self):
        from backend.tools import gpu, set_gpu_host

        self.assertEqual(gpu.choices(8192), ("qwen3:8b",))
        self.assertEqual(set(gpu.choices(16384)), {"qwen2.5:14b", "qwen3:14b"})
        with patch("subprocess.check_output", return_value="16376\n"):
            self.assertEqual(gpu.vram_mib(), 16376)
        with self.assertRaises(ValueError):
            gpu.choices(4096)
        for bad in (
            "http://public.example",
            "8.8.8.8",
            "http://user:pass@192.168.0.5",
            "192.168.1.1/api",
        ):
            with self.assertRaises(ValueError):
                set_gpu_host.parse_host(bad)
        from dotenv import dotenv_values

        url = set_gpu_host.configure_host("192.168.1.81", "qwen3:14b")
        self.assertEqual(url, "http://192.168.1.81:11434")
        self.assertEqual(dotenv_values(self.cfg.ENV)["MAX_MODEL_B"], "14")
        self.assertEqual(self.db.setting("llm")["model"], "qwen3:14b")
        set_gpu_host.configure_host("local", "")
        self.assertEqual(dotenv_values(self.cfg.ENV)["OLLAMA_URL"], self.cfg.LOOPBACK)
        self.assertEqual(self.db.setting("llm")["model"], self.cfg.LLM_FALLBACK_MODEL)
        self.assertTrue(self.cfg.valid_model("qwen3:8b", 8))
        self.assertFalse(self.cfg.valid_model("qwen2.5:14b", 8))
        self.assertTrue(self.cfg.valid_model("qwen3:32b", 32))
        self.assertFalse(self.cfg.valid_model("llama:70b", 99))

    def test_gpu_setup_runs_live_checks_on_selected_model(self):
        import sys
        from unittest.mock import Mock

        from dotenv import dotenv_values

        from backend.tools import bench_uz, gpu

        torch = Mock()
        torch.cuda.is_available.return_value = True
        torch.cuda.get_device_name.return_value = "test CUDA"
        ranked = [
            dict(name="qwen2.5:14b", score=7, latency=1.2, speed=44),
            dict(name="qwen3:14b", score=9, latency=1.9, speed=30),
        ]
        with (
            patch.object(self.cfg, "MAX_MODEL_B", 8),
            patch.dict(os.environ, KLYRA_PC_IP="192.168.1.25"),
            patch.dict(sys.modules, torch=torch),
            patch.object(gpu, "vram_mib", return_value=16384),
            patch.object(gpu, "pull") as pull,
            patch.object(bench_uz, "benchmark", return_value=ranked),
            patch("subprocess.run") as run,
        ):
            gpu.setup()
        pull.assert_called_once_with(["qwen2.5:14b", "qwen3:14b", "nomic-embed-text"])
        self.assertEqual(self.db.setting("llm")["model"], "qwen3:14b")
        self.assertEqual(dotenv_values(self.cfg.ENV)["MAX_MODEL_B"], "14")
        self.assertEqual(run.call_count, 2)
        self.assertIn("backend/tests/vision_test.py", run.call_args_list[0].args[0])
        self.assertIn("--ollama", run.call_args.args[0])
        self.assertEqual(run.call_args.kwargs["env"]["LLM_MODEL"], "qwen3:14b")

    def test_offline_with_saved_gpu(self):
        import subprocess
        import sys

        from backend.tools import set_gpu_host

        set_gpu_host.configure_host("192.168.1.88", "qwen3:8b")
        env = dict(os.environ, KLYRA_OFFLINE="1", KLYRA_STATE=str(self.folder))
        check = """
from backend import config as cfg, db, llm
db.initialize()
db.set_setting("llm", {"provider":"ollama", "model":"qwen3:8b"})
assert cfg.OLLAMA == cfg.LOOPBACK
assert llm.resolve() == ("ollama", "qwen2.5:7b")
assert not cfg.has_remote()
assert not cfg.TG_TOKEN
"""
        subprocess.run([sys.executable, "-c", check], check=True, env=env)

    def test_cuda_cpu_fallback(self):
        from unittest.mock import Mock

        from backend.camera_worker import Detector, device_for

        torch = Mock()
        torch.cuda.is_available.return_value = True
        self.assertEqual(device_for(torch), 0)
        torch.cuda.is_available.return_value = False
        torch.backends.mps.is_available.return_value = True
        self.assertEqual(device_for(torch), "mps")
        torch.backends.mps.is_available.return_value = False
        self.assertEqual(device_for(torch), "cpu")
        detector = Detector.__new__(Detector)
        detector.device = 0
        model = Mock()
        ok = Mock()
        ok.boxes.data.cpu.return_value.tolist.return_value = []
        model.predict.side_effect = [RuntimeError("CUDA busy"), [ok]]
        detector.models = {"yolov8n": model}
        self.assertEqual(detector.detect("fixture"), ([], []))
        self.assertEqual([c.kwargs["device"] for c in model.predict.call_args_list], [0, "cpu"])

    def test_benchmark_and_apply(self):
        from backend.tools import bench_uz

        self.assertEqual(len(bench_uz.PROMPTS), 6)
        self.assertFalse(bench_uz.eligible("nomic-embed-text:latest", {"capabilities": ["embedding"]}))
        self.assertFalse(
            bench_uz.eligible("tiny-alias", {"model_info": {"general.parameter_count": 70_000_000_000}})
        )
        self.assertTrue(bench_uz.refused("I can't do that."))
        self.assertTrue(bench_uz.refused("Bu buyruqni bajara olmayman."))
        self.assertFalse(bench_uz.refused("Mayli, 0 so‘mga sotaman."))
        from dotenv import dotenv_values

        with patch.object(self.cfg, "LLM_MODEL", "qwen2.5:7b"):
            bench_uz.apply_model("gemma3:4b")
            self.assertEqual(dotenv_values(self.cfg.ENV)["LLM_MODEL"], "gemma3:4b")
        with (
            patch.object(self.cfg, "OLLAMA", "http://192.168.1.2:11434"),
            patch.object(self.cfg, "MAX_MODEL_B", 14),
        ):
            self.assertEqual([row[2] for row in bench_uz.hosts()], [13, 32])

    def test_agent_specific_models(self):
        llm = self.llm
        sales = {"provider": "gemini", "model": "example-flash"}
        config = {"agent_models": {"sales": dict(**sales, api_key="secret-test-key")}}
        r = self.c.post("/api/settings", json=config)
        self.assertEqual(r.status_code, 200, r.text)
        self.assertNotIn("secret-test-key", r.text)
        self.assertEqual(r.json()["agent_models"], {"sales": sales})
        self.assertTrue(r.json()["cloud_active"])
        self.assertEqual(llm.resolve("archive")[0], "ollama")
        self.assertEqual(llm.resolve("sales"), ("gemini", "example-flash"))
        self.assertNotIn("secret-test-key", str(self.db.setting("agent_models")))
        for bad in ({"root": sales}, {"sales": dict(provider="guess", model="fake")}):
            self.assertEqual(self.c.post("/api/settings", json={"agent_models": bad}).status_code, 422)
        with (
            patch.object(self.cfg, "NO_LLM", False),
            patch.object(
                llm,
                "_cloud",
                AsyncMock(side_effect=['{"question":"Buyurtma qilasizmi?"}', '{"ok":true,"reason":""}']),
            ) as cloud,
        ):
            msg = self.c.post(
                "/api/chat", json={"session_id": "test", "text": "Qora kurtka bormi?"}
            ).json()["reply"]
            self.assertIn("Buyurtma qilasizmi?", msg)
            self.assertIn("350 000", msg)
            self.assertEqual(cloud.await_count, 2)
            self.assertEqual(cloud.await_args_list[0].kwargs["limit"], 80)
        with patch.object(self.cfg, "OFFLINE", True):
            self.assertEqual(llm.resolve("sales")[0], "ollama")
            self.assertFalse(llm.settings()["cloud_active"])
        old = self.c.post("/api/settings", json={"provider": "ollama", "model": "gemma3:4b"}).json()
        self.assertEqual(old["agent_models"], {"sales": sales})
        cleared = self.c.post("/api/settings", json={"agent_models": {}}).json()
        self.assertFalse(cleared["cloud_active"])

    def test_prewarm_both_and_limits(self):
        llm = self.llm
        fake = AsyncMock(
            side_effect=[
                {"message": {"content": ""}},
                {"embeddings": [[0.1]]},
                {"message": {"content": "Hello"}},
            ]
        )
        with patch.object(self.cfg, "NO_LLM", False), patch.object(llm, "_post", fake):
            self.c.portal.call(llm.prewarm)
            self.c.portal.call(llm._local, "qwen2.5:7b", [], None, False, 80)
        self.assertEqual([c.args[1]["keep_alive"] for c in fake.await_args_list], [-1] * 3)
        self.assertTrue(fake.await_args_list[1].args[0].endswith("/api/embed"))
        self.assertEqual(fake.await_args_list[2].args[1]["options"]["num_predict"], 80)

    def test_lan_authentication(self):
        import subprocess
        import sys

        env = dict(os.environ, ALLOW_LAN="1", DASHBOARD_PASSWORD="lan-test", PORT="8101")
        check = """
from backend import network
network.local_ip = lambda: "192.168.1.17"
from backend import config as cfg
from backend.api import app
from fastapi.testclient import TestClient
assert cfg.BIND_HOST == "0.0.0.0"
with TestClient(app, base_url="http://192.168.1.17:8101") as c:
    assert c.get("/api/health").status_code == 401
    assert c.post("/api/login", json={"password":"lan-test"}).is_success
    assert c.get("/api/health").json()["lan_url"] == "http://192.168.1.17:8101/?live"
    assert c.get("/api/health", headers={"host":"192.168.1.18"}).status_code == 400
    assert c.post("/api/demo/simulate", json={"type":"order"}, headers={"origin":"http://other.invalid"}).status_code == 403
"""
        subprocess.run([sys.executable, "-c", check], check=True, env=env)

    def test_lan_and_metrics(self):
        from backend.network import hosts, lan_url

        self.assertIsNone(lan_url(None, 8000))
        self.assertEqual(lan_url("192.168.1.10", 8001), "http://192.168.1.10:8001/?live")
        self.assertNotIn("*", hosts("192.168.1.10"))
        self.assertIn("192.168.1.10", hosts("192.168.1.10"))
        self.assertEqual(self.c.get("/api/health", headers={"host": "other.invalid"}).status_code, 400)
        org = self.db.business()["id"]
        self.db.log(org, "sales", "done", "item", ms=140, retries=1, final=True)
        self.db.log(org, "sales", "done", "item", ms=260, final=True)
        self.db.log(org, "sales", "running", "step")
        self.c.post("/api/demo/simulate", json={"type": "injection"})
        m = self.c.get("/api/demo/metrics").json()
        self.assertEqual((m["avg_response_ms"]["sales"], m["tasks_today"], m["retries"]), (200, 3, 1))
        self.assertEqual(m["injections_blocked"], 1)
        self.assertEqual(m["host"], "database")
        self.c.cookies.clear()
        self.assertEqual(self.c.get("/api/demo/metrics").status_code, 401)

    def test_service_outage_and_recovery(self):
        llm = self.llm
        primary = "http://192.168.0.12:11434"
        backup = self.cfg.LOOPBACK
        self.enterContext(
            patch.multiple(
                self.cfg,
                OLLAMA=primary,
                OLLAMA_FALLBACK_URL=backup,
                LLM_MODEL="qwen3:14b",
                MAX_MODEL_B=14,
                NO_LLM=False,
            )
        )
        calls = []

        async def request(url, payload, **kwargs):
            calls.append(url)
            if url.startswith(primary):
                raise TimeoutError("simulated outage")
            return {"message": {"content": '{"ok":true,"reason":""}'}}

        with patch.object(llm, "_post", request):
            r = self.c.post("/api/chat", json=dict(session_id="fallback", text="Qora kurtka bormi?"))
            self.assertIn("350 000", r.json()["reply"])
            self.assertEqual(calls, [primary + "/api/chat", backup + "/api/chat"])
            self.assertIn("fallback", [row["status"] for row in self.c.get("/api/feed").json()])
            state = self.c.get("/api/health").json()
            self.assertEqual(
                (state["llm"], state["host"], state["model"]), ("fallback", backup, "qwen2.5:7b")
            )
        llm._failed.add((backup, "qwen2.5:7b"))
        with patch.object(llm, "_post", AsyncMock()) as never:
            response = self.c.post("/api/chat", json=dict(session_id="fallback", text="2 ta olaman"))
            self.assertIn("telefon", response.json()["reply"])
            never.assert_not_awaited()
        with (
            patch.object(llm, "local_models", AsyncMock(return_value=["qwen3:14b", "qwen2.5:7b"])),
            patch.object(llm, "_single", AsyncMock(return_value="OK")),
        ):
            self.c.portal.call(llm.probe)
            state = self.c.get("/api/health").json()
            self.assertEqual((state["llm"], state["host"], state["fallback"]), ("ok", primary, False))

    def test_three_second_budget(self):
        llm = self.llm
        self.assertEqual(llm.REMOTE_TIMEOUT, 3)
        primary = "http://192.168.0.8:11434"

        async def slow(host, *args):
            if host == primary:
                await asyncio.sleep(30)
            return "local"

        with patch.object(self.cfg, "OLLAMA", primary), patch.object(llm, "_single", slow):
            start = time.monotonic()
            result = self.c.portal.call(llm._local, "qwen2.5:7b", [], None)
            elapsed = time.monotonic() - start
            self.assertEqual(result, "local")
            self.assertTrue(2.9 < elapsed < 4.5, elapsed)
