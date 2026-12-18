"""Import three bundled, fictional company snapshots. No external scripts or SQL dumps run."""
import asyncio
import csv
import hashlib
import io
import logging
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from zipfile import ZipFile

from backend import config as cfg, db
from backend.agents.archive import extract
from backend.seed import prompts
from backend.tools.readonly import snapshot, select

DEMOS = {
    "demoplast": ("Demoplast Navoiy", "Quvur zavodi", 1, "2026-12-15"),
    "zarnur": ("Zarnur Industrial", "Sanoat korxonasi", 0, "2026-12-15"),
    "libosxona": ("Libosxona", "Kiyim doʻkoni", 3, "2026-12-17"),
}
AGENTS = ["sales", "warehouse", "archive", "reporter", "marketing"]


def make_snapshot(slug, arc):
    path = snapshot(slug)
    if path.exists():
        return
    tmp = path.with_suffix(".part")
    tmp.unlink(missing_ok=True)
    if slug != "zarnur":
        tmp.write_bytes(arc.read(next(n for n in arc.namelist() if n.endswith(".sqlite"))))
    with closing(sqlite3.connect(tmp)) as con:
        con.execute("PRAGMA trusted_schema=OFF")
        if slug == "zarnur":
            with con:
                for name in arc.namelist():
                    if not name.startswith("11_CSV_eksport/") or not name.endswith(".csv"):
                        continue
                    table = Path(name).stem
                    with arc.open(name) as binary:
                        reader = csv.reader(io.TextIOWrapper(binary, encoding="utf-8-sig", newline=""))
                        cols = next(reader)
                        if not all(re.fullmatch("[a-zA-Z_][a-zA-Z_0-9]*", s) for s in [table, *cols]):
                            raise ValueError("Invalid CSV header")
                        # Keep codes and leading zeroes in the original form.
                        numeric = {"soni", "miqdor", "jami", "narx", "narx_qqssiz", "summa",
                                   "hisoblangan", "qolga", "brak", "sifatli", "soat", "tannarx"}
                        fields = ",".join('"' + k + '" ' + ("NUMERIC" if k in numeric else "TEXT") for k in cols)
                        con.execute(f'CREATE TABLE "{table}" ({fields})')
                        placeholders = ",".join("?" for k in cols)
                        con.executemany(f'INSERT INTO "{table}" VALUES ({placeholders})', reader)
        if con.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("Corrupt snapshot")
    tmp.replace(path)


def catalog(slug):
    if slug == "demoplast":
        sql = """SELECT nomi,liniya,narx_01_10_dan,qoldiq_15_12_2026,birlik
                 FROM mahsulotlar JOIN v_ombor_qoldiq USING(kod) ORDER BY kod"""
    elif slug == "libosxona":
        sql = """SELECT m.nomi, m.kategoriya, round(m.narx*(100-coalesce(a.qiymat,0))/100.0) price,
                 sum(q.soni) stock,m.tavsif FROM mahsulotlar m
                 JOIN variantlar v ON v.sku=m.sku JOIN qoldiq q USING(variant_id)
                 LEFT JOIN aksiyalar a ON a.qamrov='kategoriya:'||m.kategoriya
                 AND '2026-12-17' BETWEEN a.boshlanish AND a.tugash AND a.turi='foiz'
                 GROUP BY m.sku ORDER BY m.sku"""
    else:
        sql = """SELECT m.nomi,m.guruh,(SELECT n.narx_qqssiz FROM narxlar n
                 WHERE n.mahsulot_id=m.id AND n.amal_sanasi<='2026-12-15'
                 ORDER BY n.amal_sanasi DESC LIMIT 1) price,
                 round(sum(h.miqdor),3) stock,m.birlik FROM mahsulotlar m
                 LEFT JOIN ombor_harakati h ON h.mahsulot_id=m.id GROUP BY m.id ORDER BY m.id"""
    return [(n, c, int(price), int(stock or 0), details or "")
            for n,c,price,stock,details in (r.values() for r in select(slug,sql,timeout=2))]


def summary(slug):
    if slug == "libosxona":
        query = "SELECT count(*) n,sum(jami) total,min(sana) start,max(sana) finish FROM cheklar"
    else:
        query = """SELECT count(*) n,sum(jami) total,min(sana) start,max(sana) finish
                   FROM fakturalar WHERE boshlangich_qoldiq IN (0,'f') AND sana>='2026-01-01'"""
    return select(slug,query)[0]


def index_documents(slug, org, arc):
    seen = set()
    existing = {r["file_path"] for r in db.rows("SELECT file_path FROM documents WHERE org_id=?",org)}
    for name in arc.namelist():
        title = Path(name).name
        ext = Path(name).suffix.lower()
        if name.startswith("11_CSV_eksport/") or ext == ".sqlite" or title.startswith("README"):
            continue
        raw = arc.read(name)
        digest = hashlib.sha256(raw).digest()
        if digest in seen:
            continue
        seen.add(digest)
        key = f"demo/{slug}.zip/{name}"
        if key in existing:
            continue
        if ext in {".jpg", ".jpeg", ".png"}:
            parts = [(1, "Rasm · " + title)]
        else:
            try:
                parts = extract(raw, ext, max_chunks=10000)
            except Exception as exc:
                logging.warning("Title only: %s (%s)",title,type(exc).__name__)
                parts = [(1, "Fayl · " + title)]
        db.add_document(org, title, key, ["owner"], [(page,text,None) for page,text in parts])


def load():
    for slug, (name, kind, branches, date) in DEMOS.items():
        path = cfg.DATA / "demo" / (slug + ".zip")
        if not path.exists():
            continue
        with ZipFile(path) as arc:
            make_snapshot(slug,arc)
            exists = db.rows("SELECT id FROM businesses WHERE slug=?",slug)
            if exists:
                org = exists[0]["id"]
            else:
                items = catalog(slug)
                hours = "09:00–21:00" if slug=="libosxona" else "—"
                profile = (name,kind,"Rasmiy",hours)
                if not branches:
                    branches = select(slug,"SELECT count(*) n FROM filiallar")[0]["n"]
                info = dict(slug=slug,city="Navoiy",branches=branches,enabled=AGENTS,
                            summary=dict(**summary(slug),date=date,products=len(items)))
                org = db.create_business(*profile, items, prompts(*profile), metadata=info,
                                         activate=not bool(db.business()))
            index_documents(slug,org,arc)


async def embed_pending(limit=500):
    """Optional, restartable batch job. Keyword search is immediately available."""
    from backend import llm
    import numpy as np
    total = 0
    while total < limit:
        parts = db.rows("""SELECT c.id,c.text,c.document_id FROM chunks c
                         JOIN documents d ON d.id=c.document_id WHERE c.embedding IS NULL
                         ORDER BY CASE WHEN d.title LIKE '%.eml' THEN 0 ELSE 1 END,c.id LIMIT ?""",
                         min(16,limit-total))
        if not parts:
            break
        vectors = await llm.embed(["search_document: "+p["text"] for p in parts])
        batch = [(np.asarray(v,dtype=np.float32).tobytes(),p["id"]) for p,v in zip(parts,vectors) if v]
        if not batch:
            break
        with db.connection(True) as con:
            con.executemany("UPDATE chunks SET embedding=? WHERE id=?",batch)
            if cfg.DATABASE_URL:
                from backend.postgres import index_vectors
                for did in {p["document_id"] for p in parts}:
                    index_vectors(con,did)
        total += len(batch)
    return total


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--embed", type=int, default=0, help="Maximum new embeddings")
    args = parser.parse_args()
    db.initialize()
    load()
    for row in db.rows("SELECT slug,summary FROM businesses WHERE slug IS NOT NULL"):
        print(row)
    if args.embed:
        print("Indekslangan",asyncio.run(embed_pending(args.embed)))
