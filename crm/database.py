"""Open a CTM workspace on SQLite (a file path) or Postgres (a postgres:// URL), and initialize it.

SQLite workspaces from the original shared-stage schema are upgraded atomically.
"""
import sqlite3
from contextlib import closing
from pathlib import Path

SCHEMA = Path(__file__).with_name('schema.sql')
POSTGRES_SCHEMA = Path(__file__).with_name('schema_postgres.sql')
DEFAULT_STAGES = [('New lead', 'open'), ('In touch', 'open'), ('Qualified', 'open'),
                  ('Won', 'won'), ('Closed', 'closed')]


def is_postgres(target):
    return str(target).startswith(('postgres://', 'postgresql://'))


def connect(target):
    if is_postgres(target):
        from .postgres import Connection
        return Connection(str(target))
    db = sqlite3.connect(target, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys = ON')
    return db


def insert(db, sql, params):
    """Run an INSERT and return the new row's id."""
    if isinstance(db, sqlite3.Connection):
        return db.execute(sql, params).lastrowid
    return db.execute(sql + ' RETURNING id', params).fetchone()['id']


def begin_write(db):
    """Serialize workspace changes: one writer at a time, as with SQLite's BEGIN IMMEDIATE."""
    if isinstance(db, sqlite3.Connection):
        db.execute('BEGIN IMMEDIATE')
    else:
        db.execute('SELECT pg_advisory_xact_lock(4327)')


def begin_read(db):
    """Read every table from one consistent snapshot."""
    if isinstance(db, sqlite3.Connection):
        db.execute('BEGIN')
    else:
        db.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY')


def add_stages(db, project):
    for index, (name, kind) in enumerate(DEFAULT_STAGES, 1):
        db.execute('INSERT INTO stages(project_id,name,kind,position) VALUES(?,?,?,?)', (project, name, kind, index))


def create_tables(db, schema=SCHEMA):
    for statement in schema.read_text().split(';'):
        if statement.strip():
            db.execute(statement)


def upgrade(db):
    tables = ('stages', 'records', 'tasks', 'rules', 'activity', 'runs')
    for table in reversed(tables):
        db.execute(f'ALTER TABLE {table} RENAME TO old_{table}')
    db.execute('DROP INDEX IF EXISTS ix_rules_trigger')
    db.execute('DROP INDEX IF EXISTS ix_activity_record')
    create_tables(db)
    projects = [r[0] for r in db.execute('SELECT id FROM projects ORDER BY id')]
    if not projects:
        projects.append(insert(db, "INSERT INTO projects(name) VALUES('CTM')", ()))
    for project in projects:
        for stage in db.execute('SELECT * FROM old_stages ORDER BY id'):
            stage_id = db.execute('INSERT INTO stages(id,project_id,name,kind,position) VALUES(?,?,?,?,?)',
                                  (stage['id'] if project == projects[0] else None, project, stage['name'],
                                   stage['kind'], stage['position'])).lastrowid
            for table in ('records', 'rules'):
                db.execute(f'UPDATE old_{table} SET stage_id=? WHERE project_id=? AND stage_id=?',
                           (stage_id, project, stage['id']))
    for table in tables[1:]:
        columns = ','.join(r['name'] for r in db.execute(f'PRAGMA table_info(old_{table})'))
        db.execute(f'INSERT INTO {table}({columns}) SELECT {columns} FROM old_{table}')
    db.execute("UPDATE records SET kind='Customer' WHERE stage_id IN (SELECT id FROM stages WHERE kind='won')")
    for table in reversed(tables):
        db.execute(f'DROP TABLE old_{table}')


def add_default_project(db):
    if not db.execute('SELECT 1 FROM projects LIMIT 1').fetchone():
        add_stages(db, insert(db, "INSERT INTO projects(name) VALUES('CTM')", ()))


def initialize(target):
    if is_postgres(target):
        with closing(connect(target)) as db, db:
            begin_write(db)
            create_tables(db, POSTGRES_SCHEMA)
            add_default_project(db)
        return
    path = target
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with closing(connect(path)) as db, db:
        db.execute('PRAGMA journal_mode=WAL')
        # The old child tables are rebuilt together. Validate all links before committing.
        db.execute('PRAGMA foreign_keys=OFF')
        db.execute('BEGIN IMMEDIATE')
        columns = {r['name'] for r in db.execute('PRAGMA table_info(stages)')}
        if columns and 'project_id' not in columns:
            upgrade(db)
        else:
            create_tables(db)
        add_default_project(db)
        if db.execute('PRAGMA foreign_key_check').fetchone():
            raise sqlite3.IntegrityError('Workspace contains an invalid project link.')
