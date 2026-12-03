"""The book-a-demo endpoint: input checks that the browser form can't be trusted to do."""
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('demo', Path(__file__).resolve().parents[1] / 'api' / 'demo.py')
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)

GOOD = {'name': 'Test Person', 'email': 'test@example.com', 'company': 'Test Co'}


class DemoForm(unittest.TestCase):
    def setUp(self):
        self.store = Path(tempfile.mkdtemp()) / 'requests.jsonl'

    def test_bad_lengths_are_refused_before_reading(self):
        for header in ('abc', '-1', str(demo.MAX_BYTES + 1)):
            self.assertIsNone(demo.body_length(header), header)
        self.assertEqual(demo.body_length('10'), 10)
        self.assertIsNone(demo.body_length(None))
        self.assertEqual(demo.respond({'Content-Type': 'application/json'}, io.BytesIO(b''))[0], 413)

    def test_deep_json_and_server_errors_still_answer_in_json(self):
        deep = b'[' * 4000 + b']' * 4000
        self.assertEqual(demo.process(deep, 'application/json', self.store)[0], 400)
        body = json.dumps(GOOD).encode()
        headers = {'Content-Length': str(len(body)), 'Content-Type': 'application/json'}
        status, payload = demo.respond(headers, io.BytesIO(body), Path('/nonexistent-dir/requests.jsonl'))
        self.assertEqual(status, 500)
        self.assertIn('error', payload)

    def test_cross_site_posts_are_refused(self):
        body = json.dumps(GOOD).encode()
        headers = {'Origin': 'https://evil.example', 'Host': 'ownwork.example', 'Content-Length': str(len(body)),
                   'Content-Type': 'application/json'}
        status, _ = demo.respond(headers, io.BytesIO(body))
        self.assertEqual(status, 403)
        self.assertTrue(demo.same_origin({'Origin': 'https://ownwork.example', 'Host': 'ownwork.example'}))

    def test_fields_must_be_text(self):
        bad = {**GOOD, 'name': None, 'company': False}
        status, _ = demo.process(json.dumps(bad).encode(), 'application/json', self.store)
        self.assertEqual(status, 400)
        self.assertFalse(self.store.exists())


if __name__ == '__main__':
    unittest.main()
