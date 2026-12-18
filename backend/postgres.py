"""Compatibility for the application's fixed SQL statements. No user SQL here."""

import json
import struct

class Row(dict):
    def __getitem__(self, key):
        if isinstance(key, int):
            return tuple(self.values())[key]
        return super().__getitem__(key)


def row_factory(cursor):
    fields = [x.name for x in cursor.description or ()]
    return lambda values: Row(zip(fields, values))


class Insert:
    def __init__(self, cursor):
        result = cursor.fetchone()
        self.lastrowid = result[0] if result else None


class Postgres:
    def __init__(self, dsn):
        import psycopg
        self.conn = psycopg.connect(dsn, row_factory=row_factory, connect_timeout=5, prepare_threshold=None)

    def __enter__(self):
        self.conn.__enter__()
        return self

    def __exit__(self, *args):
        return self.conn.__exit__(*args)

    def executescript(self, sql):
        self.conn.execute(sql)

    def execute(self, sql, params=()):
        sql = sql.strip()
        # PostgreSQL sequences already keep task and approval IDs monotonic.
        if sql.startswith("INSERT OR REPLACE INTO reset_floor"):
            return self.conn.execute("SELECT 1")
        if sql.startswith("INSERT INTO tasks VALUES"):
            sql = "INSERT INTO tasks VALUES(DEFAULT," + sql.split("tasks)),", 1)[1]
        if sql.startswith("INSERT INTO approvals(id,"):
            sql = sql.split("VALUES(", 1)[0] + "VALUES(DEFAULT," + sql.split("approvals)),", 1)[1]
        returning = sql.startswith(tuple("INSERT INTO " + table for table in (
            "business(", "orders(", "customers(", "tasks ", "approvals(", "documents(", "events(", "users("
        ))) and "RETURNING " not in sql
        if returning:
            sql += " RETURNING id"
        cursor = self.conn.execute(sql.replace("%", "%%").replace("?", "%s"), params)
        return Insert(cursor) if returning else cursor

    def executemany(self, sql, params):
        with self.conn.cursor() as cur:
            cur.executemany(sql.replace("%", "%%").replace("?", "%s"), params)


def index_vectors(con, did):
    rows = con.execute("""SELECT c.id,d.title,c.document_id,c.text,c.embedding,c.page FROM chunks c
            JOIN documents d ON d.id=c.document_id WHERE c.document_id=? AND c.embedding IS NOT NULL""", (did,))
    con.executemany("""INSERT INTO embeddings(id,source,doc_id,chunk,embedding,meta)
                    VALUES (?,?,?,?,?::vector,?::jsonb) ON CONFLICT(id) DO NOTHING""", [
        (r[0],r[1],r[2],r[3],json.dumps(struct.unpack("768f",r[4])),json.dumps({"page":r[5]}))
        for r in rows if len(r[4]) == 3072
    ])


def readable(rows, org, role, vector):
    access = """ WHERE d.org_id=? AND c.access_roles_json::jsonb @> ?::jsonb
              AND d.access_roles_json::jsonb @> ?::jsonb"""
    params = (org, json.dumps([role]), json.dumps([role]))
    base = """SELECT c.id,d.title,c.page,c.text,c.embedding FROM chunks c
              JOIN documents d ON c.document_id=d.id"""
    if vector is not None and len(vector) == 768:
        hits = rows(base + " JOIN embeddings e ON e.id=c.id" + access +
                    " ORDER BY e.embedding <=> ?::vector LIMIT 48", *params, json.dumps(vector))
        if hits:
            return hits
    return rows(base + access, *params)
