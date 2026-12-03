const paths = {
  overview:'<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
  projects:'<path d="M3 7V5a1 1 0 0 1 1-1h5l2 3h9a1 1 0 0 1 1 1v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z"/>',
  records:'<circle cx="9" cy="8" r="3.3"/><path d="M2.5 20v-2c0-3 3-5 6.5-5s6.5 2 6.5 5v2M16 5a3.5 3.5 0 0 1 0 6m2 3c2 .5 3.5 2 3.5 4v2"/>',
  pipeline:'<rect x="3" y="4" width="5" height="15" rx="1"/><rect x="10" y="4" width="5" height="10" rx="1"/><rect x="17" y="4" width="4" height="6" rx="1"/>',
  tasks:'<rect x="3" y="4" width="18" height="17" rx="3"/><path d="m7 12 3 3 7-7"/>',
  activity:'<path d="M2 12h5l3-8 4 16 3-8h5"/>',
  rules:'<path d="m13 2-9 12h7l-1 8 10-13h-8Z"/>',
  payments:'<rect x="2" y="5" width="20" height="14" rx="2"/><path d="M3 10h18M6 15h3"/>',
  reports:'<path d="M4 3v17h17M8 16v-4m5 4V7m5 9v-7"/>',
  search:'<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/>',
  plus:'<path d="M12 5v14M5 12h14"/>', arrow:'<path d="M4 12h15m-6-6 6 6-6 6"/>',
  chevron:'<path d="m9 6 6 6-6 6"/>', down:'<path d="m6 9 6 6 6-6"/>',
  calendar:'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 10h18"/>',
  layers:'<path d="m12 3 10 5-10 5L2 8Zm-9 10 9 5 9-5m-18 5 9 5 9-5"/>',
  menu:'<path d="M3 6h18M3 12h18M3 18h18"/>', close:'<path d="m5 5 14 14m0-14L5 19"/>',
  edit:'<path d="m4 16 11-11 4 4L8 20l-5 1Zm10-10 4 4"/>',
  check:'<path d="m4 12 5 5L20 6"/>', local:'<rect x="2" y="4" width="20" height="14" rx="2"/><path d="M8 21h8m-4-3v3"/>',
  arrowUp:'<path d="M6 18 18 6M7 6h11v11"/>',
  clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v6l4 2"/>',
  filter:'<path d="M3 6h18M6 12h12m-9 6h6"/>',
  settings:'<path d="M3 7h7m4 0h7M3 17h12m4 0h2"/><circle cx="12" cy="7" r="2"/><circle cx="17" cy="17" r="2"/>',
  note:'<path d="M4 3h11l5 5v13H4Zm11 0v6h5M8 13h8m-8 4h6"/>',
  inbox:'<path d="M3 14 7 4h10l4 10v6H3Zm0 0h5l2 3h4l2-3h5"/>',
  history:'<path d="M3 10a9 9 0 1 1 1 7M3 4v6h6m3-3v6l4 2"/>'
};
export function icon(name, size=18) {
  return '<svg aria-hidden="true" focusable="false" width="'+size+'" height="'+size+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">'+(paths[name] || paths.note)+'</svg>';
}
export const esc = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
export const byId = (list,id) => list.find(item => item.id === Number(id));
export const count = (n,word) => n+' '+word+(n===1?'':'s');
export const money = cents => new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',minimumFractionDigits:cents%100?2:0,maximumFractionDigits:2}).format(cents/100);
export function localDate(date=new Date()) {
  return [date.getFullYear(),String(date.getMonth()+1).padStart(2,'0'),String(date.getDate()).padStart(2,'0')].join('-');
}
export const dateLabel = iso => new Date(iso.length===10?iso+'T12:00:00':iso).toLocaleDateString('en-US',{month:'short',day:'numeric',year:'numeric'});
export const timeLabel = iso => new Date(iso).toLocaleTimeString('en-US',{hour:'numeric',minute:'2-digit'});
export const match = (term,...values) => values.some(x=>String(x??'').toLocaleLowerCase().includes(term.trim().toLocaleLowerCase()));
export function button(label,action,tone='secondary',glyph='',attrs='') {
  return '<button type="button" class="btn '+tone+'" data-action="'+action+'" '+attrs+'>'+(glyph?icon(glyph,16):'')+esc(label)+'</button>';
}
export const link = (label,route) => '<a class="text-link" href="#/'+route+'">'+esc(label)+icon('arrow',15)+'</a>';
export const chip = (label,color='iris') => '<span class="chip '+color+'"><i></i>'+esc(label)+'</span>';
export function empty(title,body,action='',glyph='inbox') {
  return '<div class="empty"><span class="empty-icon">'+icon(glyph,24)+'</span><strong>'+esc(title)+'</strong><p>'+esc(body)+'</p>'+action+'</div>';
}
export const colors=['iris','blue','amber','teal','rose','slate'];
export const stageColor = (st,index) => st.kind==='won'?'teal':st.kind==='closed'?'slate':colors[index%3];
export const sortedStages = db => [...db.stages].sort((a,b)=>a.position-b.position);
export const initials = name => name.trim().split(/\s+/).slice(0,2).map(x=>Array.from(x)[0]).join('').toUpperCase();
export const avatar = (name,color='iris') => '<span class="avatar '+color+'">'+esc(initials(name))+'</span>';
export function select(name,label,options,selected) {
  return '<label class="select-filter"><span class="sr">'+esc(label)+'</span><select data-filter="'+name+'" aria-label="'+esc(label)+'">'+options.map(([v,l])=>'<option value="'+esc(v)+'" '+(String(v)===String(selected)?'selected':'')+'>'+esc(l)+'</option>').join('')+'</select>'+icon('down',13)+'</label>';
}
