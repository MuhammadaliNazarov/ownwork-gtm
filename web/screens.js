import {icon,esc,byId,count,money,localDate,dateLabel,timeLabel,match,button,link,chip,empty,stageColor,sortedStages,avatar,select} from './ui.js';

export const navigation = [
  ['Workspace',[['overview','Overview'],['projects','Projects'],['records','Records'],['pipeline','Pipeline'],['tasks','Follow-ups']]],
  ['Operations',[['payments','Money received'],['rules','Automations'],['activity','Activity'],['reports','Reports']]]
];
export const titles = Object.fromEntries(navigation.flatMap(([,items])=>items));
export function getScope(db,projectId) {
  const within = rows => rows.filter(x=>!projectId || x.project_id===Number(projectId));
  const records=within(db.records);
  return {db, projectId, projects:db.projects.filter(x=>!projectId||x.id===Number(projectId)),
    records, active:records.filter(x=>!x.archived), tasks:within(db.tasks), rules:within(db.rules),
    payments:within(db.payments||[]), runs:within(db.runs).reverse(), events:within(db.activity).reverse(), stages:within(sortedStages(db))};
}
const projectName = (s,id) => byId(s.db.projects,id)?.name || 'Workspace';
const recordName = (s,id) => byId(s.db.records,id)?.name || '';
const projectTag = (s,id) => chip(projectName(s,id),byId(s.db.projects,id)?.color || 'iris');
const stageTag = (s,id) => { const st=byId(s.stages,id); return st?chip(st.name,stageColor(st,s.stages.indexOf(st))):''; };
const idAttr = id => 'data-id="'+id+'"';
const sortedTasks = tasks => [...tasks].sort((a,b)=>a.done-b.done || a.due.localeCompare(b.due) || a.id-b.id);
const sum = records => records.reduce((n,r)=>n+r.value_cents,0);
const head = (title,sub='',action='') => '<div class="page-heading"><div><h1>'+esc(title)+'</h1>'+(sub?'<p>'+esc(sub)+'</p>':'')+'</div><div class="head-actions">'+action+'</div></div>';
const panelHead = (title,detail='',right='') => '<header class="panel-head"><div><h2>'+esc(title)+'</h2>'+(detail?'<p>'+esc(detail)+'</p>':'')+'</div>'+right+'</header>';
const panel = (heading,body,extra='') => '<section class="panel '+extra+'">'+heading+body+'</section>';
const searchInput = (placeholder,f) => '<label class="list-search">'+icon('search',16)+'<input type="search" data-filter="q" value="'+esc(f.q||'')+'" placeholder="'+esc(placeholder)+'" aria-label="'+esc(placeholder)+'"></label>';
const toolbar = (...items) => '<div class="filters">'+items.join('')+'</div>';

function summary(s) {
  const open=s.active.filter(r=>byId(s.stages,r.stage_id)?.kind==='open');
  const pending=s.tasks.filter(t=>!t.done);
  return {open,pending,customers:s.active.filter(r=>r.kind==='Customer'),won:s.active.filter(r=>byId(s.stages,r.stage_id)?.kind==='won')};
}
function metric(title,value,detail,glyph,route,tone='') {
  return '<a class="metric '+tone+'" href="#/'+route+'"><div class="metric-label"><span class="metric-icon">'+icon(glyph,18)+'</span>'+esc(title)+'</div><strong>'+esc(value)+'</strong><div class="metric-foot">'+esc(detail)+icon('arrowUp',15)+'</div></a>';
}
function pipelineRows(s) {
  const max=Math.max(1,...s.stages.map(st=>s.active.filter(r=>r.stage_id===st.id).length));
  return '<div class="stage-chart">'+s.stages.map((st,i)=>{
    const rows=s.active.filter(r=>r.stage_id===st.id),color=stageColor(st,i);
    return '<a class="chart-row '+color+'" href="#/pipeline"><span class="stage-label"><i></i>'+esc(s.projectId?st.name:projectName(s,st.project_id)+' · '+st.name)+'</span><span class="track"><span style="width:'+rows.length/max*100+'%"></span></span><b>'+rows.length+'</b></a>';
  }).join('')+'</div>';
}
function taskRows(s,tasks,compact=false) {
  return '<div class="task-list">'+tasks.map(t=>{
    const overdue=!t.done && t.due<localDate();
    const label=t.due===localDate()?'Today':dateLabel(t.due);
    return '<div class="task-row '+(t.done?'complete':'')+'"><button type="button" class="check-task" data-action="task.toggle" data-id="'+t.id+'" aria-label="'+esc((t.done?'Reopen ':'Complete ')+t.title)+'" aria-pressed="'+Boolean(t.done)+'">'+(t.done?icon('check',14):'')+'</button><button class="row-text" data-action="task.edit" data-id="'+t.id+'"><strong>'+esc(t.title)+'</strong><small>'+esc([recordName(s,t.record_id),projectName(s,t.project_id)].filter(Boolean).join(' · '))+'</small></button><span class="due '+(overdue?'late':'')+'">'+(compact?'':icon('calendar',14))+esc(overdue?'Overdue · '+label:label)+'</span></div>';
  }).join('')+'</div>';
}
function events(s,items) {
  const glyphs={project:'projects',record:'records',task:'tasks',automation:'rules',note:'note',stage:'pipeline',payment:'payments'};
  return '<ul class="events">'+items.map(a=>'<li><span class="event-icon">'+icon(glyphs[a.category],15)+'</span><div><strong>'+esc(a.message)+'</strong><small>'+esc([projectName(s,a.project_id),a.record_id?recordName(s,a.record_id):''].filter(Boolean).join(' · '))+'</small></div><time datetime="'+esc(a.created_at)+'">'+esc(dateLabel(a.created_at))+'<small>'+esc(timeLabel(a.created_at))+'</small></time></li>').join('')+'</ul>';
}
export function overview(s) {
  const {open,pending,customers}=summary(s);
  const overdue=pending.filter(t=>t.due<localDate()).length;
  const date=new Date().toLocaleDateString('en-US',{weekday:'long',month:'long',day:'numeric',year:'numeric'});
  return '<div class="date-line">'+icon('calendar',14)+esc(date)+'</div>'+head('Workspace overview','Your pipeline, follow-ups, and recent activity.',button('New record','record.new','primary','plus'))+
    '<div class="metric-grid overview-metrics"><a class="metric hero" href="#/pipeline"><div class="contours" aria-hidden="true">'+Array.from({length:13},(_,i)=>'<i style="--i:'+i+'"></i>').join('')+'</div><div class="metric-label"><span class="metric-icon">'+icon('layers',18)+'</span>Open pipeline value</div><strong>'+money(sum(open))+'</strong><div class="metric-foot">'+esc(count(open.length,'open record'))+'<span class="hero-arrow">'+icon('arrowUp',15)+'</span></div></a>'+
    monthlyReceiptMetric(receipts(s).monthly)+
    metric('Active records',s.active.length,count(customers.length,'customer')+' · '+count(s.active.length-customers.length,'lead'),'records','records','records-metric')+
    metric('Open follow-ups',pending.length,overdue?count(overdue,'overdue follow-up'):pending.filter(t=>t.due===localDate()).length+' due today','tasks','tasks','tasks-metric')+'</div>'+
    '<div class="overview-split">'+panel(panelHead('Pipeline by stage','Active records',link('View pipeline','pipeline')),pipelineRows(s))+
    panel(panelHead('Next follow-ups','Ordered by due date',link('View all','tasks')),pending.length?taskRows(s,sortedTasks(pending).slice(0,4),true):empty('Your follow-up list is clear','Schedule the next step for a relationship.',button('Add follow-up','task.new','quiet','plus'),'tasks'))+'</div>'+
    panel(panelHead('Recent activity','Latest workspace changes',link('View activity','activity')),s.events.length?events(s,s.events.slice(0,4)):empty('Your activity starts here','Add your first lead or customer to start tracking relationships.',button('New record','record.new','quiet','plus'),'activity'));
}

export function projects(s,f) {
  const items=s.projects.filter(p=>match(f.q||'',p.name,p.description));
  return head('Projects','Organize relationships and follow-ups by project.',button('New project','project.new','primary','plus'))+
    toolbar(searchInput('Search projects',f))+
    (items.length?'<div class="project-grid">'+items.map(p=>{
      const records=s.db.records.filter(r=>r.project_id===p.id&&!r.archived),tasks=s.db.tasks.filter(t=>t.project_id===p.id&&!t.done);
      return '<article class="panel project-card"><div class="project-top"><span class="project-symbol '+p.color+'">'+icon('projects',22)+'</span>'+button('Edit','project.edit','plain','edit',idAttr(p.id))+'</div><h2>'+esc(p.name)+'</h2>'+(p.description?'<p>'+esc(p.description)+'</p>':'')+'<div class="project-stats"><span>'+count(records.length,'active record')+'</span><span>'+count(tasks.length,'open task')+'</span></div>'+button('Open project','project.open','quiet','arrow',idAttr(p.id))+'</article>';
    }).join('')+'</div>':panel('',empty(f.q?'No matching projects':'Create your first project',f.q?'Try another project name.':'A project keeps its records, pipeline, and follow-ups together.',f.q?'':button('New project','project.new','secondary','plus'),'projects')));
}
function recordsTable(s,items) {
  return '<div class="table-scroll"><table><thead><tr><th>Record</th><th>Project</th><th>Type</th><th>Stage</th><th class="numeric">Value</th></tr></thead><tbody>'+items.map(r=>'<tr><td><a class="person-link" href="#/records/'+r.id+'">'+avatar(r.name,byId(s.db.projects,r.project_id)?.color)+'<span><strong>'+esc(r.name)+'</strong><small>'+esc(r.company||r.email||'')+'</small></span></a></td><td>'+projectTag(s,r.project_id)+'</td><td>'+esc(r.kind)+'</td><td>'+stageTag(s,r.stage_id)+'</td><td class="numeric">'+money(r.value_cents)+'</td></tr>').join('')+'</tbody></table></div>';
}
export function records(s,f) {
  const items=s.records.filter(r=>Boolean(r.archived)===(f.status==='archived') && (!f.kind||r.kind===f.kind) &&
    (!f.stage||r.stage_id===Number(f.stage)) && match(f.q||'',r.name,r.company,r.email,r.phone,r.notes,r.source,projectName(s,r.project_id))).reverse();
  return head('Records','Track the people and companies in your pipeline.',button('New record','record.new','primary','plus'))+
    toolbar(searchInput('Search records',f),select('kind','Record type',[['','All types'],['Lead','Leads'],['Customer','Customers']],f.kind||''),
      select('stage','Pipeline stage',[['','All stages'],...s.stages.map(x=>[x.id,s.projectId?x.name:projectName(s,x.project_id)+' · '+x.name])],f.stage||''),
      select('status','Record status',[['','Active'],['archived','Archived']],f.status||''))+
    panel(panelHead('Records',count(items.length,'result')),items.length?recordsTable(s,items):empty('No records to show',s.records.length?'Adjust your search or filters.':'Add a lead or customer to start your pipeline.',button('New record','record.new','quiet','plus'),'records'));
}
export function recordDetail(s,id) {
  const r=byId(s.records,id);
  if(!r) return head('Record unavailable')+link('Back to records','records');
  const history=s.db.activity.filter(a=>a.record_id===r.id).reverse(), tasks=sortedTasks(s.db.tasks.filter(t=>t.record_id===r.id));
  return link('All records','records')+head(r.name,r.company||r.kind,button('Edit record','record.edit','primary','edit',idAttr(r.id)))+
    '<div class="detail-layout">'+panel(panelHead('Record details','',r.archived?chip('Archived','slate'):''),'<dl class="facts">'+
    [['Project',projectTag(s,r.project_id)],['Type',esc(r.kind)],['Lead source',esc(r.source)||'—'],['Stage',stageTag(s,r.stage_id)],['Value',money(r.value_cents)],['Email',esc(r.email)||'—'],['Phone',esc(r.phone)||'—'],['Created',esc(dateLabel(r.created_at))],['Notes','<span class="pre">'+(esc(r.notes)||'—')+'</span>']].map(([k,v])=>'<div><dt>'+k+'</dt><dd>'+v+'</dd></div>').join('')+'</dl><div class="panel-bottom">'+button(r.archived?'Restore record':'Archive record','record.archive','quiet','history',idAttr(r.id))+'</div>')+
    panel(panelHead('Follow-ups','',button('Add follow-up','task.new','quiet','plus','data-record="'+r.id+'"')),tasks.length?taskRows(s,tasks):empty('No follow-ups yet','Schedule a next step for this record.','','tasks'))+'</div>'+
    (r.kind==='Customer'?panel(panelHead('Money received','',r.archived?'':button('Record payment','payment.new','quiet','plus','data-record="'+r.id+'"')),ledger(s,s.payments.filter(p=>p.record_id===r.id))):'')+
    panel(panelHead('Record activity','',button('Add note','note.new','quiet','plus',idAttr(r.id))),events(s,history));
}

export function pipeline(s,f) {
  const items=s.active.filter(r=>match(f.q||'',r.name,r.company,projectName(s,r.project_id)));
  return head('Pipeline','Move records through the stages of a relationship.',button('Manage stages','stages.manage','secondary','settings')+button('New record','record.new','primary','plus'))+
    toolbar(searchInput('Search pipeline',f))+'<div class="board">'+s.stages.map((st,i)=>{
      const rows=items.filter(r=>r.stage_id===st.id);
      return '<section class="lane '+stageColor(st,i)+'"><header><h2><i class="dot"></i>'+esc(s.projectId?st.name:projectName(s,st.project_id)+' · '+st.name)+'</h2><b>'+rows.length+'</b></header><p>'+money(sum(rows))+'</p>'+rows.map(r=>'<article class="deal"><a href="#/records/'+r.id+'"><strong>'+esc(r.name)+'</strong><small>'+esc(r.company||projectName(s,r.project_id))+'</small></a><div class="deal-foot"><b>'+money(r.value_cents)+'</b>'+button('Move','record.move','plain','chevron',idAttr(r.id))+'</div></article>').join('')+(rows.length?'':'<div class="lane-empty">No matching records</div>')+button('Add record','record.new','plain','plus','data-stage="'+st.id+'"')+'</section>';
    }).join('')+'</div>';
}
export function tasks(s,f) {
  const today=localDate(), status=f.status||'open';
  const items=sortedTasks(s.tasks.filter(t=>(status==='all'||(status==='done'?t.done:!t.done)) &&
    (!f.due||!t.done&&(f.due==='overdue'?t.due<today:t.due===today)) && match(f.q||'',t.title,recordName(s,t.record_id),projectName(s,t.project_id))));
  return head('Follow-ups','Keep the next action and its due date together.',button('New follow-up','task.new','primary','plus'))+
    toolbar(searchInput('Search follow-ups',f),select('status','Completion status',[['open','Open'],['done','Completed'],['all','All statuses']],status),
      select('due','Due date',[['','Any due date'],['today','Due today'],['overdue','Overdue']],f.due||''))+
    panel(panelHead('Follow-up list',count(items.length,'result')),items.length?taskRows(s,items):empty('No follow-ups to show',s.tasks.length?'Try changing the filters.':'Add a task with a due date to plan your next contact.',button('Add follow-up','task.new','quiet','plus'),'tasks'));
}
export function rules(s,f) {
  const rows=s.rules.filter(r=>match(f.q||'',r.name,r.title,projectName(s,r.project_id)) && (!f.status||r.enabled===Number(f.status)));
  return head('Automations','Create a follow-up when a record enters a stage.',button('New rule','rule.new','primary','plus'))+
    toolbar(searchInput('Search rules',f),select('status','Rule status',[['','All statuses'],['1','Enabled'],['0','Disabled']],f.status??''))+
    panel(panelHead('Stage rules',count(rows.length,'rule')),rows.length?'<div class="rules-list">'+rows.map(r=>'<div class="rule-row"><span class="event-icon">'+icon('rules')+'</span><div class="grow"><strong>'+esc(r.name)+'</strong><small>'+esc(projectName(s,r.project_id))+' · '+esc(byId(s.stages,r.stage_id)?.name)+'</small><p>'+esc(r.title)+' · '+esc(r.days===0?'Due on entry':'Due after '+count(r.days,'day'))+'</p></div><button class="toggle '+(r.enabled?'on':'')+'" role="switch" aria-checked="'+Boolean(r.enabled)+'" aria-label="'+esc('Enable '+r.name)+'" data-action="rule.toggle" data-id="'+r.id+'"><i></i>'+esc(r.enabled?'Enabled':'Disabled')+'</button>'+button('Edit','rule.edit','plain','edit',idAttr(r.id))+'</div>').join('')+'</div>':empty('No matching stage rules','Choose a project, a trigger stage, and the follow-up to create.',button('New rule','rule.new','quiet','plus'),'rules'))+
    panel(panelHead('Run history',count(s.runs.length,'run')),s.runs.length?'<div class="table-scroll"><table><thead><tr><th>Rule / stage</th><th>Record</th><th>Outcome</th><th>Time</th></tr></thead><tbody>'+s.runs.map(r=>'<tr><td><strong>'+esc(r.rule_name)+'</strong><small>'+esc(r.stage_name)+'</small></td><td><a href="#/records/'+r.record_id+'">'+esc(recordName(s,r.record_id))+'</a></td><td>'+chip(r.status,r.task_id?'teal':'slate')+'</td><td>'+esc(dateLabel(r.created_at))+'<small>'+esc(timeLabel(r.created_at))+'</small></td></tr>').join('')+'</tbody></table></div>':empty('No runs yet','Each matching stage entry will appear here with its outcome.','','history'));
}
export function activity(s,f) {
  const items=s.events.filter(a=>(!f.kind||a.category===f.kind)&&match(f.q||'',a.message,recordName(s,a.record_id),projectName(s,a.project_id)));
  return head('Activity','Review changes across your workspace.')+toolbar(searchInput('Search activity',f),
    select('kind','Activity category',[['','All activity'],...['project','record','task','automation','stage','note','payment'].map(k=>[k,k[0].toUpperCase()+k.slice(1)])],f.kind||''))+
    panel(panelHead('Activity log',count(items.length,'event')),items.length?events(s,items):empty('No activity to show','Project changes, record updates, and follow-ups will appear here.','','activity'));
}
function receipts(s) {
  const included=s.payments.filter(p=>!p.voided_at);
  const month=localDate().slice(0,7);
  return {included,monthly:included.filter(p=>p.received_on.startsWith(month))};
}
const receiptTotal=rows=>money(rows.reduce((n,p)=>n+p.amount_cents,0));
const monthlyReceiptMetric=rows=>metric('Received this month',receiptTotal(rows),count(rows.length,'payment'),'payments','payments');
function receiptMetrics(s) {
  const {included,monthly}=receipts(s);
  return '<div class="metric-grid receipt-metrics">'+monthlyReceiptMetric(monthly)+
    metric('Received all time',receiptTotal(included),count(included.length,'payment'),'payments','payments')+'</div>';
}
function ledger(s,entries) {
  if(!entries.length)return empty('No payments to show','Recorded payments appear here.','','payments');
  const sorted=[...entries].sort((a,b)=>b.received_on.localeCompare(a.received_on)||b.id-a.id);
  return '<div class="table-scroll"><table><thead><tr><th>Date received</th><th>Customer</th><th>Project</th><th class="numeric">USD</th><th>Note</th><th>Status</th><th></th></tr></thead><tbody>'+
    sorted.map(p=>'<tr><td>'+esc(dateLabel(p.received_on))+'</td><td>'+link(recordName(s,p.record_id),'records/'+p.record_id)+'</td><td>'+projectTag(s,p.project_id)+
      '</td><td class="numeric">'+money(p.amount_cents)+'</td><td>'+esc(p.note)+'</td><td>'+chip(p.voided_at?'Voided':'Received',p.voided_at?'slate':'teal')+
      '</td><td>'+(p.voided_at?'':button('Void','payment.void','plain','history',idAttr(p.id)))+'</td></tr>').join('')+'</tbody></table></div>';
}
export function payments(s,f) {
  const customers=s.active.filter(r=>r.kind==='Customer');
  const entries=s.payments.filter(p=>match(f.q||'',recordName(s,p.record_id),projectName(s,p.project_id),p.note));
  return head('Money received','Manual USD payments by date received.',customers.length?button('Record payment','payment.new','primary','plus'):'')+
    receiptMetrics(s)+toolbar(searchInput('Search payments',f))+
    panel(panelHead('Payments ledger'),ledger(s,entries))+
    (customers.length?'':panel('',empty('Add a customer to record a payment','Moving a lead to a Won stage also makes them a customer.',
      button('New record','record.new','secondary','plus'),'records')));
}
function sourceReport(s) {
  const sources=new Map();
  for(const record of s.active){
    const label=record.source||'Unspecified';
    sources.set(label,(sources.get(label)||0)+1);
  }
  const rows=[...sources].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]));
  return panel(panelHead('Lead sources','Active records, including converted customers'),rows.length?
    '<div class="table-scroll"><table><thead><tr><th>Source</th><th class="numeric">Records</th></tr></thead><tbody>'+
    rows.map(([name,total])=>'<tr><td>'+esc(name)+'</td><td class="numeric">'+total+'</td></tr>').join('')+'</tbody></table></div>':
    empty('No sources yet','Add a lead source when creating a record.'));
}
function nextSteps(s,open,pending) {
  const linked=new Set(pending.map(task=>task.record_id));
  const missing=open.filter(record=>!linked.has(record.id));
  const overdue=sortedTasks(pending.filter(task=>task.due<localDate()));
  return '<div class="overview-split">'+panel(panelHead('Overdue follow-ups',count(overdue.length,'overdue task')),
    overdue.length?taskRows(s,overdue.slice(0,5)):empty('No overdue follow-ups',''))+
    panel(panelHead('No next step',count(missing.length,'open record')+' without a follow-up'),
    missing.length?recordsTable(s,missing.slice(0,5)):empty('Every open record has a next step',''))+'</div>';
}
export function reports(s) {
  const {open,won,pending}=summary(s);
  return head('Reports','Current relationship value and workload by stage and project.')+
    '<div class="metric-grid report-metrics">'+metric('Open pipeline',money(sum(open)),count(open.length,'open record'),'pipeline','pipeline')+metric('Won value',money(sum(won)),count(won.length,'won record'),'reports','records')+metric('Open follow-ups',pending.length,count(s.tasks.filter(t=>t.done).length,'completed task'),'tasks','tasks')+'</div>'+
    receiptMetrics(s)+sourceReport(s)+nextSteps(s,open,pending)+
    panel(panelHead('Stage performance'),'<div class="table-scroll"><table><thead><tr><th>Pipeline stage</th><th>Outcome</th><th class="numeric">Active records</th><th class="numeric">Total value</th></tr></thead><tbody>'+s.stages.map(st=>{
      const rows=s.active.filter(r=>r.stage_id===st.id);return '<tr><td>'+stageTag(s,st.id)+(s.projectId?'':'<small>'+esc(projectName(s,st.project_id))+'</small>')+'</td><td class="capitalize">'+esc(st.kind)+'</td><td class="numeric">'+rows.length+'</td><td class="numeric">'+money(sum(rows))+'</td></tr>';
    }).join('')+'</tbody></table></div>')+
    panel(panelHead('Project breakdown'),s.projects.length?'<div class="table-scroll"><table><thead><tr><th>Project</th><th class="numeric">Active records</th><th class="numeric">Open value</th><th class="numeric">Open follow-ups</th></tr></thead><tbody>'+s.projects.map(p=>'<tr><td>'+projectTag(s,p.id)+'</td><td class="numeric">'+s.active.filter(r=>r.project_id===p.id).length+'</td><td class="numeric">'+money(sum(open.filter(r=>r.project_id===p.id)))+'</td><td class="numeric">'+pending.filter(t=>t.project_id===p.id).length+'</td></tr>').join('')+'</tbody></table></div>':empty('No projects yet','Create a project to see its totals here.',button('Create project','project.new','quiet','plus'),'projects'));
}
