"""Check the Ownwork site: every page, link and image resolves, the form works, and screenshots are taken.

Usage: python3 scripts/site_check.py [--no-shot]
"""
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from functools import partial
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'site'
IMAGES = ['inbox', 'departments', 'graph', 'router-log', 'eval', 'roi']
SECTIONS = ['how', 'features', 'ownership', 'pricing', 'demo', 'book']
errors = []


def fail(message):
    errors.append(message)


class Refs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a:
            self.ids.add(a['id'])
        for key in ('href', 'src', 'action'):
            if a.get(key):
                self.refs.append((tag, key, a[key]))


def load_demo():
    spec = importlib.util.spec_from_file_location('demo_api', ROOT / 'api' / 'demo.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_static():
    pages = sorted(SITE.rglob('*.html'))
    if not pages:
        fail('site/ has no HTML pages')
    for page in pages:
        text = page.read_text()
        parser = Refs()
        parser.feed(text)
        for tag, key, ref in parser.refs:
            if re.match(r'^(https?:|mailto:|data:)', ref):
                if key == 'src':
                    fail(f'{page.name}: external {key} {ref} (site must not load remote assets)')
                continue
            if ref.startswith('#'):
                if ref[1:] not in parser.ids:
                    fail(f'{page.name}: anchor {ref} has no matching id')
                continue
            if key == 'action':
                if ref != '/api/demo' or not (ROOT / 'api' / 'demo.py').exists():
                    fail(f'{page.name}: form action {ref} has no function')
                continue
            target = (page.parent / ref.split('#')[0].split('?')[0]).resolve()
            if not target.is_file() or SITE not in target.parents:
                fail(f'{page.name}: {tag} {key}="{ref}" does not resolve inside site/')
        if page.name == 'index.html':
            for section in SECTIONS:
                if section not in parser.ids:
                    fail(f'index.html: missing section #{section}')
            for name in IMAGES:
                if f'img/{name}.png' not in text:
                    fail(f'index.html: demo does not reference img/{name}.png')
    for name in IMAGES:
        image = SITE / 'img' / f'{name}.png'
        if not image.is_file() or image.read_bytes()[:8] != b'\x89PNG\r\n\x1a\n':
            fail(f'site/img/{name}.png missing or not a PNG')
    source = (ROOT / 'api' / 'demo.py').read_text()
    for banned in ('smtplib', 'urllib.request', 'requests', 'sendgrid', 'http.client', 'socket'):
        if re.search(rf'^\s*(import|from)\s+{banned}', source, re.M):
            fail(f'api/demo.py imports {banned}: the form must not send anything out')
    vercel = json.loads((ROOT / 'vercel.json').read_text())
    if vercel.get('outputDirectory') != 'site':
        fail('vercel.json: outputDirectory must be "site" so / serves the site')
    if '/site' not in (ROOT / '.vercelignore').read_text():
        fail('.vercelignore does not upload site/')


def serve(demo):
    store = Path(tempfile.mkdtemp(prefix='ownwork-demo-')) / 'requests.jsonl'

    class Site(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            if self.path != '/api/demo':
                self.send_error(404)
                return
            body = self.rfile.read(int(self.headers.get('Content-Length') or 0))
            status, payload = demo.process(body, self.headers.get('Content-Type', ''), store)
            out = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(out)))
            self.end_headers()
            self.wfile.write(out)

    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Site, directory=str(SITE)))
    Thread(target=server.serve_forever, daemon=True).start()
    return server, store


def post(base, payload):
    request = urllib.request.Request(base + '/api/demo', json.dumps(payload).encode(), {'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as exc:
        return exc.code, json.load(exc)


def check_runtime(base, store):
    with urllib.request.urlopen(base + '/') as response:
        if response.status != 200 or b'Own your' not in response.read():
            fail('GET / did not serve the site')
    good = {'name': 'Test Person', 'email': 'test@example.com', 'company': 'Test Co', 'size': '100 to 500', 'note': 'x'}
    status, body = post(base, good)
    if status != 200 or 'message' not in body:
        fail(f'valid demo request rejected: {status} {body}')
    if not store.exists() or json.loads(store.read_text().splitlines()[-1])['company'] != 'Test Co':
        fail('valid demo request was not stored')
    for bad in ({**good, 'email': 'nope'}, {**good, 'name': ''}, {}):
        if post(base, bad)[0] != 400:
            fail(f'invalid demo request accepted: {bad}')
    lines = len(store.read_text().splitlines())
    post(base, {**good, 'website': 'spam.example'})
    if len(store.read_text().splitlines()) != lines:
        fail('honeypot submission was stored')


def playwright_module():
    candidates = [os.environ.get('CTM_PLAYWRIGHT'), 'playwright',
                  '/opt/homebrew/lib/node_modules/omniroute/node_modules/playwright',
                  str(Path.home() / '.agents/skills/gstack/node_modules/playwright'),
                  str(Path.home() / '.npm/_npx/d6c95a2c1e52845a/node_modules/playwright'),
                  '/Applications/ChatGPT.app/Contents/Resources/cua_node/lib/node_modules/playwright']
    for candidate in filter(None, candidates):
        probe = subprocess.run(['node', '-e', f'require({json.dumps(candidate)}).chromium.launch().then(b=>b.close())'], cwd=ROOT, capture_output=True)
        if probe.returncode == 0:
            return candidate
    return None


def shoot(base):
    module = playwright_module()
    if not module:
        fail('Playwright not found: set CTM_PLAYWRIGHT to a playwright node module path')
        return
    env = dict(os.environ, SITE_URL=base, CTM_PLAYWRIGHT=module)
    result = subprocess.run(['node', 'scripts/site_shot.mjs'], cwd=ROOT, env=env, capture_output=True, text=True)
    sys.stdout.write(result.stdout)
    if result.returncode:
        fail('screenshot run failed: ' + (result.stderr or result.stdout).strip()[-600:])
    for name in ('site.png', 'site-mobile.png'):
        if not (ROOT / 'proof' / name).is_file():
            fail(f'proof/{name} was not written')


def main():
    check_static()
    server, store = serve(load_demo())
    base = f'http://127.0.0.1:{server.server_port}'
    try:
        check_runtime(base, store)
        if '--no-shot' not in sys.argv:
            shoot(base)
    finally:
        server.shutdown()
    if errors:
        print('SITE CHECK FAILED')
        for message in errors:
            print(' -', message)
        return 1
    print('SITE CHECK OK: pages, links, images, form and screenshots')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
