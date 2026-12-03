"""SQLite-backed workspace. Each command, including its automation, is one transaction."""
import json
import os
import re
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from .database import add_stages, begin_read, begin_write, connect, initialize, insert

TABLES = ('projects', 'stages', 'records', 'tasks', 'rules', 'runs', 'activity', 'payments')
COLORS = ('iris', 'teal', 'amber', 'rose', 'blue')


class Invalid(ValueError):
    pass


class Conflict(Invalid):
    pass


def state(path):
    with closing(connect(path)) as db:
        begin_read(db)
        return {table: [dict(row) for row in db.execute(f'SELECT * FROM {table} ORDER BY id')]
                for table in TABLES}


def string(data, key, *, required=False, limit=200):
    value = data.get(key, '')
    if not isinstance(value, str) or len(value.strip()) > limit:
        raise Invalid(f'Check {key.replace("_", " ")} (maximum {limit} characters).')
    value = value.strip()
    if required and not value:
        raise Invalid(f'Enter {key.replace("_", " ")}.')
    return value


def integer(data, key, low=1, high=2**53-1):
    value = data.get(key)
    if type(value) is not int or not low <= value <= high:
        raise Invalid(f'Choose a valid {key.replace("_", " ")}.')
    return value


def choice(data, key, options):
    val = data.get(key)
    if val not in options:
        raise Invalid(f'Choose a valid {key}.')
    return val


def row(db, table, item_id):
    found = db.execute(f'SELECT * FROM {table} WHERE id=?', (item_id,)).fetchone()
    if found is None:
        raise Invalid(f'The selected {table} item no longer exists.')
    return found


def owned(db, table, item_id, project_id):
    item = row(db, table, item_id)
    if item['project_id'] != project_id:
        raise Invalid('Choose an item in the same project.')
    return item


def now():
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds')


def today():
    """The workspace's calendar date: CTM_TIMEZONE when set (cloud servers run on UTC), else the computer's."""
    zone = os.environ.get('CTM_TIMEZONE')
    return datetime.now(ZoneInfo(zone)).date() if zone else date.today()


def log(db, project, record, category, message):
    return insert(db, 'INSERT INTO activity(project_id,record_id,category,message,created_at) VALUES(?,?,?,?,?)',
                  (project, record, category, message, now()))


def save(db, table, item_id, values):
    if item_id is None:
        fields = ','.join(values)
        params = ','.join('?' for _ in values)
        return insert(db, f'INSERT INTO {table} ({fields}) VALUES ({params})', tuple(values.values()))
    row(db, table, item_id)
    fields = ','.join(f'{k}=?' for k in values)
    db.execute(f'UPDATE {table} SET {fields} WHERE id=?', (*values.values(), item_id))
    return item_id


def project(db, data, item_id):
    name = string(data, 'name', required=True, limit=100)
    key = save(db, 'projects', item_id, dict(name=name, description=string(data, 'description', limit=2000),
                                              color=choice(data, 'color', COLORS)))
    if not item_id:
        add_stages(db, key)
    log(db, key, None, 'project', f'{"Updated" if item_id else "Created"} project {name}')
    return key


def stage(db, data, item_id):
    project_id = integer(data, 'project_id')
    row(db, 'projects', project_id)
    vals = dict(project_id=project_id, name=string(data, 'name', required=True, limit=60), kind=choice(data, 'kind', ('open','won','closed')))
    if item_id is None:
        vals['position'] = db.execute('SELECT COALESCE(MAX(position),0)+1 AS position FROM stages WHERE project_id=?',(project_id,)).fetchone()['position']
    key = save(db, 'stages', item_id, vals)
    if vals['kind'] == 'won':
        db.execute("UPDATE records SET kind='Customer',version=version+1,updated_at=? WHERE stage_id=? AND kind='Lead'", (now(),key))
    log(db, project_id, None, 'stage', f'{"Updated" if item_id else "Added"} stage {vals["name"]}')
    return key


def enter_stage(db, record_id, project_id, stage_row, event_id):
    for rule in db.execute('SELECT * FROM rules WHERE project_id=? AND stage_id=?', (project_id,stage_row['id'])):
        if db.execute('SELECT 1 FROM runs WHERE rule_id=? AND event_id=?', (rule['id'],event_id)).fetchone():
            continue
        task_id = None
        if rule['enabled']:
            due = today() + timedelta(days=rule['days'])
            task_id = save(db, 'tasks', None, dict(project_id=project_id, record_id=record_id, title=rule['title'],
                                                   due=due.isoformat(), created_at=now()))
            log(db, project_id, record_id, 'automation', f'{rule["name"]} created follow-up “{rule["title"]}”')
        save(db, 'runs', None, dict(project_id=project_id, record_id=record_id, rule_id=rule['id'], event_id=event_id,
                                    task_id=task_id, rule_name=rule['name'], stage_name=stage_row['name'],
                                    status='Created task' if task_id else 'Skipped · disabled', created_at=now()))


def record(db, data, item_id):
    previous = row(db, 'records', item_id) if item_id else None
    project_id = integer(data, 'project_id')
    row(db, 'projects', project_id)
    if previous and project_id != previous['project_id']:
        raise Invalid('A record stays with its original project.')
    stage_row = owned(db, 'stages', integer(data, 'stage_id'), project_id)
    email = string(data, 'email', limit=254)
    if email and not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email):
        raise Invalid('Enter a valid email address.')
    vals = dict(project_id=project_id, stage_id=stage_row['id'], name=string(data,'name',required=True),
                source=string(data,'source'), company=string(data,'company'), email=email, phone=string(data,'phone',limit=80),
                kind=choice(data,'kind',('Lead','Customer')), value_cents=integer(data,'value_cents',0,10**13),
                notes=string(data,'notes',limit=10000), updated_at=now())
    if stage_row['kind'] == 'won':
        vals['kind'] = 'Customer'
    if previous and vals['kind'] != 'Customer' and db.execute(
            'SELECT 1 FROM payments WHERE record_id=? LIMIT 1', (item_id,)).fetchone():
        raise Invalid('A record with payment history must remain a customer.')
    vals['version'] = previous['version'] + 1 if previous else 1
    if not previous:
        vals['created_at'] = vals['updated_at']
    key = save(db,'records',item_id,vals)
    transition = not previous or previous['stage_id'] != stage_row['id']
    verb = 'Added' if not previous else 'Moved' if transition else 'Updated'
    message = f'{verb} {vals["name"]}' + (f' · {stage_row["name"]}' if transition else '')
    event = log(db,project_id,key,'record',message)
    if transition:
        enter_stage(db,key,project_id,stage_row,event)
    return key


def task(db, data, item_id):
    project_id = integer(data,'project_id')
    row(db,'projects',project_id)
    record_id = data.get('record_id')
    if record_id is not None and row(db,'records',integer(data,'record_id'))['project_id'] != project_id:
        raise Invalid('Choose a record in the same project.')
    if item_id and row(db,'tasks',item_id)['project_id'] != project_id:
        raise Invalid('A task stays with its original project.')
    try:
        due = date.fromisoformat(string(data,'due',required=True)).isoformat()
    except ValueError as exc:
        raise Invalid('Choose a valid due date.') from exc
    vals = dict(project_id=project_id, record_id=record_id, title=string(data,'title',required=True), due=due)
    if not item_id:
        vals['created_at'] = now()
    key = save(db,'tasks',item_id,vals)
    log(db,project_id,record_id,'task',f'{"Updated" if item_id else "Added"} follow-up “{vals["title"]}”')
    return key


def rule(db, data, item_id):
    project_id = integer(data,'project_id')
    row(db,'projects',project_id)
    if item_id and row(db,'rules',item_id)['project_id'] != project_id:
        raise Invalid('A rule stays with its original project.')
    stage_id = integer(data,'stage_id')
    owned(db,'stages',stage_id,project_id)
    vals = dict(project_id=project_id, stage_id=stage_id, name=string(data,'name',required=True),
                title=string(data,'title',required=True), days=integer(data,'days',0,365), enabled=integer(data,'enabled',0,1))
    key = save(db,'rules',item_id,vals)
    log(db,project_id,None,'automation',f'{"Updated" if item_id else "Added"} rule “{vals["name"]}”')
    return key


def payment(db, data):
    project_id = integer(data, 'project_id')
    record_id = integer(data, 'record_id')
    customer = owned(db, 'records', record_id, project_id)
    if customer['kind'] != 'Customer' or customer['archived']:
        raise Invalid('Choose an active customer in this project.')
    amount = integer(data, 'amount_cents', 1, 10**13)
    received = string(data, 'received_on', required=True, limit=10)
    try:
        if date.fromisoformat(received).isoformat() != received:
            raise ValueError
    except ValueError as exc:
        raise Invalid('Choose a valid payment date.') from exc
    if received > today().isoformat():
        raise Invalid('The date received cannot be in the future.')
    key = save(db, 'payments', None, dict(project_id=project_id, record_id=record_id,
               amount_cents=amount, received_on=received, note=string(data, 'note', limit=2000), created_at=now()))
    log(db, project_id, record_id, 'payment', f'Recorded payment #{key} · USD {amount//100:,}.{amount%100:02}')
    return key


def void_payment(db, data):
    key = integer(data, 'id')
    entry = owned(db, 'payments', key, integer(data, 'project_id'))
    if not entry['voided_at']:
        save(db, 'payments', key, {'voided_at':now()})
        log(db, entry['project_id'], entry['record_id'], 'payment', f'Voided payment #{key}')
    return key


def change_status(db, table, item_id, key, flag):
    current = row(db,table,item_id)
    if current[key] == flag:
        return item_id
    updates = {key:flag}
    if table == 'records':
        updates.update(version=current['version']+1,updated_at=now())
    save(db,table,item_id,updates)
    if table == 'tasks':
        log(db,current['project_id'],current['record_id'],'task',f'{"Completed" if flag else "Reopened"} “{current["title"]}”')
    else:
        log(db,current['project_id'],item_id,'record',f'{"Archived" if flag else "Restored"} {current["name"]}')
    return item_id


SAVERS = {'project.save':project, 'stage.save':stage, 'record.save':record, 'task.save':task, 'rule.save':rule}


ACTION_TABLES = {
    'project.save':'projects', 'stage.save':'stages', 'stage.order':'stages',
    'record.save':'records', 'record.move':'records', 'record.archive':'records', 'note.add':'records',
    'task.save':'tasks', 'task.status':'tasks', 'rule.save':'rules', 'rule.status':'rules',
    'payment.void':'payments',
}


def command(path, request):
    if not isinstance(request,dict) or not isinstance(request.get('data'),dict):
        raise Invalid('Invalid command.')
    token = string(request,'token',required=True,limit=100)
    action = string(request,'action',required=True)
    data = request['data']
    item_id = integer(data,'id') if 'id' in data else None
    body = json.dumps([action,data],sort_keys=True)
    with closing(connect(path)) as db, db:
        begin_write(db)
        existing = db.execute('SELECT body,result FROM commands WHERE token=?',(token,)).fetchone()
        if existing:
            if existing['body'] != body:
                raise Invalid('This request identifier was already used for another change.')
            return json.loads(existing['result'])
        table = ACTION_TABLES.get(action)
        if item_id is not None and table:
            current = (row(db,table,item_id) if table == 'projects' else
                       owned(db,table,item_id,integer(data,'project_id')))
            if 'expected' in data and dict(current) != data['expected']:
                raise Conflict('This item changed in another window. Reopen it to edit the latest version.')
            if action in ('record.save','record.move','record.archive') and 'expected' not in data:
                raise Invalid('Reopen the record before saving changes.')
        if action in SAVERS:
            key = SAVERS[action](db,data,item_id)
        elif action == 'payment.add':
            key = payment(db,data)
        elif action == 'payment.void':
            key = void_payment(db,data)
        elif action == 'stage.order':
            key = integer(data,'id')
            direction = choice(data,'direction',('up','down'))
            current = row(db,'stages',key)
            stages = list(db.execute('SELECT id,position FROM stages WHERE project_id=? ORDER BY position,id',(current['project_id'],)))
            pos = next(i for i,st in enumerate(stages) if st['id']==key)
            dest = pos + (-1 if direction=='up' else 1)
            if 0 <= dest < len(stages):
                other = stages[dest]
                save(db,'stages',key,dict(position=other['position']))
                save(db,'stages',other['id'],dict(position=current['position']))
                log(db,current['project_id'],None,'stage',f'Reordered stage {current["name"]}')
        elif action == 'record.move':
            rec = dict(row(db,'records',integer(data,'id')))
            target = owned(db,'stages',integer(data,'stage_id'),rec['project_id'])
            key = rec['id']
            if rec['stage_id'] != target['id']:
                save(db,'records',key,dict(stage_id=target['id'],updated_at=now(),version=rec['version']+1,
                                              kind='Customer' if target['kind']=='won' else rec['kind']))
                event = log(db,rec['project_id'],key,'record',f'Moved {rec["name"]} · {target["name"]}')
                enter_stage(db,key,rec['project_id'],target,event)
        elif action == 'rule.status':
            key = integer(data,'id')
            current = row(db,'rules',key)
            flag = integer(data,'enabled',0,1)
            if current['enabled'] != flag:
                save(db,'rules',key,dict(enabled=flag))
                log(db,current['project_id'],None,'automation',f'{"Enabled" if flag else "Disabled"} rule “{current["name"]}”')
        elif action == 'task.status':
            key = change_status(db,'tasks',integer(data,'id'),'done',integer(data,'done',0,1))
        elif action == 'record.archive':
            key = change_status(db,'records',integer(data,'id'),'archived',integer(data,'archived',0,1))
        elif action == 'note.add':
            rec = row(db,'records',integer(data,'id'))
            key = log(db,rec['project_id'],rec['id'],'note',string(data,'text',required=True,limit=4000))
        else:
            raise Invalid('Unknown command.')
        result = {'id':key}
        db.execute('INSERT INTO commands VALUES(?,?,?)',(token,body,json.dumps(result)))
        return result
