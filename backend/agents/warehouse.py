"""Inventory reads, explicit owner count adjustments and read-only camera audits."""

import re

from .. import db
from .base import Result, SubAgent
from .sales import search


class Warehouse(SubAgent):
    name = "warehouse"
    description = "Stock counts, reorder thresholds and inventory reconciliation"
    tools = {"products": db.products, "audit": db.discrepancies}

    async def run(self, t):
        if t.extra.get("audit"):
            diff = db.discrepancies(t.org)
            text = (
                "Ombor tekshirildi. Tafovut yo‘q."
                if not diff
                else "Omborda tafovut · "
                + ", ".join(f"{p['name']} ({p['stock']} / {p['expected']})" for p in diff[:10])
            )
            return Result(text, {"differences": diff})
        if not t.owner:
            raise ValueError("Owner required")
        raw_cmd, _, raw_arg = t.text.partition(" ")
        is_slash = raw_cmd.lower() == "/stock"
        query = raw_arg.strip() if is_slash else ""
        low = t.text.strip().lower()
        catalog = db.products(t.org)
        # Bulk restock all products (e.g. "hamma mahsulotlar keldi yangila hammasida 10 tadan bor")
        if not is_slash and re.search(r"hamm\w*|barcha\w*", low) and re.search(r"yangila|keldi|qil|qo['’‘`]?y|bor|tadan", low):
            qty_m = re.search(r"\b(\d{1,6})\s*(?:ta|tadan|dona)?", low)
            if qty_m and catalog:
                qty = int(qty_m[1])
                with db.connection() as c:
                    for p in catalog:
                        delta = qty - p["stock"]
                        c.execute("UPDATE products SET stock=? WHERE id=? AND business_id=?", (qty, p["id"], t.org))
                        if delta != 0:
                            c.execute(
                                "INSERT INTO inventory_ledger(product_id,delta,reason,created_at) VALUES(?,?,?,datetime('now'))",
                                (p["id"], delta, "owner_bulk_stock"),
                            )
                return Result(
                    f"Barcha {len(catalog)} xil mahsulot qoldig‘i {qty} donadan qilib yangilandi (jami {len(catalog) * qty} dona)."
                )
        # Clear / zero entire warehouse (two-step safe confirmation)
        if re.fullmatch(r"/clear_stock\s+tasdiq", low):
            if not catalog:
                return Result("Ombor bo‘sh.")
            with db.connection() as c:
                for p in catalog:
                    if p["stock"] > 0:
                        c.execute("UPDATE products SET stock=0 WHERE id=? AND business_id=?", (p["id"], t.org))
                        c.execute(
                            "INSERT INTO inventory_ledger(product_id,delta,reason,created_at) VALUES(?,?,?,datetime('now'))",
                            (p["id"], -p["stock"], "owner_clear_stock"),
                        )
            return Result(f"Ombor tozalandi: {len(catalog)} ta mahsulot qoldig‘i 0 ga tushirildi.")
        if not is_slash and re.search(r"ombor.*(?:tozala|o['’‘`]?chir|nol|0\s*qil)|(?:tozala|o['’‘`]?chir).*ombor", low):
            total_units = sum(p["stock"] for p in catalog)
            return Result(
                f"Diqqat! Omborda {len(catalog)} xil mahsulot ({total_units} dona) bor.\n"
                "Barchasini 0 ga tushirish uchun tasdiqlang:\n"
                "→ `/clear_stock tasdiq`\n"
                "Yoki bitta mahsulotni o‘zgartirish uchun:\n"
                "→ `/stock <mahsulot nomi> = <son>`"
            )
        # Natural owner stock adjustment (e.g. "Karton quti (L) = 50" or "Karton quti 50 qil")
        if not is_slash:
            nat_eq = re.fullmatch(r"(.+?)\s*=\s*(\d{1,7})", t.text.strip())
            nat_qil = re.fullmatch(r"(.+?)\s+(\d{1,7})\s*(?:ta|dona)?\s*(?:qil|qo['’‘`]?y|bo['’‘`]?lsin)", low)
            nat = nat_eq or nat_qil
            if nat:
                matches = search(catalog, nat[1].strip())
                if len(matches) == 1:
                    p = matches[0]
                    qty = int(nat[2])
                    return Result(
                        f"{p['name']} · {p['stock']} → {qty}",
                        {"products": matches, "owner_natural": True},
                        [{"action": "stock", "payload": {"id": p["id"], "old": p["stock"], "stock": qty}}],
                    )
            if re.search(r"qolmadi|tugadi|nol\s*qil|0\s*qil|tozala|o['’‘`]?chir", low):
                cleaned = re.sub(r"\b(?:qolmadi|tugadi|nol|qil|tozala|o['’‘`]?chir|hamma\w*|ombord\w*|barchasini|0)\b", " ", low).strip()
                norm_clean = " ".join(cleaned.split())
                exact = [p for p in catalog if p["name"].casefold() == norm_clean]
                matches = exact or search(catalog, norm_clean)
                if len(matches) == 1:
                    p = matches[0]
                    return Result(
                        f"{p['name']} · {p['stock']} → 0",
                        {"products": matches, "owner_natural": True},
                        [{"action": "stock", "payload": {"id": p["id"], "old": p["stock"], "stock": 0}}],
                    )
        if is_slash:
            change = re.fullmatch(r"(.+?)\s*=\s*(\d{1,7})", query)
            if "=" in query and not change:
                return Result("Namuna · /stock Qora kurtka = 15")
            if change:
                matches = [p for p in catalog if p["name"].casefold() == change[1].strip().casefold()]
                if len(matches) != 1:
                    return Result(t.say("To‘liq mahsulot nomini kiriting.", "Укажите полное название."))
                p = matches[0]
                qty = int(change[2])
                return Result(
                    f"{p['name']} · {p['stock']} → {qty}",
                    {"products": matches},
                    [{"action": "stock", "payload": {"id": p["id"], "old": p["stock"], "stock": qty}}],
                )
        found = (search(catalog, query) if query else catalog)[:50]
        if not found:
            return Result(t.say("Mahsulot topilmadi.", "Товар не найден."))
        if not is_slash:
            total_units = sum(p["stock"] for p in catalog)
            header = t.say(
                f"Bazada {len(catalog)} xil mahsulot, jami {total_units} dona:\n",
                f"В базе {len(catalog)} видов товаров, всего {total_units} шт.:\n",
            )
            return Result(
                header
                + "\n".join(
                    f"{p['name']} · {p['stock']} dona"
                    + (" (kam)" if p["stock"] <= p["low_stock_threshold"] else "")
                    for p in found
                ),
                {"inventory": found},
            )
        return Result(
            t.say("Ombor qoldig‘i (dona)\n", "Остаток на складе (шт.)\n")
            + "\n".join(
                f"{p['name']} · {p['stock']}"
                + (" (kam)" if p["stock"] <= p["low_stock_threshold"] else "")
                for p in found
            ),
            {"inventory": found},
        )

    def check(self, t, r):
        if "differences" in r.data and db.discrepancies(t.org) != r.data["differences"]:
            return "Inventory changed"
        actual = {p["id"]: p for p in db.products(t.org)}
        for p in r.data.get("inventory", []) + r.data.get("products", []):
            if actual.get(p["id"]) != p:
                return "Stock changed"
        if r.actions and (not t.owner or (not t.text.lower().startswith("/stock ") and not r.data.get("owner_natural"))):
            return "Invalid stock command"
        return super().check(t, r)
