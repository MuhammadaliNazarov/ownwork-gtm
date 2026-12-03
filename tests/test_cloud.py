"""The hosted demo handler: open access, sample data on first use, origin checks and fail-closed configuration.

The Postgres test runs when CTM_TEST_POSTGRES is set (a server URL that may create databases).
"""
import json
import os
import unittest
import uuid
from types import SimpleNamespace
from unittest import mock

from cloud import handler
from cloud.handler import CloudHandler
from test_http import Connection
from test_postgres import database_url

HOST = 'ctm.example.test'
SERVER = os.environ.get('CTM_TEST_POSTGRES')


class QuietCloud(CloudHandler):
    def log_message(self, *args):
        pass


class CloudTests(unittest.TestCase):
    url = 'postgresql://ctm@localhost:1/unused'

    def request(self, method, path, body=b'', headers=None):
        values = {'Host': HOST, 'Content-Length': str(len(body)), **(headers or {})}
        text = f'{method} {path} HTTP/1.1\r\n' + ''.join(f'{k}: {v}\r\n' for k, v in values.items()) + '\r\n'
        conn = Connection(text.encode() + body)
        with mock.patch.dict(os.environ, {'DATABASE_URL': self.url}):
            QuietCloud(conn, ('203.0.113.9', 443), SimpleNamespace())
        head, payload = bytes(conn.response).split(b'\r\n\r\n', 1)
        lines = head.decode().split('\r\n')
        return int(lines[0].split()[1]), dict(line.split(': ', 1) for line in lines[1:]), payload.decode()

    def test_missing_or_local_database_fails_closed(self):
        for url in ('', '/tmp/workspace.sqlite3'):
            self.url = url
            with self.subTest(url=url):
                self.assertEqual(self.request('GET', '/')[0], 503)

    def test_cross_origin_posts_are_refused(self):
        headers = {'Content-Type': 'application/json', 'Origin': 'https://attacker.example'}
        self.assertEqual(self.request('POST', '/api/commands', b'{}', headers)[0], 403)

    def test_only_the_interface_is_served(self):
        for path in ('/', '/app.js', '/styles.css'):
            self.assertEqual(self.request('GET', path)[0], 200)
        for path in ('/server.py', '/crm/schema.sql', '/../server.py'):
            self.assertEqual(self.request('GET', path)[0], 404)
        self.assertEqual(self.request('GET', '/login')[1]['Location'], '/')

    @unittest.skipUnless(SERVER, 'Set CTM_TEST_POSTGRES to run the demo on Postgres.')
    def test_demo_starts_with_sample_data_once_and_accepts_changes(self):
        import psycopg
        name = 'ctm_test_' + uuid.uuid4().hex[:12]
        with psycopg.connect(SERVER, autocommit=True) as admin:
            admin.execute(f'CREATE DATABASE {name}')
        self.addCleanup(lambda: psycopg.connect(SERVER, autocommit=True).execute(f'DROP DATABASE {name} WITH (FORCE)'))
        self.url = database_url(name)
        first = json.loads(self.request('GET', '/api/workspace')[2])
        handler._ready.clear()
        again = json.loads(self.request('GET', '/api/workspace')[2])
        self.assertEqual(first, again)
        self.assertEqual([p['name'] for p in first['projects']], ['CTM', 'Prism Field Studio', 'Mosaic Market'])
        self.assertEqual(len(first['records']), 8)
        command = json.dumps({'action': 'project.save', 'token': 'cloud-proof', 'data': {'name': 'Demo Extra', 'color': 'teal'}}).encode()
        headers = {'Content-Type': 'application/json', 'Origin': f'https://{HOST}'}
        self.assertEqual(self.request('POST', '/api/commands', command, headers)[0], 200)
        self.assertEqual(self.request('POST', '/api/commands', command, headers)[0], 200)
        names = [p['name'] for p in json.loads(self.request('GET', '/api/workspace')[2])['projects']]
        self.assertEqual(names.count('Demo Extra'), 1)
