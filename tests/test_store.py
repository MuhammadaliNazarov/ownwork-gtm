import sqlite3
import tempfile
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from crm.store import Invalid, command, initialize, state


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        base = Path(__file__).resolve().parents[1] / '.local'
        base.mkdir(exist_ok=True)
        folder = tempfile.TemporaryDirectory(dir=base)
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'test.sqlite3'
        initialize(self.path)

    def apply(self, action, data):
        return command(self.path, dict(action=action, token=uuid.uuid4().hex, data=data))['id']

    def project(self, name='Synthetic North'):
        return self.apply('project.save', dict(name=name, color='iris'))

    def record(self, project):
        return dict(name='Example Contact',project_id=project,stage_id=self.stage(project,'New lead'),kind='Lead',value_cents=12345)

    def stage(self, project, name):
        return next(s['id'] for s in state(self.path)['stages'] if s['project_id']==project and s['name']==name)

    def current(self, table, key):
        return next(r for r in state(self.path)[table] if r['id']==key)

    def test_empty_and_persistence(self):
        blank = state(self.path)
        self.assertEqual([k for k,v in blank.items() if v], ['projects', 'stages'])
        self.assertEqual([p['name'] for p in blank['projects']], ['CTM'])
        self.project()
        initialize(self.path)
        self.assertEqual(len(state(self.path)['projects']),2)

    def test_retries_stage_entry_disabled_and_reentry(self):
        project = self.project()
        rule = dict(project_id=project,stage_id=self.stage(project,'In touch'),name='First touch',title='Check in',days=2,enabled=1)
        rule_id = self.apply('rule.save',rule)
        rec = self.record(project)
        rec['id'] = self.apply('record.save',rec)
        rec['stage_id'] = rule['stage_id']
        rec['expected'] = self.current('records',rec['id'])
        request = dict(token='one-transition',action='record.save',data=rec)
        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(lambda _: command(self.path,request), range(3)))
        rec['expected'] = self.current('records',rec['id'])
        self.apply('record.save',rec)
        data = state(self.path)
        self.assertEqual((len(data['tasks']),len(data['runs'])),(1,1))
        self.apply('rule.save',dict(rule,id=rule_id,enabled=0))
        self.apply('record.save',dict(rec,stage_id=self.stage(project,'New lead'),expected=self.current('records',rec['id'])))
        rec['expected'] = self.current('records',rec['id'])
        self.apply('record.save',rec)
        data = state(self.path)
        self.assertEqual((len(data['tasks']),len(data['runs'])),(1,2))
        self.assertEqual(data['runs'][-1]['status'],'Skipped · disabled')
        self.apply('task.status',dict(id=data['tasks'][0]['id'],project_id=project,done=1))
        self.assertEqual(state(self.path)['tasks'][0]['done'],1)

    def test_invalid_commands_roll_back(self):
        p1, p2 = self.project(), self.project('Synthetic South')
        rec = self.apply('record.save',self.record(p1))
        before = state(self.path)
        with self.assertRaises(Invalid):
            self.apply('task.save',dict(project_id=p2,record_id=rec,title='Example',due='2026-06-06'))
        with self.assertRaises(Invalid):
            self.apply('record.save',dict(self.record(p1),value_cents=-5))
        with self.assertRaises(sqlite3.IntegrityError):
            self.project()
        self.assertEqual(before,state(self.path))

    def test_stage_config_archive_notes_and_idempotency(self):
        p = self.project()
        stage = self.apply('stage.save',dict(project_id=p,name='Review',kind='open'))
        rec = self.apply('record.save',dict(self.record(p),stage_id=stage))
        self.apply('note.add',dict(project_id=p,id=rec,text='Synthetic note'))
        request = dict(action='record.archive',token='archive',data=dict(project_id=p,id=rec,archived=1,expected=self.current('records',rec)))
        command(self.path,request)
        with self.assertRaises(Invalid):
            command(self.path,dict(request,data=dict(project_id=p,id=rec,archived=0)))
        self.assertEqual(state(self.path)['records'][0]['archived'],1)
        self.apply('record.archive',dict(project_id=p,id=rec,archived=0,expected=self.current('records',rec)))
        self.assertTrue(any(a['message']=='Synthetic note' for a in state(self.path)['activity']))

    def test_stage_ownership_and_stale_actions(self):
        a, b = self.project(), self.project('South')
        rec = self.apply('record.save',self.record(a))
        task = self.apply('task.save',dict(project_id=a,record_id=rec,title='Call',due='2026-11-26'))
        original = self.current('records',rec)
        wrong_stage = self.stage(b,'Won')
        before = state(self.path)
        for action, data in [
            ('record.save',dict(self.record(a),stage_id=wrong_stage)),
            ('record.move',dict(id=rec,project_id=a,stage_id=wrong_stage,expected=original)),
            ('record.move',dict(id=rec,project_id=b,stage_id=wrong_stage)),
            ('record.archive',dict(id=rec,project_id=b,archived=1)),
            ('task.status',dict(id=task,project_id=b,done=1)),
            ('task.save',dict(id=task,project_id=b,title='Wrong',due='2026-11-26')),
            ('note.add',dict(id=rec,project_id=b,text='Wrong')),
            ('stage.save',dict(id=wrong_stage,project_id=a,name='Wrong',kind='open')),
            ('stage.order',dict(id=wrong_stage,project_id=a,direction='up')),
            ('rule.save',dict(project_id=a,stage_id=wrong_stage,name='Wrong',title='Call',days=0,enabled=1)),
        ]:
            with self.subTest(action=action), self.assertRaises(Invalid):
                self.apply(action,data)
        self.assertEqual(state(self.path),before)
        self.apply('record.move',dict(id=rec,project_id=a,stage_id=self.stage(a,'Won'),expected=original))
        self.assertEqual(self.current('records',rec)['kind'],'Customer')
        for extra in ({}, {'expected':original}):
            with self.assertRaises(Invalid):
                self.apply('record.save',dict(self.record(a),id=rec,**extra))
            for action,fields in [('record.move',{'stage_id':original['stage_id']}),('record.archive',{'archived':1})]:
                with self.subTest(action=action), self.assertRaises(Invalid):
                    self.apply(action,dict(id=rec,project_id=a,**fields,**extra))
        self.assertEqual(self.current('records',rec)['stage_id'],self.stage(a,'Won'))
        self.assertEqual(self.current('records',rec)['archived'],0)
        direct = self.apply('record.save',dict(self.record(b),stage_id=wrong_stage,source='Referral'))
        self.assertEqual((self.current('records',direct)['kind'],self.current('records',direct)['source']),('Customer','Referral'))

    def test_stage_customization_is_local(self):
        a, b = self.project(), self.project('South')
        before = [s for s in state(self.path)['stages'] if s['project_id']==b]
        stage = self.stage(a,'New lead')
        self.apply('stage.save',dict(id=stage,project_id=a,name='Intake',kind='open'))
        self.apply('stage.order',dict(id=stage,project_id=a,direction='down'))
        self.assertEqual(self.current('stages',stage)['position'],2)
        self.assertEqual([s for s in state(self.path)['stages'] if s['project_id']==b],before)

    def test_payments_are_customer_owned_positive_and_audited(self):
        p, other = self.project(), self.project('South')
        customer = self.apply('record.save',dict(self.record(p),kind='Customer'))
        lead = self.apply('record.save',self.record(p))
        entry = dict(project_id=p,record_id=customer,amount_cents=2345,received_on='2020-10-31',note='Deposit')
        before = state(self.path)
        for invalid in (dict(project_id=other),dict(record_id=lead),dict(amount_cents=0),dict(amount_cents=-1),
                        dict(amount_cents=1.1),dict(amount_cents=True),dict(received_on='2026-02-30'),dict(received_on='9999-01-01')):
            with self.subTest(invalid=invalid), self.assertRaises(Invalid):
                self.apply('payment.add',{**entry,**invalid})
        self.assertEqual(state(self.path),before)
        request = dict(token='receipt',action='payment.add',data=entry)
        with ThreadPoolExecutor(max_workers=3) as pool:
            responses = list(pool.map(lambda _:command(self.path,request),range(3)))
        key = responses[0]['id']
        self.assertEqual(len(set(result['id'] for result in responses)),1)
        with self.assertRaises(Invalid):
            self.apply('payment.void',dict(id=key,project_id=other))
        with self.assertRaises(Invalid):
            self.apply('record.save',dict(self.record(p),id=customer,expected=self.current('records',customer)))
        self.apply('payment.void',dict(id=key,project_id=p))
        self.apply('payment.void',dict(id=key,project_id=p))
        data = state(self.path)
        self.assertEqual(len(data['payments']),1)
        self.assertTrue(data['payments'][0]['voided_at'])
        self.assertEqual(data['payments'][0]['amount_cents'],2345)
        audit = [e for e in data['activity'] if e['category']=='payment']
        self.assertEqual([e['record_id'] for e in audit],[customer,customer])
        self.assertIn('Voided',audit[-1]['message'])

    def test_schema_rejects_cross_project_links(self):
        from crm.database import connect
        from contextlib import closing
        a,b = self.project(),self.project('South')
        record = self.apply('record.save',self.record(a))
        rule = self.apply('rule.save',dict(project_id=a,stage_id=self.stage(a,'Won'),enabled=1,days=1,
                                           name='Customer handoff',title='Welcome'))
        self.apply('record.move',dict(project_id=a,id=record,stage_id=self.stage(a,'Won'),expected=self.current('records',record)))
        self.apply('payment.add',dict(project_id=a,record_id=record,amount_cents=1,received_on='2020-11-26'))
        with closing(connect(self.path)) as db:
            for table in ('records','tasks','rules','runs','activity','payments'):
                with self.subTest(table=table), self.assertRaises(sqlite3.IntegrityError):
                    db.execute(f'UPDATE {table} SET project_id=? WHERE project_id=? AND id=(SELECT MAX(id) FROM {table})',(b,a))
                db.rollback()
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("UPDATE rules SET stage_id=? WHERE id=?",(self.stage(b,'Won'),rule))
