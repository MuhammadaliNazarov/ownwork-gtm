"""Populate only the proof database with invented records and export a proof summary."""
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

from crm.store import state
from demo.sample import seed
from server import PROOF_DB


def main():
    PROOF_DB.parent.mkdir(parents=True,exist_ok=True)
    anchor=PROOF_DB.parent/'proof-date.txt'
    if not anchor.exists():
        anchor.write_text(date.today().isoformat()+'\n')
    data=seed(PROOF_DB,date.fromisoformat(anchor.read_text().strip()))
    active=[r for r in data['records'] if not r['archived']]
    stages={s['id']:s['kind'] for s in data['stages']}
    receipts=[p for p in data['payments'] if not p['voided_at']]
    month=anchor.read_text().strip()[:7]
    proof={
        'source':'Invented proof workspace', 'projects':len(data['projects']), 'active_records':len(active),
        'open_pipeline_usd':sum(r['value_cents'] for r in active if stages[r['stage_id']]=='open')/100,
        'won_value_usd':sum(r['value_cents'] for r in active if stages[r['stage_id']]=='won')/100,
        'receipt_month':month,
        'received_this_month_usd':sum(p['amount_cents'] for p in receipts if p['received_on'][:7]==month)/100,
        'received_all_time_usd':sum(p['amount_cents'] for p in receipts)/100,
        'voided_entries':len(data['payments'])-len(receipts),
        'open_follow_ups':sum(not t['done'] for t in data['tasks']),
        'automation_outcomes':[r['status'] for r in data['runs']],
        'activity_events':len(data['activity'])
    }
    report=json.dumps(proof,indent=2,ensure_ascii=False)+'\n'
    (ROOT/'docs/proof/synthetic-summary.json').write_text(report)
    print(report,end='')
    print('Open with: python3 server.py --proof --port 4318')


if __name__=='__main__':
    main()
