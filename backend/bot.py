"""Optional Telegram transport. The backend stays usable without a token or network."""

import asyncio
import logging
import json
from .tools.shop import lookup

from . import config as cfg
from . import db, eventbus, security

_bot = None


async def notify(kind: str, text: str, aid=None, photo=None):
    if not _bot or not cfg.OWNER_CHAT_ID:
        return
    from aiogram.types import FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup

    text = security.plain(text)
    keyboard = None
    if kind == "approval":
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="Tasdiqlash", callback_data=f"approve:{aid}"),
                    InlineKeyboardButton(text="Rad etish", callback_data=f"reject:{aid}"),
                ]
            ]
        )
    if photo:
        await _bot.send_photo(cfg.OWNER_CHAT_ID, FSInputFile(cfg.SNAPSHOTS / photo), caption=text[:1000])
    else:
        await _bot.send_message(cfg.OWNER_CHAT_ID, text[:4000], reply_markup=keyboard)


def is_owner(user_id, chat_id):
    return cfg.OWNER_CHAT_ID != 0 and user_id == chat_id == cfg.OWNER_CHAT_ID


def selected_org():
    if not cfg.DEMO_MODE:
        return None
    saved = db.setting("bot_org")
    if saved and db.demo_slug(saved):
        return saved
    shops = db.rows("SELECT id FROM businesses WHERE slug='libosxona'")
    return shops[0]["id"] if shops else None


async def welcome(m):
    from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, WebAppInfo
    buttons = []
    if cfg.MINI_APP_URL.startswith("https://") and db.demo_slug(db.business()["id"])=="libosxona":
        buttons.append([KeyboardButton(text="Libosxonani ochish",web_app=WebAppInfo(url=cfg.MINI_APP_URL))])
    buttons.append([KeyboardButton(text="Katalog"),KeyboardButton(text="Ish vaqti")])
    await m.answer("Assalomu alaykum! Men Klyraman. Sizga mahsulot topib beraman. "
                   "Nomini yozing yoki katalogni oching. Narx va qoldiqni tekshirib, "
                   "buyurtma oldidan tanlovingizni koʻrsataman. Bu demo, toʻlov olinmaydi.",
                   reply_markup=ReplyKeyboardMarkup(keyboard=buttons,resize_keyboard=True))


async def shop_message(m):
    if not m.from_user or m.chat.type!="private" or not cfg.DEMO_MODE:
        return
    org = selected_org()
    if not org or db.demo_slug(org)!="libosxona":
        return await m.answer("Kiyim doʻkoni hozir faol emas.")
    db.current_org.set(org)
    try:
        if len(m.web_app_data.data)>512:
            raise ValueError
        data = json.loads(m.web_app_data.data)
        item = lookup(data)
    except (ValueError,TypeError):
        return await m.answer("Qoldiqni qayta tekshiring va katalogdan tanlang.")
    uid="tg:"+str(m.from_user.id)
    member=db.customer(org,uid)
    product=next(p for p in db.products(org) if p["name"]==item["nomi"])
    if product["price"]!=item["price"] or product["stock"]<data["qty"]:
        return await m.answer("Narx yoki qoldiq oʻzgargan. Katalogni yangilang.")
    db.remember(member["id"],{"id":product["id"],"qty":data["qty"],"buy":True,
                              "variant":data["id"],"branch":data["branch"]},"uz")
    total=f"{data['qty']*item['price']:,}".replace(","," ")
    return await m.answer(f"{item['nomi']} · {item['color']}, {item['size']} · {item['branch']}\n"
                          f"{data['qty']} ta, jami {total} soʻm. Demo buyurtmaga ism va sinov telefon raqamini "
                          "yozing yoki «bekor» deb yuboring.")


async def run(manager):
    global _bot
    if not cfg.TG_TOKEN:
        return
    try:
        from aiogram import Bot, Dispatcher, F
    except Exception as e:
        logging.warning("Telegram library unavailable: %s", type(e).__name__)
        return
    while True:
        try:
            dp = Dispatcher()

            dp.message.register(shop_message,F.web_app_data)

            @dp.message(F.text)
            async def receive(m):
                if not m.from_user or not m.text.strip() or m.chat.type!="private":
                    return
                owner = is_owner(m.from_user.id, m.chat.id)
                if owner and m.text.startswith("/biznes"):
                    demos = db.rows("SELECT id,slug,name FROM businesses JOIN business USING(id) WHERE slug IS NOT NULL") if cfg.DEMO_MODE else []
                    choice = next((d for d in demos if d["slug"] == m.text.partition(" ")[2].strip()),None)
                    if choice:
                        db.set_setting("bot_org",choice["id"])
                        return await m.answer(choice["name"])
                    return await m.answer("\n".join("/biznes " + d["slug"] for d in demos) or "Demo oʻchirilgan.")
                db.current_org.set(selected_org())
                if m.text.lower().split()[0] in {"/start","/help"}:
                    return await welcome(m)
                result = await manager.chat(
                    "tg:" + str(m.from_user.id),
                    m.text[:2000],
                    owner,
                    "owner" if owner else "staff",
                    {"internal": owner, "shop": True},
                )
                await m.answer(security.plain(result["reply"])[:4000])

            @dp.callback_query()
            async def decide(q):
                if not q.message or not is_owner(q.from_user.id, q.message.chat.id):
                    return await q.answer("Ruxsat yo‘q", show_alert=True)
                cmd, _, aid = (q.data or "").partition(":")
                if not aid.isdecimal() or len(aid) > 18 or cmd not in ("approve", "reject"):
                    return await q.answer()
                db.current_org.set(selected_org())
                ok = db.decide(db.business()["id"], int(aid), cmd == "approve")
                await q.answer("Saqlandi" if ok else "So‘rov faol emas")
                if ok:
                    await q.message.edit_reply_markup(reply_markup=None)

            _bot = Bot(cfg.TG_TOKEN)
            await _bot.get_me()
            eventbus.services["telegram"] = "ok"
            await dp.start_polling(_bot, handle_signals=False, close_bot_session=False)
        except Exception as e:
            logging.warning("Telegram unavailable: %s", type(e).__name__)
        finally:
            eventbus.services["telegram"] = "off"
            if _bot:
                await _bot.session.close()
            _bot = None
        await asyncio.sleep(15)
