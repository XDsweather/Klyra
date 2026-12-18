"""Proposals only. The manager controls release through an owner decision."""

import re

from .. import db
from .base import Result, SubAgent
from .sales import money, search


class Marketing(SubAgent):
    name = "marketing"
    description = "Draft bilingual posts and propose follow-ups for interested leads"
    tools = {"products": db.products, "leads": db.leads}

    async def run(self, t):
        if not t.owner:
            raise ValueError("Owner required")
        cmd, _, query = t.text.partition(" ")
        if cmd.lower() == "/leads":
            leads = db.leads(t.org)
            if not leads:
                return Result(t.say("Yangi murojaatlar yo‘q.", "Нет новых обращений."))
            message = (
                "Assalomu alaykum! Mahsulot tanlashda yordam kerakmi?\n"
                "Здравствуйте! Помочь с выбором товара?"
            )
            summary = f"{len(leads)} mijoz uchun taklif"
            return Result(
                summary + "\n" + message,
                {},
                [
                    dict(
                        action="bulk_message",
                        summary=summary,
                        payload={"customer_ids": leads, "text": message},
                    )
                ],
            )
        all_products = db.products(t.org)
        if query.strip():
            matches = search(all_products, query)
        else:
            in_stock = [p for p in all_products if p["stock"] > 0]
            matches = sorted(in_stock, key=lambda item: -item["stock"])
        if not matches:
            return Result(t.say("Mahsulot nomini kiriting.", "Укажите товар."))
        p = matches[0]
        if p["stock"] <= 0:
            return Result(t.say("Mahsulot tugagan.", "Товара нет в наличии."))
        summary = "Reklama · " + p["name"]
        text = self.post(p)
        return Result(
            text,
            {"products": [p]},
            [
                dict(
                    action="publish_post",
                    summary=summary,
                    payload=dict(product_id=p["id"], text=text, price=p["price"]),
                )
            ],
        )

    def post(self, p):
        n = p["name"]
        price = money(p["price"])
        tag = re.sub(r"[^\w]", "", n)
        return (
            f"{n} sotuvda! Narxi {price} so‘m. Buyurtma uchun yozing.\n"
            f"{n} в наличии! Цена {price} сум. Напишите нам для заказа.\n#Klyra #{tag}"
        )

    def check(self, t, r):
        if not t.owner:
            return "Not owner"
        if r.data.get("products"):
            p = r.data["products"][0]
            if (
                p not in db.products(t.org)
                or r.output != self.post(p)
                or r.actions[0]["payload"]["text"] != r.output
            ):
                return "Invalid post"
        return super().check(t, r)
