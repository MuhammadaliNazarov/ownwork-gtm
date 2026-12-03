"""Book-a-demo endpoint. Validates the request and stores it. It never sends email or calls another service.

Local: appends to .local/demo-requests.jsonl. On Vercel the disk is temporary, so the request is also
printed to the function log, where Ali reads it. Durable storage is a later step.
"""
import json
import os
import re
import time
from http.server import BaseHTTPRequestHandler
from pathlib import Path

MAX_BYTES = 8192
EMAIL = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
FIELDS = ('name', 'email', 'company', 'size', 'note')


def store_path():
    base = Path('/tmp') if os.environ.get('VERCEL') else Path(__file__).resolve().parents[1] / '.local'
    base.mkdir(parents=True, exist_ok=True)
    return base / 'demo-requests.jsonl'


def process(body, content_type, path=None):
    """Return (status, json-able dict)."""
    if len(body) > MAX_BYTES:
        return 413, {'error': 'Request too large.'}
    try:
        if content_type.startswith('application/json'):
            data = json.loads(body or b'{}')
        else:
            from urllib.parse import parse_qsl
            data = dict(parse_qsl(body.decode('utf-8')))
    except (ValueError, UnicodeError):
        return 400, {'error': 'Could not read the request.'}
    if not isinstance(data, dict):
        return 400, {'error': 'Could not read the request.'}
    if data.get('website'):  # honeypot: pretend success
        return 200, {'message': 'Thanks. We will reply by hand.'}
    clean = {key: str(data.get(key, '')).strip()[:1000] for key in FIELDS}
    if not clean['name'] or not clean['company'] or not EMAIL.match(clean['email']):
        return 400, {'error': 'Name, company and a valid email are required.'}
    clean['receivedAt'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    line = json.dumps(clean)
    with (path or store_path()).open('a', encoding='utf-8') as out:
        out.write(line + '\n')
    print('DEMO_REQUEST', line, flush=True)
    return 200, {'message': 'Request recorded. We reply by hand. Nothing is emailed automatically.'}


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get('Content-Length') or 0)
        status, payload = process(self.rfile.read(min(length, MAX_BYTES + 1)), self.headers.get('Content-Type', ''))
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        body = b'{"error":"POST only."}'
        self.send_response(405)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)
