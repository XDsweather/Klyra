"""Product search, conversational checkout and database-backed answer verification."""

import json
import re

from .. import db, llm, security
from ..security import norm
from .base import Result, SubAgent, Task

PHONE = re.compile(r"(?<!\d)(?:\+?998[ ()-]*)?(?:\d[ ()-]*){8}\d(?!\d)")
BUY = r"\b(?:buyurtma\w*|olaman|olmoqchiman|oling|sotib|zakaz\w*|закаж\w*|заказ\w*|беру|куплю|купить|оформ\w*)\b"
QTY = r"(?<!\d)(\d{1,4})\s*(?:ta|dona|шт\w*|порци\w*)\b"
ALIASES = {
    "куртк": "kurtka",
    "черн": "qora",
    "чёрн": "qora",
    "футбол": "futbolka",
    "джинс": "jinsi",
    "бел": "oq",
    "плов": "osh",
    "самс": "somsa",
    "лагман": "lagmon",
    "lagman": "lagmon",
    "кроссов": "krossovka",
    "плать": "koylak",
    "рубаш": "koylak",
    "син": "kok",
    "кофе": "kofe",
    "шашлык": "shashlik",
}


def money(n):
    return f"{n:,}".replace(",", " ")


def words(text):
    raw = re.findall(r"[a-zа-яё0-9]+", norm(text))
    return {next((v for k, v in ALIASES.items() if w.startswith(k)), w) for w in raw}


def search(catalog: list, query: str) -> list:
    tokens = words(query)

    def score(p):
        n = words(p["name"])
        return (
            int(norm(p["name"]) in norm(query) and len(norm(p["name"])) > 3) * 10
            + 3 * len(n & tokens)
            + len(words(p["category"]) & tokens)
        )

    scores = [(score(p), p) for p in catalog]
    return [p for s, p in sorted(scores, key=lambda pair: -pair[0]) if s > 0]


def parse_name(text, product):
    text = PHONE.sub(" ", text)
    text = re.sub(
        QTY
        + "|"
        + BUY
        + r"|\b(?:men|mening|ismim|ismi|nomim|ism|tel|telefon\w*|name|номер|зовут|меня|я|имя|да|ha|kerak|iltimos|beraman|bermoqchiman|bering|qilaman|qilmoqchiman|menga|для|мне|хочу|сделать)\b",
        " ",
        text,
        flags=re.I,
    )
    skip = words(product["name"] + " " + product["category"]) | {
        "s",
        "m",
        "l",
        "xl",
        "xxl",
        "razmer",
        "olcham",
        "размер",
    }
    parts = [
        w for w in re.findall("[a-zA-ZА-Яа-яЁёʻʼ’‘'-]+", text) if not words(w) & skip and len(w) > 1
    ]
    return " ".join(parts[:3]).strip("-' ")[:70]


def line(p: dict, t: Task) -> str:
    price = money(p["price"])
    detail = " · " + p["description"][:55] if p["description"] else ""
    stock = p["stock"]
    unit = p["description"] if p["description"] in {"metr","m3","tonna","kg","litr","qop","m2","banka","chelak","komplekt"} else None
    if unit:
        return p["name"] + t.say(f" — {price} soʻm/{unit}. Qoldiq {stock} {unit}", f" — {price} сум/{unit}. Остаток {stock} {unit}")
    return (
        p["name"]
        + t.say(f" — {price} so‘m. Qoldiq {stock} ta", f" — {price} сум. В наличии {stock} шт.")
        + detail
    )


def confirmation(t, p, qty):
    cost = money(qty * p["price"])
    return t.say(
        f"Buyurtma qabul qilindi. {p['name']} × {qty}. Jami {cost} so‘m.",
        f"Заказ принят. {p['name']} × {qty}. Итого {cost} сум.",
    )


class Sales(SubAgent):
    name = "sales"
    description = "Catalog, prices, availability, sizes and customer orders"
    tools = {"search": db.products}

    async def run(self, t: Task) -> Result:
        text = norm(t.text)
        notes = json.loads(t.customer["notes"])
        catalog = db.products(t.org)
        found = search(catalog, text)
        if re.search(r"bekor|отмен", text):
            return Result(t.say("Savat tozalandi.", "Корзина очищена."), {"notes": {}})
        if re.search(r"ish vaqt|soat nech|qachon ochiq|время работы|график|открыт", text):
            return Result(t.say("Ish vaqti ", "Время работы ") + db.business()["hours"])
        selecting = bool(re.search(BUY, text)) or notes.get("buy", False)
        phone = PHONE.search(t.text)
        qty_match = re.search(QTY, PHONE.sub("", text))
        previously = next((p for p in catalog if p["id"] == notes.get("id")), None)
        p = found[0] if found else previously
        if previously and qty_match:
            selecting = True
        if previously and re.match(r"^(?:ha|да)(?:$|[ ,.])", text):
            selecting = True
        if (
            not found
            and not selecting
            and not re.search(r"narx|razmer|olcham|qancha|qoldiq|размер|цен|сколько", text)
        ):
            p = None
        if not p:
            if re.search(
                r"tavsiya|katalog|menyu|nima bor|assal|salom|start|привет|меню|предлож|каталог|посовет|здравств",
                text,
            ):
                options = sorted([x for x in catalog if x["stock"]], key=lambda x: x["price"])[:2]
                if options:
                    return Result(
                        t.say("Tavsiya qilaman\n", "Рекомендую\n")
                        + "\n".join(line(x, t) for x in options),
                        {"products": options},
                    )
            if not selecting and len(text) > 3 and not llm.unavailable(self.name):
                selected = await self.tool_loop(
                    t,
                    {
                        "search": lambda query: [
                            x["name"] for x in (search(catalog, query) or catalog)[:15]
                        ]
                    },
                )
                p = next(
                    (
                        x
                        for x in catalog
                        if x["name"] == selected
                        and words(x["name"] + " " + x["description"]) & words(text)
                    ),
                    None,
                )
            if not p:
                return Result(
                    t.say(
                        "Qaysi mahsulotni izlayapsiz? Masalan, ",
                        "Какой товар вас интересует? Например, ",
                    )
                    + ", ".join(x["name"] for x in catalog[:3])
                    + "."
                )
        if previously and p["id"] != previously["id"]:
            notes = {}
            selecting = bool(re.search(BUY, text))
        current = {"id": p["id"]}
        if notes.get("variant") and notes.get("branch"):
            current.update(variant=notes["variant"],branch=notes["branch"])
        data = {"notes": current, "products": [p]}
        if not p["stock"]:
            return Result(line(p, t) + t.say(". Hozir tugagan.", ". Сейчас нет в наличии."), data)
        if not selecting and not (phone and found and parse_name(t.text, p)):
            question = t.say("Buyurtma berasizmi?", "Оформить заказ?")
            if self.name in llm.settings()["agent_models"] and not llm.unavailable(self.name):
                # The optional model can personalize the checkout question, never the product facts.
                question_data = await llm.chat_json(
                    llm.message(
                        self.system_prompt(t)
                        + " Write only a short checkout question in the customer's language. No claims or numbers.",
                        security.wrap(security.redact(t.text)),
                    ),
                    llm.obj(question={"type": "string", "maxLength": 65}),
                    agent=self.name,
                )
                if question_data:
                    q = question_data["question"].strip()
                    if (
                        re.fullmatch("[a-zA-Zа-яА-ЯёЁʻʼ’‘' ,?-]{5,64}\\?", q)
                        and re.search("buyurtma|заказ", q.lower())
                        and security.guard(q) == "safe"
                        and security.lang(q) == t.language
                        and not re.search("bepul|бесплат|скидк|chegirma", q.lower())
                    ):
                        question = q
            return Result(line(p, t) + ". " + question, data)
        qty = int(qty_match[1]) if qty_match else notes.get("qty", 1)
        if not 1 <= qty <= min(999, p["stock"]):
            current["buy"] = True
            return Result(
                line(p, t) + t.say(". Miqdorni aniqlashtiring.", ". Уточните количество."), data
            )
        name = parse_name(t.text, p) or notes.get("name", "") or t.customer["name"]
        number = re.sub(r"\D", "", phone[0]) if phone else notes.get("phone", "") or t.customer["phone"]
        current.update(buy=True, qty=qty, name=name, phone=number)
        if not name or not number:
            need = t.say("Ismingizni", "Ваше имя") if not name else ""
            if not number:
                need += t.say(" va " if need else "", " и " if need else "") + t.say(
                    "telefon raqamingizni", "номер телефона"
                )
            return Result(
                f"{p['name']} × {qty}. " + t.say(need + " yuboring.", "Пришлите " + need + "."), data
            )
        order = dict(
            name=name,
            phone=number,
            items=[dict(name=p["name"], qty=qty, price=p["price"])],
            total=qty * p["price"],
        )
        if current.get("variant"):
            order["items"][0].update(variant=current["variant"],branch=current["branch"])
        data.pop("notes")
        return Result(confirmation(t, p, qty), data, [dict(action="order", payload=order)])

    def check(self, t, r):
        if not r.output:
            return "Empty response"
        current = {p["id"]: p for p in db.products(t.org)}
        items = r.data.get("products", [])
        for p in items:
            if p != current.get(p["id"]):
                return "Catalog changed"
        if r.actions:
            if len(r.actions) != 1 or r.actions[0]["action"] != "order":
                return "Forbidden tool"
            o = r.actions[0]["payload"]
            if len(o["items"]) != 1 or len(items) != 1:
                return "Invalid cart"
            item = o["items"][0]
            p = items[0]
            if (
                item["price"] != p["price"]
                or item["name"] != p["name"]
                or not 1 <= item["qty"] <= p["stock"]
                or o["total"] != item["qty"] * p["price"]
                or r.output != confirmation(t, p, item["qty"])
            ):
                return "Invalid order"
        elif items:
            valid = ["\n".join(line(p, t) for p in items)]
            if len(items) == 1:
                p = items[0]
                valid.append(f"{p['name']} × {r.data['notes'].get('qty', 1)}.")
            if not any(s in r.output for s in valid):
                return "Invalid price, stock or language"
            rest = r.output
            for s in valid:
                rest = rest.replace(s, "")
            if re.search(r"\d", rest):
                return "Unverified numbers"
        stripped = r.output
        for item in current.values():
            stripped = stripped.replace(item["name"], "")
            if item["description"]:
                stripped = stripped.replace(item["description"][:55], "")
        if t.ru != bool(re.search("[а-яА-ЯёЁ]", stripped)):
            return "Incorrect response language"
        return ""
