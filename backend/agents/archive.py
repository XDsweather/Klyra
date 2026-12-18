"""Local extractive RAG. SQL applies tenant and role filters before ranking."""

import asyncio
from openpyxl import load_workbook
import io
import re
import uuid
from pathlib import Path

import numpy as np
from docx import Document
from docx.oxml.ns import qn
from fastapi import HTTPException
from pypdf import PdfReader

from .. import config as cfg
from .. import db, llm, security
from ..onboarding import check_zip, read_upload
from .base import Result, SubAgent


def extract(raw: bytes, suffix: str, max_chunks=300) -> list[tuple]:
    if suffix == ".pdf":
        reader = PdfReader(io.BytesIO(raw))
        if reader.is_encrypted or len(reader.pages) > 150:
            raise ValueError("Invalid PDF")
        pages = [p.extract_text() or "" for p in reader.pages]
    elif suffix == ".docx":
        check_zip(raw)
        doc = Document(io.BytesIO(raw))
        pages = [""]
        for p in doc.element.body.iter(qn("w:p")):
            if p.xpath("./w:pPr/w:pageBreakBefore") and pages[-1].strip():
                pages.append("")
            for e in p.iter():
                if e.tag == qn("w:br") and e.get(qn("w:type")) == "page":
                    pages.append("")
                elif e.tag == qn("w:t"):
                    pages[-1] += e.text or ""
                elif e.tag in (qn("w:br"), qn("w:tab")):
                    pages[-1] += " "
            pages[-1] += "\n"
    elif suffix == ".xlsx":
        check_zip(raw)
        book = load_workbook(io.BytesIO(raw), read_only=True, data_only=True, keep_links=False)
        pages = []
        try:
            for sheet in book.worksheets[:30]:
                if (sheet.max_row or 0) > 20000 or (sheet.max_column or 0) > 150:
                    raise ValueError("Sheet too large")
                lines = [sheet.title]
                for i, row in enumerate(sheet.values):
                    if i >= 20000 or len(row) > 150:
                        raise ValueError("Sheet too large")
                    lines.append(" | ".join(str(x) if x is not None else "" for x in row))
                pages.append("\n".join(lines))
        finally:
            book.close()
    elif suffix in (".csv", ".json", ".eml", ".txt", ".md"):
        pages = [raw.decode("utf-8-sig").replace("\x00", "")]
    else:
        raise ValueError("Expected XLSX, CSV, PDF or DOCX")
    out = []
    for n, page in enumerate(pages, 1):
        text = page.strip()
        for start in range(0, len(text), 700):
            chunk = text[start : start + 800].strip()
            if chunk:
                out.append((n, chunk))
            if start + 800 >= len(text):
                break
    if not out or len(out) > max_chunks:
        raise ValueError("Empty or excessive content")
    return out


async def ingest(org: int, title: str, raw: bytes, roles: list) -> int:
    if not roles or not set(roles) <= cfg.ROLES:
        raise ValueError("Invalid role")
    title = Path(title.replace("\\", "/")).name[:160]
    suffix = Path(title).suffix.lower()
    chunks = await asyncio.to_thread(extract, raw, suffix)
    vectors = []
    for start in range(0, len(chunks), 24):
        batch = chunks[start : start + 24]
        try:
            result = await asyncio.wait_for(
                llm.embed(["search_document: " + s for _, s in batch]), timeout=15
            )
        except asyncio.TimeoutError:
            result = [None] * len(batch)
        vectors.extend(np.array(x, dtype=np.float32).tobytes() if x else None for x in result)
    folder = cfg.STATE / "documents"
    folder.mkdir(mode=0o700, exist_ok=True)
    path = folder / (uuid.uuid4().hex + suffix)
    path.write_bytes(raw)
    try:
        db.add_document(org, title, path.name, roles, [(n, s, v) for (n, s), v in zip(chunks, vectors)])
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return len(chunks)


async def upload_document(org, file, access_roles):
    if Path(file.filename or "").suffix.lower() not in {".csv", ".xlsx", ".pdf", ".docx"}:
        raise HTTPException(422, "XLSX, CSV, PDF yoki DOCX faylini tanlang.")
    data = await read_upload(file)
    try:
        return await ingest(
            org, file.filename or "", data, sorted(set(x.strip() for x in access_roles.split(",")))
        )
    except Exception as e:
        raise HTTPException(422, "Invalid document or access roles") from e


def terms(text: str) -> set:
    ignored = set(
        "necha nechi kun qancha nima qaysi va uchun haqida muddati ayting qanday bormi bor mi "
        "в и сколько дней на по какой это о что у как можно ли".split()
    )
    raw = re.findall(r"[\w]+", security.norm(text))
    mapping = {
        "отпуск": "tatil",
        "трудов": "mehnat",
        "договор": "shartnoma",
        "приказ": "buyruq",
        "оплачиваем": "haq",
        "сотрудник": "xodim",
    }
    tokens = set()
    for w in raw:
        if w in ignored or len(w) < 3:
            continue
        if w.startswith("tatil"):
            w = "tatil"
        w = next((val for key, val in mapping.items() if w.startswith(key)), w)
        tokens.add(w[:6])
    return tokens


async def retrieve(org, role, question):
    if cfg.DATABASE_URL:
        vec = (await llm.embed(["search_query: " + question]))[0]
        if vec:
            hit = best_match(db.readable(org, role, vec), question, np.array(vec, dtype=np.float32))
            if hit:
                return hit
        return best_match(db.readable(org, role), question, None)
    accessible = db.readable(org, role)
    keys = terms(question)
    if not accessible or not keys:
        return None
    vector = None
    if any(r["embedding"] for r in accessible):
        emb = (await llm.embed(["search_query: " + question]))[0]
        if emb:
            vector = np.array(emb, dtype=np.float32)
    return best_match(accessible, question, vector)


def best_match(accessible, question, vector):
    keys = terms(question)
    if not keys:
        return None
    matches = []
    for row in accessible:
        sim = 0
        if row["embedding"] and vector is not None:
            v = np.frombuffer(row["embedding"], dtype=np.float32)
            if v.shape == vector.shape:
                sim = float(v @ vector / (np.linalg.norm(v) * np.linalg.norm(vector) + 1e-9))
        haystack = security.norm(row["text"])
        if not sim and not any(key in haystack for key in keys) and not re.search("[а-я]", haystack):
            continue
        for snippet in re.split(r"(?<=[.!?])\s+|\n+", row["text"]):
            if security.guard(snippet) != "safe":
                continue
            overlap = keys & terms(snippet)
            if not overlap or len(overlap) / len(keys) < 0.65:
                continue
            if re.search(r"necha|qancha|сколько", question.lower()) and not re.search(r"\d", snippet):
                continue
            score = len(overlap) / len(keys) + sim * 0.25
            matches.append((score, row, snippet.strip()))
    if not matches:
        return None
    return max(matches, key=lambda x: x[0])[1:]


def draft_bytes(title, excerpt, source, page):
    doc = Document()
    doc.add_heading(title, 0)
    doc.add_paragraph("LOYIHA · Ko‘rib chiqish uchun")
    doc.add_paragraph(excerpt)
    doc.add_paragraph(f"Asos · {source}, {page}-bet")
    doc.add_paragraph("Mas’ul __________________     Sana ______________")
    stream = io.BytesIO()
    doc.save(stream)
    return stream.getvalue()


class Archive(SubAgent):
    name = "archive"
    description = "Answer internal document questions with access-checked quotations"
    tools = {"read": db.readable}

    async def run(self, t):
        cmd, _, question = t.text.partition(" ")
        hit = await retrieve(t.org, t.role, question)
        if not hit:
            return Result(t.say("Hujjatda topilmadi", "В документе не найдено"), {"sources": []})
        row, text = hit
        title, page = row["title"], row["page"]
        source = dict(title=title, page=page)
        data = {"chunk": row["id"], "sources": [source], "quote": text}
        citation = f"[{title}, " + t.say(f"{page}-bet", f"стр. {page}") + "]"
        if cmd == "/draft" and t.owner:
            payload = dict(title=question[:100], excerpt=text, source=title, page=page)
            summary = "Hujjat loyihasi · " + question[:100]
            return Result(
                summary + "\n" + text + " " + citation,
                data,
                [dict(action="draft_document", summary=summary, payload=payload)],
            )
        return Result(text + " " + citation, data)

    def check(self, t, r):
        if not r.data.get("sources"):
            return (
                ""
                if r.output in ("Hujjatda topilmadi", "В документе не найдено") and not r.actions
                else "No source"
            )
        src = r.data["sources"][0]
        for row in db.readable(t.org, t.role):
            if (
                row["id"] == r.data["chunk"]
                and row["page"] == src["page"]
                and row["title"] == src["title"]
                and r.data["quote"] in row["text"]
                and r.data["quote"] in r.output
            ):
                return ""
        return "Source inaccessible"
