import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from crm.database import connect, initialize
from crm.store import state

LEGACY_SCHEMA = Path(__file__).parent / 'fixtures' / 'shared-stages.sql'


class MigrationTests(unittest.TestCase):
    def test_shared_stages_preserve_history_and_acquire_project_owners(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'old.sqlite3'
            with closing(connect(path)) as db, db:
                db.executescript(LEGACY_SCHEMA.read_text())
                db.executescript("""
                    INSERT INTO projects(id,name) VALUES(5,'Example A'),(9,'Example B');
                    INSERT INTO stages VALUES(8,'New','open',1),(13,'Converted','won',2);
                    INSERT INTO records VALUES(1,5,8,'A','','','','Lead',123,'',0,'2020','2020'),
                                              (2,9,13,'B','','','','Lead',456,'',0,'2020','2020');
                    INSERT INTO tasks VALUES(1,9,2,'Call','2020-01-01',1,'2020');
                    INSERT INTO rules VALUES(1,9,13,'Handoff','Call',0,1);
                    INSERT INTO activity VALUES(1,9,2,'record','Moved B','2020');
                    INSERT INTO runs VALUES(1,9,2,1,1,1,'Handoff','Converted','Created task','2020');
                    INSERT INTO commands VALUES('old','[]','{}');
                """)
            initialize(path)
            migrated = state(path)
            stages = {s['id']:s for s in migrated['stages']}
            self.assertEqual(len(stages),4)
            for record, expected in zip(migrated['records'],('New','Converted'),strict=True):
                stage = stages[record['stage_id']]
                self.assertEqual((stage['name'],stage['project_id']),(expected,record['project_id']))
            self.assertEqual(migrated['records'][1]['kind'],'Customer')
            self.assertEqual(migrated['rules'][0]['stage_id'],migrated['records'][1]['stage_id'])
            self.assertEqual(migrated['runs'][0]['task_id'],1)
            with closing(connect(path)) as db:
                self.assertEqual(db.execute('SELECT count(*) FROM commands').fetchone()[0],1)
                self.assertEqual(list(db.execute('PRAGMA foreign_key_check')),[])
            initialize(path)
            self.assertEqual(state(path),migrated)
