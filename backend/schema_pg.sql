CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS business(
 id BIGSERIAL PRIMARY KEY, name TEXT, type TEXT, tone TEXT, hours TEXT, language TEXT,
 profile_json TEXT, active BIGINT NOT NULL DEFAULT 0);
CREATE UNIQUE INDEX IF NOT EXISTS one_active ON business(active) WHERE active=1;
CREATE TABLE IF NOT EXISTS products(
 id BIGSERIAL PRIMARY KEY, business_id BIGINT REFERENCES business, name TEXT, category TEXT,
 price BIGINT NOT NULL CHECK(price>=0), stock BIGINT NOT NULL CHECK(stock>=0),
 low_stock_threshold BIGINT DEFAULT 3, attributes_json TEXT, UNIQUE(business_id,name));
CREATE TABLE IF NOT EXISTS faq(id BIGSERIAL PRIMARY KEY,business_id BIGINT REFERENCES business,q TEXT,a TEXT);
CREATE TABLE IF NOT EXISTS customers(
 id BIGSERIAL PRIMARY KEY, business_id BIGINT REFERENCES business, tg_id TEXT, name TEXT DEFAULT '',
 phone TEXT DEFAULT '', language TEXT, notes TEXT DEFAULT '{}', last_seen TEXT, UNIQUE(business_id,tg_id));
CREATE TABLE IF NOT EXISTS orders(
 id BIGSERIAL PRIMARY KEY,business_id BIGINT REFERENCES business,customer_id BIGINT REFERENCES customers,
 items_json TEXT,total BIGINT,status TEXT CHECK(status IN ('new','confirmed','done','cancelled')),
 created_at TEXT,customer_name TEXT);
CREATE TABLE IF NOT EXISTS tasks(
 id BIGSERIAL PRIMARY KEY,business_id BIGINT REFERENCES business,parent_id BIGINT REFERENCES tasks,
 from_agent TEXT,to_agent TEXT,input TEXT,output TEXT,status TEXT CHECK(status IN
 ('pending','running','verifying','done','failed','needs_approval','blocked')),
 verify_reason TEXT,retries BIGINT,ms BIGINT,created_at TEXT,final BIGINT DEFAULT 0);
CREATE INDEX IF NOT EXISTS task_business ON tasks(business_id,id);
CREATE TABLE IF NOT EXISTS events(
 id BIGSERIAL PRIMARY KEY,business_id BIGINT REFERENCES business,source TEXT,type TEXT,payload_json TEXT,
 snapshot_path TEXT,created_at TEXT);
CREATE TABLE IF NOT EXISTS approvals(
 id BIGSERIAL PRIMARY KEY, business_id BIGINT REFERENCES business,task_id BIGINT REFERENCES tasks,
 action TEXT,summary TEXT,payload_json TEXT,status TEXT DEFAULT 'pending' CHECK(status IN
 ('pending','approved','rejected')),decided_at TEXT,created_at TEXT);
CREATE TABLE IF NOT EXISTS users(
 id BIGSERIAL PRIMARY KEY,tg_id TEXT,name TEXT,role TEXT CHECK(role IN ('owner','manager','warehouse','staff')),
 org_id BIGINT REFERENCES business,UNIQUE(tg_id,org_id));
CREATE TABLE IF NOT EXISTS documents(
 id BIGSERIAL PRIMARY KEY,org_id BIGINT REFERENCES business,title TEXT,file_path TEXT,
 access_roles_json TEXT,uploaded_at TEXT);
CREATE TABLE IF NOT EXISTS chunks(
 id BIGSERIAL PRIMARY KEY,document_id BIGINT REFERENCES documents,text TEXT,page BIGINT,embedding BYTEA,
 access_roles_json TEXT);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT);
CREATE TABLE IF NOT EXISTS inventory_ledger(
 id BIGSERIAL PRIMARY KEY, product_id BIGINT REFERENCES products, delta BIGINT NOT NULL,
 reason TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS product_entries ON inventory_ledger(product_id);
INSERT INTO inventory_ledger(product_id,delta,reason,created_at)
 SELECT id,stock,'opening',CURRENT_TIMESTAMP::text FROM products p
 WHERE NOT EXISTS(SELECT 1 FROM inventory_ledger l WHERE l.product_id=p.id);
CREATE TABLE IF NOT EXISTS reset_floor(name TEXT PRIMARY KEY,floor BIGINT NOT NULL);

-- One-to-one extension of legacy business rows, including original catalog IDs.
CREATE TABLE IF NOT EXISTS businesses(
 id BIGINT PRIMARY KEY REFERENCES business(id) ON DELETE CASCADE,
 slug TEXT UNIQUE, city TEXT NOT NULL DEFAULT '', branches BIGINT NOT NULL DEFAULT 1,
 enabled TEXT NOT NULL DEFAULT '[]', summary TEXT NOT NULL DEFAULT '{}');
CREATE TABLE IF NOT EXISTS business_members(
 user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 business_id BIGINT NOT NULL REFERENCES business(id) ON DELETE CASCADE,
 role TEXT NOT NULL CHECK(role IN ('owner','employee')), PRIMARY KEY(user_id,business_id));
CREATE TABLE IF NOT EXISTS sessions(
 digest TEXT PRIMARY KEY, user_id BIGINT REFERENCES users(id) ON DELETE CASCADE,
 business_id BIGINT REFERENCES business(id) ON DELETE SET NULL,
 expires BIGINT NOT NULL, tutorial BIGINT NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS session_expiry ON sessions(expires);
CREATE TABLE IF NOT EXISTS tutorial_progress(
 user_id BIGINT REFERENCES users(id) ON DELETE CASCADE, role TEXT NOT NULL,
 step BIGINT NOT NULL, PRIMARY KEY(user_id,role));
CREATE TABLE IF NOT EXISTS task_hosts(
 task_id BIGINT PRIMARY KEY REFERENCES tasks(id) ON DELETE CASCADE, host TEXT, model TEXT);
CREATE INDEX IF NOT EXISTS doc_org ON documents(org_id);
CREATE INDEX IF NOT EXISTS chunk_doc ON chunks(document_id);

ALTER TABLE users ADD COLUMN IF NOT EXISTS login TEXT;
ALTER TABLE users ADD COLUMN IF NOT EXISTS password_hash TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS account_login ON users(login);
CREATE TABLE IF NOT EXISTS embeddings(
 id BIGINT PRIMARY KEY REFERENCES chunks(id) ON DELETE CASCADE,
 source TEXT,doc_id BIGINT REFERENCES documents(id) ON DELETE CASCADE,
 chunk TEXT, embedding vector(768), meta jsonb);
CREATE INDEX IF NOT EXISTS embed_cosine ON embeddings USING hnsw (embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS branch_reservations(
 business_id INTEGER REFERENCES business(id) ON DELETE CASCADE, variant TEXT NOT NULL,
 branch TEXT NOT NULL, qty INTEGER NOT NULL CHECK(qty>0),PRIMARY KEY(business_id,variant,branch));
