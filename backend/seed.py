"""First launch imports frontend-owned files read-only or seeds a tiny demo in SQLite."""

import asyncio
import logging

from . import config as cfg
from . import db

BASIC = [
    ("Qora kurtka", "Kurtka", 350000, 12, "S, M, L, XL"),
    ("Oq futbolka", "Futbolka", 95000, 15, "M, L, XL"),
    ("Ko‘k jinsi", "Shim", 220000, 3, "30, 32, 34"),
]


def prompts(name, kind, tone, hours):
    return {
        a: f"You are the {a} of {name} ({kind}). Tone: {tone}. Hours: {hours}. Use verified data only."
        for a in cfg.ICONS
    }


async def seed(reset=False):
    from .agents.archive import ingest
    from .onboarding import parse_catalog

    db.initialize()
    if cfg.DEMO_MODE and (cfg.DATA / "demo/demoplast.zip").exists() and not reset:
        from .tools.load_demo import load
        await asyncio.to_thread(load)
        return
    if db.business() and not reset:
        return
    source = cfg.DATA / "store_clothes.xlsx"
    candidates = [source] + [p for p in sorted(cfg.DATA.glob("*.xlsx")) if p != source]
    if reset:
        candidates = [source]
    catalog = BASIC
    profile = ("Klyra Style", "Kiyim do‘koni", "Samimiy", "09:00-20:00")
    for path in candidates:
        if not path.is_file():
            continue
        try:
            catalog = parse_catalog(path.read_bytes())
            if path.stem == "cafe_menu":
                profile = ("Klyra Kafe", "Kafe", "Samimiy", "08:00-22:00")
            break
        except Exception as e:
            logging.warning("Skipped invalid seed catalog: %s", type(e).__name__)
    org = db.create_business(*profile, catalog, prompts(*profile), reset=reset)
    imported = False
    for path in sorted((cfg.DATA / "archive").glob("*")):
        if path.suffix.lower() not in (".docx", ".pdf"):
            continue
        try:
            await ingest(org, path.name, path.read_bytes(), ["owner", "manager"])
            imported = True
        except Exception as e:
            logging.warning("Skipped invalid seed document: %s", type(e).__name__)
    if not imported and cfg.DEMO_MODE:
        db.add_document(
            org,
            "Mehnat nizomi (demo)",
            "",
            ["owner", "manager"],
            [(1, "Yillik mehnat ta’tili 21 kalendar kunni tashkil etadi.", None)],
        )


if __name__ == "__main__":
    asyncio.run(seed())
