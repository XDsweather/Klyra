"""The only SQL boundary. Mutations run in short, explicit write transactions."""

import json
import sqlite3
from collections import Counter
from contextlib import contextmanager
from datetime import datetime
from typing import Iterator

from . import config as cfg
from . import supabase_sync


def now() -> str:
    return datetime.now().astimezone().isoformat(timespec="milliseconds")


def pack(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


@contextmanager
def connection(write=False) -> Iterator[sqlite3.Connection]:
    con = sqlite3.connect(cfg.DB, timeout=5)
    con.row_factory = sqlite3.Row
    try:
        con.execute("PRAGMA foreign_keys=ON")
        if write:
            con.execute("BEGIN IMMEDIATE")
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def rows(sql, *args) -> list[dict]:
    with connection() as con:
        return [dict(r) for r in con.execute(sql, args)]


def execute(sql, *args) -> int:
    with connection(True) as con:
        return con.execute(sql, args).lastrowid


def initialize():
    cfg.STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    cfg.SNAPSHOTS.mkdir(mode=0o700, parents=True, exist_ok=True)
    with connection() as con:
        con.executescript((cfg.BASE / "schema.sql").read_text(encoding="utf-8"))


def business() -> dict:
    result = rows("SELECT id,name,type,tone,hours,language FROM business WHERE active=1")
    return result[0] if result else {}


def update_business(org: int, name: str, kind: str, tone: str, hours: str) -> dict:
    with connection(True) as con:
        row = con.execute(
            "UPDATE business SET name=?,type=?,tone=?,hours=? WHERE id=? AND active=1 "
            "RETURNING id,name,type,tone,hours,language",
            (name, kind, tone, hours, org),
        ).fetchone()
        if not row:
            raise ValueError("Inactive business")
        return dict(row)


def add_product(org: int, name: str, category: str, price: int, stock: int, description: str = "") -> dict:
    from . import security

    target_key = security.norm(name)
    with connection(True) as con:
        if not con.execute("SELECT 1 FROM business WHERE id=? AND active=1", (org,)).fetchone():
            raise ValueError("Inactive business")
        existing = con.execute("SELECT name FROM products WHERE business_id=?", (org,)).fetchall()
        if any(security.norm(r["name"]) == target_key for r in existing):
            raise ValueError("Duplicate product")
        pid = con.execute(
            "INSERT INTO products(business_id,name,category,price,stock,attributes_json) VALUES(?,?,?,?,?,?)",
            (org, name, category, price, stock, pack({"description": description})),
        ).lastrowid
        con.execute(
            "INSERT INTO inventory_ledger VALUES(NULL,?,?,?,?)",
            (pid, stock, "manual add", now()),
        )
        return dict(
            id=pid,
            business_id=org,
            name=name,
            category=category,
            price=price,
            stock=stock,
            low_stock_threshold=3,
            description=description,
        )


def merge_products(org: int, catalog: list) -> tuple[int, int]:
    """Merge parsed Excel rows into the active business without wiping orders/chats/docs."""
    from . import security

    added, updated = 0, 0
    with connection(True) as con:
        if not con.execute("SELECT 1 FROM business WHERE id=? AND active=1", (org,)).fetchone():
            raise ValueError("Inactive business")
        existing_rows = con.execute(
            "SELECT id,name,stock FROM products WHERE business_id=?", (org,)
        ).fetchall()
        by_norm = {security.norm(r["name"]): r for r in existing_rows}
        stamp = now()
        for name, category, price, stock, description in catalog:
            key = security.norm(name)
            match = by_norm.get(key)
            if match:
                con.execute(
                    "UPDATE products SET name=?,category=?,price=?,stock=?,attributes_json=? WHERE id=?",
                    (name, category, price, stock, pack({"description": description}), match["id"]),
                )
                delta = stock - match["stock"]
                if delta != 0:
                    con.execute(
                        "INSERT INTO inventory_ledger VALUES(NULL,?,?,?,?)",
                        (match["id"], delta, "excel import", stamp),
                    )
                updated += 1
            else:
                pid = con.execute(
                    "INSERT INTO products(business_id,name,category,price,stock,attributes_json) VALUES(?,?,?,?,?,?)",
                    (org, name, category, price, stock, pack({"description": description})),
                ).lastrowid
                con.execute(
                    "INSERT INTO inventory_ledger VALUES(NULL,?,?,?,?)",
                    (pid, stock, "excel import", stamp),
                )
                by_norm[key] = {"id": pid, "name": name, "stock": stock}
                added += 1
    return added, updated


def profile(org: int) -> dict:
    return json.loads(rows("SELECT profile_json FROM business WHERE id=?", org)[0]["profile_json"])


def create_business(
    name: str, kind: str, tone: str, hours: str, catalog: list, prompts: dict, *, reset=False
) -> int:
    with connection(True) as con:
        if reset:
            if not cfg.DEMO_MODE:
                raise ValueError("Reset available in demo mode only")
            # Keep feed cursors and Telegram approval IDs monotonic across live resets.
            for table in ("tasks", "approvals"):
                con.execute(
                    f"""INSERT OR REPLACE INTO reset_floor VALUES(?,max(
                     coalesce((SELECT floor FROM reset_floor WHERE name=?),0),
                     coalesce((SELECT max(id) FROM {table}),0)))""",
                    (table, table),
                )
            for table in (
                "approvals",
                "tasks",
                "events",
                "orders",
                "inventory_ledger",
                "products",
                "customers",
                "users",
                "faq",
                "chunks",
                "documents",
            ):
                con.execute(f"DELETE FROM {table}")
        con.execute("UPDATE business SET active=0 WHERE active=1")
        org = con.execute(
            "INSERT INTO business VALUES(NULL,?,?,?,?,?,?,1)",
            (name, kind, tone, hours, "uz", pack(prompts)),
        ).lastrowid
        if reset:
            con.execute("DELETE FROM business WHERE id!=?", (org,))
        con.executemany(
            """INSERT INTO products(business_id,name,category,price,stock,attributes_json)
                         VALUES(?,?,?,?,?,?)""",
            [(org, n, c, p, s, pack({"description": d})) for n, c, p, s, d in catalog],
        )
        con.execute(
            """INSERT INTO inventory_ledger(product_id,delta,reason,created_at)
                       SELECT id,stock,'opening',? FROM products WHERE business_id=?""",
            (now(), org),
        )
        if cfg.OWNER_CHAT_ID:
            con.execute(
                "INSERT INTO users VALUES(NULL,?,'Owner','owner',?)", (str(cfg.OWNER_CHAT_ID), org)
            )
    supabase_sync.enqueue(
        "business",
        {
            "local_id": org,
            "name": name,
            "type": kind,
            "tone": tone,
            "hours": hours,
            "language": "uz",
            "profile_json": prompts,
            "products": catalog,
        },
    )
    return org


def products(org: int) -> list[dict]:
    data = rows("SELECT * FROM products WHERE business_id=? ORDER BY id", org)
    for p in data:
        p.update(json.loads(p.pop("attributes_json")))
    return data


def customer(org: int, uid: str) -> dict:
    execute(
        """INSERT INTO customers(business_id,tg_id,language,last_seen) VALUES(?,?,'uz',?)
             ON CONFLICT(business_id,tg_id) DO UPDATE SET last_seen=excluded.last_seen""",
        org,
        uid,
        now(),
    )
    return rows("SELECT * FROM customers WHERE business_id=? AND tg_id=?", org, uid)[0]


def remember(cid: int, notes: dict, language: str):
    execute("UPDATE customers SET notes=?,language=? WHERE id=?", pack(notes), language, cid)


def place_order(
    org: int, cid: int, name: str, phone: str, items: list, total: int, language: str
) -> tuple:
    """Recheck prices and reserve units atomically, even across concurrent buyers."""
    with connection(True) as con:
        if (
            not items
            or not con.execute("SELECT 1 FROM business WHERE id=? AND active=1", (org,)).fetchone()
        ):
            raise ValueError("Inactive business")
        lines, low = [], []
        for item in items:
            n, qty, price = (item[k] for k in ("name", "qty", "price"))
            if type(qty) != int or not 1 <= qty <= 999:
                raise ValueError("Quantity")
            r = con.execute(
                """UPDATE products SET stock=stock-? WHERE business_id=? AND name=?
                           AND price=? AND stock>=? RETURNING stock,low_stock_threshold,id""",
                (qty, org, n, price, qty),
            ).fetchone()
            if not r:
                raise ValueError("Stock or price changed")
            con.execute(
                "INSERT INTO inventory_ledger VALUES(NULL,?,?,?,?)", (r[2], -qty, "order", now())
            )
            lines.append(dict(name=n, qty=qty, price=price))
            if r[0] <= r[1]:
                low.append((n, r[0]))
        if total != sum(i["price"] * i["qty"] for i in lines):
            raise ValueError("Total")
        if not con.execute(
            """UPDATE customers SET name=?,phone=?,notes='{}',language=?
                               WHERE id=? AND business_id=?""",
            (name, phone, language, cid, org),
        ).rowcount:
            raise ValueError("Customer")
        oid = con.execute(
            """INSERT INTO orders VALUES(NULL,?,?,?,?,'new',?,?)""",
            (org, cid, pack(lines), total, now(), name),
        ).lastrowid
    supabase_sync.enqueue(
        "order",
        {
            "local_org_id": org,
            "local_id": oid,
            "customer_name": name,
            "items": lines,
            "total": total,
        },
    )
    return oid, low


def orders(org: int, limit: int) -> list[dict]:
    data = rows(
        """SELECT id,created_at ts,customer_name customer,items_json,total,status FROM orders
                 WHERE business_id=? ORDER BY id DESC LIMIT ?""",
        org,
        limit,
    )
    for r in data:
        r["items"] = json.loads(r.pop("items_json"))
    return data


def set_order_status(org: int, order_id: int, status: str) -> bool:
    if status not in ("confirmed", "done", "cancelled"):
        raise ValueError("Invalid order status")
    with connection(True) as con:
        cur = con.execute(
            "UPDATE orders SET status=? WHERE id=? AND business_id=? AND status!='cancelled'",
            (status, order_id, org),
        )
        return cur.rowcount > 0


def log(
    org: int,
    to: str,
    status: str,
    text: str,
    parent=None,
    sender="manager",
    ms=0,
    reason="",
    retries=0,
    request="",
    final=False,
) -> int:
    tid = execute(
        """INSERT INTO tasks VALUES(
         (SELECT floor+1 FROM reset_floor WHERE name='tasks' AND NOT EXISTS(SELECT 1 FROM tasks)),
         ?,?,?,?,?,?,?,?,?,?,?,?)""",
        org,
        parent,
        sender,
        to,
        request,
        text,
        status,
        reason,
        retries,
        ms,
        now(),
        int(final),
    )
    if final:
        supabase_sync.enqueue(
            "task",
            {
                "local_org_id": org,
                "local_id": tid,
                "parent_id": parent,
                "from_agent": sender,
                "to_agent": to,
                "input": request,
                "output": text,
                "status": status,
                "verify_reason": reason,
                "retries": retries,
                "ms": ms,
                "final": final,
            },
        )
    return tid


def feed(org: int, after: int) -> list[dict]:
    return rows(
        """SELECT id,created_at ts,from_agent,to_agent,output text,CASE WHEN verify_reason='fallback' THEN 'fallback' ELSE status END AS status,ms,parent_id
                   FROM tasks WHERE business_id=? AND id>? ORDER BY id LIMIT 500""",
        org,
        after,
    )


def alert(org: int, kind: str, text: str, snapshot=None, source="system") -> int:
    eid = execute(
        "INSERT INTO events VALUES(NULL,?,?,?,?,?,?)",
        org,
        source,
        kind,
        pack({"text": text}),
        snapshot,
        now(),
    )
    supabase_sync.enqueue(
        "event",
        {
            "local_org_id": org,
            "source": source,
            "type": kind,
            "text": text,
            "snapshot": snapshot,
        },
    )
    return eid


def alerts(org: int, limit: int) -> list[dict]:
    out = rows(
        """SELECT id,created_at ts,type,payload_json,snapshot_path FROM events
                WHERE business_id=? ORDER BY id DESC LIMIT ?""",
        org,
        limit,
    )
    for r in out:
        r["text"] = json.loads(r.pop("payload_json"))["text"]
        path = r.pop("snapshot_path")
        r["snapshot_url"] = "/snapshots/" + path if path else None
    return out


def has_snapshot(org: int, name: str) -> bool:
    return bool(rows("SELECT 1 FROM events WHERE business_id=? AND snapshot_path=? LIMIT 1", org, name))


def stats(org: int) -> dict:
    since = now()[:10]
    sale = rows(
        """SELECT count(*) n, coalesce(sum(total),0) total FROM orders
                 WHERE business_id=? AND created_at>=? AND status!='cancelled'""",
        org,
        since,
    )[0]
    alarms = rows(
        """SELECT count(*) n,count(CASE WHEN type='injection_blocked' THEN 1 END) attacks
                   FROM events WHERE business_id=? AND created_at>=?""",
        org,
        since,
    )[0]
    checks = Counter(
        r["status"]
        for r in rows(
            """SELECT status FROM tasks WHERE business_id=?
                     AND final=1 AND created_at>=?""",
            org,
            since,
        )
    )
    passed = checks["done"] + checks["needs_approval"]
    return dict(
        orders_today=sale["n"],
        revenue_today=sale["total"],
        alerts_today=alarms["n"],
        verified_pct=round(100 * passed / max(1, passed + checks["failed"]), 1),
        injections_blocked=alarms["attacks"],
        hours_saved=round(passed * 3 / 60, 2),
    )


def propose(org: int, task: int, action: str, summary: str, payload: dict) -> int:
    if action not in cfg.RISKY:
        raise ValueError("Unknown action")
    aid = execute(
        """INSERT INTO approvals(id,business_id,task_id,action,summary,payload_json,created_at)
                      VALUES((SELECT floor+1 FROM reset_floor WHERE name='approvals'
                           AND NOT EXISTS(SELECT 1 FROM approvals)),?,?,?,?,?,?)""",
        org,
        task,
        action,
        summary,
        pack(payload),
        now(),
    )
    supabase_sync.enqueue(
        "approval",
        {
            "local_org_id": org,
            "local_id": aid,
            "action": action,
            "summary": summary,
            "payload": payload,
            "status": "pending",
        },
    )
    return aid


def approvals(org: int) -> list[dict]:
    result = rows(
        """SELECT id,created_at ts,action,summary,payload_json FROM approvals
                   WHERE business_id=? AND status='pending' ORDER BY id DESC""",
        org,
    )
    for r in result:
        r["payload"] = json.loads(r.pop("payload_json"))
    return result


def decide(org: int, aid: int, approve: bool) -> bool:
    """A single consumer wins. Demo publishing and outreach are audit-only."""
    with connection(True) as con:
        row = con.execute(
            """UPDATE approvals SET status=?,decided_at=? WHERE id=? AND business_id=?
                           AND status='pending' RETURNING *""",
            ("approved" if approve else "rejected", now(), aid, org),
        ).fetchone()
        if not row:
            return False
        if approve and row["action"] == "publish_post":
            payload = json.loads(row["payload_json"])
            if not con.execute(
                "SELECT 1 FROM products WHERE id=? AND business_id=? AND price=? AND stock>0",
                (payload["product_id"], org, payload["price"]),
            ).fetchone():
                con.execute("UPDATE approvals SET status='rejected' WHERE id=?", (aid,))
                con.execute(
                    """INSERT INTO tasks(business_id,parent_id,from_agent,to_agent,output,status,
                        verify_reason,retries,ms,created_at) VALUES(?,?,'manager','marketing',?,'failed',?,0,0,?)""",
                    (
                        org,
                        row["task_id"],
                        "Reklama bekor qilindi · mahsulot o‘zgardi",
                        "stale approval",
                        now(),
                    ),
                )
                return False
        agency = "archive" if row["action"] == "draft_document" else "marketing"
        text = ("Tasdiqlandi" if approve else "Rad etildi") + " · " + row["summary"]
        if approve and row["action"] == "publish_post":
            text = "E’lon qilindi (demo) · " + row["summary"]
        con.execute(
            """INSERT INTO tasks(business_id,parent_id,from_agent,to_agent,input,output,status,
                       verify_reason,retries,ms,created_at) VALUES(?,?,'manager',?,?,?,'done',?,0,0,?)""",
            (
                org,
                row["task_id"],
                agency,
                row["action"],
                text,
                "approved" if approve else "rejected",
                now(),
            ),
        )
    supabase_sync.enqueue(
        "approval_decision",
        {
            "local_org_id": org,
            "local_id": aid,
            "status": "approved" if approve else "rejected",
            "decided_at": now(),
        },
    )
    return True


def setting(key: str, default=None):
    data = rows("SELECT value FROM settings WHERE key=?", key)
    return json.loads(data[0]["value"]) if data else default


def set_setting(key: str, value):
    execute("INSERT OR REPLACE INTO settings VALUES(?,?)", key, pack(value))


def add_document(org: int, title: str, filename: str, roles: list, chunks: list) -> int:
    with connection(True) as con:
        did = con.execute(
            "INSERT INTO documents VALUES(NULL,?,?,?,?,?)", (org, title, filename, pack(roles), now())
        ).lastrowid
        con.executemany(
            "INSERT INTO chunks VALUES(NULL,?,?,?,?,?)",
            [(did, text, page, vec, pack(roles)) for page, text, vec in chunks],
        )
        return did


def readable(org: int, role: str) -> list[dict]:
    if role not in cfg.ROLES:
        return []
    return rows(
        """SELECT c.id,d.title,c.page,c.text,c.embedding FROM chunks c
                   JOIN documents d ON d.id=c.document_id WHERE d.org_id=?
                   AND EXISTS(SELECT 1 FROM json_each(c.access_roles_json) WHERE value=?)
                   AND EXISTS(SELECT 1 FROM json_each(d.access_roles_json) WHERE value=?)""",
        org,
        role,
        role,
    )


def approved_draft(org: int, aid: int):
    data = rows(
        """SELECT payload_json FROM approvals WHERE business_id=? AND id=?
                 AND status='approved' AND action='draft_document'""",
        org,
        aid,
    )
    return json.loads(data[0]["payload_json"]) if data else None


def leads(org: int) -> list[int]:
    return [
        r["id"]
        for r in rows(
            """SELECT c.id FROM customers c WHERE business_id=? AND notes!='{}'
                  AND NOT EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=c.id AND o.status!='cancelled')
                  ORDER BY last_seen DESC LIMIT 100""",
            org,
        )
    ]


def top_products(org: int) -> list[tuple]:
    orders_today = rows(
        """SELECT items_json FROM orders WHERE business_id=? AND created_at>=?
                        AND status!='cancelled'""",
        org,
        now()[:10],
    )
    counts = Counter()
    for r in orders_today:
        for item in json.loads(r["items_json"]):
            counts[item["name"]] += item["qty"]
    return counts.most_common(3)


def discrepancies(org: int) -> list[dict]:
    return rows(
        """SELECT p.name,p.stock,SUM(l.delta) AS expected FROM products p JOIN inventory_ledger l
                  ON p.id=l.product_id WHERE p.business_id=? GROUP BY p.id HAVING p.stock!=SUM(l.delta)""",
        org,
    )


def adjust(org: int, id: int, old: int, stock: int) -> dict:
    with connection(True) as con:
        row = con.execute(
            """UPDATE products SET stock=? WHERE id=? AND business_id=? AND stock=?
                           RETURNING name,stock,low_stock_threshold""",
            (stock, id, org, old),
        ).fetchone()
        if not row:
            raise ValueError("Stock changed")
        balance = con.execute(
            "SELECT coalesce(sum(delta),0) FROM inventory_ledger WHERE product_id=?", (id,)
        ).fetchone()[0]
        con.execute(
            "INSERT INTO inventory_ledger VALUES(NULL,?,?,?,?)",
            (id, stock - balance, "owner count", now()),
        )
        return dict(row)


def task_status(org: int, tid: int):
    found = rows("SELECT status FROM tasks WHERE business_id=? AND id=?", org, tid)
    return found[0]["status"] if found else None


def save_settings(changes: dict):
    with connection(True) as con:
        con.executemany(
            "INSERT OR REPLACE INTO settings VALUES(?,?)", [(k, pack(v)) for k, v in changes.items()]
        )


def create_account(name: str, contact: str, password_hash: str, salt: str) -> dict:
    with connection(True) as con:
        aid = con.execute(
            "INSERT INTO accounts(name,contact,password_hash,salt,created_at) VALUES(?,?,?,?,?)",
            (name, contact, password_hash, salt, now()),
        ).lastrowid
    supabase_sync.enqueue(
        "account",
        {
            "name": name,
            "contact": contact,
            "password_hash": password_hash,
            "salt": salt,
        },
    )
    return {"id": aid, "name": name, "contact": contact}


def account_by_contact(contact: str) -> dict | None:
    found = rows(
        "SELECT id,name,contact,password_hash,salt FROM accounts WHERE contact=? LIMIT 1",
        contact,
    )
    return found[0] if found else None


def save_session(token: str, expires_at: float, user: dict | None = None):
    import time

    with connection(True) as con:
        con.execute("DELETE FROM sessions WHERE expires_at<?", (time.time(),))
        con.execute(
            "INSERT OR REPLACE INTO sessions(token,expires_at,user_json) VALUES(?,?,?)",
            (token, expires_at, pack(user) if user else None),
        )


def get_session(token: str) -> dict | None:
    import time

    if not token:
        return None
    found = rows(
        "SELECT expires_at,user_json FROM sessions WHERE token=? LIMIT 1",
        token,
    )
    if not found or found[0]["expires_at"] < time.time():
        return None
    raw_user = found[0]["user_json"]
    return {"user": json.loads(raw_user) if raw_user else None}


def delete_session(token: str):
    if not token:
        return
    execute("DELETE FROM sessions WHERE token=?", token)


def metrics(org: int) -> dict:
    daily = stats(org)
    grouped = rows(
        """SELECT to_agent,round(avg(ms),1) mean_ms, sum(retries) retried,
                    count(*) total FROM tasks WHERE business_id=? AND final=1 AND created_at>=?
                    GROUP BY to_agent""",
        org,
        now()[:10],
    )
    return dict(
        avg_response_ms={r["to_agent"]: r["mean_ms"] for r in grouped},
        tasks_today=sum(r["total"] for r in grouped),
        retries=sum(r["retried"] for r in grouped),
        verified_pct=daily["verified_pct"],
        injections_blocked=daily["injections_blocked"],
    )
