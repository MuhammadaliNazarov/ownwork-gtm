"""Check a hosted CTM deployment over HTTPS with synthetic data and write docs/proof/cloud/api-checks.txt.

Usage: CTM_TEST_URL=https://... [CTM_BYPASS=...] python3 scripts/cloud_check.py [--persisted]
--persisted only confirms that data written by an earlier run is still there (run it after a redeploy).
"""
import json
import os
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener

URL = os.environ['CTM_TEST_URL'].rstrip('/')
OUT = Path(__file__).resolve().parents[1] / 'docs' / 'proof' / 'cloud' / 'api-checks.txt'
MARKER = 'Synthetic API Check'


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def call(method, path, body=None, content='application/json', origin=True):
    headers = {'Content-Type': content}
    if origin:
        headers['Origin'] = URL
    if os.environ.get('CTM_BYPASS'):
        headers['x-vercel-protection-bypass'] = os.environ['CTM_BYPASS']
    data = body if isinstance(body, bytes) or body is None else json.dumps(body).encode()
    try:
        response = build_opener(NoRedirect).open(Request(URL + path, data=data, method=method, headers=headers), timeout=30)
        return response.status, response.headers, response.read().decode()
    except HTTPError as error:
        return error.code, error.headers, error.read().decode()


def main(persisted):
    lines = []
    check = lambda ok, text: (lines.append(('PASS ' if ok else 'FAIL ') + text), ok)[1]
    workspace = lambda: json.loads(call('GET', '/api/workspace')[2])
    if persisted:
        found = [p for p in workspace()['projects'] if p['name'] == MARKER]
        check(len(found) == 1, 'Synthetic project written before the redeploy is still in the database.')
        return report(lines)
    send = lambda request: call('POST', '/api/commands', request)
    sample = [p['name'] for p in workspace()['projects']]
    check({'Prism Field Studio', 'Mosaic Market'} <= set(sample), f'The demo opens with sample projects {sample}.')
    evil = Request(URL + '/api/commands', data=b'{}', method='POST', headers={
        'Content-Type': 'application/json', 'Origin': 'https://attacker.example',
        **({'x-vercel-protection-bypass': os.environ['CTM_BYPASS']} if os.environ.get('CTM_BYPASS') else {})})
    try:
        build_opener().open(evil, timeout=30)
        status = 200
    except HTTPError as error:
        status = error.code
    check(status == 403, 'A POST from another website returns 403.')

    project = json.loads(send({'action': 'project.save', 'token': 'api-check-project',
                               'data': {'name': MARKER, 'color': 'teal'}})[2])['id']
    stages = {s['name']: s['id'] for s in workspace()['stages'] if s['project_id'] == project}
    check(len(stages) == 5, 'A new project gets its own five stages.')
    send({'action': 'rule.save', 'token': uuid.uuid4().hex, 'data': {
        'project_id': project, 'stage_id': stages['Won'], 'name': 'API handoff', 'title': 'Send welcome', 'days': 0, 'enabled': 1}})
    record = {'project_id': project, 'stage_id': stages['New lead'], 'name': 'Avery Example', 'kind': 'Lead',
              'value_cents': 50000, 'company': 'Example Co', 'email': '', 'phone': '', 'notes': '', 'source': 'API check'}
    key = json.loads(send({'action': 'record.save', 'token': uuid.uuid4().hex, 'data': record})[2])['id']
    original = next(r for r in workspace()['records'] if r['id'] == key)

    def stale_save(n):
        return send({'action': 'record.save', 'token': uuid.uuid4().hex,
                     'data': dict(record, id=key, name=f'Window {n}', expected=original)})[0]
    with ThreadPoolExecutor(max_workers=6) as pool:
        statuses = sorted(pool.map(stale_save, range(6)))
    check(statuses == [200] + [409] * 5, f'Six simultaneous edits of one version: one saved, five rejected as stale {statuses}.')

    current = next(r for r in workspace()['records'] if r['id'] == key)
    move = {'action': 'record.move', 'token': 'api-check-move',
            'data': {'id': key, 'project_id': project, 'stage_id': stages['Won'], 'expected': current}}
    pay = {'action': 'payment.add', 'token': 'api-check-pay',
           'data': {'project_id': project, 'record_id': key, 'amount_cents': 125075, 'received_on': '2026-11-01'}}
    with ThreadPoolExecutor(max_workers=8) as pool:
        moved = list(pool.map(lambda _: send(move), range(8)))
        paid = list(pool.map(lambda _: send(pay), range(8)))
    data = workspace()
    runs = [r for r in data['runs'] if r['project_id'] == project]
    payments = [p for p in data['payments'] if p['project_id'] == project]
    check(all(s == 200 for s, *_ in moved + paid), 'Eight retries of the same move and payment all succeed.')
    check(len(runs) == 1 and len(payments) == 1, f'Retries produced {len(runs)} automation run and {len(payments)} payment.')
    check(next(r for r in data['records'] if r['id'] == key)['kind'] == 'Customer', 'Moving to Won converts the lead to a Customer.')
    other = [p['id'] for p in data['projects'] if p['name'] == 'CTM'][0]
    status = send({'action': 'payment.void', 'token': uuid.uuid4().hex, 'data': {'id': payments[0]['id'], 'project_id': other}})[0]
    check(status == 400, 'Voiding the payment from another project is refused.')
    return report(lines)


def report(lines):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    mode = 'a' if '--persisted' in sys.argv else 'w'
    with OUT.open(mode) as file:
        file.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    return 0 if all(line.startswith('PASS') for line in lines) else 1


if __name__ == '__main__':
    raise SystemExit(main('--persisted' in sys.argv))
