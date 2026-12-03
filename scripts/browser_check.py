"""Run the Playwright CRM workflow against a disposable local workspace."""
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from server import make_server


def main():
    with TemporaryDirectory(prefix='ctm-playwright-') as directory:
        with make_server(0, Path(directory) / 'workspace.sqlite3') as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            env = dict(os.environ, CTM_TEST_URL=f'http://127.0.0.1:{server.server_port}')
            try:
                result = subprocess.run(['node', 'tests/browser-flow.mjs'], cwd=ROOT, env=env, check=False)
                return result.returncode
            finally:
                server.shutdown()
                thread.join()


if __name__ == '__main__':
    raise SystemExit(main())
