const root=document.querySelector('#root');
let me, role, stages, today, programmes, record, flash='', filters={}, lastReport='', lastAudit='';
const paths={
 book:'M12 6 2 3v15l10 3 10-3V3L12 6v15 M6 1l6 2 6-2',
 list:'M4 4h16v16H4zM4 9h16M9 9v11M9 14h11',
 chart:'M4 20V9m8 11V4m8 16v-7',
 history:'M3 11a9 9 0 1 1 2 7M3 4v7h6M12 7v5l4 2',
 settings:'M3 6h5m4 0h9M3 18h9m4 0h5M8 4h4v4H8zM12 16h4v4h-4z',
 out:'M10 4H4v16h6m-1-8h12m-5-5 5 5-5 5',
 plus:'M12 5v14M5 12h14', search:'M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0zm-2 5 6 6',
 users:'M14 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0zM2 20c0-8 16-8 16 0M17 5q6 3 0 6m2 4q3 1 3 5',
 check:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0zM8 12l3 3 5-6',
 alert:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0zM12 7v6m0 3v.2',
 award:'M19 9a7 7 0 1 1-14 0 7 7 0 1 1 14 0zM8 15l-1 7 5-3 5 3-1-7M9 9l2 2 4-4',
 arrow:'M9 6l6 6-6 6', save:'M12 3v12M7 10l5 5 5-5M4 15v5h16v-5', calendar:'M3 5h18v16H3zM3 10h18M8 3v4m8-4v4'
};
const icon=k=>`<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[k]}"/></svg>`;
const brand=`<div class="brand">${icon('book')}<b>AdmitDesk<small>Screening register</small></b></div>`;
const esc=x=>String(x??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;');
const avatar=(name,id)=>`<span class="avatar c${id%5}">${esc(name.split(/\s+/).slice(0,2).map(n=>n[0]).join('').toUpperCase())}</span>`;
const pill=s=>`<span class="pill ${s}">${s}</span>`;
const input=(key,label,value='',extra='required')=>`<label>${label}<input name="${key}" value="${esc(value)}" ${extra}></label>`;
const opts=(arr,v)=>arr.map(item=>{let [x,label]=Array.isArray(item)?item:[item,item];return `<option value="${esc(x)}" ${String(x)===String(v)?'selected':''}>${esc(label)}</option>`}).join('');
const select=(k,label,arr,v)=>`<label>${label}<select name="${k}">${opts(arr,v)}</select></label>`;
const btn=(text,light=false)=>`<button class="${light?'light':''}">${text}</button>`;
const link=(to,text,light=false)=>`<a class="btn ${light?'light':''}" href="#${to}">${text}</a>`;
const notice=(s,c='success')=>s?`<div class="notice ${c}">${esc(s)}</div>`:'';
const head=(h,sub,buttons='')=>`<div class="row head"><div><h1>${h}</h1><p class="sub">${sub}</p></div><div class="flex">${buttons}</div></div>`;
const card=(h,body)=>`<section class="card stack"><h2>${h}</h2>${body}</section>`;
const table=(titles,rows)=>`<div class="scroll"><table><thead><tr>${titles.map(t=>`<th>${t}</th>`).join('')}</tr></thead><tbody>${rows.join('')||`<tr><td colspan="${titles.length}">No matching records.</td></tr>`}</tbody></table></div>`;
const tr=(...vals)=>'<tr>'+vals.map(x=>`<td>${x}</td>`).join('')+'</tr>';
const dateText=d=>new Date(d+'T12:00:00').toLocaleDateString('en-GB',{day:'numeric',month:'long',year:'numeric'});
async function api(action,fields={}){
 let r;
 try{
 r=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...fields,action})});
 }catch{
  const local=['127.0.0.1','localhost'].includes(location.hostname);
  const help=local?'Check that Start-Windows.bat is running and keep its window open.':'Check your connection and reopen the project if necessary.';
  const saved=action==='register'?' In another tab, try signing in with your new username before submitting again.':'';
  throw Error('No response from the server. '+help+saved);
 }
 const data=await r.json();
 if(r.status===401){me=null;throw Error('Sign in to continue.')}
 if(!r.ok) throw Error(data.error);
 return data;
}
const credentials=`${input('login','Username','','required autocomplete="username" pattern="[a-zA-Z0-9_.\\-]{3,40}"')}${input('password','Password','','required type="password" minlength="8" autocomplete="current-password"')}`;
function auth(signup=false){
 root.innerHTML=`<div class="auth ${signup?'applying':''}"><div class="cover">${brand}<h1>Admission Stage-Wise Screening Register</h1><p>Track applications from registration to the final decision.</p>
 <svg class="campus" viewBox="0 0 380 205" fill="none" stroke="#71cbbd" stroke-width="1.7" stroke-linejoin="round">
 <circle cx="275" cy="72" r="59" fill="#21425a" stroke="none"/>
 <path d="M10 194h360M22 194v-79h101v79M257 194v-79h101v79M14 115v-9h109M257 106h109v9h-8M119 100h142v-9H119zM108 91l82-48 82 48zM139 84l51-30 51 30zM128 100v79h124v-79M120 179h140v7H120zM112 186h156v8H112zM190 43V9l30 8-30 9M171 179v-33a19 19 0 0 1 38 0v33m-19 0v-51"/>
 ${[40,69,98,270,299,328].map(x=>`<path d="M${x} 129h12v19h-12z m0 31h12v19h-12z"/>`).join('')}
 ${[136,151,221,236].map(x=>`<path d="M${x} 100h8v79h-8z"/>`).join('')}<path d="M30 61q8-4 14 4 6-8 14-4M70 39q6-3 11 4 5-7 11-4"/></svg></div>
 <div class="login stack">${flash}
 ${signup?`<h2>New application</h2>${registration()}<a href="#login">Back to sign in</a>`:
 `<h1>Sign in</h1><p class="sub">Use your staff or applicant account.</p><form data-act="login" class="stack">${credentials}${btn('Sign in')}</form>
 <p><a class="btn light" href="#apply">Apply as a new student</a></p>
 <div class="notice c0"><strong>Demo accounts</strong><p>Use <b>officer</b>, <b>clerk</b>, <b>applicant</b>, <b>admin</b> or <b>management</b> with password <b>Demo@123</b>.</p><p class="space">Use sample data only. Choose clerk to verify documents.</p></div>`}</div></div>`;
 flash='';
}
const courses=()=> (programmes||[{id:1,name:'BCA'},{id:2,name:'B.Sc. Computer Science'},{id:3,name:'B.Com.'}]).filter(p=>p.active!==0).map(p=>[p.id,p.name]);
const fileField=(key,title)=>`<label>${title}<input type="file" name="${key}" accept=".pdf,.jpg,.jpeg,.png"></label>`;
const fileHint='<p class="sub">PDF, JPG or PNG up to 2 MB each. <a href="/sample.pdf" download>Get a sample PDF</a></p>';
const percentField=(name,label,value,required=false)=>input(name,label,value,`type="text" inputmode="decimal" pattern="[0-9]{1,3}([.][0-9]{1,2})?" placeholder="e.g. 75.50" ${required?'required':''}`);
const scores=a=>`<div class="grid">${percentField('pcm','PCM percentage',a.pcm,true)}${percentField('entrance','Entrance score (%)',a.entrance)}</div>`;
function registration(a={}){
 const fields=`<div class="grid">
  ${input('name','Full name',a.name,'required maxlength="80"')}
  ${input('phone','Phone',a.phone,'required pattern="[0-9]{10}" placeholder="10 digits"')}
  ${select('programme','Course',courses(),a.programme)}
  ${select('quota','Quota',['Govt','COMEDK','Management'],a.quota)}
  ${input('email','Email (optional)',a.email,'type="email"')}
  ${input('alternate','Alternate phone (optional)',a.alternate,'pattern="[0-9]{10}"')}
 </div>`;
 if(a.id)return `<form data-act="profile" class="stack">${fields}${btn('Save changes')}</form>`;
 return `<form data-act="register" class="stack">
  <h3>1. Your details</h3>${fields}
  <h3>2. Marks</h3><p class="sub">Enter your combined Physics, Chemistry and Maths percentage from 0 to 100. Only COMEDK needs an entrance score before eligibility.</p>
  ${scores(a)}
  <h3>3. Documents</h3><p class="sub">Attach both now or add them later from My application.</p>
  <div class="grid">${fileField('marksheet','Marksheet')}${fileField('identity','ID proof')}</div>${fileHint}
  <h3>4. Create a student login</h3><p class="sub">Choose a username of at least 3 letters or numbers and a password of at least 8 characters.</p>
  <div class="grid">${credentials}</div>
  ${btn('Submit application')}
 </form>`;
}
function shell(page,title,body){
 const nav=role==='Applicant'?[['detail','list','My application']]:[['register','list','Applicants'],['reports','chart','Reports']];
 if(role==='Administrator')nav.push(['rules','settings','Rule register'],['staff','users','Staff accounts'],['backups','save','Backups']);
 root.innerHTML=`<aside>${brand}<div class="label">Workspace</div><nav>${nav.map(([id,i,text])=>`<a href="#${id}" class="${page===id?'on':''}">${icon(i)}${text}</a>`).join('')}</nav>
 <footer><div class="who">${avatar(me.name,me.id)}<div>${esc(me.name)}<small>${role}</small></div></div><button id="logout" aria-label="Sign out">${icon('out')}Sign out</button></footer></aside>
 <main><div class="bar"><div class="flex">Admissions ${icon('arrow')} <b>${title}</b></div><div class="flex">${icon('calendar')} ${dateText(today)}</div></div><div class="wrap">${flash?`<div class="head">${flash}</div>`:''}${body}</div></main>`;
 flash='';
}
async function register(){
 const {items,total}=await api('list',filters);
 const page=filters.page||0;
 shell('register','Applicants',head('Applicants',({Clerk:'Open a record marked Review files. Check both documents and save their status.',Officer:'Open an application to check the rules and move it to the next stage.',Management:'Open Reports for admission totals and quota details.',Administrator:'Use Rule register for cut-offs or Staff accounts to manage access.'})[role],role==='Clerk'?link('new',icon('plus')+'New applicant'):'')
 +`<section class="card table">
 <form class="filters" data-act="filter"><div class="search">${icon('search')}<input name="q" aria-label="Search" placeholder="Search by ID, name or phone" value="${esc(filters.q)}"></div>
 <select aria-label="Stage" name="stage">${opts([['','All stages'],...stages.map((s,i)=>[i+1,s])],filters.stage)}</select>
 <select aria-label="Status" name="status">${opts([['','All statuses'],'Ready','Blocked','Approved','Rejected'],filters.status)}</select>${btn('Search',true)}${filters.q||filters.stage||filters.status?link('clear','Clear',true):''}</form>
 ${table(['Applicant','Programme','Current stage','Status'],items.map(a=>`<tr data-url="app/${a.id}"><td><div class="flex">${avatar(a.name,a.id)}<div><a href="#app/${a.id}">${esc(a.name)}</a><small>A${a.id}<span class="mobile-stage"> · ${stages[a.stage-1]}</span></small></div></div></td><td>${esc(a.course)}</td><td>${stages[a.stage-1]}</td><td>${a.review?'<span class="pill Pending">Review files</span>':pill(a.status)}</td></tr>`))}
 <div class="bottom row">${total?20*page+1:0}–${20*page+items.length} of ${total} applications<div class="flex">${linkExport()}${page?'<button id="prev" class="light">Previous</button>':''}${20*(page+1)<total?'<button id="next" class="light">Next</button>':''}</div></div></section>`);
}
function linkExport(all=false){return `<a class="btn light" href="/export?${esc(new URLSearchParams(all?{}:filters))}">${icon('save')}Export CSV</a>`}
const reasons=(r,w)=>[[r,'error','What needs attention'],[w,'warn','Advisories']].map(([items,c,h])=>items.length?`<div class="notice ${c}"><b>${h} (${items.length})</b><ul>${items.map(x=>`<li>${esc(x)}</li>`).join('')}</ul></div>`:'').join('');
function logs(rows){
 return rows.map(l=>`<div class="line stack"><div class="row"><div class="flex">${pill(l.result)}<b>A${l.application} · ${stages[l.from_stage-1]} ${l.from_stage!==l.to_stage?' → '+stages[l.to_stage-1]:''}</b></div><small>${l.time}</small></div>
 <p>${esc(l.rationale)||'No remarks'}</p><small>${esc(l.reviewer)} (#${l.actor}) · Rule versions ${esc(l.versions)}</small>
 ${reasons(JSON.parse(l.reasons),JSON.parse(l.warnings))}</div>`).join('')||'<p>No decisions recorded.</p>';
}
// Only officers can advance a record. Written reasons belong to the final stage.
function officerAction(stage,blocked){
 if(role!=='Officer')return '';
 if(stage===4){
  return `<form data-act="decide" class="stack">
   <label>Reason for approval or rejection<textarea name="rationale" required></textarea></label>
   <div class="flex">${blocked?'':'<button value="Approved">Approve</button>'}<button class="danger" value="Rejected">Reject</button></div>
  </form>`;
 }
 const label=blocked?'Check and continue':'Continue to '+stages[stage];
 return `<form data-act="decide"><button value="Advanced">${label}</button></form>`;
}

const fold=(label,body)=>`<details class="fold"><summary>${label}</summary><div class="space stack">${body}</div></details>`;

function screeningPanel(a,c,history){
 const heading=`<div class="row"><h2>${a.final==='Pending'?stages[a.stage-1]:'Final outcome'}</h2>${pill(a.stage===1&&role!=='Officer'?'Pending':c.status)}</div>`;
 if(a.final!=='Pending'){
  return `<section class="card stack">${heading}<p>${esc(history[0]?.rationale)}</p><small>This application is closed. Sign out and select Apply as a new student to start a new example.</small></section>`;
 }
 const blocked=c.reasons.length>0;
 const pending=a.stage===1&&['Clerk','Applicant'].includes(role)&&!blocked;
 const guidance=pending?'<p>Registration saved. The clerk can check your files now. The officer moves the application to the next stage.</p>':blocked?reasons(c.reasons,[]):`<p>${role==='Officer'?'All required checks passed.':'All required checks passed. Waiting for the admission officer.'}</p>`;
 const notes=c.warnings.length?fold('Optional checks ('+c.warnings.length+')',reasons([],c.warnings)):'';
 return `<section class="card stack">${heading}${guidance}${notes}${officerAction(a.stage,blocked)}</section>`;
}

async function detail(id){
 const {a,docs,check:c,logs:history}=await api('detail',{id});
 record={id:a.id,revision:a.revision,stage:a.stage};
 const editable=a.final==='Pending', canUpload=['Applicant','Clerk'].includes(role)&&a.stage<=2;
 const profile=`<div class="grid">${[['Phone',a.phone],['Alternate',a.alternate],['Email',a.email],['Fee status',a.fee]].map(([k,x])=>`<div><small>${k}</small>${esc(x)||'—'}</div>`).join('')}</div>`;
 const reviewing=role==='Clerk'&&a.stage<=2;
 const docHTML=[1,2].map(k=>{
  const d=docs[k]||{status:'Missing'}, name=k===1?'Marksheet':'ID proof';
  const download=d.present&&['Clerk','Officer','Applicant'].includes(role)?`<a href="/document?id=${a.id}&kind=${k}">Download ${name.toLowerCase()}</a>`:'';
  const upload=canUpload&&!(role==='Applicant'&&d.status==='Verified')?
   `<form data-kind="${k}" data-act="upload" class="stack"><input type="file" aria-label="Upload ${name}" name="file" accept=".pdf,.jpg,.jpeg,.png" required>${btn(d.present?'Replace file':'Upload file',true)}</form>`:'';
  const status=d.present?['Verified','Rejected','Missing']:['Missing'];
  const controls=reviewing?`<div class="grid">
   <label>${name} status<select form="review" name="status${k}">${opts([['',d.reviewer?'Keep '+d.status.toLowerCase():'Choose status'],...status],'')}</select></label>
   <label>Note (optional)<input form="review" name="note${k}" placeholder="e.g. Please upload a clear copy"></label>
   </div>`:'';
  return `<div class="line stack"><div class="row"><strong>${name}</strong>${pill(d.status)}</div>
   ${d.reviewer?`<small>${esc(d.clerk)} · ${d.reviewed_at} ${esc(d.note)}</small>`:''}
   ${download}${controls}
   ${d.present&&upload?fold('Replace '+name.toLowerCase(),upload):upload}</div>`;
 }).join('');
 const review=reviewing?`<form id="review" data-act="review" class="stack">${btn('Save verification')}</form>`:'';
 const canEnter=canUpload&&docs[1]?.status!=='Verified';
 const summary=`<p>PCM <b>${a.pcm?a.pcm+'%':'Not entered'}</b> · Entrance <b>${a.entrance?a.entrance+'%':'Not entered'}</b></p>`;
 const submitted=summary+(canEnter?fold(a.pcm?'Edit marks':'Enter marks',`<form data-act="scores" class="stack">${scores(a)}${btn('Save marks')}</form>`):'');
 const marks=a.stage<3?'':card('Academic scores',`<p class="sub">PCM cut-off ${c.limits.cutoff==null?'unavailable':(c.limits.cutoff/100).toFixed(2)+'%'} ${c.limits.minimum!=null&&c.limits.maximum!=null&&c.limits.precision!=null?` · ${c.limits.minimum/100}–${c.limits.maximum/100}% · Up to ${c.limits.precision} decimal places`:''}</p>`+
 (a.stage===3&&['Clerk','Officer'].includes(role)?`<form data-act="marks" class="stack"><div class="grid">${input('pcm','PCM (%)',a.pcm,'inputmode="decimal" required pattern="[0-9]{1,3}([.][0-9]{1,2})?"')}${input('entrance',a.quota==='COMEDK'?'Entrance (%)':'Entrance (%) · Optional',a.entrance,'inputmode="decimal" pattern="[0-9]{1,3}([.][0-9]{1,2})?"')}</div>${select('fee','Fee status',['Pending','Paid','Loan review'],a.fee)}${btn('Save scores')}</form>`:`<p>PCM ${a.pcm?a.pcm+'%':'—'} · Entrance ${a.entrance?a.entrance+'%':'—'}</p>`));
 const contact=canUpload&&a.stage===1?fold('Edit contact and course details',registration(a)):fold('Contact and fee details',profile);
 const files=(reviewing?'<p>Check the files against the marks above. Choose a status for each. If a file is missing, upload it first or mark it Missing.</p>':'')+(canUpload?fileHint:'')+docHTML+review;
 const checklist=a.stage<=2?card(reviewing?'Verify documents':'Documents',files):fold('Documents',files);
 const steps=`<div class="steps">${stages.map((s,i)=>`<div class="step ${i+1===a.stage?'current':i<a.stage?'done':''}">${i+1}. ${s}</div>`).join('')}</div>`;
 const title=head(esc(a.name),`A${a.id} · ${esc(a.course)} · ${a.quota}`,role==='Applicant'?'':link('register','← Applicants',true));
 const panel=screeningPanel(a,c,history);
 const early=a.stage<=2?card('Submitted marks',submitted):'';
 const task=a.stage===3&&['Clerk','Officer'].includes(role)?marks+panel:panel+marks;
 shell(role==='Applicant'?'detail':'register','Application A'+a.id,
  `<div class="record">${title}${steps}${reviewing?early+checklist+task:task+early+checklist}${contact}</div>`);
}
async function reporting(audit){
 const day=audit?lastAudit:(lastReport||today),page=audit?'audit':'reports';
 const data=await api(page,{day});
 const filter=`<form class="flex" data-act="${page}">${input('day','Review date',day,'type="date" '+(audit?'':'required'))}${btn('Show',true)}</form>`;
 let body=head(audit?'Audit history':'Admission reports',audit?'Clear the date to see all activity.':'Applications by stage and quota.',(audit?link('reports','← Reports',true):linkExport(true))+'<button id="print">Print</button>');
 if(audit){
 body+=card('Screening records',filter+logs(data.logs))+card('Activity',data.events.map(e=>`<div class="line">${esc(e.detail)}<small>${e.application?'A'+e.application+' · ':''}${esc(e.name)} (#${e.actor}) · ${e.time}</small></div>`).join('')||'<p>No activity.</p>');
 }else{
 const summary=(key,vals)=>table([key,'Total','Pending','Approved','Rejected'],vals.map(([v,label])=>{
 const count=s=>data.groups.filter(g=>g[key]===v&&(!s||g.final===s)).reduce((n,g)=>n+g.n,0);
 return tr(label,count(),count('Pending'),count('Approved'),count('Rejected'));
 }));
 body+=card('Stage summary',summary('stage',stages.map((s,i)=>[i+1,s])))+card('Quota summary',summary('quota',['Govt','COMEDK','Management'].map(v=>[v,v])))+card('Daily screening',filter+`<p>${data.daily.length} reviews on ${dateText(day)}</p>`+link('audit','Audit history',true));
 }
 shell('reports',audit?'Audit history':'Reports',body);
}
const labels={cutoff:'PCM cut-off (%)',minimum:'Minimum score (%)',maximum:'Maximum score (%)',precision:'Decimal places',required:'Required documents',freshness:'Verification age (days)'};
async function administration(page){
 const data=await api('admin');
 const title={rules:'Rule register',staff:'Staff accounts',backups:'Backups'}[page];
 let html=head(title,{rules:'Choose a course, set the new rule and select when it applies.',staff:'Create a staff login or change access for an existing account.',backups:'Save a copy before changing rules or testing the demo.'}[page]);
 if(page==='rules'){
 const val=r=>['cutoff','minimum','maximum'].includes(r.key)?(r.value/100).toFixed(2)+'%':r.key==='required'?['','Marksheet','ID proof','Both'][r.value]:r.value;
 html+=card('Add a rule version',`<p class="sub">Enter 45 for a 45% cut-off. Use whole numbers for days and decimal places.</p><form data-act="rule" class="stack"><div class="grid">${select('programme','Programme',courses())}${select('key','Rule',Object.entries(labels))}<div id="ruleValue">${input('value','Value')}</div>${select('replace','Earlier version',[['no','Preserve existing dates'],['yes','End previous version the day before']])}${input('start','Valid from',today,'required type="date" min="'+today+'"')}${input('end','Valid through','','required type="date"')}</div>${btn('Save version')}</form>`);
 html+=card('Rule versions',table(['ID','Programme','Rule','Value','Valid from','Through'],data.rules.map(r=>tr('#'+r.id,esc(programmes.find(p=>p.id===r.programme).name),r.rule_id+' · '+labels[r.key],val(r),r.valid_from,r.valid_to))));
 }else if(page==='staff'){
 const roles=['Officer','Clerk','Management','Administrator'];
 html+=card('Create staff account',`<form data-act="newStaff" class="stack"><div class="grid">${input('name','Name')}${select('role','Role',roles)}${credentials}</div>${btn('Create account')}</form>`);
 html+=card('Access settings',data.staff.map(u=>`<div class="line"><b>${esc(u.name)} · ${esc(u.login)}</b>${u.id===me.id?' (you)':`<form class="flex space" data-act="role" data-uid="${u.id}">${select('role','Role',roles,u.role)}${select('active','Access',[[1,'Enabled'],[0,'Disabled']],u.active)}${btn('Update',true)}</form>`}</div>`).join(''));
 }else{
 html+=card('Database snapshots',`<p>Each local backup includes user accounts, documents, rules and history. Files are stored in data/backups.</p><form data-act="backup">${btn('Create backup')}</form>`+data.backups.map(f=>`<form class="line row" data-act="restore"><input type="hidden" name="file" value="${esc(f)}">${esc(f)}${btn('Restore',true)}</form>`).join(''));
 }
 shell(page,title,html);
}
function go(hash){if(location.hash==='#'+hash)render();else location.hash=hash}
async function render(){
 try{
 const [page,id]=location.hash.slice(1).split('/');
 if(!me)return auth(page==='apply');
 if(role==='Applicant')await detail(me.own);
 else if(page==='app')await detail(id);
 else if(page==='new'&&role==='Clerk')shell('register','New application',head('New applicant','Set a login for the applicant.',link('register','Cancel',true))+card('Registration',registration()));
 else if(['reports','audit'].includes(page))await reporting(page==='audit');
 else if(['staff','rules','backups'].includes(page)&&role==='Administrator')await administration(page);
 else if(page==='clear'){filters={};go('register')}
 else await register();
 window.scrollTo(0,0);
 }catch(e){if(!me)auth();else shell('register','Error',notice(e.message,'error')+link('register','Back',true))}
}
async function start(){
 try{const s=await api('me');me={...s.user,own:s.own};({role}=me);({stages,today,programmes}=s)}catch{me=null}
 await render();
}
root.addEventListener('change',e=>{
 if(e.target.name==='key'){
  document.querySelector('#ruleValue').innerHTML=e.target.value==='required'
   ?select('value','Required files',[[3,'Both documents'],[1,'Marksheet only'],[2,'ID proof only']])
   :input('value','Value');
 }
});
root.addEventListener('click',async e=>{
 const b=e.target.closest('button'),row=e.target.closest('[data-url]');
 if(row)go(row.dataset.url);
 if(b?.id==='logout'){await api('logout');me=null;filters={};go('login')}
 if(b?.id==='print')window.print();
 if(['next','prev'].includes(b?.id)){filters.page=(filters.page||0)+(b.id==='next'?1:-1);render()}
});
root.addEventListener('submit',async e=>{
 e.preventDefault();
 const f=e.target,b=e.submitter,act=f.dataset.act,d=Object.fromEntries(new FormData(f));
 f.querySelector('.error')?.remove();
 if(act==='filter'){filters=d;return render()}
 if(act==='audit'||act==='reports'){if(act==='audit')lastAudit=d.day;else lastReport=d.day;return render()}
 if(act==='review'&&[1,2].some(k=>d['status'+k]==='Missing'&&document.querySelector('a[href="/document?id='+record.id+'&kind='+k+'"]'))&&!confirm('Remove the file marked Missing?'))return;
 if(act==='restore'&&!confirm('Replace the current database with this snapshot and sign everyone out? A safety backup will be created.'))return;
 if(act==='decide'&&b.value!=='Advanced'&&!confirm('Record this final decision?'))return;
 try{
 b.disabled=true;
 if(act==='login'){await api(act,d);history.replaceState(null,'','#register');return start()}
 for(const key of ['file','marksheet','identity']){
  const file=d[key];
  if(!(file instanceof File))continue;
  if(!file.name){delete d[key];continue}
  if(file.size>2097152||!file.size)throw Error('Choose a non-empty file up to 2 MB.');
  d[key]=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(',')[1]);reader.onerror=()=>reject(Error('Cannot read file.'));reader.readAsDataURL(file)});
 }
 if(['upload','review','profile','scores','marks','decide'].includes(act))Object.assign(d,record);
 if(f.dataset.kind)d.kind=f.dataset.kind;
 if(f.dataset.uid)d.uid=f.dataset.uid;
 if(act==='decide'){d.result=b.value;d.target=record.stage+1;d.rationale??=''}
 const res=await api(act,d);
 if(res.logout){me=null;flash=notice('Snapshot restored. Sign in again.');return go('login')}
 if(act==='register'){
  flash=notice('Application A'+res.id+' registered.');
  if(me)return go('app/'+res.id);
  flash=notice('Application A'+res.id+' registered. If asked, sign in with your new username.');
  history.replaceState(null,'','#detail');
  return start();
 }
 flash=res.decision?notice(res.decision==='Blocked'?'Still blocked. Complete the checks below.':res.decision==='Advanced'?'Moved to '+stages[record.stage]+'.':'Application '+res.decision.toLowerCase()+'.',res.decision==='Blocked'?'error':'success'):notice(act==='review'?'Verification saved.':'Saved successfully.');
 await render();
 }catch(err){if(!me&&act!=='login'&&act!=='register')auth();else f.insertAdjacentHTML('beforeend',notice(err.message,'error'))}
 finally{b.disabled=false}
});
window.addEventListener('hashchange',render);
start();
