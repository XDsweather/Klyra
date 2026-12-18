"""The only SQL boundary. Mutations run in short, explicit write transactions."""

import json
import sqlite3
from contextvars import ContextVar
from .postgres import Postgres

current_org = ContextVar("current_org", default=None)
current_user = ContextVar("current_user", default=None)
current_session = ContextVar("current_session", default=None)
current_role = ContextVar("current_role", default="owner")
from collections import Counter
from contextlib import contextmanager
from datetime import datetime
from typing import Iterator

from . import config as cfg


def now() -> str:
    return datetime.now().astimezone().isoformat(timespec="milliseconds")


def pack(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


@contextmanager
def connection(write=False) -> Iterator[sqlite3.Connection]:
    if cfg.DATABASE_URL:
        with Postgres(cfg.DATABASE_URL) as con:
            yield con
        return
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
        return getattr(con.execute(sql, args), "lastrowid", None)


def initialize():
    cfg.STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    cfg.SNAPSHOTS.mkdir(mode=0o700, parents=True, exist_ok=True)
    with connection() as con:
        schema = "schema_pg.sql" if cfg.DATABASE_URL else "schema.sql"
        con.executescript((cfg.BASE / schema).read_text(encoding="utf-8"))
        if not cfg.DATABASE_URL:
            existing = {r[1] for r in con.execute("PRAGMA table_info(users)")}
            for field in ("login", "password_hash"):
                if field not in existing:
                    con.execute(f"ALTER TABLE users ADD COLUMN {field} TEXT")
            con.execute("CREATE UNIQUE INDEX IF NOT EXISTS account_login ON users(login)")


def business() -> dict:
    query = "SELECT id,name,type,tone,hours,language FROM business WHERE "
    selected = current_org.get()
    result = rows(query + "id=?", selected) if selected else rows(query + "active=1")
    return result[0] if result else {}


def profile(org: int) -> dict:
    return json.loads(rows("SELECT profile_json FROM business WHERE id=?", org)[0]["profile_json"])


def create_business(
    name: str, kind: str, tone: str, hours: str, catalog: list, prompts: dict, *, reset=False, metadata=None, activate=True, member=None
) -> int:
    with connection(True) as con:
        if reset:
            if not cfg.DEMO_MODE:
                raise ValueError("Reset available in demo mode only")
            if con.execute("SELECT 1 FROM users WHERE login IS NOT NULL LIMIT 1").fetchone() or con.execute(
                "SELECT 1 FROM businesses LIMIT 1"
            ).fetchone():
                raise ValueError("Use an isolated KLYRA_STATE for reset. This database contains accounts or businesses.")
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
        if activate:
            con.execute("UPDATE business SET active=0 WHERE active=1")
        org = con.execute(
            "INSERT INTO business(name,type,tone,hours,language,profile_json,active) VALUES(?,?,?,?,?,?,?)",
            (name, kind, tone, hours, "uz", pack(prompts), int(activate)),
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
        if metadata:
            con.execute("INSERT INTO businesses(id,slug,city,branches,enabled,summary) VALUES(?,?,?,?,?,?)",
                        (org, metadata.get("slug"), metadata["city"], metadata["branches"],
                         pack(metadata["enabled"]), pack(metadata.get("summary", {}))))
        if member:
            con.execute("INSERT INTO business_members VALUES(?,?,'owner')", (member, org))
        if cfg.OWNER_CHAT_ID and activate:
            con.execute(
                "INSERT INTO users(tg_id,name,role,org_id) VALUES(?,'Owner','owner',?)", (str(cfg.OWNER_CHAT_ID), org)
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
            or (current_org.get() is not None and current_org.get() != org)
            or not con.execute("SELECT 1 FROM business WHERE id=? AND (active=1 OR id=?)",
                               (org, current_org.get())).fetchone()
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
                "INSERT INTO inventory_ledger(product_id,delta,reason,created_at) VALUES(?,?,?,?)", (r[2], -qty, "order", now())
            )
            line = dict(name=n, qty=qty, price=price)
            if item.get("variant"):
                from .tools.shop import lookup
                option = lookup(dict(id=item["variant"],branch=item["branch"],qty=qty))
                if option["nomi"]!=n or option["price"]!=price:
                    raise ValueError("Mismatched variant")
                reserved = con.execute("""INSERT INTO branch_reservations(business_id,variant,branch,qty)
                    VALUES(?,?,?,?) ON CONFLICT(business_id,variant,branch)
                    DO UPDATE SET qty=branch_reservations.qty+excluded.qty
                    WHERE branch_reservations.qty+excluded.qty<=? RETURNING qty""",
                    (org,item["variant"],item["branch"],qty,option["qty"])).fetchone()
                if not reserved:
                    raise ValueError("Variant unavailable")
                line.update(variant=item["variant"],branch=item["branch"])
            lines.append(line)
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
            """INSERT INTO orders(business_id,customer_id,items_json,total,status,created_at,customer_name) VALUES(?,?,?,?,'new',?,?)""",
            (org, cid, pack(lines), total, now(), name),
        ).lastrowid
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
    machine=None,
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
    if machine:
        execute("INSERT INTO task_hosts VALUES(?,?,?)", tid, *machine)
    return tid


def feed(org: int, after: int) -> list[dict]:
    return rows(
        """SELECT id,created_at ts,from_agent,to_agent,output text,CASE WHEN verify_reason='fallback' THEN 'fallback' ELSE status END AS status,ms,parent_id,h.host,h.model
                   FROM tasks LEFT JOIN task_hosts h ON h.task_id=tasks.id WHERE business_id=? AND id>? ORDER BY id LIMIT 500""",
        org,
        after,
    )


def alert(org: int, kind: str, text: str, snapshot=None, source="system") -> int:
    return execute(
        "INSERT INTO events(business_id,source,type,payload_json,snapshot_path,created_at) VALUES(?,?,?,?,?,?)",
        org,
        source,
        kind,
        pack({"text": text}),
        snapshot,
        now(),
    )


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
    return execute(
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
            text = "Qoralama tasdiqlandi · " + row["summary"]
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
    return True


def setting(key: str, default=None):
    data = rows("SELECT value FROM settings WHERE key=?", key)
    return json.loads(data[0]["value"]) if data else default


def set_setting(key: str, value):
    execute("INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", key, pack(value))


def add_document(org: int, title: str, filename: str, roles: list, chunks: list) -> int:
    with connection(True) as con:
        did = con.execute(
            "INSERT INTO documents(org_id,title,file_path,access_roles_json,uploaded_at) VALUES(?,?,?,?,?)", (org, title, filename, pack(roles), now())
        ).lastrowid
        con.executemany(
            "INSERT INTO chunks(document_id,text,page,embedding,access_roles_json) VALUES(?,?,?,?,?)",
            [(did, text, page, vec, pack(roles)) for page, text, vec in chunks],
        )
        if cfg.DATABASE_URL:
            from .postgres import index_vectors
            index_vectors(con, did)
        return did


def readable(org: int, role: str, vector=None) -> list[dict]:
    if role not in cfg.ROLES:
        return []
    if cfg.DATABASE_URL:
        from .postgres import readable as pg_readable
        return pg_readable(rows, org, role, vector)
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
            "INSERT INTO inventory_ledger(product_id,delta,reason,created_at) VALUES(?,?,?,?)",
            (id, stock - balance, "owner count", now()),
        )
        return dict(row)


def task_status(org: int, tid: int):
    found = rows("SELECT status FROM tasks WHERE business_id=? AND id=?", org, tid)
    return found[0]["status"] if found else None


def save_settings(changes: dict):
    with connection(True) as con:
        con.executemany(
            "INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", [(k, pack(v)) for k, v in changes.items()]
        )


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


def demo_slug(org):
    result = rows("SELECT slug FROM businesses WHERE id=?",org)
    return result[0]["slug"] if result else None


def enabled(org):
    result = rows("SELECT enabled FROM businesses WHERE id=?",org)
    return set(json.loads(result[0]["enabled"])) if result else set(cfg.ICONS)


def replace_catalog(org, products):
    """Import a catalog once. Inventory changes thereafter go through the ledger."""
    with connection(True) as con:
        if con.execute("SELECT 1 FROM products WHERE business_id=? LIMIT 1",(org,)).fetchone():
            return
        con.executemany("""INSERT INTO products(business_id,name,category,price,stock,attributes_json)
                       VALUES(?,?,?,?,?,?)""",
                        [(org,n,c,p,s,pack({"description":d})) for n,c,p,s,d in products])
        con.execute("""INSERT INTO inventory_ledger(product_id,delta,reason,created_at)
                    SELECT id,stock,'opening',? FROM products WHERE business_id=?""",(now(),org))
