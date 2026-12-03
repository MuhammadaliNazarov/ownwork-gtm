import {test} from 'node:test';
import assert from 'node:assert/strict';
import {getScope,overview,records,recordDetail,pipeline,tasks,rules,activity,reports,projects} from '../web/screens.js';
import {editor,stageManager,recordOptions} from '../web/forms.js';
import {localDate,esc,money} from '../web/ui.js';

const stages=[{id:1,project_id:1,name:'Intake',kind:'open',position:1},{id:2,project_id:2,name:'Won',kind:'won',position:2}];
const blank={projects:[],stages,records:[],tasks:[],rules:[],runs:[],activity:[]};
const base={kind:'Lead',archived:0,email:'',phone:'',notes:'',created_at:'2026-11-26T15:00:00Z'};
const db={...blank,projects:[{id:1,name:'Example A',color:'teal'},{id:2,name:'Example B',color:'iris'}],
  records:[{...base,id:1,project_id:1,name:'Mira <Demo>',company:'Example One',stage_id:1,value_cents:12345},
    {...base,id:2,project_id:2,name:'Kit Demo',company:'Example Two',stage_id:2,value_cents:30000,kind:'Customer'},
    {...base,id:3,project_id:1,name:'Archived Example',company:'Archive',stage_id:1,value_cents:10100,archived:1}],
  tasks:[{id:1,title:'Synthetic check-in',project_id:1,record_id:1,done:0,due:localDate()},
    {id:2,title:'Completed synthetic task',project_id:2,record_id:2,done:1,due:'2026-01-01'}]};

test('every destination renders an empty workspace without fixture content',()=>{
  const s=getScope(blank,0);
  for(const view of [overview,records,pipeline,tasks,rules,activity,reports,projects]){
    const html=view(s,{});
    assert.match(html,/<h1>/);
    assert.doesNotMatch(html,/undefined|NaN|Example One|Mira/);
  }
  assert.match(overview(s),/New record/);
});
test('overview and reports use current active value and task status within project scope',()=>{
  const s=getScope(db,1);
  assert.equal(s.projects.length,1);
  assert.equal(s.active.length,1);
  assert.match(overview(s),/\$123\.45/);
  assert.match(overview(s),/1 due today/);
  assert.match(reports(s),/Example A/);
  assert.doesNotMatch(reports(s),/Example B|\$300|\$224\.45/);
  assert.match(reports(getScope(db,2)),/\$300/);
});
test('record and task filters match the selected status, project and text',()=>{
  const s=getScope(db,0);
  assert.match(records(s,{q:'example one'}),/Mira &lt;Demo&gt;/);
  assert.doesNotMatch(records(s,{kind:'Customer'}),/Mira|Archived Example/);
  assert.match(records(s,{status:'archived'}),/Archived Example/);
  assert.doesNotMatch(records(s,{stage:'2'}),/Mira/);
  assert.doesNotMatch(tasks(s,{status:'done'}),/Synthetic check-in/);
  assert.match(tasks(s,{due:'today'}),/Synthetic check-in/);
  assert.doesNotMatch(pipeline(s,{}),/Archived Example/);
  assert.match(recordDetail(s,1),/Synthetic check-in/);
});
test('creation forms, stage settings and task record choices are scoped',()=>{
  assert.match(editor('project',blank,{next:{type:'record'}}),/Create and continue/);
  for(const type of ['record','project','task','rule','stage']){
    const html=editor(type,db,{projectId:1});
    assert.match(html,new RegExp('data-command="'+type+'\\.save"'));
    assert.doesNotMatch(html,/undefined/);
  }
  assert.deepEqual(recordOptions(db,1).map(x=>x[0]),['',1]);
  assert.deepEqual(recordOptions(db,1,3).map(x=>x[0]),['',1,3]);
  assert.match(stageManager(db),/Move Intake down/);
  assert.match(editor('move',db,{item:db.records[0]}),/record.move/);
});
test('user content is escaped and cents remain exact when displayed',()=>{
  assert.equal(esc('<img "x">'), '&lt;img &quot;x&quot;&gt;');
  assert.equal(money(1),'$0.01');
  assert.doesNotMatch(recordDetail(getScope(db,0),1),/<Demo>/);
});

test('direct record routes, record choices and stage controls respect project scope',()=>{
  const s=getScope(db,2);
  assert.match(recordDetail(s,1),/Record unavailable/);
  assert.doesNotMatch(recordDetail(s,1),/Mira/);
  assert.doesNotMatch(editor('rule',db,{projectId:2}),/>Intake</);
  assert.doesNotMatch(stageManager(db,2),/Move Intake/);
  assert.doesNotMatch(pipeline(s,{}),/Intake/);
});

test('sources, month and all-time receipts, voids and deal values are independent',async()=>{
  const {payments}=await import('../web/screens.js');
  const today=localDate();
  const old='2000-01-01';
  const data={...db,records:db.records.map(r=>({...r,source:r.id===2?'North referral':'South referral'})),payments:[
    {id:1,project_id:2,record_id:2,amount_cents:1250,received_on:today,note:'Deposit'},
    {id:2,project_id:2,record_id:2,amount_cents:2350,received_on:old,note:'Balance'},
    {id:3,project_id:2,record_id:2,amount_cents:1175,received_on:old,note:'Correction',voided_at:today},
    {id:4,project_id:1,record_id:1,amount_cents:9999,received_on:today,note:'Other project'},
  ]};
  const s=getScope(data,2),report=reports(s),ledger=payments(s,{});
  assert.match(report,/Received this month<\/div><strong>\$12\.50/);
  assert.match(report,/Received all time<\/div><strong>\$36</);
  assert.match(report,/Won value<\/div><strong>\$300</);
  assert.match(report,/Open pipeline<\/div><strong>\$0</);
  assert.match(report,/North referral/);
  assert.doesNotMatch(report,/South referral/);
  assert.match(records(s,{q:'north referral'}),/Kit Demo/);
  assert.match(ledger,/Correction/);
  assert.match(ledger,/Voided/);
  assert.doesNotMatch(ledger,/Other project/);
  assert.match(editor('payment',data,{projectId:2}),/Kit Demo/);
  assert.doesNotMatch(editor('payment',data,{projectId:2}),/Mira/);
});

test('all-project stage performance identifies the owner of each stage',()=>{
  const repeated={...db,stages:[{...db.stages[0],name:'Won',kind:'won'},db.stages[1]]};
  const html=reports(getScope(repeated,0)).split('Stage performance')[1].split('Project breakdown')[0];
  assert.match(html,/Won<\/span><small>Example A<\/small>/);
  assert.match(html,/Won<\/span><small>Example B<\/small>/);
});
