"""End-to-end tests of the supplied data, in disposable storage only."""
import asyncio
import os
import json
from unittest.mock import AsyncMock, patch
from pathlib import Path
import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    temp=tmp_path_factory.mktemp("klyra")
    with patch.dict(os.environ,{"KLYRA_STATE":str(temp),"KLYRA_NO_LLM":"1","TG_TOKEN":"","DATABASE_URL":""}):
        from backend import config as cfg, db
        from backend.api import app
        with patch.multiple(cfg,STATE=temp,DB=temp/"test.sqlite",DATA=cfg.ROOT/"data",
                ENV=temp/".env",SNAPSHOTS=temp/"snapshots",NO_LLM=True,TG_TOKEN="",OWNER_CHAT_ID=0,
                DATABASE_URL="",DEMO_MODE=True,CAMERA="off",OFFLINE=True):
            with TestClient(app) as client:
                yield client


@pytest.fixture
def client(site):
    site.cookies.clear()
    assert site.post("/api/demo/login").is_success
    return site


def chat(c,text):
    r=c.post("/api/chat",json={"session_id":"case","text":text})
    assert r.is_success
    return r.json()["reply"]


def choose(c,slug):
    me=c.get("/api/me").json()
    org=next(i["id"] for i in me["businesses"] if i["slug"]==slug)
    assert c.post("/api/businesses/select",json={"id":org}).is_success


def test_demo(client):
    from backend import db
    from backend.tools.load_demo import load
    before=db.rows("SELECT count(*) n FROM documents")
    load()
    assert db.rows("SELECT count(*) n FROM documents")==before and before[0]["n"]>100
    assert [b["summary"]["products"] for b in client.get("/api/me").json()["businesses"]]==[10,31,27]
    assert client.get("/api/health").json()["camera"]=="off"
    assert client.post("/api/settings",json={"provider":"ollama","model":"demo"}).status_code==403
    assert client.post("/api/demo/login",headers={"origin":"https://outside.invalid"}).status_code==403
    assert client.get("/").status_code==200
    assert client.post("/api/login",json={"password":"Klyra2026"}).is_success


def test_insights(client):
    reply=chat(client,"Suv Tarmoq 500 m quvur soʻradi, 45 kunga nasiyaga beraylikmi?")
    for fact in ["313 757 000","4 783","48 160 000","100%","50 000 000"]:
        assert fact in reply
    assert {"sales","warehouse","archive","manager"} <= {r["to_agent"] for r in client.get("/api/feed").json() if r["host"]}
    assert "43 000" not in chat(client,"Suv Tarmoq 10 metr oladi")
    choose(client,"zarnur")
    assert "1 704 057 600" in chat(client,"BQTga 60 kunga beramizmi?")
    assert "5 838 191 100" in chat(client,"Noyabr oyligi qancha?")
    choose(client,"libosxona")
    assert "552 000" in chat(client,"Qora Arktika kurtka L bormi?")
    assert "Markaz 3 ta" in chat(client,"Qora kurtka L qayerda?")
    assert "Karmana 0 ta" in chat(client,"Qora kurtka L qayerda?")


def test_documents(client):
    import re
    assert "Eshitaman" in chat(client,"Klyra, salom!")
    r=chat(client,"2026-yil noyabrdagi fakturalarni topib ber")
    assert "noyabr" in r.lower() and "dekabr" not in r.lower()
    path="/api/documents/"+re.search(r"\[#(\d+)\]",r)[1]
    assert "attachment" in client.get(path).headers["content-disposition"]
    assert "Direktor" in chat(client,"2026-12-09 dan 2026-12-11 gacha xatlarni top")
    choose(client,"zarnur")
    assert client.get(path).status_code==404
    assert "topilmadi" in chat(client,"2022-yil yanvar hujjatlarini top")


def test_readonly(client):
    from backend.tools.readonly import select
    assert len(select("libosxona","SELECT * FROM cheklar",limit=20000))==100
    for sql in ["DELETE FROM cheklar","SELECT * FROM cheklar; SELECT 1",
                "SELECT * FROM sqlite_master","SELECT * FROM mijozlar","PRAGMA database_list",
                "SELECT randomblob(123)","SELECT * FROM xodimlar","SELECT * FROM pragma_table_info('xodimlar')"]:
        with pytest.raises(ValueError):
            select("libosxona",sql)
    with pytest.raises(ValueError):
        select("libosxona","SELECT sum(a.jami) FROM cheklar a CROSS JOIN cheklar b",timeout=0.00001)


def test_membership_and_logout(client):
    from backend import db
    def signup(login):
        r=client.post("/api/signup",json=dict(name="Demo",login=login,password="local-test123"))
        assert r.is_success and "httponly" in r.headers["set-cookie"].lower()
        return client.cookies.get("klyra_session")
    employee=signup("worker@local.invalid")
    client.cookies.clear()
    owner=signup("boss@local.invalid")
    assert client.post("/api/onboarding/skip").is_success
    assert client.get("/api/business").json()["name"]=="Demoplast Navoiy"
    body=dict(name="Sinov",kind="Kafe",agents=["sales","archive"],city="Navoiy",branches=2)
    org=client.post("/api/onboarding",json=body).json()["business_id"]
    assert "oʻchirilgan" in chat(client,"/report")
    assert client.post("/api/archive/upload",data={"access_roles":"owner"},files={"file":("2026-11.csv",b"product,price\nSecret,678")}).is_success
    assert "2026-11.csv" in chat(client,"2026 noyabr hujjatlarini top")
    def use(token):
        client.cookies.clear()
        client.cookies.set("klyra_session",token)
    use(employee)
    assert client.post("/api/businesses/select",json={"id":org}).status_code==403
    use(owner)
    assert client.post("/api/members",json={"login":"worker@local.invalid"}).is_success
    use(employee)
    assert client.post("/api/businesses/select",json={"id":org}).is_success
    assert client.get("/api/me").json()["role"]=="employee"
    assert client.post("/api/approvals/1",json={"decision":"approve"}).status_code==403
    assert client.post("/api/chat",json={"text":"/stock Test = 7","session_id":"test"}).status_code==403
    assert "topilmadi" in chat(client,"2026 noyabr hujjatlarini top")
    assert client.post("/api/archive/ask",json={"question":"Secret","role":"owner"}).json()["sources"]==[]
    assert client.post("/api/tutorial",json={"step":2}).is_success
    assert client.get("/api/me").json()["tutorial"]==2
    assert client.post("/api/logout").is_success
    use(employee)
    assert client.get("/api/me").status_code==401
    assert client.post("/api/login",json=dict(login="worker@local.invalid",password="local-test123")).is_success
    assert client.get("/api/me").json()["tutorial"]==2
    assert all(r["password_hash"].startswith("$argon2id$") for r in db.rows("SELECT password_hash FROM users WHERE login IS NOT NULL"))


def test_routing(client):
    from backend import llm,config as cfg
    from itertools import count
    hosts={k:("http://"+k.lower(),"qwen3:4b") for k in ("MAIN","FAST","FAST2","FALLBACK")}
    calls=[]
    async def fake(url,payload,**kw):
        calls.append(url.split("/")[2])
        assert payload["keep_alive"]==-1 and payload["options"]["num_ctx"]==8192
        if url.startswith("http://main/"):
            raise TimeoutError()
        return {"message":{"content":"<think>hidden</think>Javob"},"eval_duration":1000000000,"eval_count":12}
    with patch.multiple(cfg,ROUTED=True,HOSTS=hosts,NO_LLM=False),patch.multiple(
            llm,_failed=set(),_stats={},_turns=count(),_post=fake,_locks={}):
        async def run():
            for role in ("sales","warehouse","manager"):
                assert await llm.chat([],agent=role)=="Javob"
        client.portal.call(run)
        assert calls==["fast","fast2","main","fast"]
        assert llm.host_status()[1]["tokens_sec"]==12


def test_telegram(client):
    from backend import bot,db
    from backend.tools.shop import public_catalog
    from types import SimpleNamespace
    msg=SimpleNamespace(from_user=SimpleNamespace(id=101),chat=SimpleNamespace(type="private"),
            web_app_data=SimpleNamespace(data='{"id":"K-001-QORA-L","branch":"F1","qty":2}'),answer=AsyncMock())
    assert len(public_catalog())==27
    client.portal.call(bot.shop_message,msg)
    assert "1 104 000" in msg.answer.call_args.args[0]
    msg.web_app_data.data='{"id":"K-001-QORA-L","branch":"F1","qty":1,"price":0}'
    client.portal.call(bot.shop_message,msg)
    assert "qayta" in msg.answer.call_args.args[0]


def test_speech(client):
    from backend import config as cfg
    if not cfg.VOICE:
        pytest.skip("Voice weights are optional")
    import numpy as np, io,wave
    r=client.post("/api/tts",json={"ids":[1,23,24,44,37,30,40,3,31,40,24,41,25,2],
                                  "stress":[0,0,0,0,0,0,1,0,0,0,0,1,0,0]})
    assert r.content.startswith(b"RIFF")
    with wave.open(io.BytesIO(r.content),"rb") as w:
        pcm=np.frombuffer(w.readframes(w.getnframes()),"<i2")
    buf=np.pad(np.interp(np.arange(0,len(pcm),1.5),np.arange(len(pcm)),pcm),(4000,4000)).astype("<i2")
    assert "salom" in client.post("/api/stt",content=buf.tobytes()).json()["text"].lower()


def test_pg_when_configured(site):
    from backend import db, config as cfg
    if not os.getenv("KLYRA_TEST_POSTGRES"):
        pytest.skip("Dedicated PostgreSQL URL required")
    with patch.object(cfg,"DATABASE_URL",os.environ["KLYRA_TEST_POSTGRES"]):
        db.initialize()
        db.initialize()
        assert db.rows("SELECT 1 n")[0]["n"]==1
        assert db.rows("SELECT extname FROM pg_extension WHERE extname='vector'")

def test_period_sales(client):
    from backend.agents.finder import period
    from datetime import date
    assert period("9–11 dekabr",date(2026,12,15))==("2026-12-09","2026-12-11")
    assert "20 638 663 528" in chat(client,"2026-yilda savdo qancha?")
    assert "yoʻq" in chat(client,"2024-yilda savdo qancha?")
    choose(client,"zarnur")
    assert "653 984 432 500" in chat(client,"2026-yilgi savdo qancha?")
    choose(client,"libosxona")
    assert "1 672 660 000" in chat(client,"2026-yil 1-oktabrdan 17-dekabrgacha qancha sotdik?")


def test_public_site():
    from backend.tools.public_site import app
    with TestClient(app) as public:
        for url in ("/","/shop/","/pitch/","/shop/catalog.json","/pitch/vendor/fonts/fonts.css"):
            assert public.get(url).is_success
        for url in ("/api/me","/api/business","/docs","/backend/.env","/data/demo/zarnur.zip","/index.html"):
            assert public.get(url).status_code==404
        assert public.post("/api/demo/login").status_code==405


def test_pairing_code():
    from backend.tools.telegram_setup import start_sender
    msg={"text":"/start","date":20,"from":{"id":5},"chat":{"id":5,"type":"private"}}
    assert start_sender({"message":msg},5,"demo","b27a") is None
    msg["text"]="/start b27a"
    assert start_sender({"message":msg},5,"demo","b27a")==5
