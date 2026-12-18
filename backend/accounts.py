"""Local credentials, revocable sessions and per-request organization membership."""
import asyncio
import hashlib
import hmac
import json
import re
import secrets
import time
from typing import Literal

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from . import config as cfg, db
from .seed import prompts
from .tools.load_demo import AGENTS

router = APIRouter(prefix="/api")
hasher = PasswordHasher()
LIFETIME = 8*60*60
PUBLIC = {"/api/login", "/api/signup", "/api/demo/login", "/api/start"}
NO_ORG = {"/api/me", "/api/logout", "/api/businesses", "/api/businesses/select",
          "/api/onboarding/skip", "/api/onboarding", "/api/health", "/api/settings"}
OWNER_POST = {"/api/settings", "/api/archive/upload", "/api/demo/simulate",
              "/api/onboard", "/api/members"}


def normalize(value):
    value = value.strip().casefold()
    if re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
        return value
    if re.fullmatch(r"\+?[\d ()-]+", value):
        digits = re.sub(r"\D", "", value)
        if 9 <= len(digits) <= 15:
            return digits
    raise HTTPException(422, "Telefon raqami yoki email manzilini tekshiring.")


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def demo_id():
    if cfg.DEMO_MODE:
        result = db.rows("SELECT id FROM businesses WHERE slug='demoplast'")
        if result:
            return result[0]["id"]


def available(user):
    return db.rows("""SELECT b.id,b.name,b.type,d.slug,d.city,d.branches,d.summary,d.enabled,
       coalesce(m.role,'owner') role FROM businesses d JOIN business b ON b.id=d.id
       LEFT JOIN business_members m ON m.business_id=b.id AND m.user_id=?
       WHERE m.user_id IS NOT NULL OR (d.slug IS NOT NULL AND ?=1 AND NOT EXISTS (SELECT 1 FROM business_members restricted JOIN businesses b2 ON restricted.business_id=b2.id WHERE restricted.user_id=? AND b2.slug IS NOT NULL))
       ORDER BY CASE WHEN m.user_id IS NOT NULL THEN 0 ELSE 1 END, b.id""", user,int(cfg.DEMO_MODE),user)


def issue(request, response, user=None, org=None):
    token = secrets.token_urlsafe(32)
    stamp = int(time.time())
    with db.connection(True) as con:
        con.execute("DELETE FROM sessions WHERE expires<=? OR digest=?",
                    (stamp,digest(request.cookies.get("klyra_session",""))))
        con.execute("INSERT INTO sessions(digest,user_id,business_id,expires) VALUES(?,?,?,?)",
                    (digest(token),user,org,stamp+LIFETIME))
    response.set_cookie("klyra_session",token,max_age=LIFETIME,httponly=True,samesite="strict",
                        secure=request.url.scheme=="https")
    return {"ok": True}


def lookup_session(token):
    key = digest(token)
    found = db.rows("""SELECT s.user_id,s.business_id,m.role,d.slug FROM sessions s
                   LEFT JOIN businesses d ON d.id=s.business_id
                   LEFT JOIN business_members m ON m.user_id=s.user_id AND m.business_id=s.business_id
                   WHERE digest=? AND expires>?""",key,int(time.time()))
    return key,found


def bind(request, session):
    key, found = session
    if not found:
        return 401
    row = found[0]
    user, org = row["user_id"], row["business_id"]
    if org and not row["role"] and not (cfg.DEMO_MODE and row["slug"]):
        return 403
    if request.method=="POST" and request.headers.get("sec-fetch-site")=="cross-site":
        return 403
    if user and not org and request.url.path not in NO_ORG:
        return 403
    role = row["role"] or "owner"
    db.current_session.set(key)
    db.current_user.set(user)
    db.current_role.set(role)
    db.current_org.set(org)
    path = request.url.path
    if request.method == "POST":
        if role != "owner" and (path in OWNER_POST or path.startswith("/api/approvals/")):
            return 403
        if path == "/api/settings" and (user or org):
            # Settings are machine-wide. Only the local administrator configures them.
            return 403
        if row["slug"] and path in ("/api/archive/upload","/api/onboard"):
            return 403
    if role != "owner" and path.startswith(("/api/archive/drafts/", "/snapshots/")):
        return 403
    return None


class Login(BaseModel):
    login: str = Field("",max_length=180)
    password: str = Field(max_length=256)


class Signup(Login):
    name: str = Field(min_length=1,max_length=100)
    password: str = Field(min_length=8,max_length=256)


def allow(request):
    if not request.app.state.logins.allow(request.client.host,20):
        raise HTTPException(429,"Bir daqiqadan keyin qayta urining.")


@router.get("/start")
def start():
    return {"demo":bool(demo_id())}


@router.post("/signup")
async def signup(body:Signup,request:Request,response:Response):
    allow(request)
    login = normalize(body.login)
    if not body.name.strip() or not body.password.strip():
        raise HTTPException(422)
    encoded = await asyncio.to_thread(hasher.hash,body.password)
    with db.connection(True) as con:
        row = con.execute("""INSERT INTO users(name,login,password_hash) VALUES(?,?,?)
                        ON CONFLICT(login) DO NOTHING RETURNING id""",(body.name.strip(),login,encoded)).fetchone()
    if not row:
        raise HTTPException(409,"Bu hisob mavjud. Kirish tugmasini bosing.")
    return issue(request,response,row[0],demo_id())


@router.post("/login")
async def login(body:Login,request:Request,response:Response):
    allow(request)
    if not body.login:
        if cfg.DEMO_MODE and demo_id() and hmac.compare_digest(body.password.encode(),cfg.DEMO_PASSWORD.encode()):
            return issue(request,response,org=demo_id())
        if cfg.PASSWORD and hmac.compare_digest(body.password.encode(),cfg.PASSWORD.encode()):
            return issue(request,response,org=demo_id() if cfg.PASSWORD=="klyra2026" else None)
    else:
        rows = db.rows("SELECT id,password_hash FROM users WHERE login=?",normalize(body.login))
        if rows:
            try:
                await asyncio.to_thread(hasher.verify, rows[0]["password_hash"],body.password)
                user = rows[0]["id"]
                choices = available(user)
                return issue(request,response,user,choices[0]["id"] if choices else None)
            except VerificationError:
                pass
    return JSONResponse({"ok":False},401)


@router.post("/demo/login")
def demo_login(request:Request,response:Response):
    allow(request)
    org = demo_id()
    if not org:
        raise HTTPException(403)
    return issue(request,response,org=org)


@router.post("/logout")
def logout(response:Response):
    db.execute("DELETE FROM sessions WHERE digest=?",db.current_session.get())
    response.delete_cookie("klyra_session")
    return {"ok":True}


def progress():
    user = db.current_user.get()
    if user:
        rows = db.rows("SELECT step FROM tutorial_progress WHERE user_id=? AND role=?", user,db.current_role.get())
        return rows[0]["step"] if rows else 0
    return db.rows("SELECT tutorial FROM sessions WHERE digest=?",db.current_session.get())[0]["tutorial"]


@router.get("/me")
def me():
    uid = db.current_user.get()
    choices = available(uid)
    selected = db.current_org.get()
    for item in choices:
        item["summary"] = json.loads(item["summary"])
        item["enabled"] = json.loads(item["enabled"])
    return dict(registered=bool(uid),role=db.current_role.get(),business_id=selected,
                businesses=choices,tutorial=progress(),voice=cfg.VOICE,admin=not (uid or selected))


class Tutorial(BaseModel):
    step: int = Field(ge=0,le=5)


@router.post("/tutorial")
def tutorial(body:Tutorial):
    user = db.current_user.get()
    if user:
        db.execute("""INSERT INTO tutorial_progress VALUES(?,?,?)
                   ON CONFLICT(user_id,role) DO UPDATE SET step=excluded.step""", user,db.current_role.get(),body.step)
    else:
        db.execute("UPDATE sessions SET tutorial=? WHERE digest=?",body.step,db.current_session.get())
    return {"ok":True}


class Switch(BaseModel):
    id: int = Field(gt=0,lt=2**63)


def switch(org):
    db.execute("UPDATE sessions SET business_id=? WHERE digest=?",org,db.current_session.get())
    return {"ok":True,"business_id":org}


@router.post("/businesses/select")
def choose(body:Switch):
    if not any(item["id"]==body.id for item in available(db.current_user.get())):
        raise HTTPException(403)
    return switch(body.id)


@router.post("/onboarding/skip")
def skip():
    org = demo_id()
    if not org:
        raise HTTPException(409,"Demo rejimi oʻchirilgan.")
    return choose(Switch(id=org))


class Profile(BaseModel):
    name: str = Field(min_length=1,max_length=100)
    kind: Literal["Zavod","Doʻkon","Kafe","Xizmat","Boshqa"]
    city: str = Field("",max_length=80)
    branches: int = Field(1,ge=1,le=10000)
    agents: list[Literal["sales","warehouse","archive","reporter","marketing"]] = Field(default_factory=lambda: AGENTS.copy())
    tone: str = Field("Samimiy",max_length=100)
    hours: str = Field("09:00–21:00",max_length=80)


@router.post("/onboarding")
def onboard(body:Profile):
    uid = db.current_user.get()
    if not uid or not body.name.strip():
        raise HTTPException(403)
    info = (body.name.strip(),body.kind,body.tone,body.hours)
    org = db.create_business(*info, [], prompts(*info), activate=False, member=uid,
               metadata=dict(city=body.city.strip(),branches=body.branches,enabled=sorted(set(body.agents))))
    return switch(org)


class Member(BaseModel):
    login: str = Field(max_length=180)


@router.post("/members")
def member(body:Member):
    user,org = db.current_user.get(),db.current_org.get()
    if not user or not db.rows("SELECT 1 FROM business_members WHERE user_id=? AND business_id=? AND role='owner'",user,org):
        raise HTTPException(403)
    target = db.rows("SELECT id FROM users WHERE login=?",normalize(body.login))
    if not target or target[0]["id"]==user:
        raise HTTPException(404,"Boshqa roʻyxatdan oʻtgan hisobni kiriting.")
    db.execute("INSERT INTO business_members VALUES(?,?,'employee') ON CONFLICT DO NOTHING",target[0]["id"],org)
    return {"ok":True}
