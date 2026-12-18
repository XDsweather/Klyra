"""Klyra Business v0.0.1 HTTP contract. Run one worker on loopback."""

import asyncio
import os
import re
from contextlib import asynccontextmanager
from typing import Literal
from urllib.parse import quote
from zipfile import ZipFile
import json

from fastapi import FastAPI, Form, HTTPException, Query, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import accounts, bot, camera_worker, db, eventbus, llm, security
from . import config as cfg
from .agents.manager import Manager, tree
from .seed import seed
from .voice import router as voice_router


@asynccontextmanager
async def lifespan(app):
    await seed()
    app.state.manager = Manager()
    app.state.logins = security.Limiter()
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
app.include_router(accounts.router)
app.include_router(voice_router)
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
        if path not in accounts.PUBLIC:
            status = await asyncio.to_thread(accounts.lookup_session, request.cookies.get("klyra_session",""))
            error = accounts.bind(request, status)
            if error:
                return JSONResponse({"ok":False}, error)
        length = request.headers.get("content-length", "0")
        if not length.isdecimal() or len(length) > 15:
            return JSONResponse({"ok": False}, 400)
        if int(length) > 13 * 1024 * 1024:
            return JSONResponse({"ok": False}, 413)
    r = await call_next(request)
    if protected:
        r.headers["Cache-Control"] = "no-store"
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["X-Frame-Options"] = "DENY"
    r.headers["Referrer-Policy"] = "no-referrer"
    r.headers["Permissions-Policy"] = "camera=(), microphone=(self)"
    r.headers["Content-Security-Policy"] = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                                            "img-src 'self' data: blob:; frame-ancestors 'none'; base-uri 'none'; object-src 'none'")
    return r


class Simulation(BaseModel):
    type: Literal["no_helmet", "no_vest", "restricted_zone", "injection", "order", "low_stock"]


@app.post("/api/demo/simulate")
async def simulate(body: Simulation):
    from .demo import simulate_event

    if not cfg.DEMO_MODE or (db.current_org.get() and not db.demo_slug(oid())):
        raise HTTPException(403, "Demo mode only")
    return await simulate_event(app.state.manager, body.type)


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
    data = db.feed(oid(), after_id)
    if db.current_role.get() != "owner":
        for row in data:
            row["text"] = "Agent vazifasi"
    return data


@app.get("/api/alerts")
async def alerts(limit: int = Query(20, ge=1, le=500)):
    return db.alerts(oid(), limit)


@app.get("/api/orders")
async def orders(limit: int = Query(20, ge=1, le=500)):
    return db.orders(oid(), limit) if db.current_role.get()=="owner" else []


@app.get("/api/approvals")
async def approvals():
    return db.approvals(oid()) if db.current_role.get() == "owner" else []


@app.post("/api/approvals/{id}")
async def decide(id: int, body: Choice):
    return {"ok": 0 < id < 2**63 and db.decide(oid(), id, body.decision == "approve")}


@app.post("/api/chat")
async def chat(body: Chat):
    privileged = db.current_role.get() == "owner"
    owner = privileged and body.text.startswith("/")
    if not privileged and body.text.lower().startswith("/stock") and "=" in body.text:
        raise HTTPException(403)
    uid = str(db.current_user.get() or db.current_session.get())
    result = await app.state.manager.chat(
        "web:" + uid + ":" + body.session_id, body.text, owner, "owner" if privileged else "staff",
        {"dashboard": True}
    )
    return {"reply": result["reply"], "task_id": result["task_id"]}


@app.post("/api/onboard")
async def onboard(
    file: UploadFile, name: str = Form(), type: str = Form(), tone: str = Form(), hours: str = Form()
):
    from .onboarding import onboard_file

    if db.current_user.get():
        raise HTTPException(403)
    n, agents = await onboard_file(file, name, type, tone, hours)
    return dict(ok=True, products_count=n, agents=agents)


@app.post("/api/archive/upload")
async def upload(file: UploadFile, access_roles: str = Form()):
    from .agents.archive import upload_document

    from .onboarding import import_if_catalog
    org = oid()
    catalog = await import_if_catalog(file, org)
    count = await upload_document(org, file, access_roles)
    if catalog:
        db.replace_catalog(org, catalog)
    return dict(ok=True, chunks=count)


@app.post("/api/archive/ask")
async def ask(body: Ask):
    role = body.role if db.current_role.get() == "owner" else "staff"
    r = await app.state.manager.chat(
        "web:archive:" + str(db.current_session.get()) + role, "/ask " + body.question, True, role
    )
    return {"answer": r["reply"], "sources": r["sources"]}


@app.get("/api/documents/{did}")
def original_document(did: int):
    from pathlib import Path
    if not 0<did<2**63:
        raise HTTPException(404)
    result=db.rows("SELECT title,file_path,access_roles_json FROM documents WHERE org_id=? AND id=?",oid(),did)
    role="owner" if db.current_role.get()=="owner" else "staff"
    if not result or role not in json.loads(result[0]["access_roles_json"]):
        raise HTTPException(404)
    file=result[0]
    name=file["file_path"]
    if name.startswith("demo/"):
        folder,source,member=name.split("/",2)
        if source!=db.demo_slug(oid())+".zip":
            raise HTTPException(404)
        with ZipFile(cfg.DATA/folder/source) as arc:
            return Response(arc.read(member),media_type="application/octet-stream",
                headers={"Content-Disposition":"attachment; filename*=UTF-8''"+quote(file["title"])})
    if not name or Path(name).name!=name:
        raise HTTPException(404)
    return FileResponse(cfg.STATE/"documents"/name,media_type="application/octet-stream",filename=file["title"])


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
        hosts=llm.host_status(),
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
    @app.get("/")
    async def home():
        return FileResponse(cfg.ROOT / "static/landing.html")

    app.mount("/static", StaticFiles(directory=cfg.ROOT / "static"), name="static")
    app.mount("/", StaticFiles(directory=cfg.ROOT / "static", html=True), name="dashboard")
else:

    @app.get("/")
    async def no_dashboard():
        return HTMLResponse("Klyra Business v0.0.1 · API tayyor. Boshqaruv paneli hali ulanmagan.")
