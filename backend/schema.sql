PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS business(
 id INTEGER PRIMARY KEY, name TEXT, type TEXT, tone TEXT, hours TEXT, language TEXT,
 profile_json TEXT, active INTEGER NOT NULL DEFAULT 0);
CREATE UNIQUE INDEX IF NOT EXISTS one_active ON business(active) WHERE active=1;
CREATE TABLE IF NOT EXISTS products(
 id INTEGER PRIMARY KEY, business_id INTEGER REFERENCES business, name TEXT, category TEXT,
 price INTEGER NOT NULL CHECK(price>=0), stock INTEGER NOT NULL CHECK(stock>=0),
 low_stock_threshold INTEGER DEFAULT 3, attributes_json TEXT, UNIQUE(business_id,name));
CREATE TABLE IF NOT EXISTS faq(id INTEGER PRIMARY KEY,business_id INTEGER REFERENCES business,q TEXT,a TEXT);
CREATE TABLE IF NOT EXISTS customers(
 id INTEGER PRIMARY KEY, business_id INTEGER REFERENCES business, tg_id TEXT, name TEXT DEFAULT '',
 phone TEXT DEFAULT '', language TEXT, notes TEXT DEFAULT '{}', last_seen TEXT, UNIQUE(business_id,tg_id));
CREATE TABLE IF NOT EXISTS orders(
 id INTEGER PRIMARY KEY,business_id INTEGER REFERENCES business,customer_id INTEGER REFERENCES customers,
 items_json TEXT,total INTEGER,status TEXT CHECK(status IN ('new','confirmed','done','cancelled')),
 created_at TEXT,customer_name TEXT);
CREATE TABLE IF NOT EXISTS tasks(
 id INTEGER PRIMARY KEY,business_id INTEGER REFERENCES business,parent_id INTEGER REFERENCES tasks,
 from_agent TEXT,to_agent TEXT,input TEXT,output TEXT,status TEXT CHECK(status IN
 ('pending','running','verifying','done','failed','needs_approval','blocked')),
 verify_reason TEXT,retries INTEGER,ms INTEGER,created_at TEXT,final INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS task_business ON tasks(business_id,id);
CREATE TABLE IF NOT EXISTS events(
 id INTEGER PRIMARY KEY,business_id INTEGER REFERENCES business,source TEXT,type TEXT,payload_json TEXT,
 snapshot_path TEXT,created_at TEXT);
CREATE TABLE IF NOT EXISTS approvals(
 id INTEGER PRIMARY KEY, business_id INTEGER REFERENCES business,task_id INTEGER REFERENCES tasks,
 action TEXT,summary TEXT,payload_json TEXT,status TEXT DEFAULT 'pending' CHECK(status IN
 ('pending','approved','rejected')),decided_at TEXT,created_at TEXT);
CREATE TABLE IF NOT EXISTS users(
 id INTEGER PRIMARY KEY,tg_id TEXT,name TEXT,role TEXT CHECK(role IN ('owner','manager','warehouse','staff')),
 org_id INTEGER REFERENCES business,UNIQUE(tg_id,org_id));
CREATE TABLE IF NOT EXISTS documents(
 id INTEGER PRIMARY KEY,org_id INTEGER REFERENCES business,title TEXT,file_path TEXT,
 access_roles_json TEXT,uploaded_at TEXT);
CREATE TABLE IF NOT EXISTS chunks(
 id INTEGER PRIMARY KEY,document_id INTEGER REFERENCES documents,text TEXT,page INTEGER,embedding BLOB,
 access_roles_json TEXT);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT);
CREATE TABLE IF NOT EXISTS inventory_ledger(
 id INTEGER PRIMARY KEY, product_id INTEGER REFERENCES products, delta INTEGER NOT NULL,
 reason TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS product_entries ON inventory_ledger(product_id);
INSERT INTO inventory_ledger(product_id,delta,reason,created_at)
 SELECT id,stock,'opening',datetime('now') FROM products p
 WHERE NOT EXISTS(SELECT 1 FROM inventory_ledger l WHERE l.product_id=p.id);
CREATE TABLE IF NOT EXISTS reset_floor(name TEXT PRIMARY KEY,floor INTEGER NOT NULL);

-- One-to-one extension of legacy business rows, including original catalog IDs.
CREATE TABLE IF NOT EXISTS businesses(
 id INTEGER PRIMARY KEY REFERENCES business(id) ON DELETE CASCADE,
 slug TEXT UNIQUE, city TEXT NOT NULL DEFAULT '', branches INTEGER NOT NULL DEFAULT 1,
 enabled TEXT NOT NULL DEFAULT '[]', summary TEXT NOT NULL DEFAULT '{}');
CREATE TABLE IF NOT EXISTS business_members(
 user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 business_id INTEGER NOT NULL REFERENCES business(id) ON DELETE CASCADE,
 role TEXT NOT NULL CHECK(role IN ('owner','employee')), PRIMARY KEY(user_id,business_id));
CREATE TABLE IF NOT EXISTS sessions(
 digest TEXT PRIMARY KEY, user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
 business_id INTEGER REFERENCES business(id) ON DELETE SET NULL,
 expires INTEGER NOT NULL, tutorial INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS session_expiry ON sessions(expires);
CREATE TABLE IF NOT EXISTS tutorial_progress(
 user_id INTEGER REFERENCES users(id) ON DELETE CASCADE, role TEXT NOT NULL,
 step INTEGER NOT NULL, PRIMARY KEY(user_id,role));
CREATE TABLE IF NOT EXISTS task_hosts(
 task_id INTEGER PRIMARY KEY REFERENCES tasks(id) ON DELETE CASCADE, host TEXT, model TEXT);
CREATE INDEX IF NOT EXISTS doc_org ON documents(org_id);
CREATE INDEX IF NOT EXISTS chunk_doc ON chunks(document_id);

CREATE TABLE IF NOT EXISTS branch_reservations(
 business_id INTEGER REFERENCES business(id) ON DELETE CASCADE, variant TEXT NOT NULL,
 branch TEXT NOT NULL, qty INTEGER NOT NULL CHECK(qty>0),PRIMARY KEY(business_id,variant,branch));
