"""Serve the Ownwork site locally, with the demo form working (requests go to .local/demo-requests.jsonl).

Usage: python3 scripts/serve_site.py [--port 8000]
"""
import argparse
import importlib.util
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'site'


def load_demo():
    spec = importlib.util.spec_from_file_location('demo_api', ROOT / 'api' / 'demo.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_server(port, store=None, quiet=False):
    demo = load_demo()

    class Site(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            if not quiet:
                super().log_message(*args)

        def do_POST(self):
            if self.path != '/api/demo':
                self.send_error(404)
                return
            if self.headers.get('Host', '').split(':')[0] not in ('127.0.0.1', 'localhost'):
                self.send_error(403)  # local preview only: refuse requests that name another host
                return
            status, payload = demo.respond(self.headers, self.rfile, store)
            out = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(out)))
            self.end_headers()
            self.wfile.write(out)

    return ThreadingHTTPServer(('127.0.0.1', port), partial(Site, directory=str(SITE)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8000)
    args = parser.parse_args()
    with make_server(args.port) as server:
        print(f'Ownwork site  http://127.0.0.1:{server.server_port}', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
