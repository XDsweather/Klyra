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
        catalog = db.products(t.org)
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
        if r.actions and (not t.owner or not t.text.lower().startswith("/stock ")):
            return "Invalid stock command"
        return super().check(t, r)
