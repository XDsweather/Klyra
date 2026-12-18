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
        query = t.text.partition(" ")[2].strip()
        catalog = db.products(t.org)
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
        return Result(
            t.say("Ombor qoldigʻi\n", "Остаток на складе\n")
            + "\n".join(
                f"{p['name']} · {p['stock']}" + (" " + p["description"] if p["description"] in {"metr","tonna","kg","m3","m2","qop","chelak","banka","komplekt"} else "")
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
