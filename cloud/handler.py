"""The hosted demo: the local handler backed by Postgres, open to anyone with the link.

The workspace starts with invented sample data so it can be presented. It is not meant for real customers or money.
DATABASE_URL (a postgres:// URL) must be set; without it every request is refused.
"""
import os
from urllib.parse import urlsplit

from crm.database import initialize, is_postgres
from crm.store import state, today
from demo.sample import seed
from server import Handler

_ready = set()


def prepare(url):
    """Create the tables and, on an empty workspace, the sample data. Runs once per server process."""
    if url not in _ready:
        initialize(url)
        if not state(url)['records']:
            seed(url, today())
        _ready.add(url)


class CloudHandler(Handler):
    def database(self):
        url = os.environ['DATABASE_URL']
        prepare(url)
        return url

    def admit(self):
        if not is_postgres(os.environ.get('DATABASE_URL', '')):
            self.json(503, {'error': 'This workspace is not configured.'})
            return False
        if self.command == 'POST' and not self.same_origin():
            self.json(403, {'error': 'Open this workspace through its own address.'})
            return False
        if urlsplit(self.path).path in ('/login', '/logout'):
            self.redirect('/')
            return False
        return True

    def same_origin(self):
        origin = self.headers.get('Origin')
        return origin is None or origin == f'https://{self.headers.get("Host")}'

    def redirect(self, location):
        self.send_response(303)
        self.send_header('Location', location)
        self.send_header('Content-Length', '0')
        self.end_headers()
