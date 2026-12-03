-- Original local schema used by the migration regression test.
CREATE TABLE projects (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL COLLATE NOCASE UNIQUE, description TEXT NOT NULL DEFAULT '', color TEXT NOT NULL DEFAULT 'iris');
CREATE TABLE stages (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL COLLATE NOCASE UNIQUE, kind TEXT NOT NULL CHECK(kind IN ('open','won','closed')), position INTEGER NOT NULL);
CREATE TABLE records (
 id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL REFERENCES projects, stage_id INTEGER NOT NULL REFERENCES stages,
 name TEXT NOT NULL, company TEXT NOT NULL, email TEXT NOT NULL, phone TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('Lead','Customer')),
 value_cents INTEGER NOT NULL CHECK(value_cents>=0), notes TEXT NOT NULL, archived INTEGER NOT NULL DEFAULT 0,
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE tasks (
 id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL REFERENCES projects, record_id INTEGER REFERENCES records,
 title TEXT NOT NULL, due TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
CREATE TABLE rules (
 id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL REFERENCES projects, stage_id INTEGER NOT NULL REFERENCES stages,
 name TEXT NOT NULL, title TEXT NOT NULL, days INTEGER NOT NULL CHECK(days BETWEEN 0 AND 365), enabled INTEGER NOT NULL);
CREATE TABLE activity (
 id INTEGER PRIMARY KEY, project_id INTEGER REFERENCES projects, record_id INTEGER REFERENCES records,
 category TEXT NOT NULL, message TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE runs (
 id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL REFERENCES projects, record_id INTEGER NOT NULL REFERENCES records,
 rule_id INTEGER NOT NULL REFERENCES rules, event_id INTEGER NOT NULL REFERENCES activity, task_id INTEGER REFERENCES tasks,
 rule_name TEXT NOT NULL, stage_name TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE(rule_id,event_id));
CREATE TABLE commands (token TEXT PRIMARY KEY, body TEXT NOT NULL, result TEXT NOT NULL);
CREATE INDEX ix_rules_trigger ON rules(project_id,stage_id);
CREATE INDEX ix_activity_record ON activity(record_id,id);
