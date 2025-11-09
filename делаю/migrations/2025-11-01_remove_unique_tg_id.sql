PRAGMA foreign_keys=OFF;
BEGIN TRANSACTION;

-- 1) Drop UNIQUE on partners.tg_id by recreating the table
CREATE TABLE partners_new (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    tg_id INTEGER NOT NULL,
    partner_type TEXT NOT NULL DEFAULT 'Online',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tg_id) REFERENCES users (tg_id)
);
INSERT INTO partners_new (id, name, description, tg_id, partner_type, created_at)
SELECT id, name, description, tg_id, partner_type, created_at FROM partners;
DROP TABLE partners;
ALTER TABLE partners_new RENAME TO partners;
CREATE INDEX IF NOT EXISTS idx_partners_tg_id ON partners (tg_id);

-- 2) Point models.partner_id to users(tg_id) instead of partners(tg_id)
CREATE TABLE models_new (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id INTEGER NOT NULL,
    partner_id INTEGER NOT NULL,
    photo TEXT NOT NULL,
    name TEXT NOT NULL,
    age INTEGER NOT NULL,
    telegram TEXT NOT NULL,
    additional_info TEXT DEFAULT '',
    model_type TEXT NOT NULL DEFAULT 'Online',
    status TEXT DEFAULT 'На рассмотрении',
    shifts INTEGER DEFAULT 0,
    drop_reason TEXT DEFAULT '',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (agent_id) REFERENCES users (tg_id),
    FOREIGN KEY (partner_id) REFERENCES users (tg_id)
);
INSERT INTO models_new (id, agent_id, partner_id, photo, name, age, telegram, additional_info, model_type, status, shifts, drop_reason, created_at)
SELECT id, agent_id, partner_id, photo, name, age, telegram, additional_info, model_type, status, shifts, drop_reason, created_at FROM models;
DROP TABLE models;
ALTER TABLE models_new RENAME TO models;

COMMIT;
PRAGMA foreign_keys=ON;
