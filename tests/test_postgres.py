"""Run the workspace tests against Postgres, plus races that only a networked database allows.

Set CTM_TEST_POSTGRES to a server URL whose user may create databases; each test gets a fresh one.
"""
import os
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit, urlunsplit

from crm.store import Conflict, command, initialize, state
from test_store import WorkspaceTests

SERVER = os.environ.get('CTM_TEST_POSTGRES')


def database_url(name):
    parts = urlsplit(SERVER)
    return urlunsplit(parts._replace(path='/' + name))


@unittest.skipUnless(SERVER, 'Set CTM_TEST_POSTGRES to run the Postgres workspace tests.')
class PostgresWorkspaceTests(WorkspaceTests):
    def setUp(self):
        import psycopg
        name = 'ctm_test_' + uuid.uuid4().hex[:12]
        with psycopg.connect(SERVER, autocommit=True) as admin:
            admin.execute(f'CREATE DATABASE {name}')

        def drop():
            with psycopg.connect(SERVER, autocommit=True) as admin:
                admin.execute(f'DROP DATABASE {name} WITH (FORCE)')
        self.addCleanup(drop)
        self.path = database_url(name)
        initialize(self.path)

    def test_concurrent_initialization_creates_one_project(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda _: initialize(self.path), range(4)))
        self.assertEqual([p['name'] for p in state(self.path)['projects']], ['CTM'])
        self.assertEqual(len(state(self.path)['stages']), 5)

    def test_concurrent_stale_saves_accept_exactly_one(self):
        project = self.project()
        key = self.apply('record.save', self.record(project))
        original = self.current('records', key)

        def save(name):
            data = dict(self.record(project), id=key, name=name, expected=original)
            try:
                command(self.path, dict(action='record.save', token=uuid.uuid4().hex, data=data))
                return 'saved'
            except Conflict:
                return 'conflict'
        with ThreadPoolExecutor(max_workers=6) as pool:
            outcomes = sorted(pool.map(save, [f'Window {n}' for n in range(6)]))
        self.assertEqual(outcomes, ['conflict'] * 5 + ['saved'])
        self.assertEqual(self.current('records', key)['version'], 2)

    def test_concurrent_retries_record_one_payment_and_one_automation_run(self):
        project = self.project()
        won = self.stage(project, 'Won')
        self.apply('rule.save', dict(project_id=project, stage_id=won, name='Handoff', title='Welcome', days=0, enabled=1))
        key = self.apply('record.save', self.record(project))
        move = dict(action='record.move', token='move-once',
                    data=dict(id=key, project_id=project, stage_id=won, expected=self.current('records', key)))
        pay = dict(action='payment.add', token='pay-once',
                   data=dict(project_id=project, record_id=key, amount_cents=125075, received_on='2026-11-01'))
        with ThreadPoolExecutor(max_workers=8) as pool:
            moved = list(pool.map(lambda _: command(self.path, move), range(8)))
            paid = list(pool.map(lambda _: command(self.path, pay), range(8)))
        data = state(self.path)
        self.assertEqual(len({r['id'] for r in moved}), 1)
        self.assertEqual(len({r['id'] for r in paid}), 1)
        self.assertEqual((len(data['runs']), len(data['tasks']), len(data['payments'])), (1, 1, 1))


del WorkspaceTests
