import ast
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


class BoundaryTests(unittest.TestCase):
    def test_store_is_independent_of_http_ui_and_fixtures(self):
        banned={'web','server','scripts','tests','http','cloud','api','demo'}
        for path in (ROOT/'crm').glob('*.py'):
            tree=ast.parse(path.read_text())
            for node in ast.walk(tree):
                names=([node.module or ''] if isinstance(node,ast.ImportFrom) else
                       [a.name for a in node.names] if isinstance(node,ast.Import) else [])
                for name in names:
                    self.assertNotIn(name.split('.')[0],banned,
                                     f'{path.name}: put HTTP handling in server.py or cloud/, and proof data in scripts/.')

    def test_browser_assets_use_local_modules(self):
        for path in (ROOT/'web').glob('*.js'):
            for line in path.read_text().splitlines():
                if line.startswith('import '):
                    self.assertRegex(line,r" from '\./[\w-]+\.js';$",
                                     'Keep browser modules in web/ and use the local HTTP API for persistence.')
        self.assertNotIn('scripts.proof',(ROOT/'server.py').read_text(),'Launch the empty workspace independently of proof fixtures.')

    def test_runtime_imports_and_package_manifest_are_dependency_free(self):
        import json
        import sys
        local = {'crm', 'cloud', 'demo', 'server'}
        driver = ROOT/'crm'/'postgres.py'
        for path in [ROOT/'server.py',*(ROOT/'crm').glob('*.py'),*(ROOT/'cloud').glob('*.py'),*(ROOT/'demo').glob('*.py'),*(ROOT/'api').glob('*.py')]:
            allowed = sys.stdlib_module_names | local | ({'psycopg'} if path == driver else set())
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node,ast.Import):
                    modules = [alias.name for alias in node.names]
                elif isinstance(node,ast.ImportFrom) and not node.level:
                    modules = [node.module]
                else:
                    continue
                for module in modules:
                    self.assertIn(module.split('.')[0],allowed,
                                  f'{path.name}: only crm/postgres.py may use a third-party package (the Postgres driver).')
        manifest = json.loads((ROOT/'package.json').read_text())
        self.assertFalse(manifest.get('dependencies'))
        self.assertFalse(manifest.get('devDependencies'))

    def test_local_workspace_runs_without_the_postgres_driver(self):
        tree = ast.parse((ROOT/'crm'/'database.py').read_text())
        for node in tree.body:
            if isinstance(node, ast.ImportFrom):
                self.assertNotEqual(node.module, 'postgres',
                                    'Import crm.postgres inside connect() so python3 server.py works without psycopg.')

    def test_uploads_are_an_allowlist(self):
        rules = (ROOT/'.vercelignore').read_text().splitlines()
        self.assertIn('/*', rules,
                      'Keep /* in .vercelignore so .local, docs and tests never upload; re-include runtime folders with !/name.')
        for private in ('.local', 'docs', 'tests', 'scripts'):
            self.assertNotIn('!/'+private, rules, f'{private} holds local data or proof; keep it out of uploads.')
