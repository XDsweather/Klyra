"""Optional Telegram transport. The backend stays usable without a token or network."""

import asyncio
import logging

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

            @dp.message(F.text)
            async def receive(m):
                if not m.from_user or not m.text.strip():
                    return
                owner = is_owner(m.from_user.id, m.chat.id)
                result = await manager.chat(
                    "tg:" + str(m.from_user.id),
                    m.text[:2000],
                    owner,
                    "owner" if owner else "staff",
                    {"internal": owner},
                )
                await m.answer(security.plain(result["reply"])[:4000])

            @dp.callback_query()
            async def decide(q):
                if not q.message or not is_owner(q.from_user.id, q.message.chat.id):
                    return await q.answer("Ruxsat yo‘q", show_alert=True)
                cmd, _, aid = (q.data or "").partition(":")
                if not aid.isdecimal() or len(aid) > 18 or cmd not in ("approve", "reject"):
                    return await q.answer()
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
