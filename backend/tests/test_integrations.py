"""Isolated tests for uploads, access filters, approval gating and camera rules."""

import io
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from docx import Document
from fastapi.testclient import TestClient
from openpyxl import Workbook


def book(rows=None):
    w = Workbook()
    w.active.append(["name", "category", "price", "stock", "description"])
    for row in rows or [["Lag‘mon", "Taom", 34000, 12, "Mol go‘shti"]]:
        w.active.append(row)
    out = io.BytesIO()
    w.save(out)
    return out.getvalue()


def document():
    doc = Document()
    doc.add_paragraph("Ichki qoidalar")
    doc.add_page_break()
    doc.add_paragraph("Maxsus bonus 7315 so‘m.")
    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()


class Integrations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        os.environ.update(
            KLYRA_STATE=cls.tmp.name,
            KLYRA_DATA=cls.tmp.name + "/none",
            KLYRA_NO_LLM="1",
            TG_TOKEN="",
            DEMO_MODE="true",
            KLYRA_NO_CAMERA="1",
            DASHBOARD_PASSWORD="test",
        )
        from backend import config as cfg
        from backend.api import app

        cfg.STATE = Path(cls.tmp.name)
        cfg.DB = cfg.STATE / "test.sqlite"
        cfg.SNAPSHOTS = cfg.STATE / "snapshots"
        cfg.ENV = cfg.STATE / ".env"
        cls.c = TestClient(app).__enter__()
        assert cls.c.post("/api/login", json={"password": "test"}).status_code == 200

    @classmethod
    def tearDownClass(cls):
        cls.c.__exit__(None, None, None)
        cls.tmp.cleanup()

    def test_archive(self):
        upload = self.c.post(
            "/api/archive/upload",
            files={"file": ("Order.docx", document())},
            data={"access_roles": "owner,warehouse"},
        )
        self.assertEqual(upload.json(), {"ok": True, "chunks": 2})

        def ask(role):
            return self.c.post(
                "/api/archive/ask", json={"question": "Maxsus bonus qancha?", "role": role}
            ).json()

        self.assertEqual(ask("staff"), dict(answer="Hujjatda topilmadi", sources=[]))
        self.assertEqual(ask("warehouse")["sources"], [dict(title="Order.docx", page=2)])
        self.assertIn("7315", ask("owner")["answer"])
        unsupported = self.c.post(
            "/api/archive/ask", json={"question": "Mehnat sug‘urtasi qancha?", "role": "owner"}
        )
        self.assertEqual(unsupported.json(), dict(answer="Hujjatda topilmadi", sources=[]))
        self.c.post("/api/chat", json=dict(session_id="draft", text="/draft Maxsus bonus"))
        aid = self.c.get("/api/approvals").json()[0]["id"]
        path = f"/api/archive/drafts/{aid}"
        self.assertEqual(self.c.get(path).status_code, 404)
        self.assertTrue(self.c.post(f"/api/approvals/{aid}", json={"decision": "approve"}).json()["ok"])
        self.assertFalse(self.c.post(f"/api/approvals/{aid}", json={"decision": "reject"}).json()["ok"])
        file = self.c.get(path)
        self.assertIn("7315", Document(io.BytesIO(file.content)).paragraphs[2].text)

    def test_pdf(self):
        from pypdf import PdfWriter
        from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

        writer = PdfWriter()
        page = writer.add_blank_page(width=300, height=250)
        font = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }
        )
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
        )
        content = DecodedStreamObject()
        content.set_data(b"BT /F1 11 Tf 20 190 Td (Uskuna kafolati 42 oy.) Tj ET")
        page[NameObject("/Contents")] = content
        stream = io.BytesIO()
        writer.write(stream)
        res = self.c.post(
            "/api/archive/upload",
            files={"file": ("Machine.pdf", stream.getvalue())},
            data={"access_roles": "warehouse"},
        )
        self.assertEqual(res.json(), {"ok": True, "chunks": 1})
        output = self.c.post(
            "/api/archive/ask", json={"question": "Uskuna kafolati qancha?", "role": "warehouse"}
        ).json()
        self.assertIn("42 oy", output["answer"])
        self.assertEqual(output["sources"], [{"title": "Machine.pdf", "page": 1}])

    def test_camera(self):
        import numpy as np

        from backend import db
        from backend.api import app
        from backend.camera_worker import Cooldown, snapshot, violations

        frame = np.zeros((200, 200, 3), dtype=np.uint8)
        people = [(30, 20, 160, 180)]
        flags = violations(people, [], frame.shape, "09:00-19:00", datetime(2026, 1, 1, 20))
        self.assertEqual(flags, {"no_helmet", "no_vest", "after_hours", "restricted_zone"})
        self.assertEqual(
            violations(
                people,
                [("helmet", 90, 25), ("vest", 90, 100)],
                frame.shape,
                "21:00-05:00",
                datetime(2026, 1, 1, 22),
            ),
            {"restricted_zone"},
        )
        cool = Cooldown()
        self.assertEqual(len(cool.accept(flags, 0)), 4)
        self.assertEqual(cool.accept(flags, 29), [])
        self.assertEqual(len(cool.accept(flags, 30)), 4)
        photo = snapshot(frame, people)
        self.c.portal.call(app.state.manager.camera, db.business()["id"], "no_helmet", photo)
        target = next(a for a in self.c.get("/api/alerts").json() if a["type"] == "no_helmet")
        self.assertEqual(self.c.get(target["snapshot_url"]).headers["content-type"], "image/jpeg")

    def test_ledger(self):
        import numpy as np

        from backend import db
        from backend.api import app
        from backend.camera_worker import snapshot

        org = db.business()["id"]

        def send(text):
            return self.c.post("/api/chat", json={"text": text, "session_id": "ledger"}).json()

        send("/stock Qora kurtka = 2")
        self.assertEqual(self.c.get("/api/alerts").json()[0]["type"], "low_stock")
        self.assertEqual(db.discrepancies(org), [])
        send("/post kurtka")
        req = self.c.get("/api/approvals").json()[0]
        send("/stock Qora kurtka = 0")
        self.assertFalse(
            self.c.post(f"/api/approvals/{req['id']}", json={"decision": "approve"}).json()["ok"]
        )
        # Deliberately simulate a count imported outside the order ledger.
        db.execute("UPDATE products SET stock=9 WHERE business_id=? AND name='Qora kurtka'", org)
        self.assertEqual(len(db.discrepancies(org)), 1)
        photo = snapshot(np.zeros((160, 180, 3), dtype=np.uint8), [(10, 10, 140, 130)])
        self.c.portal.call(app.state.manager.camera, org, "restricted_zone", photo)
        self.assertEqual(self.c.get("/api/alerts").json()[0]["type"], "stock_mismatch")
        self.assertEqual(self.c.get("/api/feed").json()[-1]["to_agent"], "reporter")
        send("/stock Qora kurtka = 12")
        self.assertFalse(db.discrepancies(org))

    def test_settings(self):
        from unittest.mock import AsyncMock, patch

        from backend import config as cfg
        from backend import db, llm

        original = self.c.get("/api/settings").json()
        with (
            patch.dict(os.environ, {}),
            patch.object(cfg, "NO_LLM", False),
            patch.object(cfg, "OFFLINE", False),
        ):
            key = "test-value-123"
            r = self.c.post("/api/settings", json=dict(provider="openai", model="test", api_key=key))
            self.assertNotIn(key, r.text)
            self.assertTrue(r.json()["key_set"] and r.json()["cloud_active"])
            self.assertNotIn(key, str(db.setting("llm")))
            if os.name == "posix":
                self.assertEqual(cfg.ENV.stat().st_mode & 0o777, 0o600)
            else:
                self.assertTrue(cfg.ENV.is_file() and key in cfg.ENV.read_text())
            with (
                patch("backend.llm._cloud", AsyncMock(side_effect=ValueError("unavailable"))),
                patch("backend.llm._local", AsyncMock(return_value="{ok:true}")),
            ):
                reply = self.c.portal.call(
                    llm.chat_json, llm.message("test", "test"), llm.obj(ok={"type": "boolean"})
                )
                self.assertEqual(reply, {"ok": True})
            self.c.post("/api/settings", json={"provider": "ollama", "model": original["model"]})
            self.assertEqual(self.c.get("/api/settings").json(), original)

    def test_onboard(self):
        form = dict(name="Sinov kafe", type="Kafe", tone="Samimiy", hours="10:00-23:00")

        def post(content):
            return self.c.post("/api/onboard", files={"file": ("menu.xlsx", content)}, data=form)

        before = self.c.get("/api/business").json()
        for bad in [b"no", book([["Test", "A", 15, -4, ""]]), book([["Test", "A", 8.5, 3, ""]])]:
            self.assertEqual(post(bad).status_code, 422)
            self.assertEqual(self.c.get("/api/business").json(), before)
        self.assertEqual(post(book()).json()["products_count"], 1)
        self.assertIn(
            "34 000",
            self.c.post("/api/chat", json=dict(session_id="a", text="Lag'mon bormi?")).json()["reply"],
        )
        self.assertFalse(self.c.get("/api/orders").json())
        self.assertFalse(
            self.c.post(
                "/api/archive/ask", json=dict(role="owner", question="Mehnat ta'tili necha kun?")
            ).json()["sources"]
        )


if __name__ == "__main__":
    unittest.main()
