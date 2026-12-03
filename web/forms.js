import {button,esc,icon,byId,sortedStages,localDate,money} from './ui.js';

const option = ([value,label],selected) => '<option value="'+esc(value)+'" '+(String(value)===String(selected)?'selected':'')+'>'+esc(label)+'</option>';
function field(label,name,value='',attrs='',type='text') {
  return '<label class="field"><span>'+esc(label)+'</span><input name="'+name+'" type="'+type+'" value="'+esc(value)+'" '+attrs+'></label>';
}
function dropdown(label,name,options,selected,attrs='') {
  return '<label class="field"><span>'+esc(label)+'</span><select name="'+name+'" '+attrs+'>'+options.map(o=>option(o,selected)).join('')+'</select></label>';
}
const area = (label,name,value='',limit=2000) => '<label class="field"><span>'+esc(label)+'</span><textarea name="'+name+'" rows="3" maxlength="'+limit+'">'+esc(value)+'</textarea></label>';
const pair = (a,b) => '<div class="form-pair">'+a+b+'</div>';
export const modalHead = (title,sub='') => '<header class="modal-head"><div><h2 id="modal-title">'+esc(title)+'</h2>'+(sub?'<p>'+esc(sub)+'</p>':'')+'</div><button class="icon-btn" type="button" data-action="dialog.close" aria-label="Close dialog">'+icon('close',18)+'</button></header>';
function form(title,action,body,submit,subtitle='') {
  return modalHead(title,subtitle)+'<form data-command="'+action+'"><div class="form-body">'+body+'<p class="form-error" role="alert" hidden></p></div><footer class="form-foot">'+button('Cancel','dialog.close','secondary')+'<button type="submit" class="btn primary">'+esc(submit)+'</button></footer></form>';
}
const hiddenId = id => id?'<input type="hidden" name="id" value="'+Number(id)+'">':'';
const projectField = (db,selected,locked) => dropdown('Project','project_id',db.projects.map(p=>[p.id,p.name]),selected,locked?'disabled':'required')+(locked?'<input type="hidden" name="project_id" value="'+Number(selected)+'">':'');
export const stageOptions = (db,project) => sortedStages(db).filter(s=>s.project_id===Number(project)).map(s=>[s.id,s.name]);
const stageField = (db,project,selected) => dropdown('Pipeline stage','stage_id',stageOptions(db,project),selected,'required');
export const customerOptions = (db,project) => db.records.filter(r=>r.project_id===Number(project)&&r.kind==='Customer'&&!r.archived).map(r=>[r.id,r.name]);
const hiddenProject = project => '<input type="hidden" name="project_id" value="'+Number(project)+'">';
export function recordOptions(db,projectId,selected) {
  return [['','Project only'],...db.records.filter(r=>r.project_id===Number(projectId)&&(!r.archived||r.id===selected)).map(r=>[r.id,r.name])];
}
export function editor(type,db,ctx) {
  const {item={},projectId,stageId,recordId,next}=ctx, id=item.id;
  const project=item.project_id||projectId||(type==='payment'&&db.records.find(r=>r.kind==='Customer'&&!r.archived)?.project_id)||db.projects[0]?.id;
  const stage=item.stage_id||stageId||stageOptions(db,project)[0]?.[0];
  if(type==='project') return form(id?'Edit project':next?'Create your first project':'New project','project.save',
    hiddenId(id)+field('Project name','name',item.name,'required maxlength="100" autofocus placeholder="e.g. Spring partnerships"')+
    area('Description','description',item.description)+dropdown('Project color','color',[['iris','Iris'],['teal','Teal'],['amber','Amber'],['rose','Rose'],['blue','Blue']],item.color||'iris'),id?'Save changes':next?'Create and continue':'Create project',next?'Your '+({record:'record',task:'follow-up',rule:'rule'}[next.type])+' will belong to this project.':'');
  if(type==='record') return form(id?'Edit record':'New record','record.save',hiddenId(id)+
    field('Record name','name',item.name,'required maxlength="200" autofocus placeholder="Person or company name"')+
    pair(projectField(db,project,!!id),dropdown('Record type','kind',[['Lead','Lead'],['Customer','Customer']],item.kind||'Lead'))+
    pair(stageField(db,project,stage),field('Value (USD)','value',id?(item.value_cents/100).toFixed(2):'0','required min="0" max="100000000000" step="0.01"','number'))+
    field('Lead source','source',item.source,'maxlength="200" placeholder="e.g. Referral"')+field('Company','company',item.company,'maxlength="200"')+pair(field('Email','email',item.email,'maxlength="254"','email'),field('Phone','phone',item.phone,'maxlength="80"','tel'))+
    area('Notes','notes',item.notes,10000),id?'Save changes':'Create record');
  if(type==='move') return form('Move record','record.move',hiddenId(id)+hiddenProject(project)+'<p class="context-line">'+esc(item.name)+' · '+money(item.value_cents)+'</p>'+stageField(db,project,stage),'Save stage');
  if(type==='task') return form(id?'Edit follow-up':'New follow-up','task.save',hiddenId(id)+
    field('Task title','title',item.title,'required maxlength="200" autofocus placeholder="What needs to happen next?"')+
    projectField(db,project,!!id||!!recordId)+dropdown('Linked record','record_id',recordOptions(db,project,item.record_id||recordId),item.record_id||recordId||'')+
    field('Due date','due',item.due||localDate(),'required','date'),id?'Save changes':'Create follow-up');
  if(type==='rule') return form(id?'Edit stage rule':'New stage rule','rule.save',hiddenId(id)+
    field('Rule name','name',item.name,'required maxlength="200" autofocus placeholder="e.g. Qualified lead check-in"')+
    pair(projectField(db,project,!!id),stageField(db,project,stage))+
    field('Follow-up title','title',item.title,'required maxlength="200" placeholder="e.g. Schedule a review"')+
    pair(field('Due after (days)','days',item.days??1,'required min="0" max="365" step="1"','number'),dropdown('Rule status','enabled',[[1,'Enabled'],[0,'Disabled']],item.enabled??1)),
    id?'Save changes':'Create rule','Runs when a record enters the selected stage, including on creation.');
  if(type==='payment') return form('Record payment','payment.add',
    projectField(db,project,!!recordId)+dropdown('Customer','record_id',[['','Choose a customer'],...customerOptions(db,project)],recordId||'','required')+
    pair(field('Amount (USD)','amount','','required min="0.01" max="100000000000" step="0.01"','number'),
         field('Date received','received_on',localDate(),'required max="'+localDate()+'"','date'))+area('Note (optional)','note'),
    'Record payment','Enter the amount received from this customer.');
  if(type==='void') return form('Void payment','payment.void',hiddenId(id)+hiddenProject(project)+
    '<p>Void the '+money(item.amount_cents)+' payment from '+esc(byId(db.records,item.record_id)?.name)+
    '? The ledger keeps the entry and excludes it from receipt totals.</p>','Void payment');
  if(type==='stage') return form(id?'Edit pipeline stage':'New pipeline stage','stage.save',hiddenId(id)+projectField(db,project,true)+
    field('Stage name','name',item.name,'required maxlength="60" autofocus')+
    dropdown('Outcome','kind',[['open','Open'],['won','Won'],['closed','Closed']],item.kind||'open'),id?'Save stage':'Create stage','Outcome determines this project’s pipeline and won totals.');
  if(type==='note') return form('Add activity note','note.add',hiddenId(id)+hiddenProject(project)+area('Note','text','',4000).replace('<textarea','<textarea required autofocus'),'Add note',item.name);
}
export function stageManager(db,project=db.projects[0]?.id) {
  const stages=sortedStages(db).filter(s=>s.project_id===Number(project));
  const rows=stages.map((s,i)=>{
    const reorder=(direction,disabled)=>'<button type="button" class="order-btn" data-action="stage.order" data-id="'+s.id+'" data-direction="'+direction+'" aria-label="'+esc('Move '+s.name+' '+direction)+'" '+(disabled?'disabled':'')+'>'+icon('down',14)+'</button>';
    return '<div><span class="grow"><strong>'+esc(s.name)+'</strong><small class="capitalize">'+esc(s.kind)+'</small></span>'+reorder('up',i===0)+reorder('down',i===stages.length-1)+button('Edit','stage.edit','plain','edit','data-id="'+s.id+'"')+'</div>';
  }).join('');
  return modalHead('Pipeline stages')+'<div class="form-body stage-manager">'+dropdown('Project','stage_project',db.projects.map(p=>[p.id,p.name]),project)+rows+'</div><footer class="form-foot">'+button('Done','dialog.close','secondary')+button('New stage','stage.new','primary','plus')+'</footer>';
}
export function payload(formEl) {
  const data=Object.fromEntries(new FormData(formEl));
  for(const key of ['id','project_id','stage_id','days','enabled']) if(key in data) data[key]=Number(data[key]);
  if('record_id' in data) data.record_id=data.record_id?Number(data.record_id):null;
  if('amount' in data){data.amount_cents=Math.round(Number(data.amount)*100);delete data.amount;}
  if('value' in data) {data.value_cents=Math.round(Number(data.value)*100);delete data.value;}
  return data;
}
