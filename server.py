"""Serve the CTM interface and API on loopback using only the standard library.

Handler holds the shared HTTP behaviour; cloud/handler.py reuses it on Vercel with sign-in and Postgres.
"""
import argparse
import json
import mimetypes
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from crm.store import Conflict, Invalid, command, initialize, state

ROOT = Path(__file__).resolve().parent
WEB = ROOT / 'web'
LIVE_DB = ROOT / '.local' / 'workspace.sqlite3'
PROOF_DB = ROOT / '.local' / 'proof-v2.sqlite3'


class Handler(BaseHTTPRequestHandler):
    def send_bytes(self, status, body, mime):
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; form-action 'self'")
        self.end_headers()
        self.wfile.write(body)

    def json(self, status, obj):
        self.send_bytes(status, json.dumps(obj).encode(), 'application/json; charset=utf-8')

    def database(self):
        return self.server.db_path

    def admit(self):
        """Return True when the request may proceed; otherwise send the refusal and return False."""
        return self.local_request()

    def local_request(self):
        port = self.server.server_port
        hosts = {f'127.0.0.1:{port}', f'localhost:{port}'}
        if port == 80:
            hosts.update(('localhost', '127.0.0.1'))
        host = self.headers.get('Host')
        origin = self.headers.get('Origin')
        if host not in hosts or (origin and origin != f'http://{host}'):
            self.json(403, {'error': 'Open this workspace through its local address.'})
            return False
        return True

    def do_GET(self):
        if not self.admit():
            return
        path = urlsplit(self.path).path
        if path in ('/crm', '/crm/'):  # the CRM lives here because / is the Ownwork site
            path = '/index.html'
        if path == '/api/workspace':
            try:
                self.json(200, state(self.database()))
            except sqlite3.Error:
                self.log_error('Workspace database unavailable')
                self.json(503, {'error': 'Could not open the workspace. Retry in a moment.'})
            return
        target = (WEB / (path.lstrip('/') or 'index.html')).resolve()
        if not target.is_relative_to(WEB) or not target.is_file():
            self.json(404, {'error': 'Page not found.'})
            return
        self.send_bytes(200, target.read_bytes(), mimetypes.guess_type(target.name)[0] or 'application/octet-stream')

    def do_POST(self):
        if not self.admit():
            return
        if urlsplit(self.path).path != '/api/commands':
            return self.json(404, {'error': 'Unknown endpoint.'})
        if self.headers.get_content_type() != 'application/json':
            return self.json(415, {'error': 'Send a JSON command.'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 262144:
                return self.json(400, {'error': 'Invalid request size.'})
            result = command(self.database(), json.loads(self.rfile.read(length)))
            self.json(200, result)
        except Conflict as exc:
            self.json(409, {'error': str(exc)})
        except sqlite3.IntegrityError:
            self.json(409, {'error': 'This name is already in use or the linked item is unavailable.'})
        except (ValueError, UnicodeError) as exc:
            self.json(400, {'error': str(exc) if isinstance(exc, Invalid) else 'Invalid JSON command.'})
        except sqlite3.Error:
            self.log_error('Workspace database unavailable')
            self.json(503, {'error': 'Could not save to the workspace. Check disk access and retry.'})


def make_server(port, db_path):
    initialize(db_path)
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    server.db_path = db_path
    return server


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=4327)
    parser.add_argument('--proof', action='store_true', help='Open the isolated synthetic proof database')
    args = parser.parse_args()
    database = PROOF_DB if args.proof else LIVE_DB
    with make_server(args.port, database) as http:
        print(f'CTM workspace   http://127.0.0.1:{http.server_port}\nDatabase        {database}', flush=True)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
