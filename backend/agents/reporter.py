from .. import db
from .base import Result, SubAgent
from .sales import money


class Reporter(SubAgent):
    name = "reporter"
    description = "Daily order, revenue, verification, safety and time estimates"
    tools = {"stats": db.stats, "top": db.top_products}

    async def run(self, t):
        if t.extra.get("mismatch"):
            return Result("Omborni qayta sanash zarur. " + t.extra["mismatch"])
        stats = db.stats(t.org)
        top = db.top_products(t.org)
        return Result(self.render(t, stats, top), {"stats": stats, "top": top})

    @staticmethod
    def render(t, s, top):
        ranks = ", ".join(f"{n} × {q}" for n, q in top) or "—"
        values = (
            s["orders_today"],
            money(s["revenue_today"]),
            ranks,
            s["alerts_today"],
            s["verified_pct"],
            s["injections_blocked"],
            s["hours_saved"],
        )
        return t.say(
            "Bugungi hisobot\nBuyurtmalar · {}\nTushum · {} so‘m\nTop mahsulotlar · {}\n"
            "Ogohlantirishlar · {}\nTekshirilgan · {}%\nBloklangan hujumlar · {}\nTejalgan vaqt · ≈{} soat",
            "Отчёт за сегодня\nЗаказы · {}\nВыручка · {} сум\nТоп товаров · {}\n"
            "Оповещения · {}\nПроверено · {}%\nЗаблокировано атак · {}\nСэкономлено · ≈{} ч",
        ).format(*values)

    def check(self, t, r):
        if "stats" in r.data and r.output != self.render(t, db.stats(t.org), db.top_products(t.org)):
            return "Statistics changed"
        return super().check(t, r)
