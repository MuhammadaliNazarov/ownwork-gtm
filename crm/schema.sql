CREATE TABLE IF NOT EXISTS projects (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL COLLATE NOCASE UNIQUE, description TEXT NOT NULL DEFAULT '', color TEXT NOT NULL DEFAULT 'iris');
CREATE TABLE IF NOT EXISTS stages (
 id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL REFERENCES projects, name TEXT NOT NULL COLLATE NOCASE,
 kind TEXT NOT NULL CHECK(kind IN ('open','won','closed')), position INTEGER NOT NULL,
 UNIQUE(project_id,name), UNIQUE(project_id,id));
CREATE TABLE IF NOT EXISTS records (
 id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL REFERENCES projects, stage_id INTEGER NOT NULL,
 name TEXT NOT NULL, company TEXT NOT NULL, email TEXT NOT NULL, phone TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('Lead','Customer')),
 value_cents INTEGER NOT NULL CHECK(value_cents>=0), notes TEXT NOT NULL, archived INTEGER NOT NULL DEFAULT 0,
 source TEXT NOT NULL DEFAULT '', version INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 UNIQUE(project_id,id), FOREIGN KEY(project_id,stage_id) REFERENCES stages(project_id,id));
CREATE TABLE IF NOT EXISTS tasks (
 id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL REFERENCES projects, record_id INTEGER,
 title TEXT NOT NULL, due TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL,
 UNIQUE(project_id,id), FOREIGN KEY(project_id,record_id) REFERENCES records(project_id,id));
CREATE TABLE IF NOT EXISTS rules (
 id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL REFERENCES projects, stage_id INTEGER NOT NULL,
 name TEXT NOT NULL, title TEXT NOT NULL, days INTEGER NOT NULL CHECK(days BETWEEN 0 AND 365), enabled INTEGER NOT NULL,
 UNIQUE(project_id,id), FOREIGN KEY(project_id,stage_id) REFERENCES stages(project_id,id));
CREATE TABLE IF NOT EXISTS activity (
 id INTEGER PRIMARY KEY, project_id INTEGER REFERENCES projects, record_id INTEGER,
 category TEXT NOT NULL, message TEXT NOT NULL, created_at TEXT NOT NULL,
 CHECK(record_id IS NULL OR project_id IS NOT NULL), UNIQUE(project_id,id),
 FOREIGN KEY(project_id,record_id) REFERENCES records(project_id,id));
CREATE TABLE IF NOT EXISTS runs (
 id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL REFERENCES projects, record_id INTEGER NOT NULL,
 rule_id INTEGER NOT NULL, event_id INTEGER NOT NULL, task_id INTEGER,
 rule_name TEXT NOT NULL, stage_name TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE(rule_id,event_id),
 FOREIGN KEY(project_id,record_id) REFERENCES records(project_id,id), FOREIGN KEY(project_id,rule_id) REFERENCES rules(project_id,id),
 FOREIGN KEY(project_id,event_id) REFERENCES activity(project_id,id), FOREIGN KEY(project_id,task_id) REFERENCES tasks(project_id,id));
CREATE TABLE IF NOT EXISTS payments (
 id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL REFERENCES projects, record_id INTEGER NOT NULL,
 amount_cents INTEGER NOT NULL CHECK(typeof(amount_cents)='integer' AND amount_cents>0),
 received_on TEXT NOT NULL, note TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, voided_at TEXT,
 FOREIGN KEY(project_id,record_id) REFERENCES records(project_id,id));
CREATE TABLE IF NOT EXISTS commands (token TEXT PRIMARY KEY, body TEXT NOT NULL, result TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS ix_rules_trigger ON rules(project_id,stage_id);
CREATE INDEX IF NOT EXISTS ix_activity_record ON activity(record_id,id);
