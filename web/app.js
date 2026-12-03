import {icon,esc,byId,select,match} from './ui.js';
import {navigation,titles,getScope,overview,projects,records,recordDetail,pipeline,tasks,rules,activity,reports,payments} from './screens.js';
import {editor,stageManager,modalHead,recordOptions,stageOptions,customerOptions,payload} from './forms.js';

const shell=document.querySelector('#shell'), dialog=document.querySelector('#dialog'), toast=document.querySelector('#toast');
const views={overview,projects,records,pipeline,tasks,rules,activity,reports,payments};
const tables={record:'records',move:'records',note:'records',project:'projects',stage:'stages',task:'tasks',rule:'rules'};
let db, scopeId=Number(sessionStorage.getItem('ctm-project'))||0, filters={}, modal={}, timer, busy=false;
let previousFocus, mutationVersion=0, refreshTicket=0;
function route() {
  const [name,id]=location.hash.replace(/^#\/?/,'').split('/');
  return {page:Object.hasOwn(views,name)?name:'overview',id:id&&/^\d+$/.test(id)?Number(id):null};
}
function notify(message) {
  toast.textContent=message;toast.classList.add('show');clearTimeout(timer);
  timer=setTimeout(()=>toast.classList.remove('show'),3500);
}
async function workspace() {
  const res=await fetch('/api/workspace',{cache:'no-store'});
  if(!res.ok) throw new Error('Could not open the workspace.');
  return res.json();
}
function defaultScope() {
  const ctm=db.projects.find(p=>p.name==='CTM');
  const elsewhereOnly=ctm&&db.records.length&&!db.records.some(r=>r.project_id===ctm.id);
  return ctm&&!elsewhereOnly?ctm.id:0;
}
function workspaceLabel() {
  return ['127.0.0.1','localhost'].includes(location.hostname)
    ?'<strong>Local workspace</strong><small><i></i>On this device</small>'
    :'<strong>Demo workspace</strong><small>Invented sample data</small>';
}
function setScope(id) {
  scopeId=Number(id)||0;sessionStorage.setItem('ctm-project',String(scopeId));
}
function renderScreen() {
  const {page,id}=route(), s=getScope(db,scopeId);
  document.querySelector('#screen').innerHTML=page==='records'&&id?recordDetail(s,id):views[page](s,filters);
}
function render() {
  if(!db)return;
  const {page,id}=route();
  if(scopeId&&!byId(db.projects,scopeId))setScope(0);
  if(sessionStorage.getItem('ctm-project')===null)setScope(defaultScope());
  const detail=page==='records'&&id?byId(getScope(db,scopeId).records,id):null;
  document.title=(detail?.name||titles[page])+' · CTM';
  const nav=navigation.map(([group,items])=>'<div class="nav-group"><p>'+esc(group)+'</p>'+items.map(([key,label])=>'<a href="#/'+key+'" '+(key===page?'aria-current="page"':'')+'>'+icon(key,19)+'<span>'+esc(label)+'</span>'+(key===page?'<i class="active-dot"></i>':'')+'</a>').join('')+'</div>').join('');
  shell.innerHTML='<button class="mobile-mask" data-action="menu.close" aria-label="Close navigation"></button><aside id="sidebar"><a class="brand" href="#/overview" aria-label="CTM overview"><img src="/mark.svg" alt=""><span><b>CTM</b><small>GTM workspace</small></span></a><nav aria-label="Main navigation">'+nav+'</nav><div class="sidebar-foot"><span class="local-icon">'+icon('local',19)+'</span><div>'+workspaceLabel()+'</div></div></aside>'+
    '<div class="workspace"><header class="topbar"><div class="crumbs"><button class="icon-btn mobile-menu" data-action="menu.open" aria-label="Open navigation" aria-controls="sidebar">'+icon('menu')+'</button><span class="crumb-root">Workspace</span><span class="crumb-slash">/</span><strong>'+esc(titles[page])+'</strong></div><div class="top-actions"><button class="search-launch" data-action="search" aria-label="Search workspace">'+icon('search',16)+'<span>Search workspace</span><kbd>⌘ K</kbd></button><span class="top-divider"></span><div class="scope-picker">'+icon('projects',16)+select('project','Project scope',[[0,'All projects'],...db.projects.map(p=>[p.id,p.name])],scopeId)+'</div></div></header><main id="main" tabindex="-1"><div id="screen"></div></main></div>';
  renderScreen();
}
function show(html,context={}) {
  if(!dialog.open)previousFocus=document.activeElement;
  modal=context;dialog.setAttribute('aria-labelledby','modal-title');dialog.innerHTML=html;
  if(!dialog.open)dialog.showModal();
  const first=dialog.querySelector('[autofocus]')||dialog.querySelector('input:not([type=hidden]),textarea,select');
  first?.focus();
}
function closeDialog() {if(!busy&&dialog.open)dialog.close();}
dialog.addEventListener('cancel',e=>{if(busy)e.preventDefault();});
dialog.addEventListener('close',()=>{modal={};if(previousFocus?.isConnected)previousFocus.focus();});
function openEditor(type,ctx={}) {
  document.body.classList.remove('menu-open');
  if(['record','task','rule'].includes(type)&&!db.projects.length){
    openEditor('project',{next:{type,...ctx}});return;
  }
  const options={projectId:scopeId,...ctx};
  show(editor(type,db,options),{type,...options});
}
function showStages(projectId=scopeId||db.projects[0]?.id) {show(stageManager(db,projectId),{type:'stages',projectId});}
function searchResults(term) {
  const s=getScope(db,scopeId), groups=[
    ['Records',s.active,r=>[r.name,r.company,r.email,r.phone,r.source],r=>'<a href="#/records/'+r.id+'" data-dismiss="true">'],
    ['Projects',s.projects,p=>[p.name,p.description],p=>'<button data-action="project.open" data-id="'+p.id+'">'],
    ['Follow-ups',s.tasks,t=>[t.title,byId(db.records,t.record_id)?.name],t=>'<button data-action="task.edit" data-id="'+t.id+'">'],
    ['Automations',s.rules,r=>[r.name,r.title],r=>'<button data-action="rule.edit" data-id="'+r.id+'">']
  ];
  if(!term.trim())return '<p class="search-hint">Search records, projects, follow-ups, and rules in the selected workspace view.</p>';
  const sections=groups.map(([label,items,values,tag])=>{
    const found=items.filter(x=>match(term,...values(x))).slice(0,15);
    return found.length?'<section class="search-section"><h3>'+label+'</h3>'+found.map(x=>tag(x)+'<span>'+esc(x.name||x.title)+'</span>'+icon('chevron',14)+(label==='Records'?'</a>':'</button>')).join('')+'</section>':'';
  }).join('');
  return sections||'<p class="search-hint">No results for “'+esc(term)+'”. Try another name or title.</p>';
}
function showSearch() {
  show(modalHead('Search workspace')+'<div class="form-body"><label class="list-search">'+icon('search')+'<input id="global-search" type="search" autofocus placeholder="Search by name or title" aria-label="Search by name or title"></label><div id="search-results">'+searchResults('')+'</div></div>',{type:'search'});
}
async function mutate(action,data,token) {
  const response=await fetch('/api/commands',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,data,token})});
  const result=await response.json();
  if(!response.ok){
    if(response.status===409){db=await workspace();render();}
    throw new Error(result.error||'Could not save the change.');
  }
  mutationVersion++;
  db=await workspace();render();
  return result;
}
function modalError(message) {
  const target=dialog.querySelector('.form-error');
  if(target){target.hidden=false;target.textContent=message;}else notify(message);
}
dialog.addEventListener('submit',async event=>{
  event.preventDefault();
  if(busy)return;
  const form=event.target, data=payload(form), action=form.dataset.command;
  if(data.id&&modal.item)data.expected=modal.item;
  const signature=JSON.stringify(data);
  if(modal.last!==signature){modal.token=crypto.randomUUID();modal.last=signature;}
  const ctx={...modal};busy=true;
  const submit=form.querySelector('[type=submit]');submit.disabled=true;
  try {
    const result=await mutate(action,data,ctx.token);
    busy=false;
    if(ctx.next){setScope(result.id);render();openEditor(ctx.next.type,{...ctx.next,projectId:result.id});return;}
    if(ctx.type==='stage'){showStages(data.project_id);notify('Stage saved.');return;}
    closeDialog();
    if(ctx.type==='record'&&!data.id){
      if(scopeId)setScope(data.project_id);
      filters={};location.hash='/records';render();
    }
    if(ctx.type==='project'&&!data.id&&scopeId){setScope(result.id);render();}
    notify(({payment:'Payment recorded.',void:'Payment voided.',task:'Follow-up saved.',rule:'Stage rule saved.',record:'Record saved.',move:'Stage updated.',note:'Note added.',project:'Project saved.'})[ctx.type]||'Saved.');
  }catch(err){modalError(err.message);}
  finally{busy=false;submit.disabled=false;}
});
async function toggle(action,data,message) {
  if(busy)return;
  busy=true;
  try{await mutate(action,data,crypto.randomUUID());notify(message);}
  catch(err){notify(err.message);}
  finally{busy=false;}
}
document.addEventListener('click',event=>{
  const el=event.target.closest('[data-action]');
  if(!el){
    if(event.target.closest('[data-dismiss]'))closeDialog();
    if(event.target.closest('nav a,.brand'))document.body.classList.remove('menu-open');
    return;
  }
  if(busy)return;
  const action=el.dataset.action, id=Number(el.dataset.id);
  if(action==='dialog.close')return closeDialog();
  if(action==='menu.open')return document.body.classList.add('menu-open');
  if(action==='menu.close')return document.body.classList.remove('menu-open');
  if(action==='search')return showSearch();
  if(action==='stages.manage')return showStages();
  if(action==='stage.order'){
    const project=modal.projectId;
    toggle(action,{id,project_id:project,direction:el.dataset.direction},'Stage order saved.').then(()=>{if(dialog.open)showStages(project);});
    return;
  }
  if(action==='project.open'){
    closeDialog();setScope(id);filters={};location.hash='/overview';render();return;
  }
  if(action==='payment.void')return openEditor('void',{item:byId(db.payments,id)});
  if(action==='record.archive'){
    const rec=byId(db.records,id);
    return toggle(action,{id,project_id:rec.project_id,expected:rec,archived:rec.archived?0:1},rec.archived?'Record restored.':'Record archived.');
  }
  if(action==='task.toggle'){
    const task=byId(db.tasks,id);
    return toggle('task.status',{id,project_id:task.project_id,expected:task,done:task.done?0:1},task.done?'Follow-up reopened.':'Follow-up completed.');
  }
  if(action==='rule.toggle'){
    const rule=byId(db.rules,id);
    return toggle('rule.status',{id,project_id:rule.project_id,expected:rule,enabled:rule.enabled?0:1},rule.enabled?'Rule disabled.':'Rule enabled.');
  }
  const [type,mode]=action.split('.');
  if(mode==='move')return openEditor('move',{item:byId(db.records,id)});
  if(mode==='edit'||(type==='note'&&mode==='new'))return openEditor(type,{item:byId(db[tables[type]],id)});
  if(mode==='new'){
    const parent=byId(db.records,el.dataset.record);
    return openEditor(type,{projectId:parent?.project_id||byId(db.stages,el.dataset.stage)?.project_id||modal.projectId||scopeId,recordId:parent?.id,stageId:Number(el.dataset.stage)||null});
  }
});
document.addEventListener('change',event=>{
  const el=event.target;
  if(el.name==='stage_project')return showStages(Number(el.value));
  if(el.name==='project_id'){
    const stage=dialog.querySelector('[name=stage_id]'),record=dialog.querySelector('[name=record_id]');
    const replace=(select,choices)=>select.replaceChildren(...choices.map(([v,l])=>new Option(l,v)));
    if(stage)replace(stage,stageOptions(db,el.value));
    if(record)replace(record,modal.type==='payment'?[['','Choose a customer'],...customerOptions(db,el.value)]:recordOptions(db,el.value));
  }
  if(el.dataset.filter==='project'){
    setScope(el.value);filters={};
    if(route().id)location.hash='/records';
    render();return;
  }
  if(el.matches('select[data-filter]')){filters[el.dataset.filter]=el.value;renderScreen();}
});
document.addEventListener('input',event=>{
  const el=event.target;
  if(el.id==='global-search')document.querySelector('#search-results').innerHTML=searchResults(el.value);
  if(el.matches('input[data-filter]')){
    const position=el.selectionStart;
    filters[el.dataset.filter]=el.value;renderScreen();
    const fresh=document.querySelector('input[data-filter]');fresh.focus();fresh.setSelectionRange(position,position);
  }
});
document.addEventListener('keydown',e=>{
  if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'&&db&&!busy){
    e.preventDefault();if(!dialog.open||modal.type==='search')showSearch();
  }
  if(e.key==='Escape')document.body.classList.remove('menu-open');
});
window.addEventListener('hashchange',()=>{
  if(dialog.open&&!busy)closeDialog();
  document.body.classList.remove('menu-open');filters={};render();window.scrollTo(0,0);
});
async function refresh() {
  if(busy||dialog.open)return;
  const ticket=++refreshTicket, version=mutationVersion;
  try{
    const next=await workspace();
    if(ticket!==refreshTicket||busy||dialog.open||version!==mutationVersion)return;
    if(!db||JSON.stringify(db)!==JSON.stringify(next)){db=next;render();}
  }catch(err){
    if(!db)shell.innerHTML='<main class="startup"><h1>Workspace unavailable</h1><p>'+esc(err.message)+'</p><button class="btn secondary" id="retry">Retry</button></main>';
    document.querySelector('#retry')?.addEventListener('click',refresh,{once:true});
    if(db)notify('Could not refresh the workspace.');
  }
}
window.addEventListener('focus',refresh);
refresh();
