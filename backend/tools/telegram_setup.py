"""Interactive Telegram pairing; no secrets in process arguments or terminal output."""

import getpass
import secrets
import logging
import re
import time

import httpx
from dotenv import dotenv_values

from .. import config as cfg

logging.getLogger("httpx").setLevel(logging.WARNING)


def start_sender(update, after, username, challenge=None):
    msg = update.get("message", {})
    sender = msg.get("from", {})
    chat = msg.get("chat", {})
    cmd = msg.get("text", "").strip().lower()
    if challenge:
        cmd, _, code = cmd.partition(" ")
        if not secrets.compare_digest(code.encode(), challenge.encode()):
            return None
    if (
        cmd not in ("/start", "/start@" + username.lower())
        or msg.get("date", 0) < after
        or chat.get("type") != "private"
        or sender.get("is_bot")
        or msg.get("forward_origin")
        or chat.get("id") != sender.get("id")
        or not isinstance(chat.get("id"), int)
    ):
        return None
    return chat["id"]


def pair(token, call, timeout=180, challenge=None):
    me = call("getMe")
    username = me["username"]
    previous = dotenv_values(cfg.ENV, interpolate=False)
    if token != previous.get("TG_TOKEN"):
        cfg.write_env("OWNER_CHAT_ID", "")
    cfg.write_env("TG_TOKEN", token)
    # Snapshot Telegram's backlog before inviting the owner. Do not accept stale /start messages.
    pending = call("getUpdates", timeout=0, limit=100, allowed_updates=["message"])
    offset = max((u["update_id"] for u in pending), default=-1) + 1
    after = int(time.time())
    print(f"Bot @{username}   QR https://t.me/{username}", flush=True)
    print("Botga shaxsiy chatda quyidagini yuboring → /start", challenge or "", flush=True)
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        for update in call("getUpdates", offset=offset, timeout=12, allowed_updates=["message"]):
            offset = max(offset, update["update_id"] + 1)
            owner = start_sender(update, after, username, challenge)
            if owner:
                cfg.write_env("OWNER_CHAT_ID", str(owner))
                print(f"Owner saved. Restart Klyra to use @{username}.")
                return owner
    raise TimeoutError("Pairing timed out. Run setup again.")


def main():
    token = getpass.getpass("Bot token (hidden): ").strip()
    if not re.fullmatch(r"\d+:[a-zA-Z0-9_-]{20,}", token):
        raise ValueError("Invalid Telegram token")
    with httpx.Client(timeout=22, trust_env=False) as client:

        def call(method, **body):
            try:
                response = client.post("https://api.telegram.org/bot" + token + "/" + method, json=body)
                if response.status_code == 409:
                    raise RuntimeError("Another bot poller or webhook is active.")
                response.raise_for_status()
                return response.json()["result"]
            except (httpx.HTTPError, ValueError, KeyError):
                raise RuntimeError("Telegram unavailable. Check token and network.") from None

        pair(token, call, challenge=secrets.token_hex(5))
