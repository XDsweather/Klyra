"""Klyra Business v0.0.1 HTTP contract. Run one worker on loopback."""

import asyncio
import hmac
import os
import re
import secrets
import time
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, Form, HTTPException, Query, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import bot, camera_worker, db, eventbus, llm, security
from . import config as cfg
from .agents.manager import Manager, tree
from .seed import seed


@asynccontextmanager
async def lifespan(app):
    await seed()
    app.state.manager = Manager()
    app.state.logins = security.Limiter()
    app.state.tokens = {}
    eventbus.reset()
    services = [
        eventbus.dispatch(app.state.manager, bot),
        bot.run(app.state.manager),
        camera_worker.watchdog(),
        llm.watchdog(),
    ]
    if os.getenv("KLYRA_PREWARMED") != "1":
        services.append(llm.prewarm())
    jobs = [asyncio.create_task(coro) for coro in services]
    try:
        yield
    finally:
        for job in jobs:
            job.cancel()
        await asyncio.gather(*jobs, return_exceptions=True)


class PlainResponse(JSONResponse):
    def render(self, content):
        return security.plain(super().render(content).decode("utf-8")).encode("utf-8")


app = FastAPI(
    default_response_class=PlainResponse,
    title="Klyra Business",
    version="0.0.1",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=cfg.network.hosts(cfg.LAN_IP))


@app.exception_handler(RequestValidationError)
async def invalid_body(request, exc):
    # A validation response must never echo keys, passwords or customer messages.
    return JSONResponse({"ok": False}, 422)


@app.middleware("http")
async def authenticate(request: Request, call_next):
    path = request.url.path
    protected = path.startswith(("/api/", "/snapshots/"))
    if protected:
        if request.method == "POST" and request.headers.get("origin") not in (
            None,
            "http://" + request.headers.get("host", ""),
        ):
            return JSONResponse({"ok": False}, 403)
        if path != "/api/login":
            token = request.cookies.get("klyra_session", "")
            if app.state.tokens.get(token, 0) < time.monotonic():
                return JSONResponse({"ok": False}, 401)
        length = request.headers.get("content-length", "0")
        if not length.isdecimal() or len(length) > 15:
            return JSONResponse({"ok": False}, 400)
        if int(length) > 13 * 1024 * 1024:
            return JSONResponse({"ok": False}, 413)
    r = await call_next(request)
    if protected:
        r.headers["Cache-Control"] = "no-store"
    r.headers["X-Content-Type-Options"] = "nosniff"
    return r


class Simulation(BaseModel):
    type: Literal["no_helmet", "no_vest", "restricted_zone", "injection", "order", "low_stock"]


@app.post("/api/demo/simulate")
async def simulate(body: Simulation):
    from .demo import simulate_event

    if not cfg.DEMO_MODE:
        raise HTTPException(403, "Demo mode only")
    return await simulate_event(app.state.manager, body.type)


class Login(BaseModel):
    password: str = Field(max_length=256)


class Choice(BaseModel):
    decision: Literal["approve", "reject"]


class Chat(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    session_id: str = Field(min_length=1, max_length=128)
    text: str = Field(min_length=1, max_length=2000)


class Ask(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=1500)
    role: Literal["owner", "manager", "warehouse", "staff"]


class ModelChoice(BaseModel):
    provider: str
    model: str = Field(min_length=1, max_length=120)
    api_key: str | None = Field(None, max_length=2048)


def oid():
    return db.business()["id"]


class Settings(BaseModel):
    provider: str | None = None
    model: str | None = Field(None, min_length=1, max_length=120)
    api_key: str | None = Field(None, max_length=2048)
    agent_models: dict[str, ModelChoice] | None = None


@app.post("/api/login")
async def login(body: Login, request: Request, response: Response):
    if not app.state.logins.allow(request.client.host, 20):
        return JSONResponse({"ok": False}, 429)
    if not cfg.PASSWORD or not hmac.compare_digest(body.password.encode(), cfg.PASSWORD.encode()):
        return JSONResponse({"ok": False}, 401)
    token = secrets.token_urlsafe(32)
    stamp = time.monotonic()
    app.state.tokens = {k: v for k, v in app.state.tokens.items() if v > stamp}
    app.state.tokens[token] = stamp + 28800
    response.set_cookie("klyra_session", token, httponly=True, samesite="strict", max_age=28800)
    return {"ok": True}


@app.get("/api/business")
async def business():
    return db.business()


@app.get("/api/demo/metrics")
async def demo_metrics():
    return {**db.metrics(oid()), **llm.runtime()}


@app.get("/api/stats")
async def stats():
    return db.stats(oid())


@app.get("/api/feed")
async def feed(after_id: int = Query(0, ge=0, le=2**63 - 1)):
    return db.feed(oid(), after_id)


@app.get("/api/alerts")
async def alerts(limit: int = Query(20, ge=1, le=500)):
    return db.alerts(oid(), limit)


@app.get("/api/orders")
async def orders(limit: int = Query(20, ge=1, le=500)):
    return db.orders(oid(), limit)


@app.get("/api/approvals")
async def approvals():
    return db.approvals(oid())


@app.post("/api/approvals/{id}")
async def decide(id: int, body: Choice):
    return {"ok": 0 < id < 2**63 and db.decide(oid(), id, body.decision == "approve")}


@app.post("/api/chat")
async def chat(body: Chat):
    owner = body.text.startswith("/")
    result = await app.state.manager.chat(
        "web:" + body.session_id, body.text, owner, "owner" if owner else "staff"
    )
    return {"reply": result["reply"], "task_id": result["task_id"]}


@app.post("/api/onboard")
async def onboard(
    file: UploadFile, name: str = Form(), type: str = Form(), tone: str = Form(), hours: str = Form()
):
    from .onboarding import onboard_file

    n, agents = await onboard_file(file, name, type, tone, hours)
    return dict(ok=True, products_count=n, agents=agents)


@app.post("/api/archive/upload")
async def upload(file: UploadFile, access_roles: str = Form()):
    from .agents.archive import upload_document

    count = await upload_document(oid(), file, access_roles)
    return dict(ok=True, chunks=count)


@app.post("/api/archive/ask")
async def ask(body: Ask):
    r = await app.state.manager.chat(
        "web:archive:" + body.role, "/ask " + body.question, True, body.role
    )
    return {"answer": r["reply"], "sources": r["sources"]}


@app.get("/api/archive/drafts/{aid}")
async def download_draft(aid: int):
    from .agents.archive import draft_bytes

    data = db.approved_draft(oid(), aid) if 0 < aid < 2**63 else None
    if not data:
        raise HTTPException(404)
    return Response(
        await asyncio.to_thread(draft_bytes, **data),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="Klyra-{aid}.docx"'},
    )


@app.get("/api/agents/tree")
async def agents():
    return tree()


@app.get("/api/settings")
async def get_settings():
    return llm.settings()


@app.post("/api/settings")
async def settings(body: Settings):
    try:
        overrides = (
            None
            if body.agent_models is None
            else {k: v.model_dump() for k, v in body.agent_models.items()}
        )
        return llm.configure(body.provider, body.model, body.api_key, overrides)
    except (ValueError, OSError) as exc:
        raise HTTPException(422, "Invalid provider, model or configuration") from exc


@app.get("/api/health")
async def health():
    return dict(
        llm=await llm.health(),
        **llm.runtime(),
        camera=eventbus.services["camera"],
        camera_source=eventbus.services["camera_source"],
        lan_url=cfg.network.lan_url(cfg.LAN_IP, cfg.PORT),
        bot=eventbus.services["telegram"],
    )


@app.get("/snapshots/{filename}")
async def snapshot(filename: str):
    if not re.fullmatch(r"[a-f0-9]{32}\.jpg", filename) or not db.has_snapshot(oid(), filename):
        raise HTTPException(404)
    path = cfg.SNAPSHOTS / filename
    if not path.is_file():
        raise HTTPException(404)
    return FileResponse(path, media_type="image/jpeg")


# No writes to the frontend checkout, including before the merge.
if (cfg.ROOT / "pitch").is_dir():

    @app.get("/pitch")
    async def pitch_redirect():
        return RedirectResponse("/pitch/", status_code=307)

    app.mount("/pitch", StaticFiles(directory=cfg.ROOT / "pitch", html=True), name="pitch")
else:

    @app.get("/pitch")
    @app.get("/pitch/")
    async def no_pitch():
        return HTMLResponse("Klyra Business · Taqdimot hali ulanmagan.")


if (cfg.ROOT / "static").is_dir():
    app.mount("/static", StaticFiles(directory=cfg.ROOT / "static"), name="static")
    app.mount("/", StaticFiles(directory=cfg.ROOT / "static", html=True), name="dashboard")
else:

    @app.get("/")
    async def no_dashboard():
        return HTMLResponse("Klyra Business v0.0.1 · API tayyor. Boshqaruv paneli hali ulanmagan.")
