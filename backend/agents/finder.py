"""Search original files by title/content date and words within the current access scope."""
import re
import json
from datetime import date, timedelta
from .. import security,db

MONTHS = "yanvar fevral mart aprel may iyun iyul avgust sentabr oktabr noyabr dekabr".split()
TYPES = {"faktura": r"faktura|счет.фактура|\bhf\b","shartnoma":"shartnoma|договор",
         "xat":r"eml\b","hisobot":"hisobot|отч[её]т","buyurtma":"buyurtma|заказ"}


def wants_documents(text):
    text = security.norm(text)
    return bool(re.search(r"hujjat|faktura|shartnoma|arxiv|xatlar|fayl|документ",text)
                or re.search(r"\b(topib|top|izla|qidir)\b",text) and any(m in text for m in MONTHS))


def period(text,today):
    years = re.findall(r"20\d{2}",text)
    year = int(years[-1]) if years else today.year
    if "otgan oy" in text:
        prev=today.replace(day=1)-timedelta(days=1)
        return prev.strftime("%Y-%m"),prev.strftime("%Y-%m")
    if "shu oy" in text or "bu oy" in text:
        return today.strftime("%Y-%m"),today.strftime("%Y-%m")
    if "kecha" in text or "bugun" in text:
        d=today-timedelta(days=int("kecha" in text))
        return d.isoformat(),d.isoformat()
    dates = re.findall(r"(20\d\d)[-./](\d{1,2})(?:[-./](\d{1,2}))?",text)
    alt = re.findall(r"\b(\d{1,2})[./-](\d{1,2})[./-](20\d\d)",text)
    if alt:
        dates=[(y,m,d) for d,m,y in alt]
    keys=[f"{y}-{int(m):02d}"+(f"-{int(d):02d}" if d else "") for y,m,d in dates]
    matches = list(re.finditer(r"(?:(?<!\d)(\d{1,2})\s*[- ]?\s*)?("+"|".join(MONTHS)+")",text))
    for match in matches:
        day = match[1]
        keys.append(f"{year}-{MONTHS.index(match[2])+1:02d}"+(f"-{int(day):02d}" if day else ""))
    span=re.search(r"\b(\d{1,2})\s*(?:dan|[-–])\s*(\d{1,2})\s*[- ]?("+"|".join(MONTHS)+")", text)
    if span:
        keys.extend(f"{year}-{MONTHS.index(span[3])+1:02d}-{int(day):02d}" for day in span.group(1,2))
    if keys:
        return min(keys), max(keys)
    return (str(year),str(year)) if years else ("","")


def find_documents(org,role,query):
    text=security.norm(query).replace("oktyabr","oktabr").replace("sentyabr","sentabr")
    details=db.rows("SELECT summary FROM businesses WHERE id=?",org)
    base = json.loads(details[0]["summary"]).get("date") if details else None
    today=date.fromisoformat(base) if base else date.today()
    lo,hi=period(text,today)
    kind=next((v for k,v in TYPES.items() if k in text),None)
    docs=db.rows("""SELECT d.id,d.title,d.access_roles_json,d.file_path,d.uploaded_at,
        (SELECT c.text FROM chunks c WHERE c.document_id=d.id ORDER BY c.id LIMIT 1) excerpt
        FROM documents d WHERE d.org_id=? ORDER BY d.id DESC""",org)
    hits=[]
    searchwords=[w for w in re.findall("[a-z]+",text) if len(w)>2 and
                 not w.startswith(tuple(MONTHS)+tuple(TYPES)+("top","ber","izla","klira","iltimos","yubor","shuni","menga","oqib","qani","chiq","qidir","hujjat","fayl",
                 "arxiv","uchun","shu","period","oralig","davr","oy","yil","menga","orasida","dan","gacha","dagi","klyra","otgan","kerak","hamma","barcha","chiqar","korsat","bugun","kecha"))]
    for doc in docs:
        if role not in json.loads(doc["access_roles_json"]):
            continue
        title=security.norm(doc["title"]).replace("_"," ")
        snippet=security.norm(doc["excerpt"] or "")
        if kind and not re.search(kind,title):
            continue
        if searchwords and not all(w in title+" "+snippet for w in searchwords):
            continue
        first,last=period(title,today)
        if title.endswith(".json"):
            continue
        if (not first or len(first)==4) and not title.endswith((".csv",".xlsx")):
            further=period(snippet[:350],today)
            if further[0] and len(further[0])>len(first):
                first,last=further
        if not first and not doc["file_path"].startswith("demo/"):
            first=last=doc["uploaded_at"][:10]
        if lo and (not first or last[:len(lo)]<lo or first[:len(hi)]>hi):
            continue
        hits.append((last,doc["title"],doc["id"]))
    if not hits:
        return "Bu shartlarga mos hujjat topilmadi. Davr yoki fayl nomini aniqlashtiring."
    names = [f"• {title} [#{did}]" for _,title,did in sorted(hits,reverse=True)[:8]]
    return f"{len(hits)} ta hujjat topdim." + (" Eng soʻnggi 8 tasi" if len(hits)>8 else "")+"\n"+"\n".join(names)
