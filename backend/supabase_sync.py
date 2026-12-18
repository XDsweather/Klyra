"""Optional background mirror from local SQLite to Supabase (PostgreSQL).

SQLite stays the primary atomic offline-first store so Klyra always works
without internet. When SUPABASE_URL and SUPABASE_SERVICE_KEY (or
SUPABASE_SECRET_KEY) are set and KLYRA_OFFLINE != 1, key writes are mirrored
asynchronously to Supabase over PostgREST using the server-side secret key.
"""

from __future__ import annotations

import logging
import os
import queue
import threading
from urllib.parse import urlparse

import httpx

from . import config as cfg

logger = logging.getLogger("klyra.supabase")

_q: queue.Queue = queue.Queue(maxsize=256)
_worker_lock = threading.Lock()
_worker_started = False
_last_error: str | None = None
_synced_count = 0


def _url() -> str:
    raw = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    if not raw or cfg.OFFLINE:
        return ""
    parsed = urlparse(raw)
    if parsed.scheme != "https" or not parsed.hostname:
        return ""
    return raw


def _key() -> str:
    if cfg.OFFLINE:
        return ""
    return (
        os.getenv("SUPABASE_SERVICE_KEY", "").strip()
        or os.getenv("SUPABASE_SECRET_KEY", "").strip()
    )


def enabled() -> bool:
    return bool(_url() and _key())


def status() -> dict:
    url = _url()
    configured = enabled()
    return {
        "db_mode": "dual" if configured else "sqlite",
        "supabase_enabled": configured,
        "supabase_host": urlparse(url).hostname if configured else None,
        "supabase_synced": _synced_count,
        "supabase_error": _last_error if configured else None,
    }


def _headers(prefer: str | None = None) -> dict[str, str]:
    key = _key()
    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }
    if prefer:
        headers["Prefer"] = prefer
    return headers


def _request(client: httpx.Client, method: str, path: str, *, params=None, body=None, prefer=None):
    base = _url()
    if not base:
        return None
    resp = client.request(
        method,
        f"{base}/rest/v1/{path.lstrip('/')}",
        params=params,
        json=body,
        headers=_headers(prefer),
    )
    resp.raise_for_status()
    if resp.text.strip():
        return resp.json()
    return None


def _remote_business_id(client: httpx.Client, local_org_id: int) -> int | None:
    rows = _request(
        client,
        "GET",
        "businesses",
        params={"local_id": f"eq.{local_org_id}", "select": "id", "limit": "1"},
    )
    if rows:
        return rows[0]["id"]
    return None


def _handle(client: httpx.Client, kind: str, data: dict):
    if kind == "account":
        _request(
            client,
            "POST",
            "accounts",
            params={"on_conflict": "contact"},
            body=data,
            prefer="resolution=merge-duplicates,return=minimal",
        )
        return

    if kind == "business":
        _request(
            client,
            "PATCH",
            "businesses",
            params={"active": "eq.true"},
            body={"active": False},
            prefer="return=minimal",
        )
        rows = _request(
            client,
            "POST",
            "businesses",
            params={"on_conflict": "local_id"},
            body={
                "local_id": data["local_id"],
                "name": data["name"],
                "type": data["type"],
                "tone": data["tone"],
                "hours": data["hours"],
                "language": data.get("language", "uz"),
                "profile_json": data.get("profile_json", {}),
                "active": True,
            },
            prefer="resolution=merge-duplicates,return=representation",
        )
        if rows and data.get("products"):
            remote_bid = rows[0]["id"]
            payload = [
                {
                    "business_id": remote_bid,
                    "name": n,
                    "category": c,
                    "price": int(p),
                    "stock": int(s),
                    "attributes_json": {"description": d},
                }
                for n, c, p, s, d in data["products"]
            ]
            _request(
                client,
                "POST",
                "products",
                params={"on_conflict": "business_id,name"},
                body=payload,
                prefer="resolution=merge-duplicates,return=minimal",
            )
        return

    remote_bid = _remote_business_id(client, data["local_org_id"])
    if remote_bid is None:
        return

    if kind == "order":
        _request(
            client,
            "POST",
            "orders",
            body={
                "business_id": remote_bid,
                "local_id": data["local_id"],
                "customer_name": data["customer_name"],
                "items_json": data["items"],
                "total": int(data["total"]),
                "status": "new",
            },
            prefer="return=minimal",
        )
    elif kind == "event":
        _request(
            client,
            "POST",
            "events",
            body={
                "business_id": remote_bid,
                "source": data["source"],
                "type": data["type"],
                "payload_json": {"text": data["text"]},
                "snapshot_path": data.get("snapshot"),
            },
            prefer="return=minimal",
        )
    elif kind == "task":
        _request(
            client,
            "POST",
            "tasks",
            body={
                "business_id": remote_bid,
                "local_id": data["local_id"],
                "parent_id": data.get("parent_id"),
                "from_agent": data["from_agent"],
                "to_agent": data["to_agent"],
                "input": data.get("input", ""),
                "output": data["output"],
                "status": data["status"],
                "verify_reason": data.get("verify_reason", ""),
                "retries": int(data.get("retries", 0)),
                "ms": int(data.get("ms", 0)),
                "final": bool(data.get("final", False)),
            },
            prefer="return=minimal",
        )
    elif kind == "approval":
        _request(
            client,
            "POST",
            "approvals",
            body={
                "business_id": remote_bid,
                "local_id": data["local_id"],
                "action": data["action"],
                "summary": data["summary"],
                "payload_json": data["payload"],
                "status": data.get("status", "pending"),
            },
            prefer="return=minimal",
        )
    elif kind == "approval_decision":
        _request(
            client,
            "PATCH",
            "approvals",
            params={"business_id": f"eq.{remote_bid}", "local_id": f"eq.{data['local_id']}"},
            body={"status": data["status"], "decided_at": data["decided_at"]},
            prefer="return=minimal",
        )


def _worker():
    global _last_error, _synced_count
    with httpx.Client(timeout=httpx.Timeout(4.0, connect=2.0), trust_env=False) as client:
        while True:
            kind, data = _q.get()
            try:
                if enabled():
                    _handle(client, kind, data)
                    _synced_count += 1
                    _last_error = None
            except Exception as exc:
                # Never print credentials or response bodies; keep failure summary safe.
                _last_error = type(exc).__name__
                logger.warning("Supabase sync skipped (%s): %s", kind, _last_error)
            finally:
                _q.task_done()


def _ensure_worker():
    global _worker_started
    with _worker_lock:
        if not _worker_started:
            threading.Thread(target=_worker, name="klyra-supabase-sync", daemon=True).start()
            _worker_started = True


def enqueue(kind: str, data: dict):
    if not enabled():
        return
    _ensure_worker()
    try:
        _q.put_nowait((kind, data))
    except queue.Full:
        logger.warning("Supabase sync queue full; dropping %s", kind)


def flush(timeout: float = 5.0):
    """Wait briefly for queued sync jobs (useful in tests or shutdown)."""
    if not enabled():
        return
    _q.join() if timeout <= 0 else threading.Event().wait(0.01)
