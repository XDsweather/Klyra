"""Bounded SELECT over an isolated, read-only snapshot, never the accounts database."""
from contextlib import closing
import re
import sqlite3
import time

from backend import config as cfg

TABLES = {
    "demoplast": {"mahsulotlar", "mijozlar", "fakturalar", "faktura_qatorlari",
                  "mijoz_tolovlari", "ombor_harakati", "ombor_boshlangich_qoldiq_2026_07_01",
                  "v_ombor_qoldiq", "v_debitorlik", "ishlab_chiqarish", "toxtashlar", "xaridlar"},
    "zarnur": {"mahsulotlar", "narxlar", "ombor_harakati", "mijozlar", "fakturalar",
               "faktura_qatorlari", "ishlab_chiqarish", "toxtashlar", "tamir_buyurtmalari",
               "ijara_shartnomalari", "logistika_buyurtmalari", "mijoz_tolovlari", "ish_haqi",
               "filiallar", "reyslar", "sifat_nazorati", "transport", "qaytarishlar"},
    "libosxona": {"mahsulotlar", "variantlar", "filiallar", "cheklar", "chek_qatorlari",
                  "qoldiq", "ranglar", "aksiyalar", "instagram_postlar", "telegram_kanal_postlar",
                  "yolda", "promo_reja", "reklama"}
}
FUNCTIONS = {"sum", "count", "avg", "min", "max", "abs", "coalesce", "round", "lower",
             "upper", "like", "date", "substr", "ifnull", "nullif", "total"}


def snapshot(slug):
    if slug not in TABLES:
        raise ValueError("Unknown demo")
    return cfg.STATE / (slug + ".sqlite")


def select(slug, sql, args=(), *, limit=50, timeout=0.4):
    path = snapshot(slug)
    if len(sql) > 6000 or not re.match(r"^\s*SELECT\b", sql, re.I) or ";" in sql:
        raise ValueError("Only one SELECT is allowed")
    def authorize(code, obj, arg, database, source):
        allowed = (code == sqlite3.SQLITE_SELECT
                   or code == sqlite3.SQLITE_READ and obj in TABLES[slug] and (database == "main" or (database is None and arg == ""))
                   or code == sqlite3.SQLITE_FUNCTION and arg in FUNCTIONS)
        return sqlite3.SQLITE_OK if allowed else sqlite3.SQLITE_DENY

    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=0.2)) as con:
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA trusted_schema=OFF")
        con.execute("PRAGMA query_only=ON")
        con.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 500_000)
        con.setlimit(sqlite3.SQLITE_LIMIT_COLUMN, 60)
        con.set_authorizer(authorize)
        until = time.monotonic() + min(timeout, 2)
        con.set_progress_handler(lambda: time.monotonic() > until, 500)
        try:
            result = con.execute("SELECT * FROM (" + sql + "\n) LIMIT ?", (*args, min(100,max(1,limit))))
            return [dict(row) for row in result]
        except sqlite3.DatabaseError as error:
            raise ValueError("Query outside allowed scope or time limit") from error
