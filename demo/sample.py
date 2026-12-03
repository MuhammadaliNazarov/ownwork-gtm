"""Invented sample workspace: two projects with leads, customers, follow-ups, an automation and receipts.

Every command uses a fixed token, so seeding twice (or from two requests at once) adds the data only once.
"""
from datetime import timedelta

from crm.store import command, initialize, state


def seed(path, today):
    initialize(path)

    def add(token,action,**data):
        return command(path,dict(token='synthetic-v1-'+token,action=action,data=data))['id']

    studio = add('studio','project.save',name='Prism Field Studio',color='iris',
                 description='Synthetic relationships for a design studio.')
    market = add('market','project.save',name='Mosaic Market',color='teal',
                 description='Synthetic relationships for a neighborhood market.')
    stages = {(s['project_id'],s['name']):s['id'] for s in state(path)['stages']}
    first, contact, qualified, won, closed = ('New lead','In touch','Qualified','Won','Closed')
    add('review-rule','rule.save',project_id=studio,stage_id=stages[studio,qualified],name='Qualification review',
        title='Review project scope',days=2,enabled=1)
    add('handoff-rule','rule.save',project_id=studio,stage_id=stages[studio,won],name='Customer handoff',
        title='Prepare welcome notes',days=0,enabled=0)
    examples = [
        ('Mira Vale','Lumen Paper',studio,first,'Lead',185000),
        ('Oren Pike','Finch Workshop',market,contact,'Lead',320000),
        ('Tess Reed','Amber Loom',studio,qualified,'Lead',550000),
        ('Nico Elm','Northlight Goods',studio,won,'Customer',780000),
        ('Sora Bay','Kite Orchard',market,qualified,'Lead',465000),
        ('Remy Clay','Rill Pottery',market,closed,'Lead',110000),
        ('Eden Moss','Juniper Ink',studio,contact,'Lead',240000),
        ('Iris Glen','Woven Grain',market,won,'Customer',605000),
    ]
    records=[]
    for i,(name,company,project,stage_id,kind,value) in enumerate(examples):
        records.append(add(f'person-{i}','record.save',name=name,company=company,project_id=project,
                           stage_id=stages[project,stage_id],source='Referral' if i%2 else 'Event',kind=kind,value_cents=value,email=f'contact{i+1}@example.invalid',
                           notes='Invented example for the demo.'))
    for i,(record_index,offset,title) in enumerate([(0,0,'Confirm introduction time'),(1,-1,'Review sample request'),
                                                    (4,3,'Share project outline'),(6,1,'Prepare discovery questions')]):
        task_id=add(f'task-{i}','task.save',title=title,record_id=records[record_index],
                    project_id=examples[record_index][2],due=(today+timedelta(days=offset)).isoformat())
        if i==3:
            add('complete','task.status',id=task_id,project_id=examples[record_index][2],done=1)
    add('note','note.add',id=records[2],project_id=studio,text='Synthetic note: interested in a small pilot.')
    def receipt(token, amount, when):
        return add(token,'payment.add',project_id=studio,record_id=records[3],amount_cents=amount,
                   received_on=when.isoformat(),note='Synthetic receipt')
    receipt('deposit',22500,today)
    receipt('earlier',10000,today.replace(day=1)-timedelta(days=1))
    correction=receipt('correction',700,today)
    add('void','payment.void',project_id=studio,id=correction)
    return state(path)

