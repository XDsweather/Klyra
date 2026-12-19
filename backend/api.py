"""Klyra Business v0.0.1 HTTP contract. Run one worker on loopback."""

import asyncio
import hashlib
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
from pydantic import BaseModel, ConfigDict, Field, field_validator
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
    app.state.session_users = {}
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
        if request.method == "POST":
            origin = request.headers.get("origin")
            host = request.headers.get("host", "")
            if origin not in (None, "http://" + host, "https://" + host):
                return JSONResponse({"ok": False}, 403)
        if path not in ("/api/login", "/api/register", "/api/logout") and not path.startswith("/api/table/"):
            token = request.cookies.get("klyra_session", "")
            if db.get_session(token) is None:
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
    model_config = ConfigDict(str_strip_whitespace=True)
    password: str = Field(max_length=256)
    contact: str = Field("", max_length=160)


class Register(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=2, max_length=80)
    contact: str = Field(min_length=5, max_length=160)
    password: str = Field(min_length=6, max_length=256)


class BusinessSetup(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=2, max_length=120)
    type: str = Field(min_length=2, max_length=120)
    tone: str = Field(min_length=2, max_length=120)
    hours: str = Field(min_length=3, max_length=120)
    template: Literal["clothes", "cafe", "factory", "warehouse"] = "clothes"
    seed_demo: bool = False


STARTER_CATALOGS = {
    "clothes": [
        ("Qora kurtka", "Kurtka", 350000, 12, "S, M, L, XL · Qishki issiq"),
        ("Oq futbolka", "Futbolka", 95000, 18, "M, L, XL · 100% paxta"),
        ("Ko‘k jinsi", "Shim", 220000, 6, "30, 32, 34 · Klassik"),
        ("Sport krossovka", "Oyoq kiyim", 480000, 5, "40–44 · Yengil taglik"),
    ],
    "cafe": [
        ("Lag‘mon", "Issiq taom", 34000, 15, "Mol go‘shti va qo‘lbola xamir"),
        ("Osh (palov)", "Issiq taom", 38000, 20, "To‘y oshi, qo‘shimcha tuxum bilan"),
        ("Somsa", "Pishiriq", 12000, 25, "Tandirda pishirilgan go‘shtli"),
        ("Kapuchino", "Ichimlik", 22000, 30, "250 ml · Arabica donlari"),
    ],
    "factory": [
        ("Metall profil 40×40", "Prokat", 85000, 40, "6 metr · 2 mm devor qalinligi"),
        ("Himoya kaskasi", "PPE", 65000, 15, "Sariq, sertifikatlangan"),
        ("Signal jileti", "PPE", 35000, 22, "Nur qaytaruvchi chiziqli"),
        ("Sanoat bo‘yog‘i (10L)", "Xomashyo", 290000, 8, "Zangga qarshi qoplama"),
    ],
    "warehouse": [
        ("Karton quti (L)", "Qadoqlash", 14000, 120, "60×40×40 sm · 3 qavatli"),
        ("Streych plyonka", "Qadoqlash", 78000, 24, "500 mm · 2 kg rulon"),
        ("Skotch (48mm)", "Sarflovchi", 12000, 50, "Shaffof, 60 metr"),
        ("Yorliq lentasi", "Sarflovchi", 26000, 10, "Termo-printer uchun"),
    ],
}


def _hash_password(password: str, salt_hex: str | None = None) -> tuple[str, str]:
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return digest.hex(), salt.hex()


def _issue_session(response: Response, user: dict | None = None):
    token = secrets.token_urlsafe(32)
    db.save_session(token, time.time() + 28800, user)
    response.set_cookie("klyra_session", token, httponly=True, samesite="strict", max_age=28800)


class Choice(BaseModel):
    decision: Literal["approve", "reject"]


class OrderStatusUpdate(BaseModel):
    status: Literal["confirmed", "done", "cancelled"]


class ProductCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=120)
    category: str = Field(min_length=1, max_length=120)
    price: int = Field(ge=0, le=10**12)
    stock: int = Field(ge=0, le=10**7)
    description: str = Field("", max_length=600)

    @field_validator("name", "category", "description")
    @classmethod
    def no_formula_injection(cls, v: str) -> str:
        if v and v.startswith(("=", "+", "-", "@")):
            raise ValueError("Formula prefix is not allowed")
        return v


class ProductStockDelta(BaseModel):
    delta: int = Field(ge=-100000, le=100000)


class BusinessProfileUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=2, max_length=120)
    type: str = Field(min_length=2, max_length=120)
    tone: str = Field(min_length=2, max_length=120)
    hours: str = Field(min_length=3, max_length=120)


class OllamaConnect(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    url: str = Field(min_length=4, max_length=200)
    model: str = Field("", max_length=120)


class SupabaseConnect(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    url: str = Field(min_length=8, max_length=256)
    service_key: str = Field("", max_length=2048)


class TelegramConnect(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    token: str = Field("", max_length=256)
    owner_chat_id: int = Field(0, ge=0, le=2**53)


class Chat(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    session_id: str = Field(min_length=1, max_length=128)
    text: str = Field(min_length=1, max_length=2000)
    mode: Literal["customer", "owner"] | None = None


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


@app.post("/api/register")
async def register(body: Register, request: Request, response: Response):
    client_host = request.client.host if request.client else "local"
    if not app.state.logins.allow(client_host, 20):
        return JSONResponse({"ok": False, "detail": "Juda ko‘p urinish. Bir daqiqadan so‘ng urining."}, 429)
    contact = body.contact.lower().strip()
    if db.account_by_contact(contact):
        return JSONResponse({"ok": False, "detail": "Bu email yoki telefon allaqachon ro‘yxatdan o‘tgan."}, 409)
    pw_hash, salt = _hash_password(body.password)
    try:
        acct = db.create_account(body.name.strip(), contact, pw_hash, salt)
    except Exception:
        return JSONResponse({"ok": False, "detail": "Hisob yaratib bo‘lmadi."}, 409)
    user = {"name": acct["name"], "contact": acct["contact"]}
    _issue_session(response, user)
    return {"ok": True, "user": user, "needs_business": True}


@app.post("/api/login")
async def login(body: Login, request: Request, response: Response):
    client_host = request.client.host if request.client else "local"
    if not app.state.logins.allow(client_host, 20):
        return JSONResponse({"ok": False}, 429)
    contact = body.contact.lower().strip()
    if contact:
        acct = db.account_by_contact(contact)
        if not acct:
            return JSONResponse({"ok": False}, 401)
        candidate, _ = _hash_password(body.password, acct["salt"])
        if not hmac.compare_digest(candidate, acct["password_hash"]):
            return JSONResponse({"ok": False}, 401)
        user = {"name": acct["name"], "contact": acct["contact"]}
        _issue_session(response, user)
        return {"ok": True, "user": user}
    if not cfg.PASSWORD or not hmac.compare_digest(body.password.encode(), cfg.PASSWORD.encode()):
        return JSONResponse({"ok": False}, 401)
    _issue_session(response)
    return {"ok": True}


@app.post("/api/logout")
async def logout(request: Request, response: Response):
    token = request.cookies.get("klyra_session", "")
    db.delete_session(token)
    response.delete_cookie("klyra_session")
    return {"ok": True}


@app.get("/api/me")
async def me(request: Request):
    token = request.cookies.get("klyra_session", "")
    session = db.get_session(token)
    user = session["user"] if session else None
    if user:
        return {"ok": True, "user": user, "is_demo": False}
    return {"ok": True, "user": {"name": "Demo egasi", "contact": ""}, "is_demo": True}


@app.post("/api/business/setup")
async def setup_business(body: BusinessSetup):
    from .agents.marketing import Marketing
    from .seed import prompts

    catalog = STARTER_CATALOGS[body.template]
    rules = prompts(body.name, body.type, body.tone, body.hours)
    org = db.create_business(body.name, body.type, body.tone, body.hours, catalog, rules)
    db.log(org, "manager", "done", f"AI xodim tayyor · {body.name} · {len(catalog)} ta mahsulot")
    if body.seed_demo:
        prods = db.products(org)
        if prods:
            p0 = prods[0]
            cid = db.customer(org, "demo:welcome")["id"]
            db.place_order(
                org,
                cid,
                "Aziza (namuna)",
                "+998900000001",
                [{"name": p0["name"], "qty": 1, "price": p0["price"]}],
                p0["price"],
                "uz",
            )
            post_text = Marketing().post(p0)
            tid = db.log(org, "marketing", "needs_approval", post_text, final=True)
            db.propose(
                org,
                tid,
                "publish_post",
                f"Reklama · {p0['name']}",
                {"product_id": p0["id"], "text": post_text, "price": p0["price"]},
            )
    return {"ok": True, "products_count": len(catalog), "agents": list(rules)}


@app.get("/api/business")
async def business():
    return db.business()


@app.post("/api/business/profile")
async def update_business_profile(body: BusinessProfileUpdate):
    try:
        updated = db.update_business(oid(), body.name, body.type, body.tone, body.hours)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    return {"ok": True, "business": updated}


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


@app.post("/api/orders/{id}/status")
async def update_order_status(id: int, body: OrderStatusUpdate):
    ok = 0 < id < 2**63 and db.set_order_status(oid(), id, body.status)
    return {"ok": ok, "status": body.status}


@app.get("/api/products")
async def products():
    return db.products(oid())


@app.post("/api/products")
async def create_product(body: ProductCreate):
    try:
        item = db.add_product(oid(), body.name, body.category, body.price, body.stock, body.description)
    except ValueError as exc:
        raise HTTPException(422, "Bu mahsulot nomi katalogda allaqachon mavjud") from exc
    except Exception as exc:
        raise HTTPException(422, "Mahsulot qo‘shib bo‘lmadi") from exc
    return {"ok": True, "product": item}


@app.post("/api/products/import")
async def import_products_merge(file: UploadFile):
    from .onboarding import parse_catalog, read_upload

    if not (file.filename or "").lower().endswith(".xlsx"):
        raise HTTPException(422, "Faqat .xlsx fayl qabul qilinadi")
    raw = await read_upload(file)
    try:
        catalog = await asyncio.to_thread(parse_catalog, raw)
    except Exception as exc:
        raise HTTPException(422, "Excel fayl formati noto‘g‘ri") from exc
    org = oid()
    added, updated = db.merge_products(org, catalog)
    db.log(org, "warehouse", "done", f"Excel yangilandi · +{added} yangi, {updated} yangilandi")
    return {"ok": True, "added": added, "updated": updated, "products_count": added + updated}


@app.post("/api/products/{pid}")
async def update_product(pid: int, body: ProductCreate):
    import json

    from .security import norm

    org = oid()
    items = db.products(org)
    cur = next((p for p in items if p["id"] == pid), None)
    if not cur:
        raise HTTPException(404, "Mahsulot topilmadi")
    new_norm = norm(body.name)
    if any(p["id"] != pid and norm(p["name"]) == new_norm for p in items):
        raise HTTPException(422, "Bu mahsulot nomi katalogda allaqachon mavjud")
    attrs = {"description": body.description} if body.description else {}
    with db.connection() as c:
        c.execute(
            "UPDATE products SET name=?, category=?, price=?, stock=?, attributes_json=? WHERE id=? AND business_id=?",
            (body.name, body.category, body.price, body.stock, json.dumps(attrs, ensure_ascii=False), pid, org),
        )
        delta = body.stock - int(cur["stock"])
        if delta != 0:
            c.execute(
                "INSERT INTO inventory_ledger(product_id,delta,reason,created_at) VALUES(?,?,?,datetime('now'))",
                (pid, delta, "owner_edit"),
            )
    updated = next(p for p in db.products(org) if p["id"] == pid)
    return {"ok": True, "product": updated}


@app.post("/api/products/{pid}/stock")
async def adjust_product_stock(pid: int, body: ProductStockDelta):
    org = oid()
    found = [p for p in db.products(org) if p["id"] == pid]
    if not found:
        raise HTTPException(404, "Mahsulot topilmadi")
    cur = found[0]
    new_stock = max(0, int(cur["stock"]) + body.delta)
    try:
        updated = db.adjust(org, pid, cur["stock"], new_stock)
    except ValueError as exc:
        raise HTTPException(409, "Qoldiq o‘zgardi, qayta urining") from exc
    return {"ok": True, "product": {"id": pid, **updated}}


@app.get("/api/products/template.xlsx")
async def product_template():
    import io

    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "Catalog"
    ws.append(["name", "category", "price", "stock", "description"])
    ws.append(["Namuna mahsulot 1", "Kategoriya", 50000, 10, "Qisqa tavsif"])
    ws.append(["Namuna mahsulot 2", "Kategoriya", 120000, 3, "Kam qoldiq namunasi"])
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return Response(
        buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="klyra_katalog_namuna.xlsx"'},
    )


@app.get("/api/approvals")
async def approvals():
    return db.approvals(oid())


@app.post("/api/approvals/{id}")
async def decide(id: int, body: Choice):
    return {"ok": 0 < id < 2**63 and db.decide(oid(), id, body.decision == "approve")}


@app.post("/api/chat")
async def chat(body: Chat):
    if body.mode == "customer":
        result = await app.state.manager.chat(
            "web:" + body.session_id, body.text, False, "staff", {}
        )
        return {"reply": result["reply"], "task_id": result["task_id"]}
    low = body.text.lower()
    is_slash = body.text.startswith("/")
    is_owner_query = not is_slash and bool(
        re.search(
            r"bazada|ombor|qoldiq|nechta\s+(?:mahsulot|taom|tovar)|(?:mahsulot|taom|tovar)\w*\s+(?:soni|nechta|qancha)|"
            r"qancha\s+(?:mahsulot|taom|tovar)|jami\s+(?:mahsulot|taom|tovar)|"
            r"остаток|остатки|склад|сколько\s+товар|hisobot|bugungi\s+tushum|отч[её]т",
            low,
        )
    )
    owner = body.mode == "owner" or is_slash or is_owner_query
    extra = {"internal": True} if (is_owner_query or body.mode == "owner") else {}
    result = await app.state.manager.chat(
        "web:" + body.session_id, body.text, owner, "owner" if owner else "staff", extra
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


@app.get("/api/db/status")
async def db_status():
    from . import supabase_sync

    return supabase_sync.status()


@app.get("/api/integrations")
async def get_integrations():
    from . import supabase_sync

    return {
        "ollama": {
            "url": cfg.OLLAMA,
            "model": llm.local_default(),
            "status": await llm.health(),
            "is_remote": cfg.has_remote(),
            "models": [m for m in await llm.local_models(cfg.OLLAMA) if "embed" not in m.lower()],
        },
        "supabase": {
            **supabase_sync.status(),
            "url": os.getenv("SUPABASE_URL", "").strip(),
            "key_set": bool(
                os.getenv("SUPABASE_SERVICE_KEY", "").strip()
                or os.getenv("SUPABASE_SECRET_KEY", "").strip()
            ),
        },
        "telegram": {
            "bot": eventbus.services["telegram"],
            "token_set": bool(os.getenv("TG_TOKEN", "").strip()),
            "owner_chat_id": cfg.OWNER_CHAT_ID or 0,
        },
    }


def _clean_ollama_url(raw: str) -> str:
    from .tools.set_gpu_host import parse_host

    s = re.sub(r"/api/tags/?$", "", raw.strip(), flags=re.I).rstrip("/")
    if s in (cfg.LOOPBACK, "http://localhost:11434", "local"):
        return cfg.LOOPBACK
    return parse_host(s)


@app.post("/api/integrations/ollama/test")
async def test_ollama_connection(body: OllamaConnect):
    try:
        target = _clean_ollama_url(body.url)
    except ValueError as exc:
        raise HTTPException(422, "Faqat lokal (127.0.0.1) yoki ichki LAN IPv4 manzil ruxsat etiladi") from exc
    models = await llm.local_models(target)
    return {"ok": bool(models), "url": target, "models": models}


def _pick_ollama_model(requested: str, models: list[str]) -> str:
    if not models:
        return requested
    chat_models = [m for m in models if "embed" not in m.lower()] or models
    if requested and (requested in models or f"{requested}:latest" in models):
        return requested
    for pref in ("qwen2.5:14b", "qwen2.5:7b", "qwen3:8b", "qwen3:4b-instruct", "qwen3:4b", "gemma3:4b", "llama3.1:8b"):
        if pref in chat_models or f"{pref}:latest" in chat_models:
            return pref if pref in chat_models else f"{pref}:latest"
    return chat_models[0]


@app.post("/api/integrations/ollama")
async def save_ollama_connection(body: OllamaConnect):
    try:
        target = _clean_ollama_url(body.url)
    except ValueError as exc:
        raise HTTPException(422, "Faqat lokal (127.0.0.1) yoki ichki LAN IPv4 manzil ruxsat etiladi") from exc
    cfg.write_env("OLLAMA_URL", target)
    cfg.OLLAMA = target
    cfg.OLLAMA_URL = target
    llm._failed.clear()
    models = await llm.local_models(target)
    req_model = (body.model or llm.local_default() or "").strip()
    chosen = _pick_ollama_model(req_model, models)
    if chosen and cfg.valid_model(chosen, limit=32):
        cfg.write_env("LLM_MODEL", chosen)
        cfg.LLM_MODEL = chosen
        db.set_setting("llm", {"provider": "ollama", "model": chosen})
    return {
        "ok": True,
        "url": target,
        "online": bool(models),
        "models": models,
        "model": chosen,
        "auto_switched": bool(models and req_model and chosen != req_model),
    }


@app.post("/api/integrations/supabase")
async def save_supabase_connection(body: SupabaseConnect):
    from urllib.parse import urlparse

    from . import supabase_sync

    parsed = urlparse(body.url.strip().rstrip("/"))
    if parsed.scheme != "https" or not parsed.hostname:
        raise HTTPException(422, "Supabase URL https:// bilan boshlanishi kerak")
    clean_url = body.url.strip().rstrip("/")
    cfg.write_env("SUPABASE_URL", clean_url)
    if body.service_key:
        if not body.service_key.isprintable():
            raise HTTPException(422, "Noto‘g‘ri kalit")
        cfg.write_env("SUPABASE_SERVICE_KEY", body.service_key)
    return {"ok": True, **supabase_sync.status()}


@app.post("/api/integrations/telegram")
async def save_telegram_connection(body: TelegramConnect):
    if body.token:
        if not re.fullmatch(r"\d+:[a-zA-Z0-9_-]{20,}", body.token):
            raise HTTPException(422, "Telegram bot token formati noto‘g‘ri")
        cfg.write_env("TG_TOKEN", body.token)
        if not cfg.OFFLINE:
            cfg.TG_TOKEN = body.token
    if body.owner_chat_id:
        cfg.write_env("OWNER_CHAT_ID", str(body.owner_chat_id))
        cfg.OWNER_CHAT_ID = body.owner_chat_id
    return {
        "ok": True,
        "token_set": bool(os.getenv("TG_TOKEN", "").strip()),
        "owner_chat_id": cfg.OWNER_CHAT_ID or 0,
        "restart_required": bool(body.token),
    }


class TableOrderItem(BaseModel):
    product_id: int = Field(ge=1)
    qty: int = Field(ge=1, le=50)


class TableOrder(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    table: int = Field(ge=1, le=200)
    customer_name: str = Field(default="Mehmon", max_length=60)
    items: list[TableOrderItem] = Field(min_length=1, max_length=30)


class TableReserve(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    table: int = Field(ge=1, le=200)
    name: str = Field(min_length=1, max_length=60)
    phone: str = Field(min_length=5, max_length=30)
    time: str = Field(min_length=3, max_length=30)
    guests: int = Field(default=2, ge=1, le=30)


class TableWaiter(BaseModel):
    table: int = Field(ge=1, le=200)
    note: str = Field(default="", max_length=120)


@app.get("/api/table/menu")
async def table_menu():
    biz = db.business()
    if not biz:
        return {"business": None, "products": []}
    return {
        "business": {"name": biz["name"], "type": biz["type"], "hours": biz["hours"]},
        "products": [
            {
                "id": p["id"],
                "name": p["name"],
                "category": p["category"],
                "price": p["price"],
                "stock": p["stock"],
                "description": p.get("description") or "",
            }
            for p in db.products(biz["id"])
            if p["stock"] > 0
        ],
    }


@app.post("/api/table/order")
async def table_order(body: TableOrder):
    import json

    biz = db.business()
    if not biz:
        raise HTTPException(404, "Biznes topilmadi")
    org = biz["id"]
    catalog = {p["id"]: p for p in db.products(org)}
    line_items = []
    total = 0
    for it in body.items:
        prod = catalog.get(it.product_id)
        if not prod:
            raise HTTPException(404, "Mahsulot topilmadi")
        if it.qty > prod["stock"]:
            raise HTTPException(409, f"{prod['name']} yetarli emas (qoldiq: {prod['stock']})")
        line_items.append({"name": prod["name"], "qty": it.qty, "price": prod["price"]})
        total += prod["price"] * it.qty
    cname = f"{body.customer_name or 'Mehmon'} (Stol #{body.table})"
    tg_id = f"table:{body.table}"
    with db.connection() as c:
        c.execute(
            "INSERT OR IGNORE INTO customers(business_id,tg_id,name,phone,language,notes,last_seen) VALUES(?,?,?,?,?,?,datetime('now'))",
            (org, tg_id, cname, "", "uz", "{}"),
        )
        cust_id = c.execute(
            "SELECT id FROM customers WHERE business_id=? AND tg_id=?", (org, tg_id)
        ).fetchone()["id"]
        oid_new = c.execute(
            "INSERT INTO orders(business_id,customer_id,items_json,total,status,created_at,customer_name) VALUES(?,?,?,?,?,datetime('now'),?)",
            (org, cust_id, json.dumps(line_items, ensure_ascii=False), total, "new", cname),
        ).lastrowid
    summary = ", ".join(f"{x['name']} × {x['qty']}" for x in line_items)
    db.log(org, "sales", "done", f"QR buyurtma · Stol #{body.table}: {summary} ({total:,} so‘m)".replace(",", " "), final=True)
    eventbus.emit("order", text=f"Stol #{body.table} — {summary}")
    return {"ok": True, "order_id": oid_new, "total": total, "table": body.table}


@app.post("/api/table/reserve")
async def table_reserve(body: TableReserve):
    import json

    biz = db.business()
    if not biz:
        raise HTTPException(404, "Biznes topilmadi")
    org = biz["id"]
    msg = f"Stol #{body.table} band qilindi: {body.name} ({body.phone}) · {body.guests} kishi · {body.time}"
    with db.connection() as c:
        c.execute(
            "INSERT INTO events(business_id,source,type,payload_json,snapshot_path,created_at) VALUES(?,?,?,?,?,datetime('now'))",
            (org, "table_qr", "reservation", json.dumps({"text": msg, "table": body.table, "time": body.time, "guests": body.guests}, ensure_ascii=False), ""),
        )
    db.log(org, "sales", "done", msg, final=True)
    eventbus.emit("alert", text=msg)
    return {"ok": True, "message": msg}


@app.post("/api/table/waiter")
async def table_waiter(body: TableWaiter):
    import json

    biz = db.business()
    if not biz:
        raise HTTPException(404, "Biznes topilmadi")
    org = biz["id"]
    msg = f"Ofitsant chaqirildi · Stol #{body.table}" + (f" ({body.note})" if body.note else "")
    with db.connection() as c:
        c.execute(
            "INSERT INTO events(business_id,source,type,payload_json,snapshot_path,created_at) VALUES(?,?,?,?,?,datetime('now'))",
            (org, "table_qr", "waiter_call", json.dumps({"text": msg, "table": body.table}, ensure_ascii=False), ""),
        )
    db.log(org, "manager", "done", msg, final=True)
    eventbus.emit("alert", text=msg)
    return {"ok": True, "message": msg}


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
