'use strict';
/* AI Studio Public Arayüzü — dinamik LLM Bağla kurulum ekranı, hazır promptlar ve yerel proje yönetimi. */
const $=id=>document.getElementById(id);
const AGENTS=['Codex','Claude','Gemini'];
// Test ortamı: yayına hazır olmayan özellikler yalnızca burada açılır
const TEST=document.body.classList.contains('test');
const MODES=[
 ['Görev','Seçtiğin ajan işi yapar. Birden çok seçersen her biri ayrı çözüm hazırlar'],
 ['Grup sohbeti','Sırayla konuşurlar, sonraki öncekileri okur'],
 ['Tartışma','İki tur: öneri, sonra eleştiri ve oylama'],
 ['Autopilot','Ekip işi bölüşür: plan, yazma, inceleme, düzeltme'],
 ['Hedef','Ekip hedefi görevlere böler, sen planı onaylarsın, işler sırayla yürür']
];
const CLOSED=['Bitti','İptal','Kesildi'];
const ICON={
 globe:'M12 3.5a8.5 8.5 0 1 0 0 17 8.5 8.5 0 0 0 0-17M3.5 12h17M12 3.5c2.6 2.4 3.8 5.2 3.8 8.5s-1.2 6.1-3.8 8.5c-2.6-2.4-3.8-5.2-3.8-8.5S9.4 5.9 12 3.5',
 team:'M16 20v-1.5a3.5 3.5 0 0 0-3.5-3.5h-5A3.5 3.5 0 0 0 4 18.5V20M10 11.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7M20 20v-1.5a3.5 3.5 0 0 0-2.6-3.4M15.5 4.7a3.5 3.5 0 0 1 0 6.6',
 chat:'M4 5h16v11H9l-5 4z',
 board:'M4 4h5v16H4zM15 4h5v10h-5z',
 check:'M5 12.5l4.5 4.5L19 7.5',
 plus:'M12 5v14M5 12h14',
 mic:'M12 4a3 3 0 0 1 3 3v4a3 3 0 0 1-6 0V7a3 3 0 0 1 3-3zM6 11a6 6 0 0 0 12 0M12 17v3',
 up:'M12 19V5M6 11l6-6 6 6',
 file:'M6 3h8l4 4v14H6zM14 3v4h4',
 play:'M8 5l11 7-11 7z',
 x:'M7 7l10 10M17 7L7 17',
 down:'M7 10l5 5 5-5',
 menu:'M4 7h16M4 12h16M4 17h16',side:'M4 5h16v14H4zM9.5 5v14',pane:'M4 5h16v14H4zM14.5 5v14',
 stop:'M7 7h10v10H7z',
 pause:'M9 6v12M15 6v12',
 lock:'M6 11h12v9H6zM9 11V8a3 3 0 0 1 6 0v3',
 log:'M5 6h14M5 12h14M5 18h9',
 phone:'M8 3h8a1 1 0 0 1 1 1v16a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1zM11 18h2',
 save:'M12 4v11M7 11l5 5 5-5M5 20h14',
 note:'M5 4h14v11l-5 5H5zM14 20v-5h5',
 term:'M4 5h16v14H4zM8 10l3 2.5L8 15M13 15h3',
 code:'M8 7l-5 5 5 5M16 7l5 5-5 5M13.5 5l-3 14',
 more:'M6 12h.01M12 12h.01M18 12h.01',
 alert:'M12 5v9M12 18.5h.01',
 dash:'M7 12h10',
 gift:'M12 4v10M8 10.5l4 4 4-4M5 16v4h14v-4',
 history:'M4 12a8 8 0 1 0 2.5-5.8M4 4v4h4M12 8v4l3 2',
 help:'M9 9.5a3 3 0 1 1 4 2.8c-.7.3-1 .8-1 1.7M12 17.5h.01',
 tune:'M4 7h9M17 7h3M4 17h3M11 17h9M15 9a2 2 0 1 0 0-4 2 2 0 0 0 0 4M9 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4',
 plug:'M9 3v4M15 3v4M7 7h10v4a5 5 0 0 1-5 5 5 5 0 0 1-5-5V7zM12 16v5'
};

function h(tag,props,...kids){
 const n=document.createElement(tag);
 for(const [k,v] of Object.entries(props||{})){
  if(v===undefined||v===null||v===false)continue;
  if(k==='class')n.className=v;else if(k==='text')n.textContent=v;
  else if(k==='c')n.style.setProperty('--c',`var(--${v})`);
  else if(k.startsWith('on'))n.addEventListener(k.slice(2),v);
  else if(k==='value')n.value=v;else n.setAttribute(k,v===true?'':v);
 }
 n.append(...kids.flat().filter(x=>x!==null&&x!==undefined&&x!==false));return n}
function ic(name,size=18){const s=document.createElementNS('http://www.w3.org/2000/svg','svg');for(const [k,v] of Object.entries({width:size,height:size,viewBox:'0 0 24 24',fill:'none',stroke:'currentColor','stroke-width':1.8,'stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true'}))s.setAttribute(k,v);const p=document.createElementNS('http://www.w3.org/2000/svg','path');p.setAttribute('d',ICON[name]);s.append(p);return s}
const dot=(n,on)=>h('span',{class:'dot'+(on?' on':''),c:n});
const button=(text,fn,cls='quiet',more={})=>h('button',{type:'button',class:cls,onclick:fn,...more},text);
const put=(id,...kids)=>$(id).replaceChildren(...kids.flat().filter(Boolean));
const clip=(s,n)=>{s=(s||'').replace(/\s+/g,' ').trim();return s.length>n?s.slice(0,n-1).trimEnd()+'…':s};
const low=s=>(s||'').toLocaleLowerCase('tr');
const day=t=>{const d=new Date(t),now=new Date(),key=x=>x.toDateString();const y=new Date(now);y.setDate(now.getDate()-1);const tm=new Date(now);tm.setDate(now.getDate()+1);
 return key(d)===key(now)?'bugün':key(d)===key(y)?'dün':key(d)===key(tm)?'yarın':d.toLocaleDateString('tr-TR',{day:'numeric',month:'short'})};
const clock=t=>new Date(t).toLocaleTimeString('tr-TR',{hour:'2-digit',minute:'2-digit'});
const stamp=t=>day(t)+' '+clock(t);
const keep=(()=>{let all={};try{all=JSON.parse(localStorage.getItem('studio-public-v1'))||{}}catch{}
 return{get:(k,d)=>all[k]??d,set(k,v){all[k]=v;try{localStorage.setItem('studio-public-v1',JSON.stringify(all))}catch{}}}})();

let data=null,boot='',version=0,offline=false,newVersion=false,promptsCache={};
let jobs=new Map(),fresh={},freshKey='';
const modelLists={},projDraft={name:'',path:''};
const setupTests={},setupDrafts={},doctorState={busy:false,report:null};
const projects=()=>data?.projects||[];
const activeAgents=()=>data?.setup?.activeAgents||[];

const S={project:keep.get('project',''),view:'sohbet',thread:'',mode:keep.get('mode',0),people:{},force:{},file:'',newFile:'',source:-1,share:true,sending:false,open:new Set(),pick:'',seen:{},tab:'akis',edit:0};
const habit=()=>{const m=keep.get('baslangic',-1);S.mode=m>=0?m:keep.get('mode',0);S.auto=keep.get('auto',true);S.people=savedPeople()};
// Görev tek ajanla açılır: hızlıdır, kotayı bir kez harcar. Diğer modlar ekip ister; iki seçim ayrı hatırlanır
const peopleKey=()=>S.mode?'people':'tek',savedPeople=()=>S.mode?{Codex:true,Claude:true,Gemini:true,...keep.get('people')}:{...keep.get('tek')};habit();
function firstAgent(){if(S.mode||!data||byRole()||chosen().length)return;const on=activeAgents().filter(n=>!blocked(n)),n=on.includes('Claude')?'Claude':on[0];if(n)S.people={[n]:true}}
const drafts=keep.get('drafts',{}),attached={};
// Taslak ve ekler konuşmaya aittir: başka konuşmaya geçince orada kalır, yanlış yere gitmez
const draftKey=()=>S.project&&(S.thread?S.project+'\n'+S.thread:S.project);
const atts=()=>{const k=draftKey();return k?attached[k]||(attached[k]=[]):[]};
function storeDraft(k,t){if(t)drafts[k]=t;else delete drafts[k];keep.set('drafts',drafts)}
function addDraft(k,t,gap){const join=o=>o+(o&&!/\s$/.test(o)?gap:'')+t;if(k===draftKey()){$('draft').value=join($('draft').value);grow();saveDraft()}else storeDraft(k,join(drafts[k]||''))}
// Gönderilen metin temizlenir; bu sırada yazılan yeni metne ve diğer konuşmaların taslağına dokunulmaz
function clearSent(k,t){if(k===draftKey()){if($('draft').value.trim()===t){$('draft').value='';grow()}saveDraft()}else if((drafts[k]||'').trim()===t)storeDraft(k,'')}
// Seçilen dosya ve kaynak mesaj da taslakla birlikte kalır
const aims={};
function keepAim(){const k=draftKey();if(k)aims[k]={source:S.source,file:S.file,newFile:S.newFile,mode:S.mode}}
function takeAim(){const a=aims[draftKey()];S.source=a?a.source:-1;S.file=a?a.file:'';S.newFile=a?a.newFile:'';return a}
function compose(t){enter('');addDraft(draftKey(),t,'\n\n');S.view='sohbet';go('#yeni');draw();$('draft').focus()}

function ensureProjectSelection(){
 const list=projects();
 if(!list.length){S.project='';return}
 if(!list.includes(S.project)){S.project=list[0];keep.set('project',S.project)}
}

/* ---- sunucu ---- */
async function post(path,body,raw){
 let r;try{r=await fetch('/'+path,{method:'POST',headers:{'X-Studio':'1'},body:raw?body:body===undefined?undefined:JSON.stringify(body)})}catch{throw Error('Sunucuya ulaşılamadı. AI Studio açık mı?')}
 if(r.status===403&&REMOTE())throw Error('Bu işlem yalnızca bilgisayarda yapılır.');
 if(!r.ok)throw Error('Sunucu işlemi kabul etmedi ('+r.status+')');
 const j=await r.json();if(j.error)throw Error(j.error);return j.id}
async function act(path,body){try{const id=await post(path,body);await sync();return id}catch(e){toast(e.message)}}

let turn=0,applied=0,timer;
async function sync(){
 const mine=++turn;let d;
 try{const r=await fetch('/events',{headers:{...(data&&boot?{'X-Since':boot+':'+data.events.length}:{}),...(!document.hidden&&document.hasFocus()?{'X-Seen':'1'}:{})}});if(!r.ok)throw Error();d=await r.json()}
 catch{if(mine<applied)return;offline=true;if(data)draw();else{put('banner',h('div',{},'AI Studio sunucusuna bağlanılamıyor. Klasördeki Baslat.cmd veya Baslat.command dosyasını aç.'));$('banner').hidden=false}return}
 if(mine<applied)return;applied=mine;const first=!data;
 if(d.prompts)promptsCache=d.prompts;
 if(d.start&&data&&d.boot===boot)d.events=data.events.slice(0,d.start).concat(d.events);
 const prior=data,grown=!data||d.boot!==boot||d.events.length!==data.events.length;boot=d.boot;
 if(version&&version!==d.version){if(unsaved())newVersion=true;else return location.reload()}
 version=d.version;d.skew=d.now*1000-Date.now();data=d;offline=false;document.body.classList.toggle('remote',REMOTE());document.body.classList.toggle('noapprove',REMOTE()&&!d.phone.approve);
 ensureProjectSelection();
 if(!d.board&&prior)d.board=prior.board;
 if(grown)digest();
 if(first)begin();else draw();
 if(grown)freshen();
 if(grown||!bookKey)readBook();
}
function begin(){
 $('rail').inert=$('composer').inert=false;
 if(data.setup?.needsOnboarding&&location.hash!=='#kurulum')location.hash='#kurulum';
 route();
 if(!REMOTE()&&activeAgents().some(n=>{const at=data.quota?.[n]?.at;return !at||Date.now()-new Date(at)>600000}))post('quota').then(loop,()=>{});
}
async function loop(){clearTimeout(timer);try{await sync()}catch(e){console.error(e)}clearTimeout(timer);timer=setTimeout(loop,document.hidden?5000:data?.live?.length||data?.quotaBusy?800:2000)}
document.addEventListener('visibilitychange',()=>{if(!document.hidden)loop()});

async function freshen(){
 const list=projects();if(!list.length)return;
 const key=list.map(p=>data.events.filter(e=>e.project===p&&(e.proposal||e.ref)).length).join();freshKey=key;
 try{const all=await Promise.all(list.map(p=>fetch('/fresh?project='+encodeURIComponent(p)).then(r=>r.ok?r.json():{})));if(freshKey!==key)return;const next=Object.assign({},...all);if(JSON.stringify(next)!==JSON.stringify(fresh)){fresh=next;draw()}}catch{}}

const books={},EMPTY={items:[],news:[]};let bookKey='',noted=new Map();
const book=()=>(S.project&&books[S.project])||EMPTY,alive=x=>['açık','düzeltildi','onaylandı'].includes(x.state);
async function readBook(){
 const p=S.project;if(!p)return;
 const key=boot+p+data.events.length;if(bookKey===key)return;bookKey=key;
 try{const r=await fetch('/ledger?project='+encodeURIComponent(p));if(!r.ok)throw 0;const d=await r.json();if(bookKey===key||!books[p]){books[p]=d;draw()}}catch{bookKey=''}}

function digest(){
 jobs=new Map();noted=new Map();
 for(const e of data.events){
  if(e.entry&&e.slot){const k=(e.at_job||e.job)+e.slot;noted.set(k,[...noted.get(k)||[],e])}
  if(!e.job)continue;let j=jobs.get(e.job);
  if(!j){if(!e.phase)continue;j={id:e.job,project:e.project,mode:e.mode,thread:e.thread,people:e.people||[],start:e,ev:[],end:null,props:[]};jobs.set(e.job,j)}
  if(e.proposal)j.props.push(e);
  if(!e.phase)continue;
  j.ev.push(e);if(e.phase==='Yeniden')j.end=null;else if(j.start.phase!=='Sırada'||CLOSED.includes(e.phase))j.end=e}
 decisions=new Map();for(const e of data.events)if(e.ref){decisions.set(e.ref,e.decision);vias.set(e.ref,e.via||'');if(e.next)renewed.set(e.ref,e.next)}}
let decisions=new Map();const vias=new Map(),renewed=new Map();
const ofThread=t=>t?[...jobs.values()].filter(j=>j.thread===t):[];
const running=t=>ofThread(t).find(j=>!j.end),blocking=t=>ofThread(t).find(j=>!j.end&&!data.idle.includes(j.id));
const liveOf=(id,n)=>data.live.find(l=>l.job===id&&(!n||l.who===n));
const board=()=>data?.board||{threads:{},todos:[],plans:[],ideas:[],tours:{}},meta=t=>board().threads[t]||{};
const nameOf=t=>meta(t).name||clip((ofThread(t)[0]?.start.body||'Adsız').split('\n')[0],60),title=j=>nameOf(j.thread);
const pendingProps=p=>p?data.events.filter(e=>e.proposal&&e.project===p&&!decisions.has(e.proposal)):[];
const waitingProps=p=>pendingProps(p).filter(e=>fresh[e.proposal]!==false);
function ticketOf(j){const e=j.ev.findLast(e=>e.ticket);return e&&!j.end&&!j.ev.some(r=>r.resolved===e.ticket)&&e.expires*1000>Date.now()+data.skew?e:null}
const waitsOf=j=>data.waits.filter(w=>w.job===j.id),working=j=>data.seats.some(s=>s[0]===j.id),WITHOUT={Codex:"Codex'siz",Claude:"Claude'suz",Gemini:"Gemini'siz"};
const back=t=>t*1000-Date.now()<72e6?clock(t*1000):day(t*1000);
const stuckOf=j=>waitsOf(j).find(w=>w.why&&!w.pool.length);
const parked=j=>!j.end&&!working(j)&&(j.ev.length===1||waitsOf(j).length>0);
function waitText(j){
 if(data.paused)return 'Sıra duraklatıldı';
 const stuck=stuckOf(j);if(stuck)return stuck.who+(stuck.why==='kotası bitti'?' kotası bitti':' '+stuck.why)+(stuck.soon?', '+back(stuck.soon)+' itibarıyla kendiliğinden sürecek':'');
 for(const w of waitsOf(j)){const [n,id]=Object.entries(w.busy).find(([,id])=>id!==j.id&&jobs.has(id))||[];if(n)return (w.why?w.who+' '+w.why+', '+n+' devralacak. Önce':n+' için sırada, önce')+' şu iş bitecek: '+clip(title(jobs.get(id)),40)}
 return 'Sırada'}
const crewOf=j=>[...new Set([...j.people,...j.ev.filter(e=>e.phase==='Devir'&&e.slot).map(e=>e.target)])];
function agentText(j,n){
 const l=liveOf(j.id,n);if(l)return (l.doing||(l.size?'Yazıyor':'Çalışıyor'))+' · '+l.seconds+' sn';
 const last=j.ev.findLast(e=>e.who===n||e.target===n||e.origin===n&&e.slot),w=waitsOf(j).find(w=>w.who===n);
 if(last?.phase==='Devir'&&last.origin===n)return last.target+' devraldı';
 if(!j.end&&w?.why)return w.pool.length?w.pool[0]+' devralacak':w.why==='kotası bitti'?'Kota bekliyor'+(w.until?' · '+back(w.until):''):w.why;
 if(last?.phase==='Hata'||last?.phase==='Kota')return last.phase==='Hata'?'Hata':'Kotası bitti';
 if(last?.phase==='Yanıt')return 'Yanıtladı'+(last.seconds?' · '+Math.round(last.seconds)+' sn':'');
 if(j.end)return '—';
 return data.held.includes(n)?'Beklemede':'Sırada'}

const FLOOR={Codex:4,Claude:1,Gemini:10};
function left(n){const q=data?.quota?.[n];if(!q)return null;const now=Date.now()/1000;
 const v=['week','five'].filter(k=>typeof q[k]==='number'&&!(q[k+'Reset']&&q[k+'Reset']<now)).map(k=>q[k]);return v.length?Math.min(...v):null}
const blocked=n=>data?.off?.includes(n)||(left(n)??100)<FLOOR[n];
function status(n){
 const l=data.live.find(l=>l.who===n);if(l)return [l.size?'Yazıyor':'Çalışıyor',true,l];
 if(data.off.includes(n))return ['Bağlı değil'];if(data.held.includes(n))return ['Beklemede'];
 const [why,until]=data.state[n]||[];if(why)return [(why==='kotası bitti'?'Kota bitti':why[0].toLocaleUpperCase('tr')+why.slice(1))+(until?' · '+back(until):'')];
 const mode=data.setup?.providers?.[n]?.mode;
 return [data.paused?'Duraklatıldı':'Hazır'+(mode?' · '+mode.toUpperCase():'')]}

/* ---- markdown ---- */
function inline(s){
 const out=[],re=/`([^`]+)`|\*\*(.+?)\*\*|\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)|(https?:\/\/[^\s<>()"'`]+[^\s<>()"'`.,;:!?])|(?<![\w*])\*([^*\s](?:[^*]*[^*\s])?)\*(?![\w*])/g;let i=0,m;
 while((m=re.exec(s))){
  if(m.index>i)out.push(s.slice(i,m.index));i=re.lastIndex;
  if(m[1])out.push(h('code',{text:m[1]}));else if(m[2])out.push(h('strong',{},inline(m[2])));
  else if(m[3])out.push(h('a',{href:m[4],target:'_blank',rel:'noopener noreferrer',text:m[3]}));
  else if(m[5])out.push(h('a',{href:m[5],target:'_blank',rel:'noopener noreferrer',text:m[5]}));else out.push(h('em',{text:m[6]}))}
 if(i<s.length)out.push(s.slice(i));return out}
function md(text){
 const root=h('div',{class:'md'}),L=(text||'').replace(/\r/g,'').split('\n');let i=0;
 const item=/^(\s*)([-*•]|\d+[.)])\s+(.*)$/,cells=r=>r.trim().replace(/^\||\|$/g,'').split('|').map(c=>c.trim());
 function list(indent){
  const first=item.exec(L[i]),ol=/\d/.test(first[2]),box=h(ol?'ol':'ul',ol&&parseInt(first[2])!==1?{start:parseInt(first[2])}:{});let li=null;
  while(i<L.length){
   const m=item.exec(L[i]);
   if(!m){if(L[i].trim()&&/^\s{2,}/.test(L[i])&&li){li.append(' ',...inline(L[i].trim()));i++;continue}
    if(!L[i].trim()&&item.test(L[i+1]||'')&&item.exec(L[i+1])[1].length>=indent){i++;continue}break}
   const d=m[1].length;if(d<indent)break;if(d>indent+1&&li){li.append(list(d));continue}
   if(/\d/.test(m[2])!==ol)break;
   li=h('li',{},inline(m[3]));box.append(li);i++}
  return box}
 while(i<L.length){
  const s=L[i];
  if(!s.trim()){i++;continue}
  const fence=/^\s*(```+|~~~+)/.exec(s);
  if(fence){const code=[];i++;while(i<L.length&&!L[i].trim().startsWith(fence[1]))code.push(L[i++]);i++;root.append(h('pre',{tabindex:0},h('code',{text:code.join('\n')})));continue}
  const head=/^(#{1,6})\s+(.*)$/.exec(s);
  if(head){root.append(h(head[1].length<3?'h2':head[1].length===3?'h3':'h4',{},inline(head[2])));i++;continue}
  if(/^\s*([-*_])(\s*\1){2,}\s*$/.test(s)){root.append(h('hr'));i++;continue}
  if(s.includes('|')&&/^\s*\|?\s*:?-{2,}/.test(L[i+1]||'')&&L[i+1].includes('|')){
   const t=h('table',{},h('thead',{},h('tr',{},cells(s).map(c=>h('th',{},inline(c)))))),b=h('tbody');i+=2;
   while(i<L.length&&L[i].includes('|'))b.append(h('tr',{},cells(L[i++]).map(c=>h('td',{},inline(c)))));t.append(b);root.append(h('div',{class:'wide',tabindex:0},t));continue}
  if(item.test(s)){const before=i;root.append(list(item.exec(s)[1].length));if(i===before)i++;continue}
  if(/^\s*>/.test(s)){const q=[];while(i<L.length&&/^\s*>/.test(L[i]))q.push(L[i++].replace(/^\s*>\s?/,''));root.append(h('blockquote',{},md(q.join('\n'))));continue}
  const p=h('p');let n=0;
  while(i<L.length&&L[i].trim()&&!(n&&(item.test(L[i])||/^\s*(```|~~~|#{1,6}\s|>)/.test(L[i])))){if(n++)p.append(h('br'));p.append(...inline(L[i++]))}
  root.append(p)}
 return root}

/* ---- katmanlar ---- */
let toastTimer;
function toast(text,label,fn){clearTimeout(toastTimer);put('toast',h('span',{text}),label&&button(label,()=>{$('toast').hidden=true;fn()},''));$('toast').hidden=false;toastTimer=setTimeout(()=>$('toast').hidden=true,label?9000:6000)}
const menus=[];
function menu(btn,pop,fill){
 const M={close(){if(pop.hidden)return;pop.hidden=true;btn.setAttribute('aria-expanded','false')},open(){menus.forEach(m=>m.close());pop.replaceChildren(...fill(M).filter(Boolean));pop.hidden=false;btn.setAttribute('aria-expanded','true');
  pop.style.transform='';const r=pop.getBoundingClientRect(),over=r.right-innerWidth+12;if(over>0)pop.style.transform=`translateX(${-over}px)`;pop.querySelector('button:not(:disabled),a')?.focus()}};
 btn.onclick=()=>pop.hidden?M.open():M.close();
 pop.addEventListener('keydown',e=>{if(!['ArrowDown','ArrowUp'].includes(e.key))return;e.preventDefault();const a=[...pop.querySelectorAll('button:not(:disabled),a')],k=a.indexOf(document.activeElement);a.at((k+(e.key==='ArrowDown'?1:-1)+a.length)%a.length).focus()});
 menus.push(M);M.btn=btn;M.pop=pop;return M}
document.addEventListener('pointerdown',e=>{for(const m of menus)if(!m.pop.contains(e.target)&&!m.btn.contains(e.target))m.close();if(card&&!card.contains(e.target)&&!e.target.closest('.agent'))hideCard()});
document.addEventListener('keydown',e=>{if(e.key!=='Escape'||document.querySelector('dialog[open]'))return;const m=menus.find(m=>!m.pop.hidden);if(m){m.close();m.btn.focus()}else if(voice)stopVoice(true);else if(card){const a=$('agent-'+cardFor);hideCard();a.focus()}else if($('rail').classList.contains('open')){rail(false);$('openRail').focus()}else if($('pane').contains(document.activeElement))closePane()});
const entry=(icon,label,fn,note,more={})=>h('button',{type:'button',class:'item',onclick:fn,...more},icon&&ic(icon),h('span',{},label,note&&h('small',{text:note})));
function rail(on){$('rail').classList.toggle('open',on);$('shade').hidden=!on;$('openRail').setAttribute('aria-expanded',on);setInert();if(on)$('projectButton').focus()}
/* Açık menü veya tam ekran sağ panel, arkasında kalanı kapatır; ikisinin kararı yalnızca burada verilir */
function setInert(){
 const menu=$('rail'),over=!$('pane').hidden&&matchMedia('(max-width:1000px)').matches;$('main').inert=$('topbar').inert=over||menu.classList.contains('open');
 if(over){menu.inert=true;menu.dataset.over='1'}else if(menu.dataset.over){menu.inert=false;delete menu.dataset.over}}
matchMedia('(min-width:821px)').addEventListener('change',e=>{if(e.matches)rail(false)});
function dialog(cls,label,...kids){const d=h('dialog',{class:cls,'aria-label':label},...kids);d.addEventListener('click',e=>{if(e.target===d)d.close()});d.onclose=()=>d.remove();document.body.append(d);d.showModal();return d}
function zoom(src,label,video){const d=dialog('',label,h('div',{class:'rowed'},h('span',{class:'grow',text:label}),button('Kapat',()=>d.close(),'btn')),video?h('video',{src,controls:true,autoplay:true}):h('img',{src,alt:label}))}

/* ---- ajan kartı ---- */
let card=null,cardFor='',cardTimer,pinned=false;
function meter(n,q,key,label){
 const v=q?.[key];if(typeof v!=='number')return null;const reset=q[key+'Reset'],past=reset&&reset*1000<Date.now();
 return h('div',{class:'meter'+(v<FLOOR[n]?' low':''),c:n},h('span',{text:label}),h('b',{text:past?'yenilendi':'%'+v+' kaldı'}),h('i',{},(()=>{const b=h('b');b.style.width=(past?100:v)+'%';return b})()),reset&&h('small',{text:past?'Yeni değer sonraki kontrolde gelir':'Yenilenme: '+stamp(reset*1000)}))}
function spentToday(n){const day=new Date().toDateString(),sum={read:0,cached:0,wrote:0};for(const e of data.events)if(e.tokens&&e.who===n&&new Date(e.at).toDateString()===day)for(const k in sum)sum[k]+=e.tokens[k]||0;return sum.read?sum:null}
function cardBody(n){
 const q=data.quota?.[n],[text,,l]=status(n),held=data.held.includes(n),off=data.off.includes(n),j=l&&jobs.get(l.job);
 if(off)return [
  h('h3',{},dot(n,false),n,h('span',{class:'mut small',text:'Bağlı değil'})),
  h('p',{class:'mut small',text:n+' şu an etkin değil. Kendi CLI aboneliğini veya API anahtarını bağlayabilirsin.'}),
  !REMOTE()&&button(n+' Bağla',()=>{hideCard();go('#kurulum')},'btn main')
 ].filter(Boolean);
 return [h('h3',{},dot(n,!!l),n,h('span',{class:'mut small',text})),
  j&&h('div',{class:'small'},h('span',{class:'mut',text:'Şu an: '}),button(title(j),()=>{hideCard();openThread(j.thread)},'quiet')),
  meter(n,q,'week','Haftalık'),meter(n,q,'five','5 saatlik'),
  spentToday(n)&&h('div',{class:'mut small',text:'Bugün panelde: '+tokenText(spentToday(n))}),
  q?.note&&h('div',{class:'mut small',text:q.note}),
  q?.error&&h('div',{class:'mut small',text:'Son okuma: '+q.error}),
  h('div',{class:'rowed'},h('span',{class:'mut grow',text:data.quotaBusy?'Kontrol ediliyor…':q?.at?'Son kontrol: '+stamp(q.at):''}),!REMOTE()&&button('Yenile',()=>act('quota'),'quiet',{disabled:data.quotaBusy})),
  !REMOTE()&&h('div',{class:'rowed'},button(held?n+' devam etsin':n+' beklesin',()=>act((held?'release/':'hold/')+n),'btn'),button('Ayarlar',()=>{hideCard();go('#kurulum')},'btn'))].filter(Boolean)}
function showCard(n,pin){
 clearTimeout(cardTimer);if(cardFor===n){pinned=pinned||pin;return}hideCard();cardFor=n;pinned=!!pin;
 card=h('div',{class:'card',role:'dialog','aria-label':n+' durumu',onpointerenter:()=>clearTimeout(cardTimer),onpointerleave:leaveCard},cardBody(n));card.dataset.key=cardKey();document.body.append(card);
 const a=$('agent-'+n);a.setAttribute('aria-expanded','true');const r=a.getBoundingClientRect(),w=card.offsetWidth,t=card.offsetHeight;
 card.style.left=Math.max(12,Math.min(r.right+8,innerWidth-w-12))+'px';card.style.top=Math.max(12,Math.min(r.top-20,innerHeight-t-12))+'px';if(r.right+8+w+12>innerWidth)card.style.top=Math.max(12,r.top-t-8)+'px';}
const cardKey=()=>JSON.stringify([data.quota?.[cardFor],data.held,data.off,data.paused,data.quotaBusy,status(cardFor)[0],data.live.map(l=>l.job+l.who)]);
function leaveCard(){clearTimeout(cardTimer);cardTimer=setTimeout(()=>{if(!pinned)hideCard()},220)}
function hideCard(){clearTimeout(cardTimer);if(card)card.remove();if(cardFor)$('agent-'+cardFor)?.setAttribute('aria-expanded','false');card=null;cardFor='';pinned=false}
for(const n of AGENTS)$('agentList').append(h('button',{type:'button',class:'agent',id:'agent-'+n,c:n,'aria-expanded':'false',onpointerenter:e=>{if(e.pointerType==='mouse'){clearTimeout(cardTimer);cardTimer=setTimeout(()=>showCard(n),120)}},onpointerleave:leaveCard,onclick:e=>{if(cardFor===n&&pinned)hideCard();else{showCard(n,true);if(!e.detail)card.querySelector('button')?.focus()}}},h('span',{class:'dot'}),h('span',{text:n}),h('span')));

/* ---- gezinme ---- */
const VIEWS=[['sohbet','Sohbet','chat'],['isler','İşler','board'],['onaylar','Onaylar','check'],['kurulum','LLM Bağla','plug'],['roller','Ekip ve roller','team'],['ayarlar','Ayarlar','more']];
function go(hash){if(location.hash===hash)route();else location.hash=hash}
const PARTS=[['genel','Genel'],['bildirimler','Bildirimler'],['ajanlar','Ajanlar'],['projeler','Projeler']];
const needText=()=>activeAgents().length?'Önce bir proje oluştur.':projects().length?'Önce bir LLM bağla.':'Önce bir LLM bağla ve proje oluştur.';
function route(){
 const s=decodeURIComponent(location.hash.slice(1)),was=S.view+S.tab;rail(false);
 const id=/^job=([\w-]+)$/.exec(s)?.[1]||(!s&&new URLSearchParams(location.search).get('job'));
 if(REMOTE()&&(['kurulum','roller'].includes(s)||/^ayarlar/.test(s))){history.replaceState(null,'','#yeni');return toast('Bu ekran yalnızca bilgisayarda açılır.')}
 if(s==='kurulum'||(data?.setup?.needsOnboarding&&!id)){if(s&&s!=='kurulum'){history.replaceState(null,'','#kurulum');toast(needText())}S.view='kurulum'}
 else if(id&&jobs.has(id)){const j=jobs.get(id);setProject(j.project);S.view='sohbet';enter(j.thread)}
 else if(s==='kararlar'){S.view='isler';S.tab='defter'}
 else if(s==='oneriler'){S.view='isler';S.tab='fikir'}
 else if(s==='roller')S.view='roller'
 else if(/^ayarlar/.test(s)){S.view='ayarlar';S.part=PARTS.find(x=>x[0]===s.slice(8))?.[0]||S.part||'genel'}
 else if(['isler','onaylar','gunluk'].includes(s)){S.view=s;if(s==='isler')S.tab='akis'}
 else{S.view='sohbet';if((s==='yeni'||!s)&&S.thread)enter('')}
 if(narrow.matches)P.on=false; // Dar ekranda panel sayfanın üstünü kaplar
 draw();if(S.view==='sohbet')$('scroll').scrollTop=$('scroll').scrollHeight;else if(was!==S.view+S.tab)$('v-'+S.view).scrollTop=0}
addEventListener('hashchange',()=>data&&route());
const openThread=t=>{const j=ofThread(t).at(-1);if(!j)return;if(j.project===S.project)enter(t);go('#job='+j.id)};
function enter(t){
 if(S.thread===t&&t)return;if(S.thread!==t){stopVoice();saveDraft();keepAim();S.thread=t;takeAim();$('draft').value=drafts[draftKey()]||'';grow();strip()}S.force={};S.auto=false;S.share=true;S.code=true;S.web=null;hintText('');
 if(!t)habit();const j=ofThread(t).findLast(j=>j.mode!=='Not');if(!j)return setSource(S.source);
 S.mode=Math.max(0,MODES.findIndex(m=>m[0]===j.mode));if(S.mode===4)S.mode=3;if(j.mode!=='Hedef')for(const n of AGENTS)S.people[n]=j.people.includes(n);
 if(S.file&&aims[draftKey()])S.mode=aims[draftKey()].mode;setSource(S.source)}
function setProject(p){
 if(!p||p===S.project)return;stopVoice();saveDraft();keepAim();S.project=p;keep.set('project',p);S.thread='';takeAim();S.pick='';S.edit=0;$('draft').value=drafts[draftKey()]||'';grow();strip();readBook()}
function newTalk(text){
 if(data?.setup?.needsOnboarding){go('#kurulum');return toast(needText())}
 enter('');if(text!==undefined)addDraft(draftKey(),text,'\n\n');S.view='sohbet';draw();rail(false);go('#yeni');$('draft').focus()}

/* ---- çizim ---- */
const last={};
function changed(id,key){key=JSON.stringify(key);if(last[id]===key)return false;last[id]=key;return true}
function draw(){
 if(!data)return;
 visit();drawRail();drawBanner();drawUpdate();
 for(const v of ['sohbet','isler','onaylar','gunluk','kurulum','roller','ayarlar'])$('v-'+v).hidden=S.view!==v;
 if(S.view==='sohbet')drawTalk();
 else if(S.view==='isler')drawBoard();
 else if(S.view==='onaylar')drawApprovals($('v-onaylar'));
 else if(S.view==='kurulum')drawSetup();
 else if(S.view==='roller')drawRoles();
 else if(S.view==='ayarlar')drawSettings();
 else drawLog();
 drawPane();
 if(card){const key=cardKey();if(card.dataset.key!==key){const f=card.contains(document.activeElement);card.replaceChildren(...cardBody(cardFor));card.dataset.key=key;if(f)card.querySelector('button')?.focus()}}
 const n=waitingProps(S.project).length;document.title=(n?'('+n+') ':'')+'AI Studio'+(TEST?' · Test':'')}

function drawRail(){
 const list=projects(),here=S.project?waitingProps(S.project).length:0,needSetup=data.setup?.needsOnboarding;
 const projLabel=S.project||'Proje oluştur';
 if(changed('project',projLabel))put('projectButton',h('span',{text:projLabel}),ic('down',16));
 {const r=data.runs?.[S.project],on=r?.state==='açık',wait=r?.state==='açılıyor';$('runButton').hidden=!data.code?.[S.project];
  if(changed('run',S.project+'|'+r?.state+'|'+r?.doing)){put('runButton',ic(on||wait?'stop':'play',18));$('runButton').className='icon'+(on?' on':wait?' wait':r?.state==='hata'?' bad':'');
   const t=on||wait?'Uygulama: '+r.doing:'Uygulamayı çalıştır';$('runButton').title=t;$('runButton').setAttribute('aria-label',t)}}
 if(changed('views',S.view+here+'.'+needSetup)){
  put('views',VIEWS.slice(0,3).map(([k,t,i])=>h('button',{type:'button',class:'tab',onclick:()=>k==='sohbet'?(S.thread?openThread(S.thread):go('#yeni')):go('#'+k),'aria-current':S.view===k?'page':null},ic(i),h('span',{text:t}),k==='onaylar'&&here>0&&h('span',{class:'count',text:here}))));
  put('connect',ic('plug',16),h('span',{text:'LLM Bağla'}),needSetup&&h('span',{class:'count',text:'!'}));put('team',ic('team',16),h('span',{text:'Ekip ve roller'}));for(const [b,v] of [['connect','kurulum'],['team','roller'],['settings','ayarlar']])S.view===v?$(b).setAttribute('aria-current','page'):$(b).removeAttribute('aria-current')}
 $('topTitle').textContent=S.view==='sohbet'?(S.project||'AI Studio'):S.view==='gunluk'?'Günlük':VIEWS.find(v=>v[0]===S.view)?.[1]||'AI Studio';
 const find=low($('findTalk').value.trim()),talks=new Map();
 for(const j of jobs.values())if(j.project===S.project){const m=meta(j.thread),t=talks.get(j.thread)||{id:j.thread,name:title(j),text:title(j)+' '+(m.group||''),busy:false,real:false,group:m.group||'',closed:!!m.closed};t.real=t.real||j.mode!=='Not';t.text+=' '+j.start.body;t.busy=t.busy||!j.end;t.at=j.ev.at(-1).at;talks.delete(j.thread);talks.set(j.thread,t)}
 const tlist=[...talks.values()].reverse().filter(t=>find?low(t.text).includes(find):t.real||t.id===S.thread),
  few=!find&&tlist.length<6&&document.activeElement!==$('findTalk'),shut=find?[]:tlist.filter(t=>t.closed&&t.id!==S.thread),seenList=tlist.filter(t=>!shut.includes(t)),groups=[...new Set(seenList.map(t=>t.group).filter(Boolean))].sort((a,b)=>a.localeCompare(b,'tr')),folded=keep.get('kapali-gruplar',[]);
 $('findTalk').hidden=few; // Az konuşmada arama yer kaplamaz
 if(changed('talks',JSON.stringify([S.project,tlist.map(t=>[t.id,t.name,t.group,t.closed,t.busy&&liveAgent(t.id)]),folded,S.open.has('arşiv'),S.view==='sohbet'?S.thread:'',find]))){
  const y=$('talkList').scrollTop;
  const row=t=>h('div',{class:'talkrow'},h('button',{type:'button',class:'talk',title:t.name,onclick:()=>openThread(t.id),'aria-current':S.view==='sohbet'&&t.id===S.thread?'true':null},h('span',{text:t.name}),t.busy&&dot(liveAgent(t.id),true)),h('button',{type:'button',class:'icon dots','aria-label':t.name+' için seçenekler',onclick:e=>talkMenu(e.currentTarget,t)},ic('more',18)));
  put('talkList',
   groups.map(g=>{const mine=seenList.filter(t=>t.group===g),off=folded.includes(g);return h('div',{class:'group'},h('button',{type:'button',class:'fold','aria-expanded':String(!off),onclick:()=>{keep.set('kapali-gruplar',off?folded.filter(x=>x!==g):[...folded,g]);draw()}},ic('down',14),h('span',{text:g}),h('span',{class:'mut',text:mine.length})),!off&&mine.map(row))}),
   seenList.filter(t=>!t.group).map(row),
   shut.length>0&&h('button',{type:'button',class:'fold','aria-expanded':String(S.open.has('arşiv')),onclick:()=>toggle('arşiv')},ic('down',14),h('span',{text:'Arşiv'}),h('span',{class:'mut',text:shut.length})),
   S.open.has('arşiv')&&shut.map(row),
   !tlist.length&&h('div',{class:'mut small',style:'padding:8px 12px',text:!list.length?'Önce LLM Bağla sayfasından ilk projeni oluştur.':find?'Eşleşen konuşma yok.':'Henüz konuşma yok.'})
  );$('talkList').scrollTop=y}
 for(const n of AGENTS){const a=$('agent-'+n),[t,busy]=status(n);a.classList.toggle('busy',!!busy);a.children[0].classList.toggle('on',!!busy);if(a.children[2].textContent!==t)a.children[2].textContent=t}
 if(changed('dots',JSON.stringify(data.live.map(l=>l.who))))put('topDots',AGENTS.map(n=>dot(n,data.live.some(l=>l.who===n))));
 if(changed('pause',data.paused))put('pause',ic(data.paused?'play':'pause',16),data.paused?'Sırayı aç':'Sırayı duraklat');$('pause').classList.toggle('on',!!data.paused);
 $('link').textContent=offline?'Bağlantı kesildi':'Yerel · V'+(data.update?.version||'')}
const liveAgent=t=>data.live.find(l=>jobs.get(l.job)?.thread===t)?.who||'Studio';

function drawBanner(){
 const lines=[];
 if(offline)lines.push(['Sunucuya ulaşılamıyor. Baslat.cmd veya Baslat.command dosyasını çalıştır.']);
 if(newVersion)lines.push(['Panelin yeni sürümü hazır.','Yenile',()=>location.reload()]);
 if(data.paused)lines.push(['Sıra duraklatıldı.','Sırayı aç',()=>act('resume')]);
 for(const n of data.held){
  if(data.off.includes(n))continue;
  const w=[...jobs.values()].filter(j=>!j.end&&j.people.includes(n)).length;
  lines.push([n+' beklemede'+(w?', '+w+' iş onu bekliyor':'')+'.',n+' devam etsin',()=>act('release/'+n)]);
 }
 if(data.bad)lines.push([data.bad+' bozuk günlük satırı atlandı.']);
 if(changed('banner',JSON.stringify(lines.map(l=>l[0])))){put('banner',lines.map(([t,b,f])=>h('div',{class:t==='Sıra duraklatıldı.'?'paused':null},h('span',{text:t}),b&&button(b,f,'btn'))));$('banner').hidden=!lines.length}}

/* ---- LLM Bağla & İlk Kurulum Ekranı ---- */
async function ensurePrompts(){
 if(Object.keys(promptsCache).length)return;
 try{const r=await fetch('/setup');if(r.ok){const j=await r.json();if(j.prompts){promptsCache=j.prompts;last.setup='';draw()}}}catch{}
}
const CLI_NAMES={Codex:'codex',Claude:'claude',Gemini:'agy'};
function drawSetup(){
 ensurePrompts();
 const setup=data.setup||{providers:{},projects:[],comingSoon:[]};
 const key=JSON.stringify([setup,promptsCache,setupTests,doctorState,modelLists,data.code]);
 if(!changed('setup',key))return;

 const providerCard=n=>{
  const p=setup.providers?.[n]||{mode:'cli',enabled:false,defaultModels:{cli:'',api:''}};
  const draft=setupDrafts[n]||(setupDrafts[n]={mode:p.mode,model:p.customModel||'',cliPath:p.cliPath||'',apiKey:''});
  const test=setupTests[n];
  const promptText=promptsCache[n]||'';

  const setMode=m=>{draft.mode=m;delete setupTests[n];last.setup='';drawSetup()};
  const saveProvider=async(enableTarget)=>{
   try{
    setupTests[n]={busy:true,text:'Kaydediliyor…'};last.setup='';drawSetup();
    await post('providers/save',{
     agent:n,
     enabled:enableTarget,
     mode:draft.mode,
     model:draft.model,
     cli_path:draft.cliPath,
     api_key:draft.apiKey?draft.apiKey:'__KEEP__'
    });
    draft.apiKey='';
    setupTests[n]={ok:true,next:enableTarget,text:enableTarget?(n+' etkinleştirildi ('+draft.mode.toUpperCase()+').'):(n+' devre dışı bırakıldı.')};
    await sync();
   }catch(e){setupTests[n]={ok:false,text:e.message};last.setup='';drawSetup()}
  };
  const runTest=async()=>{
   try{
    setupTests[n]={busy:true,text:'Bağlantı ve kimlik doğrulanıyor (ücretsiz)…'};last.setup='';drawSetup();
    const res=await post('providers/test',{agent:n,mode:draft.mode,model:draft.model,cli_path:draft.cliPath,api_key:draft.apiKey||'__KEEP__'});
    if(res.models?.length)modelLists[n+draft.mode]=res.models;
    setupTests[n]={ok:res.ok,text:(res.code&&res.code!=='OK'?'['+res.code+'] ':'')+res.detail+(res.ok&&(!p.enabled||draft.mode!==p.mode||draft.apiKey)?' Kullanmak için '+(p.enabled?'"Güncelle"':'"Bağla ve Etkinleştir"')+' düğmesine bas.':'')};
    last.setup='';drawSetup();
   }catch(e){setupTests[n]={ok:false,text:e.message};last.setup='';drawSetup()}
  };

  return h('article',{class:'pcard'+(p.enabled?' on':''),c:n},
   h('div',{class:'rowed'},
    dot(n,p.enabled),
    h('b',{class:'grow',text:p.label||n}),
    h('span',{class:'badge'+(p.enabled?' ok':''),text:p.enabled?'Bağlı · '+p.mode.toUpperCase():'Bağlı değil'})
   ),
   h('div',{class:'steps',role:'group','aria-label':n+' bağlantı yöntemi'},
    h('button',{type:'button',class:'step','aria-pressed':String(draft.mode==='cli'),onclick:()=>setMode('cli')},'Yerel CLI (Abonelik)'),
    h('button',{type:'button',class:'step','aria-pressed':String(draft.mode==='api'),onclick:()=>setMode('api')},'API Anahtarı')
   ),
   draft.mode==='cli'?[
    h('div',{class:'diag'+(p.cliDetected?' ok':'')},
     p.cliDetected?'Yerel CLI algılandı: '+p.cliResolved:'Yerel CLI bulunamadı ('+CLI_NAMES[n]+'). Kuruluysa aşağıya tam yolunu yaz, değilse kur veya API Anahtarı seçeneğini kullan.'
    ),
    h('div',{class:'field'},
     h('label',{for:'cli-'+n,text:'Özel CLI yolu (isteğe bağlı)'}),
     h('input',{type:'text',id:'cli-'+n,spellcheck:'false',value:draft.cliPath,placeholder:CLI_NAMES[n],oninput:e=>{draft.cliPath=e.target.value}})
    )
   ]:[
    h('div',{class:'field'},
     h('label',{for:'key-'+n,text:p.hasKey?'API Anahtarı (Kayıtlı: '+p.maskedKey+')':'API Anahtarı (yalnızca bu bilgisayarda saklanır)'}),
     h('input',{type:'password',id:'key-'+n,value:draft.apiKey,autocomplete:'off',placeholder:p.hasKey?'Yeni anahtar yazmazsan mevcut korunur':'API anahtarını buraya yapıştır',oninput:e=>{draft.apiKey=e.target.value}})
    ),
    p.hasKey&&button('Kayıtlı anahtarı sil',async()=>{try{await post('providers/save',{agent:n,clear_key:true});setupTests[n]={ok:true,text:'Kayıtlı API anahtarı silindi.'};await sync()}catch(e){toast(e.message)}},'quiet')
   ],
   h('div',{class:'field'},
    h('label',{for:'model-'+n,text:'Model adı (boş bırakılırsa '+(p.defaultModels[draft.mode]||'CLI’nin kendi seçimi')+')'}),
    h('input',{type:'text',id:'model-'+n,list:'models-'+n,spellcheck:'false',value:draft.model,placeholder:p.defaultModels[draft.mode]||'CLI varsayılanı',oninput:e=>{draft.model=e.target.value}}),
    h('datalist',{id:'models-'+n},(modelLists[n+draft.mode]||[]).map(m=>h('option',{value:m})))
   ),
   test&&h('div',{class:'diag'+(test.busy?'':test.ok?' ok':' bad'),text:test.text}),
   test?.next&&p.enabled&&h('div',{class:'rowed'},setup.needsOnboarding?button('Sıradaki adım: proje oluştur',()=>{const f=$('newProject');f.scrollIntoView({block:'center'});f.focus()},'btn main'):button('Sohbete Geç',()=>go('#yeni'),'btn main')),
   h('div',{class:'rowed'},
    button(p.enabled?'Güncelle':'Bağla ve Etkinleştir',()=>saveProvider(true),'btn main',{disabled:test?.busy}),
    button('Test Et',runTest,'btn',{disabled:test?.busy}),
    p.enabled&&button('Kapat',()=>saveProvider(false),'quiet',{disabled:test?.busy})
   ),
   promptText&&h('details',{},
    h('summary',{text:n+' için hazır kurulum promptu'}),
    h('pre',{class:'raw',text:promptText}),
    h('div',{class:'rowed',style:'margin-top:8px'},button(n+' Promptunu Kopyala',()=>copy(promptText),'btn'))
   )
  );
 };

 const projNameInput=h('input',{type:'text',id:'newProject',maxlength:48,placeholder:'Örnek: Mobil Uygulamam','aria-label':'Proje adı',value:projDraft.name,oninput:e=>{projDraft.name=e.target.value},style:'flex:1 1 200px'});
 const projPathInput=h('input',{type:'text',placeholder:'Kod klasörü yolu (isteğe bağlı, örn: ~/Projelerim/Uygulama veya C:\\Projelerim\\Uygulama)','aria-label':'Kod klasörü yolu',spellcheck:'false',value:projDraft.path,oninput:e=>{projDraft.path=e.target.value},style:'flex:2 1 280px'});

 put('v-kurulum',
  h('div',{class:'setup-wrap'},
   h('section',{class:'setup-hero'},
    h('div',{class:'rowed'},
     h('h1',{class:'grow',text:'Hoş Geldin · LLM Bağla ve Çalışma Alanını Kur'}),
     !setup.needsOnboarding&&button('Sohbete Geç',()=>go('#yeni'),'btn main')
    ),
    h('p',{class:'mut',text:'AI Studio yalnızca kendi bilgisayarında (127.0.0.1) çalışır; üyelik istemez ve dosya değişikliklerini sen onaylamadan diske yazmaz. Kullandığın bir veya birden fazla LLM’i bağlayıp kendi projeni oluşturarak hemen başlayabilirsin.'}),
    h('div',{class:'rowed small mut'},
     h('span',{text:'Sistem: '+(setup.system||'')}),
     h('span',{text:'·'}),
     h('span',{text:'Yerel veri klasörü: '+(setup.dataHome||'')}),
     button(doctorState.busy?'Teşhis çalışıyor…':'Ortam Teşhisi (--doctor)',async()=>{
      doctorState.busy=true;last.setup='';drawSetup();
      try{doctorState.report=await post('doctor')}catch(e){toast(e.message)}
      doctorState.busy=false;last.setup='';drawSetup();
     },'quiet')
    ),
    doctorState.report&&h('details',{open:true},
     h('summary',{text:'Ortam Teşhis Raporu (--doctor --json)'}),
     h('pre',{class:'raw',text:JSON.stringify(doctorState.report,null,2)})
    )
   ),

   h('section',{class:'stack'},
    h('div',{class:'rowed'},
     h('h2',{class:'grow',text:'1. Kullandığın LLM Modellerini Bağla'}),
     !setup.needsOnboarding&&button('Ajan ayarları',()=>go('#ayarlar/ajanlar'),'quiet')
    ),
    h('div',{class:'setup-grid'},AGENTS.map(providerCard))
   ),

   h('section',{class:'panel'},
    h('div',{class:'head'},
     h('b',{text:'Yakında Eklenecek Sağlayıcılar'}),
     h('span',{class:'mut small',text:'Çoklu adaptör altyapısı hazır'})
    ),
    h('div',{class:'soon-grid'},
     (setup.comingSoon||[]).map(item=>h('div',{class:'pcard soon','aria-disabled':'true'},
      h('div',{class:'rowed'},h('b',{class:'grow',text:item.name}),h('span',{class:'badge soon',text:item.badge||'Yakında'})),
      h('span',{class:'mut small',text:item.vendor}),
      h('p',{class:'mut small',text:item.desc})
     ))
    )
   ),

   setup.needsOnboarding&&h('section',{class:'panel'},
    h('div',{class:'head'},
     h('b',{text:'2. Projelerin'}),
     h('span',{class:'mut small',text:setup.projects?.length?setup.projects.length+' proje hazır':'Başlamak için ilk projeni oluştur'})
    ),
    h('form',{class:'rowed',onsubmit:async e=>{
     e.preventDefault();
     const nm=projNameInput.value.trim();
     if(!nm)return projNameInput.focus();
     try{
      const created=await post('projects/add',{name:nm,path:projPathInput.value.trim()});
      projDraft.name=projDraft.path='';projNameInput.value='';projPathInput.value='';
      await sync();
      setProject(created);
      toast('"'+created+'" projesi oluşturuldu.');
      if(activeAgents().length)go('#yeni');
     }catch(err){toast(err.message)}
    }},
     projNameInput,
     projPathInput,
     h('button',{type:'submit',class:'btn main',text:'Proje Oluştur'})
    ),
    setup.projects?.length>0&&h('div',{class:'rowed'},
     setup.projects.map(p=>h('span',{class:'chip'},
      h('span',{text:p+(data.code?.[p]?' ('+data.code[p].name+')':'')}),
      button('Aç',()=>{setProject(p);go('#yeni')},'quiet'),
      button(ic('x',14),async()=>{
       if(!confirm('"'+p+'" projesi listeden kaldırılsın mı? (Kod dosyalarına dokunulmaz)'))return;
       await act('projects/remove',{name:p});
      },'icon',{'aria-label':p+' projesini listeden kaldır'})
     ))
    )
   )
  )
 );
}

/* ---- sohbet ---- */
/* Kaldığım yer: kullanıcı en az 15 dakika yokken olanlar. Ziyaret proje başına tutulur, yalnızca panel öndeyken ilerler */
const AWAY=9e5,visitOf=p=>keep.get('ziyaret',{})[p];
// Kart gösterilmeden yeniden uzaklaşıldıysa eski haberler kaybolmaz, başlangıç yerinde kalır
function sinceOf(p){const v=visitOf(p);return !v?Date.now():Date.now()-v.seen>AWAY&&v.shown?v.seen:v.since}
function setVisit(p,since,shown){keep.set('ziyaret',{...keep.get('ziyaret',{}),[p]:{seen:Date.now(),since,shown}})}
const facing=()=>!document.hidden&&document.hasFocus();
function visit(){const p=S.project,v=visitOf(p);if(p&&facing()&&(!v||Date.now()-v.seen>6e4))setVisit(p,sinceOf(p),!v||v.shown&&Date.now()-v.seen<=AWAY)}
const handed=(list,from)=>{const e=list.flatMap(j=>j.ev).findLast(e=>e.phase==='Devir'&&new Date(e.at)>from);return e?(e.origin&&e.target?e.origin+' bırakınca '+e.target+' devraldı':e.body):''};
function whereLeft(){
 const from=sinceOf(S.project),talks=new Map(),you=[],run=[],news=[],at=l=>new Date(l.at(-1).ev.at(-1).at);
 for(const j of jobs.values())if(j.project===S.project&&j.mode!=='Not'&&!meta(j.thread).closed){const l=talks.get(j.thread);l?l.push(j):talks.set(j.thread,[j])}
 for(const p of waitingPlans())if(p.state==='öneri')you.push({id:p.id,name:meta(p.thread).name||'Plan',open:()=>go('#isler'),text:'Hazırlanan plan onayını bekliyor',acts:[button('Planı incele',()=>go('#isler'),'btn main')]});
 for(const [t,list] of [...talks].sort((a,b)=>at(b[1])-at(a[1]))){
  const j=list.at(-1),shift=handed(list,from),item={id:list.flatMap(x=>[x.id,...x.props.map(p=>p.proposal)]).join(),name:nameOf(t),open:()=>openThread(t)},say=(...l)=>l.filter(Boolean).join(' · ');
  // Kullanıcının kendi karara bağladığı iş haber değildir
  const done=list.filter(x=>x.end?.phase==='Bitti'&&new Date(x.end.at)>from&&!x.props.some(p=>{let id=p.proposal;while(renewed.has(id))id=renewed.get(id);return RESULT[decisions.get(id)]})),before=done.filter(x=>x!==j).length;
  if(!isTask(t)){if(done.length)news.push({...item,text:say(done.length>1?done.length+' yanıt geldi':'Yanıt geldi',shift)});continue}
  const [lane,next,acts]=stage(t),text=say(next,shift),mine=lane==='you'||!j.end;
  if(lane==='you')you.push({...item,text,acts});else if(!j.end)run.push({...item,text:text||'Sürüyor',acts});
  if(mine?before:done.length)news.push({...item,text:mine?(before>1?before+' iş':'Bir iş')+' bitti, yenisi '+(j.end?'seni bekliyor':'sürüyor'):say(done.length>1?done.length+' iş bitti':'Bitti',text)})}
 const wrote=book().items.filter(x=>x.who!=='Kullanıcı'&&new Date(x.at)>from),count=(k,name)=>{const n=wrote.filter(x=>x.type===k).length;return n&&n+' '+name},said=[count('karar','karar'),count('bulgu','bulgu'),count('itiraz','itiraz')].filter(Boolean);
 if(said.length)news.push({id:'defter',name:'Ekip defteri',open:()=>go('#kararlar'),text:said.join(', ')+' eklendi'});
 const out=outside().filter(e=>new Date(e.at)>from),files=new Set(out.flatMap(e=>e.parts.map(f=>f.path))).size;
 if(files)news.push({id:'dis',name:'Panel dışı',open:()=>go('#isler'),text:files+' dosya değişti'});
 return {you,run,news}}
function drawBrief(on){
 if(!S.project||!on){last.briefFrom='';if(changed('brief',''))put('brief');return}
 // Hesap yalnızca bir şey değişince veya dakikada bir yapılır
 const v=visitOf(S.project); const plain=l=>l.map(x=>[x.id,x.name,x.text]),wide=['Seni bekliyor','Sürüyor','Sen yokken'].map(n=>S.open.has(n));
 if(!changed('briefFrom',[S.project,wide,boot,data.events.length,data.waits,data.seats,data.paused,data.adapting,pendingProps(S.project).map(p=>fresh[p.proposal]),board().plans.map(p=>p.id+p.state),book().items.map(x=>x.no+x.state),sinceOf(S.project),Math.floor(Date.now()/6e4)]))return;
 const bugs=book().items.filter(x=>alive(x)&&x.type==='bulgu').length,w=whereLeft();
 if(facing()&&v&&!v.shown&&(w.news.length<4||wide[2]))setVisit(S.project,v.since,true); // Sığmayan haber varken görülmüş sayılmaz
 if(!changed('brief',[S.project,plain(w.you),plain(w.run),plain(w.news),bugs,wide]))return;
 const row=x=>h('li',{},h('div',{class:'grow'},h('button',{type:'button',class:'linklike',onclick:x.open,text:x.name}),h('p',{class:'mut small',text:x.text})),x.acts?.[0]);
 const part=(name,list,extra)=>list.length>0&&h('section',{'aria-label':name},h('div',{class:'rowed'},h('b',{class:'grow',text:name}),extra),h('ul',{},(S.open.has(name)?list:list.slice(0,3)).map(row)),list.length>3&&button(S.open.has(name)?'Daha az göster':'ve '+(list.length-3)+' tane daha',()=>toggle(name)));
 const card=[part('Seni bekliyor',w.you),part('Sürüyor',w.run),part('Sen yokken',w.news,(w.news.length<4||S.open.has('Sen yokken'))&&button('Gördüm',()=>{setVisit(S.project,Date.now(),true);S.open.delete('Sen yokken');draw()}))].filter(Boolean);
 put('brief',card.length>0&&h('div',{class:'panel left',role:'region','aria-label':'Kaldığın yer'},card),bugs>0&&h('button',{type:'button',class:'pill',onclick:()=>go('#kararlar')},h('b',{text:bugs}),' açık bulgu'))}

function drawTalk(){
 if(data.setup?.needsOnboarding){go('#kurulum');return}
 const list=ofThread(S.thread),box=$('scroll'),down=box.scrollTop+box.clientHeight>=box.scrollHeight-60;
 $('v-sohbet').classList.toggle('empty',!list.length);
 $('talkTitle').textContent=list.length?nameOf(S.thread):'Ne yapalım?';
 drawBrief(!list.length);
 const key=S.thread+'|'+list.map(j=>j.id+j.ev.length+'.'+book().items.filter(x=>x.job===j.id).map(x=>x.no+x.state).join()+'.'+j.props.map(p=>decisions.get(p.proposal)||fresh[p.proposal]).join()+board().plans.filter(p=>p.job===j.id).map(p=>p.id+p.state).join()).join('|')+'|'+[...S.open].join();
 let moved=false;
 if(changed('log',key)){moved=true;put('log',list.flatMap(j=>j.mode==='Autopilot'?[mine(j.start),pilot(j)]:j.mode==='Hedef'?goalTalk(j):talk(j)))}
 if(drawNow(list.filter(j=>!j.end)))moved=true;
 if(moved&&(down||S.seen.thread!==S.thread))box.scrollTop=box.scrollHeight;S.seen.thread=S.thread;
 drawComposer()}

function shots(e){
 const list=e.media?.length?e.media:(e.images||[e.image].filter(Boolean)).map(file=>({type:'image',name:'Görsel',file}));
 return list.length?h('div',{class:'shots'+(list.length>3?' many':'')},list.map(m=>{const v=m.type==='video',src=v?'/videos/'+m.file:'/images/'+m.file;return h('button',{type:'button',class:'shot','aria-label':m.name+' büyüt',title:m.name,onclick:()=>zoom(src,m.name,v)},h('img',{src:'/images/'+(v?m.frames[0].file:m.file),alt:m.name,loading:'lazy'}),v&&ic('play',34))})):null}
function mine(e){
 return h('div',{class:'mine'},shots(e),h('div',{class:'bubble',text:e.body}),
  h('div',{class:'tags'},h('span',{text:stamp(e.at)}),e.who!=='Kullanıcı'&&h('span',{text:e.who}),e.via&&h('span',{text:e.via}),e.phase==='Not'&&h('span',{text:'Ekip hafızasına not'}),e.web&&h('span',{text:'İnternet açık'}),e.file&&h('span',{text:'Dosya: '+e.file}),e.code&&h('span',{text:e.code+' kodu'}),e.share===false&&h('span',{text:'Özel'}),e.sourceJob&&jobs.has(e.sourceJob)&&h('span',{},'Kaynak: '+e.sourceWho)))}
const line=(text,bad)=>h('div',{class:'line'+(bad?' bad':''),text});
function talk(j){
 const out=[],sent={};
 for(const e of j.ev){
  if(e.phase==='Sırada'||e.phase==='Not')out.push(mine(e));
  else if(e.phase==='Gönderildi')sent[e.target]=e;
  else if(e.phase==='Yanıt')out.push(answer(j,e,sent[e.who]));
  else if(e.phase==='Oylama')out.push(h('div',{class:'panel'},h('b',{text:e.body.split('\n')[0]}),h('span',{class:'mut small',text:Object.entries(votes(e.body)).map(([n,v])=>n+' '+v+' oy').join(' · ')})));
  else if(e.phase==='Hata')out.push(line(e.body.startsWith(e.who)?e.body:e.who+': '+e.body,true));
  else if(e.phase==='Yerel kontrol'){if(e.body.includes('\n'))out.push(line('Panel kontrolü: '+e.body.split('\n')[0]))}
  else if(['Haber','Kayıt istedi','İnceleme','Devam','Kota','Devir','Yeniden','Sürüyor'].includes(e.phase))out.push(line(e.body));
  else if(e.phase==='Bekliyor'){if(!j.end&&e===j.ev.at(-1))out.push(line(e.body))}
  else if(e.phase==='Bitti'&&e.body.includes('beklenmeden'))out.push(line(e.body));
  else if(e.phase==='Güvenlik')out.push(heldView(e));
  else if(e.phase==='İptal')out.push(line(e.body==='Yeni mesajınla sürüyor.'?'Araya girdin, iş yeni mesajınla sürüyor.':'Bu işi durdurdun.'));
  else if(e.phase==='Kesildi')out.push(cut(j,e));
  else if(e.phase==='Ara'){if(e.body.trim())out.push(h('details',{},h('summary',{text:e.who+' · araya girince yarım kalan yanıt'}),h('div',{class:'say'},md(e.body))))}
  else if(!['Kontrol','Bitti','Oturum'].includes(e.phase))out.push(h('details',{},h('summary',{text:e.phase+' · '+e.who}),h('pre',{class:'raw',text:e.body})))}
 for(const p of j.props)if(p.pack&&!renewed.has(p.proposal))out.push(packCard(p));
 return out}
const sum=p=>p.files.reduce((s,f)=>[s[0]+f.add,s[1]+f.cut],[0,0]),plus=([a,c])=>'+'+a+' −'+c;
const CHECK={'geçti':'geçti','önceden':'yeni hata yok','hata':'yeni hata var','çalışmadı':'çalışmadı','bitmedi':'süresi doldu, bitmedi'};
const checksOf=p=>(p.checks||[]).map(c=>c.name+' '+CHECK[c.state]).join(' · ');
function packCard(p){
 return h('section',{class:'panel pack','aria-label':'Kod değişikliği'},h('div',{class:'head'},h('b',{text:p.files.length+' dosyada değişiklik'}),h('span',{class:'mut small',text:propState(p)})),
  h('ul',{},p.files.slice(0,5).map(f=>h('li',{},h('span',{text:f.path}),h('span',{class:'mut',text:f.kind==='değişti'?plus([f.add,f.cut]):f.kind}))),p.files.length>5&&h('li',{class:'mut',text:'ve '+(p.files.length-5)+' dosya daha'})),
  p.checks?.length>0&&h('p',{class:'mut small',text:checksOf(p)}),h('div',{},button(decisions.has(p.proposal)?'Kararı gör':'İncele',()=>openProp(p),decisions.has(p.proposal)?'btn':'btn main')))}
const votes=s=>Object.fromEntries([...s.matchAll(/(Codex|Claude|Gemini)(?:': | )(\d+)/g)].map(m=>[m[1],m[2]]));
function cut(j,e){
 const lastJob=ofThread(j.thread).at(-1)===j;
 return h('div',{class:'say'},line('İş yarıda kaldı. '+e.body,true),lastJob&&h('div',{},button('Devam et',async()=>{const id=await act('retry',{job:j.id});if(id)go('#job='+id)},'btn main')))}
/* Sonuç yazısı iş bittiği anda yazılır; sonradan verilen karar burada görünür */
const DECIDED={'Uygulandı':'Değişiklik onaylandı ve uygulandı.','Reddedildi':'Değişikliği reddettin, dosyalar aynı kaldı.','Geri alındı':'Değişiklik geri alındı, dosyalar önceki halinde.','Eskidi':'Kod sonradan değişti, bu öneri artık uygulanamaz.','Uyarlanıyor':'Kod değişti, panel öneriyi güncel koda uyarlıyor.','Ayrılıyor':'Seçtiğin dosyalar ayrı denetleniyor.'};
function outcome(j,e){
 const text=e.body.split('\n')[0],now=j.props.map(p=>{let id=p.proposal;while(renewed.has(id))id=renewed.get(id);return propState(data.events.find(x=>x.proposal===id)||p)});
 if(!text.includes('kararını bekliyor')||!now.length||now.includes('Bekliyor'))return text;
 return DECIDED[now.at(-1)]||text}
const heldView=e=>h('section',{class:'panel','aria-label':'Güvenlik kontrolü'},h('b',{text:'Güvenlik ve gizlilik kontrolünden geçmedi'}),h('ul',{class:'plainlist'},e.body.split('\n').slice(1).filter(Boolean).map(t=>h('li',{text:t}))));
const big=n=>n>=1e6?(n/1e6).toLocaleString('tr',{maximumFractionDigits:1})+' milyon':n>=1e3?Math.round(n/1e3).toLocaleString('tr')+' bin':String(n);
const tokenText=t=>big(t.read)+' token okudu'+(t.cached?' ('+big(t.cached)+' önbellekten)':'')+', '+big(t.wrote)+' yazdı';
function answer(j,e,sent){
 const prop=j.props.find(p=>p.who===e.who),index=data.events.indexOf(e),id=j.id+e.who+index,cmd=resumeCmd(j,e);
 return h('article',{class:'say'},h('div',{class:'name'},dot(e.who),e.who,h('small',{text:[e.step,e.model!=='CLI varsayılanı'&&e.model,e.seconds&&Math.round(e.seconds)+' sn'].filter(Boolean).join(' · ')})),
  j.start.file?h('div',{class:'rowed'},h('span',{text:prop?j.start.file+' için yeni sürüm hazırladı.':j.start.file+' için değişiklik önermedi.'}),prop&&button(decisions.has(prop.proposal)?'Kararı gör':'İncele',()=>openProp(prop),'btn')):md(e.body),wrote(e),
  e.commands&&h('details',{class:'ran'},h('summary',{text:e.commands.length+' komut çalıştırdı'+(e.commands.some(c=>c.code!==0)?', '+e.commands.filter(c=>c.code!==0).length+' tanesi hata verdi':'')}),e.commands.map(c=>h('div',{class:c.code===0?'':'bad'},h('code',{text:c.cmd}),h('small',{text:(c.code===0?'geçti':c.code==null?'yarıda kaldı':typeof c.code==='string'?c.code:'çıkış '+c.code)+' · '+c.seconds+' sn'})))),
  h('div',{class:'acts'},button('Kopyala',()=>copy(e.body)),!j.start.file&&button('Göreve çevir',()=>toTask(j.thread)),button('Ayrıntılar',()=>toggle(id),'quiet',{'aria-expanded':String(S.open.has(id))})),
  S.open.has(id)&&h('div',{class:'panel small'},h('span',{class:'mut',text:[e.model,e.tokens&&tokenText(e.tokens),sent?.effort||e.effort,sent?.resumed&&'oturum sürdü',stamp(e.at),sent?.context&&'eklenen ekip mesajı: '+sent.context.length,sent?.skipped&&'sığmayan eski kayıt: '+sent.skipped].filter(Boolean).join(' · ')}),
   sent&&h('details',{},h('summary',{text:'Ajana giden tam metin'}),h('pre',{class:'raw',text:sent.body})),
   cmd&&h('details',{},h('summary',{text:e.who+' oturumunu terminalde aç'}),h('pre',{class:'raw',text:cmd}),button('Komutu kopyala',()=>copy(cmd)))))}
/* Konuşmayı ajanın kendi terminal programında sürdüren komut */
function resumeCmd(j,e){
 const sid=!j.start.code&&/^[a-f0-9-]{36}$/.test(e.session||'')?e.session:'',tool={Claude:'claude --resume ',Codex:'codex resume ',Gemini:'agy --conversation '}[e.who];if(!sid||!tool||!data.talks)return '';
 const win=data.talks.includes('\\'),spot=[data.talks,e.project,e.who].join(win?'\\':'/');
 return (win?"Set-Location -LiteralPath '"+spot.replaceAll("'","''")+"'":"cd '"+spot.replaceAll("'","'\\''")+"'")+'\n'+tool+sid}
function wrote(e){
 const list=(noted.get(e.job+e.slot)||[]).filter(x=>x.who===e.who||x.via===e.who);if(!list.length)return null;
 const text=list.map(x=>x.entry==='durum'?'#'+x.on+' '+(x.state==='açık'?'yeniden açıldı':x.state):{karar:'karar',bulgu:'bulgu',itiraz:'itiraz',uygulama:'uygulanan karar'}[x.entry]+' #'+(x.no||x.on));
 return h('button',{type:'button',class:'quiet told',onclick:()=>go('#kararlar')},ic('note',16),'Ekibe iletildi: '+text.join(', '))}
function toggle(id){if(!S.open.delete(id))S.open.add(id);draw()}
async function copy(t){
 try{await navigator.clipboard.writeText(t)}
 catch{const f=h('textarea',{value:t,class:'hidden','aria-hidden':'true'}),was=document.activeElement;document.body.append(f);f.select();const ok=document.execCommand('copy');f.remove();was?.focus();if(!ok)return toast('Kopyalanamadı. Metni seçip Ctrl+C veya Cmd+C ile kopyala.')}
 toast('Panoya kopyalandı.')}

// Panelin okuduğu satır; aynı bilgi ekranda "İlgili karar" olarak durur
const APPLIED=/^UYGULANDI #\d+:.*$/gm;
const span=s=>s<60?Math.round(s)+' sn':Math.round(s/60)+' dk';
const AGENT_STEPS=['Planlama','Geliştirme','Düzeltme','Kod inceleme','QA'];
/* Ekip işi: hangi ajan hangi aşamayı yaptı, işi kime devretti */
function pilot(j){
 const steps=[];for(const e of j.ev){if(e.phase==='Yanıt'){const s=steps.findLast(s=>s.e.phase===e.step&&!s.a);if(s)s.a=e;continue}if(['Sırada','Kontrol','Bitti','Medium izni','Efor kararı','Oturum','Yeniden','Sürüyor','Bekliyor','Devam','Güvenlik','Sonuç','Kesildi','İptal'].includes(e.phase))continue;steps.push({e})}
 const open=steps.findIndex((s,i)=>S.open.has(j.id+'#'+i)),s=steps[open],end=j.ev.findLast(e=>['Sonuç','Kesildi','İptal'].includes(e.phase));
 const result=end&&h('div',{class:'say'},md(end.phase==='Kesildi'?'İş yarıda kaldı. '+end.body:end.phase==='İptal'?'Bu işi durdurdun.':outcome(j,end)),end.phase==='Sonuç'&&/\n\s*\S/.test(end.body)&&h('details',{},h('summary',{text:'Ajanın açıklaması'}),md(end.body.split('\n').slice(1).join('\n').replace(APPLIED,'').trim())));
 return h('section',{class:'panel','aria-label':'Ekip çalışması'},h('div',{class:'head'},h('b',{text:'Ekip çalışması'}),h('span',{class:'mut small',text:j.end?(j.end.phase==='Bitti'?'Tamamlandı':j.end.phase==='İptal'?'Durduruldu':'Yarıda kaldı'):'Sürüyor'})),
  result,
  h('ol',{class:'flow','aria-label':'Ajanlar arası akış'},steps.map((x,i)=>{
   // Kod inceleme ve QA aynı anda sürebilir; yeniden başlayan aşamanın eskisi açık sayılmaz
   const who=x.a?.who||x.e.target,left=AGENT_STEPS.includes(x.e.phase)&&!x.a&&!steps.slice(i+1).some(y=>y.e.phase===x.e.phase),now=left&&!j.end,halted=left&&!!j.end&&j.end.phase!=='Bitti';
   return h('li',{class:halted?'halt':now?'now':null,c:who||'Studio'},h('button',{type:'button','aria-expanded':String(i===open),onclick:()=>{steps.forEach((_,k)=>k!==i&&S.open.delete(j.id+'#'+k));toggle(j.id+'#'+i)}},
    dot(who||'Studio',now),h('b',{text:x.e.phase}),h('small',{text:[who||'Panel',halted?'yarım kaldı':now?'çalışıyor':x.a?.seconds&&span(x.a.seconds)].filter(Boolean).join(' · ')})))})),
  s&&h('div',{class:'say'},s.e.target&&h('div',{class:'name'},dot(s.a?.who||s.e.target),s.a?.who||s.e.target,h('small',{text:[s.a?.model,s.a?.effort,s.a?.seconds&&Math.round(s.a.seconds)+' sn'].filter(Boolean).join(' · ')})),
   ['Geliştirme','Düzeltme','Planlama'].includes(s.e.phase)&&s.a&&!(j.start.code&&s.e.phase!=='Planlama')?h('pre',{class:'raw',text:s.a.body}):s.e.target?(s.a?md(s.a.body):line('Yanıt bekleniyor.')):md(s.e.body),s.a&&wrote(s.a)),
  j.end?.phase==='Kesildi'&&j.ev.findLast(e=>e.phase==='Güvenlik')&&heldView(j.ev.findLast(e=>e.phase==='Güvenlik')),tally(j),
  h('div',{class:'rowed'},j.props.map(p=>!renewed.has(p.proposal)&&button(decisions.has(p.proposal)?p.file+' kararını gör':ask(p),()=>openProp(p),'btn')),
   j.end?.phase==='Kesildi'&&ofThread(j.thread).at(-1)===j&&button('Devam et',async()=>{const id=await act('retry',{job:j.id});if(id)go('#job='+id)},'btn main')))}

function tally(j){
 const list=book().items.filter(x=>x.type==='bulgu'&&x.job===j.id),open=list.filter(alive).length;
 return list.length>0&&h('button',{type:'button',class:'quiet told',onclick:()=>go('#kararlar')},ic('note',16),list.length+' bulgu yazıldı, '+(open?open+' tanesi açık':'hepsi kapandı'))}
const STEP={yaz:'Yazdı',oku:'Okudu',komut:'Çalıştırdı',internet:''};
const stepRow=s=>h('div',{class:'code' in s&&s.code!==0&&s.code!==null?'bad':null},STEP[s.kind]&&h('span',{class:'mut',text:'code' in s&&s.code===null?'Çalıştırıyor':STEP[s.kind]}),s.kind==='internet'?h('span',{class:'mut',text:s.text}):h('code',{text:s.text}),'code' in s&&s.code!==null&&h('small',{text:s.code===0?'geçti':typeof s.code==='string'?s.code:'çıkış '+s.code}));
function drawNow(list){
 const key=JSON.stringify(list.map(j=>[j.id,ticketOf(j)?.ticket,waitText(j),parked(j),data.idle.includes(j.id),j.ev.at(-1).phase,data.live.filter(l=>l.job===j.id).map(l=>l.who)]));
 const again=changed('now',S.thread+key);
 if(again)put('now',list.map(j=>{
  const lives=data.live.filter(l=>l.job===j.id),askT=ticketOf(j),wait=parked(j)&&!askT,stuck=stuckOf(j);
  const who=j.mode==='Autopilot'?lives.map(l=>l.who):crewOf(j);
  return h('section',{class:'panel','aria-label':'Süren iş'},h('div',{class:'head'},h('b',{text:lives.length?'Şu an çalışıyor':askT?'İznini bekliyor':wait?stuck?.why==='kotası bitti'?'Kota bekleniyor':'Sırada':'Hazırlanıyor'}),h('span',{class:'rowed'},wait&&stuck&&!data.idle.includes(j.id)&&button(WITHOUT[stuck.who]+' sürdür',()=>act('without',{job:j.id,who:stuck.who}),'btn'),data.idle.includes(j.id)&&button('Beklemeden bitir',()=>act('finish',{job:j.id}),'btn'),button('Durdur',()=>act('cancel',{job:j.id}),'btn'))),
   wait&&line(waitText(j)),!wait&&!lives.length&&!askT&&line(data.paused?waitText(j):'Bağlantı kontrol ediliyor…'),
   askT&&h('div',{class:'say'},h('span',{text:askT.target+' daha derin düşünmek istiyor. '+askT.body}),h('div',{class:'rowed'},button('Bir kez izin ver',()=>act('effort',{id:askT.ticket,choice:'medium'}),'btn main'),button('Normal devam etsin',()=>act('effort',{id:askT.ticket,choice:'low'}),'btn'))),
   (lives.length?who:[]).map(n=>h('div',{class:'say'},h('div',{class:'name'},dot(n,lives.some(l=>l.who===n)),n,h('small',{'data-job':j.id,'data-who':n,'aria-live':'off'})),h('div',{class:'did','data-steps':j.id+n,hidden:true,'aria-live':'off'}),h('div',{class:'live','data-text':j.id+n,hidden:true,tabindex:0,'aria-live':'off'}))))}));
 for(const s of $('now').querySelectorAll('[data-job]')){const j=jobs.get(s.dataset.job),phase=j.mode==='Autopilot'&&j.ev.findLast(e=>e.target===s.dataset.who)?.phase,step=phase?phase+' · ':'';const t=agentText(j,s.dataset.who);s.textContent=step+(liveOf(j.id,s.dataset.who)?.doing?t:t.toLocaleLowerCase('tr'))}
 let grew=false;
 for(const b of $('now').querySelectorAll('[data-steps]')){const l=data.live.find(l=>l.job+l.who===b.dataset.steps),key=JSON.stringify(l?.steps||[]);if(b.dataset.now!==key){b.dataset.now=key;b.hidden=!l?.steps.length;b.replaceChildren(...(l?.steps.length?[l.count>l.steps.length&&h('div',{class:'mut',text:'Önceki '+(l.count-l.steps.length)+' adım'}),...l.steps.map(stepRow)].filter(Boolean):[]));grew=true}}
 for(const b of $('now').querySelectorAll('[data-text]')){const l=data.live.find(l=>l.job+l.who===b.dataset.text),t=l?(l.size>l.text.length?'…':'')+l.text:'';if(b.dataset.now!==t){const end=b.scrollTop+b.clientHeight>=b.scrollHeight-30;b.dataset.now=t;b.replaceChildren(md(t));b.hidden=!t;if(end)b.scrollTop=b.scrollHeight;grew=true}}
 return again||grew}

/* ---- yazma kutusu ---- */
/* Bağlantı veya araştırma isteği internet iznini kendiliğinden açar; çipten kapatılabilir. Sunucudaki jobs.WEB ile aynı */
const WEB=/https?:\/\/|(?<![\p{L}\d])(www\.|[iİ]nternet|github|reddit|araştır|web.?(de|ten|den|sitesi)(?![\p{L}\d]))/iu;
const webOn=()=>S.web??WEB.test($('draft').value);
const codeOf=()=>!S.file&&S.code!==false&&data.code?.[S.project]?.name||'';
const locked=()=>!!S.thread&&ofThread(S.thread).some(j=>j.start.share===false);
const chosen=()=>activeAgents().filter(n=>S.people[n]&&(!blocked(n)||S.force[n]));
const canReply=()=>ofThread(S.thread).some(j=>j.mode!=='Not'&&(j.end||data.idle.includes(j.id)));
const steerable=j=>!!j&&j.mode==='Görev'&&!j.start.file&&!j.start.inspect&&!!liveOf(j.id)&&!!$('draft').value.trim()&&!atts().length;
const byRole=()=>S.mode===0&&S.auto&&!!rolesOf(S.project);
// Süren işi durdurmadan bekletilen mesajlar
const queueable=j=>!!j&&!!$('draft').value.trim()&&!atts().length&&!S.file;
function drawLater(){
 const list=(data.later||[]).filter(x=>x.thread===S.thread);if(!changed('later',JSON.stringify(list)+!!blocking(S.thread)))return;
 put('later',list.map((x,i)=>h('div',{class:'waitrow'},h('span',{class:'mut small',text:x.why?'Bekliyor':i?'Sonra':'Sırada'}),h('span',{class:'grow',title:x.text,text:clip(x.text,120)}),x.why&&h('span',{class:'mut small',text:x.why}),
  !blocking(S.thread)&&button('Gönder',async()=>{const id=await act('later',{do:'now',id:x.id});if(id)go('#job='+id)}),
  button('Düzenle',async()=>{const k=draftKey();if(await act('later',{do:'drop',id:x.id})){addDraft(k,x.text,'\n\n');draw();if(k===draftKey())$('draft').focus()}}),
  button(ic('x',14),()=>act('later',{do:'drop',id:x.id}),'icon',{'aria-label':'Bekleyen mesajı sil',title:'Sil'}))))}
async function sendLater(){
 const text=$('draft').value.trim(),j=blocking(S.thread);if(!queueable(j)||S.sending)return;
 const project=S.project,k=draftKey(),role=byRole(),who=role?[]:chosen();S.sending=true;drawComposer();
 try{await post('later',{do:'add',project,thread:S.thread,text,mode:MODES[S.mode][0],people:who.length||role?who:j.start.people,auto:role,share:S.share&&!locked(),code:S.code!==false,web:webOn()});
  if(k===draftKey())S.web=null;clearSent(k,text);await sync()}catch(e){hintText(e.message,true)}finally{S.sending=false;draw()}}
$('after').onclick=sendLater;
function drawComposer(){
 drawLater();$('after').hidden=!queueable(blocking(S.thread));$('after').disabled=S.sending;
 firstAgent();
 const enabled=activeAgents(),auto=S.mode===4,able=S.mode===0&&!!rolesOf(S.project),role=byRole(),busy=blocking(S.thread),who=role?[]:chosen(),pend=atts().some(a=>a.state!=='hazır');
 if(changed('mode',S.mode))put('modeButton',MODES[S.mode][0],ic('down',14));
 if(changed('people',JSON.stringify([S.mode,who,enabled,able,role,AGENTS.map(blocked)])))put('people',
  auto?h('span',{class:'mut small',text:'Önce plan hazırlanır, onayınla başlar'})
  :[able&&h('button',{type:'button',class:'pill who',c:'Studio','aria-pressed':String(role),title:'İşi, Ekip ve roller ekranında o alanın anası olan ajan alır.',onclick:()=>{S.auto=!role;keep.set('auto',S.auto);draw()}},h('span',{class:'dot'}),'Role göre'),...enabled.map(n=>h('button',{type:'button',class:'pill who',c:n,'aria-pressed':String(who.includes(n)),title:blocked(n)?n+' şu an iş alamıyor. Seçersen işini boştaki ajan devralır.':null,onclick:()=>{if(role){S.auto=false;keep.set('auto',false);for(const a of AGENTS)S.people[a]=S.force[a]=a===n}else{const on=who.includes(n);S.people[n]=!on;S.force[n]=!on}keep.set(peopleKey(),{...S.people});draw()}},h('span',{class:'dot'}),n))]
 );
 const src=data.events[S.source],priv=locked()||!S.share,code=codeOf();
 if(changed('chips',JSON.stringify([draftKey(),S.file,S.source,priv,locked(),code,webOn()])))put('chips',
  webOn()&&h('span',{class:'chip',title:'Ajanlar bu işte arama yapıp sayfa okuyabilir'},ic('globe',15),h('span',{text:'İnternet açık'}),button(ic('x',14),()=>{S.web=false;draw()},'icon',{'aria-label':'Bu işte interneti kapat'})),
  code&&h('span',{class:'chip'},ic('code',15),h('span',{text:code+' kodu'}),button(ic('x',14),()=>{S.code=false;draw()},'icon',{'aria-label':'Bu işte kodu kullanma'})),
  src&&h('span',{class:'chip'},h('span',{text:'Kaynak: '+src.who+' · '+clip(src.body,40)}),button(ic('x',14),()=>setSource(-1),'icon',{'aria-label':'Kaynağı kaldır'})),
  S.file&&h('span',{class:'chip'},ic('file',15),S.file==='+'?h('input',{type:'text',id:'newFile',value:S.newFile,placeholder:'örnek: fikirler.md','aria-label':'Yeni dosyanın adı',oninput:e=>S.newFile=e.target.value}):h('span',{text:S.file+' düzenlenecek'}),button(ic('x',14),()=>{S.file='';draw()},'icon',{'aria-label':'Dosyayı kaldır'})),
  priv&&h('span',{class:'chip'},ic('lock',15),h('span',{text:locked()?'Özel konuşma':'Bu konuşma özel olacak'}),!locked()&&button(ic('x',14),()=>{S.share=true;draw()},'icon',{'aria-label':'Ekiple paylaş'})));
 const need=S.mode===1||S.mode===2||S.mode===3?2:1,cut=steerable(busy),stop=!!busy&&!cut;
 const enough=S.mode===4||role?enabled.length>=1:who.length>=need;
 if(changed('send',stop+'|'+cut)){put('send',ic(stop?'stop':'up'));const t=stop?'Süren işi durdur':cut?'Araya gir: ajan yeni mesajına göre sürdürür':'Gönder';$('send').setAttribute('aria-label',t);$('send').title=t}
 if(changed('mic',!!voice))put('mic',ic(voice?'stop':'mic'));$('mic').setAttribute('aria-pressed',String(!!voice));
 if($('kitBox')&&changed('kit',JSON.stringify(data.kit)))put('kitBody',kitBody());
 $('send').disabled=S.sending||!stop&&!cut&&(pend||!enough);
 if(!hinted){const n=$('draft').value.length;
  $('hint').className='';$('hint').textContent=cut?'Gönderirsen ajan durur ve yeni mesajına göre sürdürür.':stop?'Bu konuşmada iş sürüyor. Yön vermek için yazabilirsin.':pend?'Dosyalar hazırlanıyor…':!enough?(need===2&&enabled.length>1?'Bu mod için en az 2 ajan seç.':need===2?'Bu mod en az 2 bağlı LLM ister (LLM Bağla menüsünden ekleyebilirsin).':'En az bir bağlı ajan seç.'):data.paused?'Sıra duraklatıldı. Mesajın bekler, sırayı açınca işlenir.':n>3000?n+' / 3500 karakter':code&&S.mode===3?'Ekip '+code+' kodunun kopyasında çalışır. Onayın olmadan gerçek kod değişmez.':code&&S.mode===0&&who.length>1?'Her ajan ayrı bir çözüm hazırlar. Birlikte yapsınlar istersen Autopilot seç.':code&&S.mode===0?'Değişiklikler önce onayına gelir.':S.mode===4?'Hedefini bir iki cümleyle yaz. Görevleri ve kimin yapacağını ekip önerir.':S.mode===3&&!S.file?'Autopilot dosya seçmezsen yeni bir taslak dosyası hazırlar. Onayın olmadan hiçbir dosya değişmez.':''}}
let hinted=false,hintTimer;
function hintText(t,bad){clearTimeout(hintTimer);hinted=!!t;$('hint').textContent=t;$('hint').className=bad?'bad':'';if(t)hintTimer=setTimeout(()=>{hinted=false;if(data)draw()},8000)}
function setSource(i){S.source=i;if(jobs.get(data.events[i]?.job)?.start.share===false)S.share=false;draw()}
function grow(){const d=$('draft');d.style.height='auto';d.style.height=Math.max(32,d.scrollHeight)+'px'}
function saveDraft(){if(S.project)storeDraft(draftKey(),$('draft').value)}
const unsaved=()=>!!team?.dirty||!!$('draft').value.trim()||!!$('newRule')?.value.trim()||S.edit>0||Object.values(attached).some(l=>l.length)||!!voice;
async function files(){if(!S.project)return null;try{const r=await fetch('/files?project='+encodeURIComponent(S.project)),list=await r.json();return r.ok&&Array.isArray(list)?list:null}catch{return null}}

async function send(isNote){
 const text=$('draft').value.trim();if(S.sending)return;if(!text)return hintText('Önce mesajını yaz.',true);
 if(!S.project){go('#kurulum');return toast('Önce bir proje oluştur.')}
 const project=S.project,k=draftKey(),list=atts(),sent=[...list],now=blocking(S.thread);
 if(now&&!isNote){if(!steerable(now))return;S.sending=true;drawComposer();
  try{const id=await post('steer',{job:now.id,text,web:webOn()});if(k===draftKey())S.web=null;clearSent(k,text);await sync();if(k===draftKey())go('#job='+id)}catch(e){hintText(e.message,true)}finally{S.sending=false;draw();loop()}return}
 if(!isNote&&sent.some(a=>a.state!=='hazır'))return hintText('Dosyaların hazırlanmasını bekle.',true);
 const x=isNote?{project,text}:{project,text,mode:MODES[S.mode][0],people:byRole()?[]:chosen(),auto:byRole(),thread:canReply()?S.thread:'',share:S.share&&!locked(),code:S.code!==false,web:webOn()};
 if(!isNote){
  if(S.source>=0)x.source=S.source;
  if(S.file&&(S.mode===0||S.mode===3)){x.file=S.file==='+'?S.newFile.trim():S.file;if(!x.file)return hintText('Yeni dosyanın adını yaz.',true)}
  if(sent.length)x.media=sent.map(a=>a.type==='image'?{type:'image',name:a.name,file:a.file}:{type:'video',name:a.name,file:a.file,seconds:a.seconds,frames:a.frames})}
 S.sending=true;drawComposer();
 try{
  const id=await post(isNote?'note':'job',x);
  const here=k===draftKey();clearSent(k,text);
  if(!isNote){for(const a of sent)discard(list,a);strip();delete aims[k];if(here){S.source=-1;S.file='';S.newFile='';S.web=null}}
  await sync();if(k===draftKey())go('#job='+id);if(isNote)toast('Not ekip hafızasına eklendi.')
 }catch(e){hintText(e.message,true)}finally{S.sending=false;draw();loop()}}
$('composer').onsubmit=e=>e.preventDefault();
$('send').onclick=()=>{const j=blocking(S.thread);if(j&&!steerable(j))act('cancel',{job:j.id});else send()};
$('draft').oninput=()=>{grow();saveDraft();hinted=false;drawComposer()};
$('draft').onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing&&(e.ctrlKey||e.metaKey||!e.shiftKey&&!keep.get('ctrlGonder',false)&&matchMedia('(pointer:fine)').matches)){e.preventDefault();if(!$('send').disabled&&(!blocking(S.thread)||steerable(blocking(S.thread))))send()}};

/* ---- görsel ve video ---- */
function strip(){
 put('strip',atts().map((a,i)=>{
  const move=k=>{const list=atts(),to=i+k;if(to<0||to>=list.length)return;list.splice(to,0,list.splice(i,1)[0]);strip();$('strip').children[to].querySelector('.pic').focus()};
  const pic=h('button',{type:'button',class:'pic','aria-label':a.name+', '+(i+1)+'. sırada. Ok tuşlarıyla sırala',onclick:()=>zoom(a.url,a.name,a.type==='video'),onkeydown:e=>{if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();move(e.key==='ArrowLeft'?-1:1)}}},a.type==='video'&&ic('play',24));
  if(a.thumb)pic.style.backgroundImage=`url("${a.thumb}")`;
  return h('div',{class:'att',draggable:'true',ondragstart:e=>{e.dataTransfer.setData('text/x-ek',String(i));e.dataTransfer.effectAllowed='move'},ondragover:e=>{if(e.dataTransfer.types.includes('text/x-ek')){e.preventDefault();e.currentTarget.classList.add('over')}},ondragleave:e=>e.currentTarget.classList.remove('over'),
   ondrop:e=>{if(!e.dataTransfer.types.includes('text/x-ek'))return;e.preventDefault();e.stopPropagation();const from=+e.dataTransfer.getData('text/x-ek'),list=atts();list.splice(i,0,list.splice(from,1)[0]);strip()}},
   pic,h('small',{text:a.state==='hazır'?a.name:a.state,title:a.name}),button(h('span',{},ic('x',14)),()=>{discard(atts(),a);strip();if(data)draw()},'x',{'aria-label':a.name+' dosyasını kaldır'}))}))}
function discard(list,a){a.gone=true;a.request?.abort();a.part?.request?.abort();URL.revokeObjectURL(a.url);const i=list.indexOf(a);if(i>=0)list.splice(i,1)}
function upload(path,body,a,progress){return new Promise((ok,no)=>{const x=new XMLHttpRequest();a.request=x;x.open('POST','/upload/'+path);x.setRequestHeader('X-Studio','1');
 if(progress)x.upload.onprogress=e=>e.lengthComputable&&progress(Math.round(100*e.loaded/e.total));
 x.onload=()=>{try{const j=JSON.parse(x.responseText);j.error?no(Error(j.error)):ok(j.id)}catch{no(Error('Yüklenemedi'))}};x.onerror=()=>no(Error('Sunucuya ulaşılamadı'));x.onabort=()=>no(Error(''));x.send(body)})}
const once=(v,name,ms=15000)=>new Promise((ok,no)=>{const t=setTimeout(()=>no(Error('Video okunamadı')),ms);v.addEventListener(name,()=>{clearTimeout(t);ok()},{once:true});v.addEventListener('error',()=>{clearTimeout(t);no(Error('Tarayıcı bu videoyu açamadı. MP4 (H.264) veya WebM dene'))},{once:true})});
/* Ajanlar video okuyamıyor. Video boyunca eşit aralıkla kare alınır, onlar gönderilir. */
async function framesOf(a){
 const v=h('video',{preload:'auto'});try{return await takeFrames(a,v)}finally{v.removeAttribute('src');v.load()}}
async function takeFrames(a,v){
 v.muted=true;const ready=once(v,'loadeddata');v.src=a.url;await ready;
 if(!isFinite(v.duration)){const s=once(v,'seeked');v.currentTime=1e7;await s}
 const long=isFinite(v.duration)?v.duration:v.currentTime;if(!long)throw Error('Video boş görünüyor');
 const n=Math.min(10,Math.max(3,Math.ceil(long/2))),scale=Math.min(1,1280/Math.max(v.videoWidth,v.videoHeight)),c=h('canvas',{width:Math.max(1,Math.round(v.videoWidth*scale)),height:Math.max(1,Math.round(v.videoHeight*scale))}),g=c.getContext('2d'),out=[];
 for(let i=0;i<n&&!a.gone&&!a.stop;i++){
  const t=long*(i+.5)/n,s=once(v,'seeked');v.currentTime=t;await s;g.drawImage(v,0,0,c.width,c.height);
  const blob=await new Promise(r=>c.toBlob(r,'image/jpeg',.86));if(!i){a.thumb=c.toDataURL('image/jpeg',.6);strip()}
  out.push({file:await upload('image',blob,a.part={}),t:Math.round(t*10)/10})}
 a.seconds=Math.round(long*10)/10;a.frames=out}
async function addFiles(files){
 if(!S.project)return toast('Önce bir proje oluştur.');
 const project=S.project,list=atts(),bad=[];
 for(const f of files){
  const type=/^image\/(png|jpeg|webp)$/.test(f.type)?'image':/^video\/(mp4|webm|quicktime)$/.test(f.type)||/\.mov$/i.test(f.name)?'video':'';
  if(!type){bad.push(f.name+': yalnızca PNG, JPG, WebP, MP4, MOV ve WebM');continue}
  if(list.length>=8){bad.push('En fazla 8 dosya eklenebilir');break}
  if(type==='video'&&list.filter(a=>a.type==='video').length>=2){bad.push('En fazla 2 video eklenebilir');continue}
  if(f.size>(type==='video'?200e6:10e6)){bad.push(f.name+': '+(type==='video'?'video en fazla 200 MB':'görsel en fazla 10 MB'));continue}
  const url=URL.createObjectURL(f),a={type,name:f.name||'Yapıştırılan görsel',url,thumb:type==='image'?url:'',state:'Yükleniyor'};list.push(a);
  const show=t=>{a.state=t;if(atts()===list)strip()};
  (async()=>{
   try{
    if(type==='image')a.file=await upload('image',f,a);
    else{let up='';const p=upload('video',f,a,n=>show(up='Yükleniyor %'+n));p.catch(()=>{a.stop=true});await framesOf(a);a.file=await p}
    show('hazır')}
   catch(e){if(!a.gone){discard(list,a);if(e.message)hintText(a.name+': '+e.message,true);if(atts()===list)strip()}}
   if(data)draw()})()}
 strip();if(data)draw();if(bad.length)hintText(bad.join(' · '),true)}
$('pick').onchange=e=>{addFiles([...e.target.files]);e.target.value=''};
addEventListener('paste',e=>{const f=[...e.clipboardData?.files||[]];if(f.length&&S.view==='sohbet'){e.preventDefault();addFiles(f)}});
let over=0;const hasFiles=e=>e.dataTransfer?.types.includes('Files');
addEventListener('dragenter',e=>{if(hasFiles(e)){over++;$('drop').hidden=false}});
addEventListener('dragleave',e=>{if(hasFiles(e)&&--over<=0){over=0;$('drop').hidden=true}});
addEventListener('dragover',e=>{if(hasFiles(e))e.preventDefault()});
addEventListener('drop',e=>{if(!hasFiles(e))return;e.preventDefault();over=0;$('drop').hidden=true;if(S.view!=='sohbet')go(S.thread?'#job='+ofThread(S.thread).at(-1).id:'#yeni');addFiles([...e.dataTransfer.files])});

/* ---- sesle yazma: kayıt bu bilgisayardaki sunucuda metne çevrilir ---- */
let voice=null,queue=Promise.resolve(),turning=0;
function wav(parts){
 const n=parts.reduce((s,p)=>s+p.length,0),b=new DataView(new ArrayBuffer(44+n*2)),w=(o,s)=>[...s].forEach((c,i)=>b.setUint8(o+i,c.charCodeAt(0)));
 w(0,'RIFF');b.setUint32(4,36+n*2,true);w(8,'WAVEfmt ');b.setUint32(16,16,true);b.setUint16(20,1,true);b.setUint16(22,1,true);b.setUint32(24,16000,true);b.setUint32(28,32000,true);b.setUint16(32,2,true);b.setUint16(34,16,true);w(36,'data');b.setUint32(40,n*2,true);
 let o=44;for(const p of parts)for(const v of p){b.setInt16(o,Math.max(-1,Math.min(1,v))*32767,true);o+=2}return b.buffer}
function voiceBar(){
 $('voice').hidden=!voice&&!turning;if($('voice').hidden)return;
 if(changed('voice',[!!voice,!!turning]))put('voice',voice&&h('span',{id:'level'},h('b')),h('span',{id:'voiceText'}),voice&&button('Vazgeç',()=>stopVoice(true)));
 $('voiceText').textContent=voice?'Dinliyorum · '+Math.floor((Date.now()-voice.at)/1000)+' sn'+(turning?' · yazıya çevriliyor':'')+' · bitince mikrofona bas':'Yazıya çevriliyor…'}
function insert(t){const d=$('draft'),i=d.selectionEnd,before=d.value.slice(0,i);d.setRangeText((before&&!/\s$/.test(before)?' ':'')+t,i,i,'end');grow();saveDraft();drawComposer()}
function cutVoice(v){
 if(!v.parts.length)return;const parts=v.parts,spoke=v.spoke,k=v.key;v.parts=[];v.size=0;v.quiet=0;v.spoke=false;if(!spoke)return;
 turning++;queue=queue.then(async()=>{try{if(v.dropped)return;const t=await post('speech',wav(parts),true);if(t&&!v.dropped){v.wrote=true;if(k===draftKey())insert(t);else addDraft(k,t,' ')}}catch(e){hintText(e.message,true)}finally{turning--;if(!voice&&!turning&&!v.wrote&&!v.dropped)hintText('Konuşma duyulmadı. Mikrofonu kontrol edip yeniden dene.',true);last.voice='';voiceBar()}})}
async function startVoice(){
 if(!data.speech)return kitSetup('ses');
 const k=draftKey();let stream;try{stream=await navigator.mediaDevices.getUserMedia({audio:{channelCount:1,echoCancellation:true,noiseSuppression:true,autoGainControl:true}})}
 catch(e){return hintText(e.name==='NotAllowedError'?'Mikrofon izni verilmedi. Tarayıcının veya sistemin mikrofon izinlerini kontrol et.':'Mikrofon bulunamadı.',true)}
 if(k!==draftKey())return stream.getTracks().forEach(t=>t.stop()); // İzin beklenirken başka konuşmaya geçildi
 const ctx=new AudioContext({sampleRate:16000}),node=ctx.createScriptProcessor(4096,1,1),v=voice={stream,ctx,node,parts:[],size:0,quiet:0,spoke:false,floor:.01,at:Date.now(),key:k,wrote:false,dropped:false};
 node.onaudioprocess=e=>{
  if(voice!==v)return;const s=new Float32Array(e.inputBuffer.getChannelData(0)),rms=Math.sqrt(s.reduce((t,x)=>t+x*x,0)/s.length);
  v.floor=Math.min(.02,rms<v.floor?rms:v.floor*1.02+.00001);const loud=rms>Math.max(.006,v.floor*2.5);
  v.parts.push(s);v.size+=s.length;v.quiet=loud?0:v.quiet+s.length;if(loud)v.spoke=true;
  if(!v.spoke&&v.size>16000){v.parts.shift();v.size-=s.length} // Baştaki sessizlik birikmez
  const b=$('level')?.firstChild;if(b)b.style.width=Math.min(100,rms*700)+'%';voiceBar();
  if(v.spoke&&(v.size>16000*4&&v.quiet>16000*.7||v.size>16000*24))cutVoice(v);
  if(Date.now()-v.at>600000)stopVoice()};
 ctx.createMediaStreamSource(stream).connect(node);node.connect(ctx.destination);voiceBar();draw();$('draft').focus()}
function stopVoice(drop){const v=voice;if(!v)return;voice=null;v.stream.getTracks().forEach(t=>t.stop());v.node.disconnect();v.ctx.close();
 if(drop)v.dropped=true;else if(v.spoke)cutVoice(v);else if(!turning&&!v.wrote)hintText('Konuşma duyulmadı. Mikrofonu kontrol edip yeniden dene.',true);voiceBar();draw()}
/* Kurulu değilse: ne kadar indirileceği söylenir, kullanıcı isterse indirilir */
const KITS={ses:['Sesle yazma','Sesle yazma hazır. Mikrofon düğmesine basıp konuşabilirsin.','Sesini bu bilgisayarda yazıya çevirir, ses kaydın dışarı gönderilmez.','Whisper modeli'],
 anlam:['Anlamına göre arama','Hazır. Ajanlar eski kayıtları aynı kelimeler geçmese de bulur.','Ajanlar ekip hafızasında ararken aynı kelimeler geçmeyen ilgili kayıtları da bulur. Kayıtların bu bilgisayardan çıkmaz.','Nomic dil modeli ve llama.cpp']};
let kitName='ses';
function kitBody(){const k=data.kit[kitName],t=KITS[kitName];if(k.able===false)return [h('p',{class:'mut',text:'Bu bilgisayarda desteklenmiyor. Arama kelimelerle çalışmayı sürdürür.'}),h('div',{class:'rowed'},button('Kapat',()=>$('kitBox').close(),'btn'))];return [
 k.ready?h('p',{text:t[1]}):h('p',{class:'mut',text:t[2]+' Bir kez '+Math.round(k.size/1e6)+' MB indirilir ('+t[3]+', Hugging Face ve GitHub).'}),
 !k.ready&&k.need&&h('p',{},'Önce Terminal’de şunu çalıştır: ',h('code',{text:k.need})),
 k.error&&h('p',{class:'wrong',role:'alert',text:k.error}),
 h('div',{class:'rowed'},!k.ready&&(k.busy?h('span',{class:'mut',role:'status',text:'İndiriliyor · %'+k.percent}):k.percent!==100&&button(k.error?'Yeniden dene':'İndir ve kur',()=>act('kit',{name:kitName}),'btn main')),button('Kapat',()=>$('kitBox').close(),'btn'))].filter(Boolean)}
function kitSetup(name){if($('kitBox'))return;kitName=name;const d=dialog('small',KITS[name][0],h('h2',{text:KITS[name][0]}),h('div',{id:'kitBody'},kitBody()));d.id='kitBox'}
let starting=false;
$('mic').onclick=async()=>{if(voice)return stopVoice();if(starting)return;starting=true;try{await startVoice()}finally{starting=false}};

/* ---- işler ---- */
const seg=(text,hash,on,n)=>h('button',{type:'button',class:'step',onclick:()=>go(hash),'aria-pressed':String(on)},text,n>0&&h('span',{class:'mut',text:n}));
function jobsFrame(){
 const n=book().items.filter(x=>alive(x)&&x.type!=='karar').length,f=openIdeas().length;
 if(changed('jobsFrame',S.tab)){last.board=last.ledger=last.jobsHead=last.ideas='';put('v-isler',h('div',{id:'jobsHead',class:'rowed'}),h('div',{id:'jobsBody'}));
  if(S.tab==='defter')put('jobsBody',h('form',{class:'rowed add',onsubmit:async e=>{e.preventDefault();const f=$('newRule'),t=f.value.trim();if(!t||f.disabled||!S.project)return;f.disabled=true;const id=await act('ledger',{project:S.project,action:'karar',text:t});f.disabled=false;if(id){f.value='';toast('Karar deftere yazıldı. Üç ajan da sıradaki işinde görecek.')}f.focus()}},
   h('input',{type:'text',id:'newRule',maxlength:400,autocomplete:'off',placeholder:'Ekibin uyacağı bir karar yaz','aria-label':'Yeni karar'}),h('button',{type:'submit',class:'btn main',text:'Karar ekle'})),h('div',{id:'ledgerList'}))}
 if(changed('jobsHead',S.tab+n+'.'+f))put('jobsHead',h('h1',{text:'İşler'}),h('div',{class:'steps grow',role:'group','aria-label':'Görünüm'},seg('Akış','#isler',S.tab==='akis'),seg('Kararlar ve bulgular','#kararlar',S.tab==='defter',n),seg('Öneriler','#oneriler',S.tab==='fikir',f)),h('button',{type:'button',class:'btn main',onclick:()=>newTalk()},ic('plus'),'Yeni iş'))}
/* Bir kaydı hangi ajanların istemi taşıdı */
function knows(x){
 const yes=AGENTS.filter(n=>x.seen[n]),no=AGENTS.filter(n=>!x.seen[n]),join=l=>l.length>1?l.slice(0,-1).join(', ')+' ve '+l.at(-1):l[0];
 return !no.length?'Üç ajan da biliyor':!yes.length?'Ajanlar sıradaki işlerinde görecek':join(no)+' sıradaki işinde görecek'}
const mark=(action,no,more={},project=S.project)=>act('ledger',{project,action,no,...more});
/* Geri al, bildirim ekrandayken proje değişse de doğru projeye gider */
function undoable(action,x,said){const p=S.project;mark(action,x.no).then(ok=>ok&&toast('#'+x.no+' '+said,'Geri al',()=>mark('aç',x.no,{},p)))}
function fixIt(x){newTalk('#'+x.no+' numaralı bulguyu düzelt: '+x.text)}
const packOf=x=>waitingProps(S.project).find(p=>p.pack&&p.job===x.job);
function entryCard(x){
 const items=book().items,against=items.filter(y=>y.type==='itiraz'&&y.on===x.no&&y.state==='açık'),mineToo=x.who==='Kullanıcı'||x.state==='onaylandı',p=x.type==='bulgu'&&x.draft&&packOf(x);
 if(S.edit===x.no&&x.type==='karar')return h('form',{class:'entry rowed',onsubmit:async e=>{e.preventDefault();const f=e.currentTarget.querySelector('input'),t=f.value.trim();if(!t)return;if(t===x.text||await mark('değiştir',x.no,{text:t})){S.edit=0;draw()}},onkeydown:e=>{if(e.key==='Escape'){S.edit=0;draw()}}},h('input',{type:'text',id:'editRule','data-no':x.no,maxlength:400,value:x.text,'aria-label':'#'+x.no+' kararının yeni hali',class:'grow'}),h('button',{type:'submit',class:'btn main',text:'Kaydet'}),button('Vazgeç',()=>{S.edit=0;draw()},'btn'));
 return h('article',{class:'entry'},h('p',{},h('span',{class:'mut',text:'#'+x.no+' '}),x.text),
  h('div',{class:'mut small',text:[x.type==='karar'&&x.who==='Kullanıcı'?(x.via?x.via+' senin mesajından aktardı':''):x.who+(x.roles.length?' · '+x.roles.join(' ve '):''),x.state==='onaylandı'&&'sen onayladın',stamp(x.at),x.trail&&trailWord(x).toLocaleLowerCase('tr'),x.state==='düzeltildi'?x.by+' düzelttiğini söylüyor, onayınla kapanır':'',x.draft&&x.state!=='düzeltildi'&&'onay bekleyen değişiklikte',knows(x)].filter(Boolean).join(' · ')}),
  against.map(y=>h('div',{class:'against'},h('p',{},h('b',{text:y.who+' itiraz etti: '}),y.text),h('div',{class:'rowed'},button(x.type==='karar'?'Karar kalsın':'Bulgu kalsın',()=>mark('kalsın',y.no),'btn'),button(x.type==='karar'?'Kararı kaldır':'Bulguyu kapat',()=>mark(x.type==='karar'?'kaldır':'kapat',x.no),'btn')))),
  h('div',{class:'acts'},x.type==='karar'?[button('Değiştir',()=>{S.edit=x.no;draw();$('editRule')?.focus()}),!against.length&&button('Kaldır',()=>undoable('kaldır',x,'kaldırıldı.'))]:[p?button('Değişikliği incele',()=>openProp(p)):x.state==='açık'&&button('Düzelttir',()=>fixIt(x)),!against.length&&button('Kapat',()=>undoable('kapat',x,'kapandı.'))],
   x.type==='karar'&&button('İzi gör',()=>trailDialog(x.no)),x.thread&&ofThread(x.thread).length>0&&button('Konuşmayı aç',()=>openThread(x.thread))))}
/* Kararın izi: karar, itirazlar, değişiklik ve kontrol. Yalnızca kayıtlı bağlar gösterilir, yoksa yok denir */
const TRAIL={uygulandı:'Uygulandı',kısmen:'Bir bölümü uygulandı',bekliyor:'Değişiklik onay bekliyor',reddedildi:'Değişiklik reddedildi','geri alındı':'Değişiklik geri alındı'};
/* Ekip o değişiklikte açık bulgu bıraktıysa karar tam uygulanmış gibi görünmez */
const bugsOf=c=>book().items.filter(x=>x.type==='bulgu'&&alive(x)&&x.job===c.job);
const trailWord=x=>TRAIL[x.trail.state]+(['uygulandı','kısmen'].includes(x.trail.state)&&x.trail.changes.some(c=>c.state==='onaylandı'&&bugsOf(c).length)?', bu işte açık bulgu var':'');
function trailDialog(no){
 const items=book().items,x=items.find(y=>y.no===no);if(!x)return;
 const step=(name,...c)=>h('li',{},h('b',{text:name}),...c.flat()),small=t=>h('p',{class:'mut small',text:t}),leave=fn=>()=>{d.close();fn()};
 const older=[];for(let y=x;y?.replaces&&older.length<20;){y=items.find(z=>z.no===y.replaces);if(y)older.push(y)}
 const newer=items.find(y=>y.replaces===no),talk_=x.source&&jobs.has(x.source)?jobs.get(x.source).thread:x.thread;
 const against=items.filter(y=>y.type==='itiraz'&&y.on===no).reverse();
 const change=c=>{const p=data.events.find(e=>e.proposal===c.proposal);return h('div',{class:'step-in'},
  h('p',{text:c.files.join(', ')}),small(c.who.join(' ve ')+' bu kararı uyguladığını bildirdi: '+c.how.replace(/^[\w./\\, -]*\.\w+ · /,'')),
  (c.missing.length>0||c.need.length>c.files.length)&&small('Bu pakette olmayan: '+[...c.need.filter(f=>!c.files.includes(f)),...c.missing].join(', ')),
  small({onaylandı:'Onayladın',reddedildi:'Reddettin','geri alındı':'Geri aldın',bekliyor:'Onayını bekliyor'}[c.state]+(c.state==='bekliyor'?'':' · '+stamp(c.at))),
  small('Kontrol: '+(c.checks.length?checksOf(c):'bu değişiklikte çalıştırılmadı')),
  bugsOf(c).map(b=>small('Açık bulgu #'+b.no+', '+b.who+': '+b.text)),
  p&&h('div',{},button('Değişikliği aç',leave(()=>openProp(p)),'btn')))};
 const d=dialog('small','Kararın izi',h('h2',{text:'Kararın izi',tabindex:-1,autofocus:true}),h('ol',{class:'trail'},
  step('Karar #'+no,h('p',{text:x.text}),small([x.who==='Kullanıcı'?'Sen verdin'+(x.via?', '+x.via+' mesajından aktardı':''):x.who+' verdi'+(x.state==='onaylandı'?', sen onayladın':''),stamp(x.at),!alive(x)&&x.state+(x.how?': '+x.how:'')].filter(Boolean).join(' · ')),
   older.map(y=>small('Önceki hali, #'+y.no+': '+y.text)),
   h('div',{class:'rowed'},talk_&&ofThread(talk_).length>0&&button('Konuşmayı aç',leave(()=>openThread(talk_)),'btn'),newer&&button('Yerine gelen: #'+newer.no,leave(()=>trailDialog(newer.no)),'btn'))),
  step('İtiraz',against.length?against.map(y=>h('div',{class:'step-in'},h('p',{text:y.who+': '+y.text}),small(y.state==='açık'?'Açık, senin kararını bekliyor':y.how||'Kapandı'))):small('İtiraz yok.')),
  step('Değişiklik ve kontrol',x.trail?[small(trailWord(x)),...x.trail.changes.slice().reverse().map(change)]:small('Bağ yok. Bu kararı uyguladığını bildiren bir değişiklik kaydedilmemiş.'))),
  h('div',{class:'rowed'},button('Kapat',()=>d.close(),'btn')));d.querySelector('h2').focus();d.scrollTop=0}
/* Bir değişikliğin uyguladığı kararlar */
const rulesOf=p=>book().items.filter(x=>x.trail?.changes.some(c=>c.proposal===p.proposal));
function drawLedger(){
 if(!books[S.project]){if(changed('ledger','bekle'))put('ledgerList',h('div',{class:'none',text:'Kararlar ve bulgular yükleniyor…'}));return}
 const {items,news}=book(),live=items.filter(alive),past=items.filter(x=>!alive(x)&&x.type!=='itiraz'),more=S.open.has('defter-gecmis'),notes=[...jobs.values()].filter(j=>j.project===S.project&&j.mode==='Not').slice(-6).reverse();
 const key=JSON.stringify([S.project,items,news,notes.map(j=>j.id),S.edit,more,waitingProps(S.project).map(p=>p.job)]);if(!changed('ledger',key))return;
 const mineToo=x=>x.who==='Kullanıcı'||x.state==='onaylandı',group=(name,list,none)=>(list.length>0||none)&&h('section',{class:'lane'},h('h2',{text:name+(list.length?' · '+list.length:'')}),list.map(entryCard),!list.length&&h('div',{class:'none',text:none}));
 const at=document.activeElement?.id,box=$('editRule'),kept=box&&+box.dataset.no===S.edit&&[box.value,box.selectionStart,box.selectionEnd]; // Yarım kalan düzenleme yenilemede silinmez
 put('ledgerList',h('div',{class:'board two'},h('div',{class:'lane'},group('Kararların',live.filter(x=>x.type==='karar'&&mineToo(x)),'Buraya yazdığın her karar, üç ajanın da sıradaki isteminde en başta yer alır.'),group('Ekibin kararları',live.filter(x=>x.type==='karar'&&!mineToo(x)))),
   h('div',{class:'lane'},group('Önemli bulgular',live.filter(x=>x.type==='bulgu'&&x.level==='önemli'),'Kod inceleme ve QA bulguları kapanana kadar burada ve her ajanın isteminde durur.'),group('Küçük bulgular',live.filter(x=>x.type==='bulgu'&&x.level!=='önemli')),
    news.length>0&&h('section',{class:'lane'},h('h2',{text:'Ajanlara bildirilen son olaylar'}),h('ul',{class:'news'},news.map(t=>h('li',{text:t})))),
    notes.length>0&&h('section',{class:'lane'},h('h2',{text:'Panel dışından gelen notlar'}),h('div',{class:'news'},notes.map(j=>button(stamp(j.start.at)+' · '+j.start.who+(j.start.via&&j.start.via!==j.start.who?', '+j.start.via:'')+' · '+clip(j.start.body,110),()=>openThread(j.thread))))))),
  past.length>0&&h('div',{class:'lane past'},h('div',{},button((more?'Geçmişi gizle':'Geçmiş')+' · '+past.length,()=>toggle('defter-gecmis'))),more&&past.map(x=>h('article',{class:'entry'},h('p',{class:'mut'},'#'+x.no+' '+x.text),h('div',{class:'mut small',text:[x.type==='karar'?'Karar':'Bulgu',x.state,x.by,x.how,x.moved&&stamp(x.moved)].filter(Boolean).join(' · ')}),h('div',{class:'acts'},button('Yeniden aç',()=>mark('aç',x.no)),x.type==='karar'&&button('İzi gör',()=>trailDialog(x.no)))))));
 const f=$('editRule');if(f&&kept)f.value=kept[0];if(f&&at==='editRule'){f.focus();if(kept)f.setSelectionRange(kept[1],kept[2])}}
/* ---- işler panosu ---- */
const pano=(action,more={},project=S.project)=>act('board',{project,action,...more});
const TEAM='Ekip',faces=n=>n===TEAM?AGENTS.map(a=>dot(a)):[dot(n)];
const todoOf=t=>board().todos.findLast(x=>x.run===t),mineOnly=l=>l.filter(x=>x.project===S.project);
const retryJob=async j=>{const id=await act('retry',{job:j.id});if(id)toast('İş kaldığı yerden sürüyor.','Konuşmayı aç',()=>go('#job='+id))};
const waitingPlans=()=>mineOnly(board().plans).filter(p=>['öneri','onaylandı','durdu'].includes(p.state));
/* Konuşma iş olarak nerede duruyor: [sütun, sıradaki adım, düğmeler] */
function stage(t){
 const list=ofThread(t),j=list.at(-1),open=list.flatMap(x=>x.props).filter(p=>!decisions.has(p.proposal)),good=open.filter(p=>fresh[p.proposal]!==false),td=todoOf(t),inPlan=td?.plan&&board().plans.find(p=>p.id===td.plan&&['onaylandı','durdu'].includes(p.state));
 if(!j.end){
  if(ticketOf(j))return ['you','Daha derin düşünmek için iznini istiyor',[button('İzni gör',()=>openThread(t),'btn main')]];
  if(!parked(j))return ['run',j.mode==='Autopilot'?'Adım: '+(j.ev.findLast(e=>e.phase!=='Yanıt')?.phase):''];
  const w=stuckOf(j);return ['wait',waitText(j),w?[button(WITHOUT[w.who]+' sürdür',()=>act('without',{job:j.id,who:w.who}),'btn')]:[]]}
 if(good.length)return ['you',good.length>1?good.length+' öneri onayını bekliyor':'Değişiklik onayını bekliyor',[button(good.length>1?good.length+' öneriyi incele':ask(good[0]),()=>openProp(good[0]),'btn main')]];
 if(open.length)return ['you',data.adapting?.includes(open[0].proposal)?'Panel değişikliği güncel koda uyarlıyor':'Kod değişti, hazırlanan değişiklik eskidi',[button('Değişikliği gör',()=>openProp(open[0]),'btn')]];
 if(j.end.phase==='Kesildi'){
  const held=j.ev.findLast(e=>e.phase==='Güvenlik'),old=Date.now()-new Date(j.end.at)>2592e5;
  return [old&&!inPlan?'done':'you',held?'Güvenlik ve gizlilik kontrolünden geçmedi, onayına gelmedi':'Yarıda kaldı. '+clip(j.end.body.replace(/Otomatik tekrar yok\.?\s*|\[\]/g,'').trim(),110),[button('Devam et',()=>retryJob(j),old&&!inPlan?'btn':'btn main'),inPlan&&button('Atla',()=>pano('atla',{id:td.id}),'btn')]]}
 const last=[...decisions].findLast(([id])=>list.some(x=>x.props.some(p=>p.proposal===id)))?.[1];
 if(inPlan&&['reddedildi','kaldı'].includes(td.state))return ['you',td.state==='kaldı'?'Bu görevi durdurdun, plan bekliyor':'Değişikliği uygulamadın, plan bekliyor',[button('Yeniden dene',()=>pano('yeniden',{id:td.id}),'btn main'),button('Atla',()=>pano('atla',{id:td.id}),'btn')]];
 return ['done',j.end.phase==='İptal'?'Durduruldu':last==='Reddet'?'Değişikliği reddettin':last==='Geri al'?'Değişikliği geri aldın':'']}
function isTask(t){
 const list=ofThread(t),j=list.at(-1);if(list.every(x=>x.mode==='Not'))return false;
 if(j.mode==='Hedef'&&board().plans.some(p=>p.thread===t))return false; // Plan kendi kartında durur
 return !j.end||!!meta(t).task||list.some(x=>x.mode==='Autopilot'||x.start.file||x.start.todo||x.props.length)||j.end.phase==='Kesildi'&&Date.now()-new Date(j.end.at)<2592e5}
async function shut(t,name){
 const j=ofThread(t).at(-1);if(!j.end&&!confirm('Bu iş sürüyor. Durdurulup kapatılsın mı?'))return;
 const p=S.project;if(await pano('arşiv',{thread:t,on:true}))toast('"'+clip(name,40)+'" kapatıldı.','Geri al',()=>pano('arşiv',{thread:t,on:false},p))}
function taskCard(t){
 const j=ofThread(t).at(-1),[lane,next,acts]=stage(t),td=todoOf(t),owner=td?.agent||(j.mode==='Autopilot'||j.mode==='Hedef'?TEAM:''),people=j.mode==='Autopilot'?[...new Set(j.ev.map(e=>e.target).filter(Boolean))]:crewOf(j);
 return h('article',{class:'task'},h('button',{type:'button',class:'open',onclick:()=>openThread(t),text:nameOf(t),title:clip(ofThread(t)[0].start.body,300)}),
  !j.end&&lane!=='you'?h('ul',{},people.map(n=>h('li',{},dot(n,!!liveOf(j.id,n)),h('span',{text:n}),h('span',{'data-job':j.id,'data-who':n})))):h('div',{class:'rowed small mut'},(owner===TEAM?activeAgents():owner?[owner]:people).map(n=>dot(n)),h('span',{text:owner||people.join(', ')}),h('span',{class:'when',text:stamp(j.ev.at(-1).at)})),
  next&&h('p',{class:'next',text:next}),
  h('div',{class:'rowed'},acts,h('span',{class:'grow'}),(j.end||lane==='wait')&&!(td?.plan&&lane==='you')&&button('Kapat',()=>shut(t,nameOf(t)),'quiet')))}
function todoCard(x){
 return h('article',{class:'task'},h('details',{},h('summary',{class:'openlike',text:x.title}),h('p',{class:'mut small pre',text:x.text})),h('div',{class:'rowed small mut'},faces(x.agent),h('span',{text:x.agent}),h('span',{class:'when',text:stamp(x.at)})),h('p',{class:'next',text:'Başlamadı'}),
  h('div',{class:'rowed'},button('Başlat',()=>pano('başlat',{id:x.id}),'btn main'),h('span',{class:'grow'}),button('Kapat',()=>pano('kapat',{id:x.id}),'quiet')))}
/* Panel dışında yapılan ve henüz bakılmamış değişiklikler tek kartta */
const outside=()=>{const seen=keep.get('dis',{})[S.project]||0;return data.events.filter(e=>e.entry==='olay'&&e.change&&e.project===S.project&&new Date(e.at)>Math.max(seen,Date.now()-3456e5))};
function outsideCard(list){
 const files=new Map();for(const e of list)for(const f of e.parts){const o=files.get(f.path)||{path:f.path,kind:f.kind,add:0,cut:0};o.add+=f.add;o.cut+=f.cut;o.kind=f.kind;files.set(f.path,o)}
 const all=[...files.values()],seen=()=>{keep.set('dis',{...keep.get('dis',{}),[S.project]:Date.now()});draw()};
 const look=async()=>{const who=activeAgents().filter(n=>!blocked(n))[0];if(!who)return toast('Şu an inceleyebilecek ajan yok.');const id=await act('job',{project:S.project,mode:'Görev',people:[who],share:true,text:'Panel dışında şu dosyalar değişti: '+all.slice(0,20).map(f=>f.path).join(', ')+'. Bu dosyaların şimdiki halini incele, gerçek hata varsa BULGU olarak yaz. Hiçbir dosyayı değiştirme.'});if(id){seen();toast(who+' inceliyor.','Konuşmayı aç',()=>go('#job='+id))}};
 return h('article',{class:'task','aria-label':'Panel dışındaki değişiklikler'},h('b',{text:'Panel dışında '+all.length+' dosya değişti'}),h('ul',{class:'files'},all.slice(0,4).map(f=>h('li',{},h('span',{text:f.path.split('/').at(-1),title:f.path}),h('span',{text:f.kind==='değişti'?plus([f.add,f.cut]):f.kind}))),all.length>4&&h('li',{},h('span',{text:'ve '+(all.length-4)+' dosya daha'}))),
  h('p',{class:'next',text:'Ekip biliyor · '+stamp(list.at(-1).at)}),h('div',{class:'rowed'},button('Farkı gör',()=>showChange(list),'btn'),button('İncelet',look,'btn'),h('span',{class:'grow'}),button('Gördüm',seen,'quiet')))}
async function showChange(list){
 const got=await Promise.all(list.slice(-8).reverse().map(async e=>{try{const r=await fetch('/pack/'+e.change);return [e,r.ok?await r.json():null]}catch{return [e,null]}}));
 const d=dialog('wideone','Panel dışındaki değişiklikler',h('div',{class:'rowed'},h('b',{class:'grow',text:'Panel dışındaki değişiklikler'}),button('Kapat',()=>d.close(),'btn')),got.map(([e,l])=>h('section',{class:'diff'},h('header',{},h('span',{text:stamp(e.at)})),l?fileDiffs(l):h('p',{class:'mut small about',text:'Fark okunamadı.'}))))}
const fileDiffs=(list,box,on)=>list.map((f,i)=>h('details',{open:list.length<4||!i},h('summary',{},box&&box(f),h('span',{class:'grow',text:f.path}),h('span',{class:'mut',text:(f.kind==='değişti'?'':f.kind+' · ')+plus([f.add,f.cut])})),f.binary?h('p',{class:'mut small about',text:'Görsel veya ikili dosya, farkı gösterilemiyor.'}):diffLines(f.diff,on,f.path)));
/* Hedef planı: önce onay, sonra ilerleme */
const SAID={bekliyor:'Sırada',sürüyor:'Yapılıyor',onayda:'Onayını bekliyor',kaldı:'Yarıda kaldı',bitti:'Bitti',atlandı:'Atlandı',kapandı:'Atlandı',reddedildi:'Uygulanmadı'};
const picker=(value,fn,label)=>h('select',{'aria-label':label,class:'slim',onchange:e=>fn(e.target.value)},[TEAM,...activeAgents()].map(n=>h('option',{value:n,text:n,selected:n===value})));
function planCard(p){
 const name=meta(p.thread).name||'Plan';
 if(p.state==='öneri'){
  if(S.plan?.id!==p.id)S.plan={id:p.id,rev:0,open:new Set(),tasks:p.tasks.map(t=>({...t}))};
  const T=S.plan,again=()=>{T.rev++;draw()};
  return h('section',{class:'panel plan','aria-label':'Onay bekleyen plan'},h('div',{class:'head'},h('b',{text:name+' · planı onayını bekliyor'}),h('span',{class:'mut small',text:p.who+' hazırladı · '+stamp(p.at)})),p.summary&&h('p',{text:p.summary}),
   h('ol',{class:'plantasks'},T.tasks.map((t,i)=>h('li',{},h('details',{open:T.open.has(i),ontoggle:e=>{e.target.open?T.open.add(i):T.open.delete(i)}},h('summary',{},h('span',{class:'no',text:i+1}),h('span',{class:'grow',text:t.title})),h('textarea',{rows:5,maxlength:3000,'aria-label':(i+1)+'. görevin açıklaması',value:t.text,oninput:e=>{t.text=e.target.value}})),picker(t.agent,v=>{t.agent=v},(i+1)+'. görevin sorumlusu'),T.tasks.length>1&&button(ic('x',14),()=>{T.tasks.splice(i,1);T.open.clear();again()},'icon',{'aria-label':(i+1)+'. görevi çıkar',title:'Çıkar'})))),
   h('p',{class:'mut small',text:'Seçtiğin ajan yazar, diğer ikisi inceler. Her görevin değişikliği ayrı ayrı onayına gelir, onaylamadan sonraki başlamaz.'}),
   h('div',{class:'rowed'},button('Planı onayla ve başlat',async()=>{if(await pano('plan',{id:p.id,tasks:T.tasks}))toast('Plan onaylandı, ilk görev başlıyor.')},'btn main'),button('Değişiklik iste',()=>{openThread(p.thread);S.mode=4;S.view='sohbet';if(!$('draft').value.trim())$('draft').value='Planda şunu değiştir: ';saveDraft();grow();draw();$('draft').focus()},'btn'),button('Vazgeç',()=>pano('vazgeç',{id:p.id}),'quiet')))}
 const last=new Map();for(const x of board().todos)if(x.plan===p.id)last.set(x.no,x);
 const list=[...last.values()].sort((a,b)=>a.no-b.no),done=list.filter(x=>['bitti','atlandı','kapandı'].includes(x.state)).length;
 return h('section',{class:'panel plan','aria-label':'Yürüyen plan'},h('div',{class:'head'},h('b',{text:name}),h('span',{class:'mut small',text:done+' / '+list.length+' görev bitti'+(p.state==='durdu'?' · duraklatıldı':'')})),
  h('div',{class:'bar',role:'img','aria-label':done+' / '+list.length},list.map(x=>h('i',{class:x.state==='bitti'?'full':['sürüyor','onayda'].includes(x.state)?'half':''}))),
  h('ol',{class:'plantasks'},list.map(x=>h('li',{class:x.state==='bitti'?'done':''},h('span',{class:'no',text:x.no}),x.run?h('button',{type:'button',class:'linklike grow',text:x.title,onclick:()=>openThread(x.run)}):h('span',{class:'grow',text:x.title,title:x.text}),faces(x.agent),h('span',{class:'mut small state',text:SAID[x.state]})))),
  h('div',{class:'rowed'},p.state==='durdu'?button('Sürdür',()=>pano('sürdür',{id:p.id}),'btn main'):button('Duraklat',()=>pano('durdur',{id:p.id}),'btn'),button('Plandan vazgeç',()=>confirm('Başlamamış görevler kaldırılsın mı? Süren iş tamamlanır.')&&pano('vazgeç',{id:p.id}),'quiet')))}
function goalTalk(j){
 const out=[mine(j.start)],p=board().plans.find(p=>p.job===j.id);
 for(const e of j.ev){if(['Kota','Devir','Yeniden','Sürüyor','Devam'].includes(e.phase))out.push(line(e.body));else if(e.phase==='Hata')out.push(line(e.who+': '+e.body,true));else if(e.phase==='İptal')out.push(line('Bu işi durdurdun.'));else if(e.phase==='Kesildi')out.push(cut(j,e))}
 if(p)out.push(h('section',{class:'panel','aria-label':'Plan'},h('div',{class:'head'},h('b',{text:p.tasks.length+' görevlik plan'}),h('span',{class:'mut small',text:({öneri:'Onayını bekliyor',onaylandı:'Yürüyor',durdu:'Duraklatıldı',bitti:'Bitti',vazgeçildi:'Vazgeçtin',yenilendi:'Yenisi hazırlandı'})[p.state]})),p.summary&&h('p',{text:p.summary}),h('ol',{class:'plainlist'},p.tasks.map(t=>h('li',{text:t.title+' · '+t.agent}))),['öneri','onaylandı','durdu'].includes(p.state)&&h('div',{},button(p.state==='öneri'?'Planı incele ve onayla':'Planı gör',()=>go('#isler'),p.state==='öneri'?'btn main':'btn'))));
 return out}
/* Sohbeti göreve çevirme */
function toTask(t){
 const name=h('input',{type:'text',maxlength:80,value:meta(t).name||'','aria-label':'Kısa ad',placeholder:'Kısa ad'}),text=h('textarea',{rows:5,maxlength:3000,'aria-label':'Yapılacak iş',value:'Bu konuşmada vardığımız sonucu uygula.'}),project=S.project;let agent=TEAM;
 const note=h('p',{class:'wrong',role:'alert',hidden:true}),save=async start=>{if(d.inert)return;if(!text.value.trim()){note.textContent='Ne yapılacağını yaz.';note.hidden=false;return text.focus()}d.inert=true;
  try{await post('board',{project,action:'görev',title:name.value.trim(),text:text.value.trim(),agent,thread:t,start})}catch(e){note.textContent=e.message;note.hidden=false;d.inert=false;return}
  d.close();await sync();toast(start?'Görev başladı.':'Görev İşler sayfasında bekliyor.','İşlere git',()=>go('#isler'))};
 const d=dialog('small','Göreve çevir',h('h2',{text:'Göreve çevir'}),h('p',{class:'mut',text:'Ajanlar bu konuşmayı okur. Değişiklik önce onayına gelir.'}),h('form',{class:'stack',onsubmit:e=>{e.preventDefault();save(true)}},name,text,h('label',{class:'rowed small'},h('span',{class:'mut',text:'Sorumlu'}),picker(TEAM,v=>{agent=v},'Sorumlu')),note,h('div',{class:'rowed'},h('button',{type:'submit',class:'btn main',text:'Şimdi başlat'}),button('İşlere ekle',()=>save(false),'btn'),button('Vazgeç',()=>d.close(),'quiet'))));(name.value?text:name).focus()}
/* Konuşma seçenekleri: ad, grup, arşiv */
let floating=null;
function closeFloat(){floating?.remove();floating=null}
document.addEventListener('pointerdown',e=>{if(floating&&!floating.contains(e.target)&&!e.target.closest('.dots'))closeFloat()});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&floating){closeFloat();e.stopPropagation()}},true);
function talkMenu(btn,t){
 const again=floating?.dataset.t===t.id;closeFloat();if(again)return;
 const go_=fn=>()=>{closeFloat();fn()};
 floating=h('div',{class:'pop free',role:'menu'},entry(null,'Adını değiştir',go_(()=>nameTalk(t))),entry(null,t.group?'Grubunu değiştir':'Gruba taşı',go_(()=>groupTalk(t))),!meta(t.id).task&&entry(null,'İşlere ekle',go_(()=>pano('iş',{thread:t.id,on:true}).then(ok=>ok&&toast('Konuşma İşler sayfasına eklendi.','İşlere git',()=>go('#isler'))))),entry(null,t.closed?'Arşivden çıkar':'Arşivle',go_(()=>t.closed?pano('arşiv',{thread:t.id,on:false}):shut(t.id,t.name))));
 floating.dataset.t=t.id;document.body.append(floating);const r=btn.getBoundingClientRect();floating.style.left=Math.max(8,Math.min(r.right-20,innerWidth-floating.offsetWidth-8))+'px';floating.style.top=Math.max(8,Math.min(r.bottom+4,innerHeight-floating.offsetHeight-8))+'px';floating.querySelector('button').focus()}
function askText(title,value,label,fn,extra){const f=h('input',{type:'text',maxlength:60,value,'aria-label':label}),d=dialog('small',title,h('h2',{text:title}),extra&&extra(v=>{d.close();fn(v)}),h('form',{class:'rowed',style:'margin-top:16px',onsubmit:e=>{e.preventDefault();const v=f.value.trim();if(!v)return f.focus();d.close();fn(v)}},f,h('button',{type:'submit',class:'btn main',text:'Kaydet'}),button('Vazgeç',()=>d.close(),'btn')));f.focus();f.select()}
const nameTalk=t=>askText('Konuşmanın adı',t.name,'Yeni ad',name=>pano('ad',{thread:t.id,name}));
const groupTalk=t=>askText('Grup',t.group||'','Grup adı',group=>pano('grup',{thread:t.id,group}),done=>{const names=[...new Set([...jobs.values()].filter(j=>j.project===S.project).map(j=>meta(j.thread).group).filter(Boolean))];return h('div',{class:'rowed',style:'margin-top:14px'},names.filter(g=>g!==t.group).map(g=>button(g,()=>done(g),'btn')),t.group&&button('Gruptan çıkar',()=>done(''),'quiet'),!names.length&&h('span',{class:'mut small',text:'Bir ad yaz, konuşma o grubun altında görünür.'}))});
function drawBoard(){
 jobsFrame();if(S.tab==='defter')return drawLedger();if(S.tab==='fikir')return drawIdeas();
 const protests=book().items.filter(x=>x.type==='itiraz'&&x.state==='açık'),threads=[...new Set([...jobs.values()].filter(j=>j.project===S.project).map(j=>j.thread))].filter(isTask).sort((a,b)=>new Date(ofThread(b).at(-1).ev.at(-1).at)-new Date(ofThread(a).at(-1).ev.at(-1).at));
 const live=threads.filter(t=>!meta(t).closed),gone=threads.filter(t=>meta(t).closed),lanes={wait:[],run:[],you:[],done:[]};for(const t of live)lanes[stage(t)[0]].push(t);
 const todos=mineOnly(board().todos).filter(x=>x.state==='bekliyor'&&!x.plan),plans=waitingPlans(),out=outside(),more=S.open.has('biten'),old=S.open.has('kapanan');
 const key=JSON.stringify([S.project,more,old,data.paused,data.held,Object.values(lanes).map(l=>l.map(t=>[t,nameOf(t),ofThread(t).at(-1).ev.length,stage(t).slice(0,2)])),data.live.map(l=>l.job+l.who),protests.map(x=>x.no),todos.map(x=>x.id),plans.map(p=>[p.id,p.state,meta(p.thread).name]),board().todos.map(x=>x.id+x.state),S.plan?.rev,out.map(e=>e.change),gone.length]);
 if(changed('board',key)){
  const protest=x=>{const on=book().items.find(y=>y.no===x.on),rule=on?.type==='karar';return h('article',{class:'task'},h('p',{},h('b',{text:x.who+' itiraz etti: '}),x.text),h('p',{class:'mut small',text:'#'+x.on+' '+(on?.text||'')}),h('div',{class:'rowed'},button(rule?'Karar kalsın':'Bulgu kalsın',()=>mark('kalsın',x.no),'btn'),button(rule?'Kararı kaldır':'Bulguyu kapat',()=>mark(rule?'kaldır':'kapat',x.on),'btn')))};
  const lane=(name,cards)=>h('section',{class:'lane'},h('h2',{text:name+' · '+cards.length}),cards);
  const you=[...protests.map(protest),...lanes.you.map(taskCard)],run=lanes.run.map(taskCard),wait=[...lanes.wait.map(taskCard),...todos.map(todoCard)],ended=lanes.done.length+out.length+gone.length>0,full=[you,run,wait].filter(l=>l.length).length;
  put('jobsBody',plans.length>0&&h('div',{class:'plans'},plans.map(planCard)),
   !plans.length&&!you.length&&h('p',{class:'mut calm',text:full?'Senden beklenen bir şey yok.':ended?'Senden beklenen veya süren bir iş yok.':'Henüz iş yok. Yeni iş ile başla, ilerleyişi burada görünür.'}),
   h('div',{class:'board'+(full+ended===1?' solo':'')},
   you.length>0&&lane('Seni bekliyor',you),run.length>0&&lane('Yapılıyor',run),wait.length>0&&lane('Bekliyor',wait),
   ended&&h('section',{class:'lane'},h('h2',{text:'Bitti'+(lanes.done.length?' · '+lanes.done.length:'')}),out.length>0&&outsideCard(out),(more?lanes.done:lanes.done.slice(0,6)).map(taskCard),lanes.done.length>6&&button(more?'Daha az göster':'Tümünü göster',()=>toggle('biten')),
    gone.length>0&&button((old?'Kapananları gizle':'Kapananlar')+' · '+gone.length,()=>toggle('kapanan')),old&&gone.map(t=>h('article',{class:'task slimtask'},h('button',{type:'button',class:'open mut',onclick:()=>openThread(t),text:nameOf(t)}),h('div',{class:'rowed'},button('Yeniden aç',()=>pano('arşiv',{thread:t,on:false}),'quiet')))))))}
 for(const s of $('v-isler').querySelectorAll('[data-job]'))s.textContent=agentText(jobs.get(s.dataset.job),s.dataset.who)}

/* ---- öneriler ---- */
const openIdeas=()=>mineOnly(board().ideas).filter(x=>x.state==='yeni'||x.state==='sonra'&&x.until*1000<Date.now());
function drawIdeas(){
 const list=openIdeas(),later=mineOnly(board().ideas).filter(x=>x.state==='sonra'&&!list.includes(x)),tour=board().tours[S.project],busy=data.digging?.includes(S.project),any=data.digging?.length>0,able=!!data.code?.[S.project],more=S.open.has('sonraki');
 if(!changed('ideas',JSON.stringify([S.project,list.map(x=>x.id),later.length,more,tour,busy,any,able,data.setup.autoIdeas])))return;
 const card=x=>h('article',{class:'entry idea'},h('h2',{text:x.title}),h('p',{text:x.why}),h('p',{class:'mut'},h('b',{text:'Faydası: '}),x.gain),h('details',{},h('summary',{text:x.file.split('/').at(-1)+' '+x.line+'. satır · '+x.size+' iş'}),h('pre',{class:'raw',text:x.quote})),
  h('div',{class:'rowed'},button('Göreve çevir',async()=>{const id=await pano('fikir',{id:x.id,choice:'görev'});if(id)toast('Görev İşler sayfasında, Bekliyor sütununda.','Şimdi başlat',()=>pano('başlat',{id}))},'btn main'),x.state==='yeni'&&button('Sonra',()=>pano('fikir',{id:x.id,choice:'sonra'}).then(ok=>ok&&toast('Bir hafta sonra yeniden gösterilecek.')),'btn'),button('İstemiyorum',()=>pano('fikir',{id:x.id,choice:'istemiyorum'}).then(ok=>ok&&toast('Bu konu bir daha önerilmeyecek.')),'btn')));
 put('jobsBody',h('div',{class:'rowed ideahead',style:'flex-wrap:wrap'},h('p',{class:'mut grow',role:'status',text:!able?'Öneri için önce projeye kod klasörü bağla.':busy?'Kod okunuyor. Birkaç dakika sürebilir, başka işler bundan etkilenmez.':(tour?'Son araştırma '+stamp(tour.at)+' · '+tour.text+'. ':'')+'Bağlı ajanlardan biri kodu okuyup geliştirme önerir. Hiçbir dosyayı değiştirmez.'}),able&&h('label',{class:'rowed small mut'},h('input',{type:'checkbox',class:'tick',checked:!!data.setup.autoIdeas,onchange:e=>act('settings',{auto_ideas:e.target.checked})}),'Boştayken günde bir kez kendiliğinden baksın'),able&&button(busy?'Araştırılıyor…':'Şimdi araştır',()=>act('ideas',{project:S.project}),'btn',{disabled:any})),
  list.length?h('div',{class:'board two'},list.map(card)):h('div',{class:'none',text:busy?'Öneriler hazırlanınca burada görünecek.':'Bekleyen öneri yok.'}),
  later.length>0&&h('div',{class:'lane past'},h('div',{},button((more?'Ertelenenleri gizle':'Ertelenenler')+' · '+later.length,()=>toggle('sonraki'))),more&&h('div',{class:'board two'},later.map(card))))}

/* ---- ekip ve roller ---- */
const rolesOf=p=>board().roles?.[p];
let team=null; // kaydedilmemiş rol düzeni
function teamOf(){
 const had=rolesOf(S.project),stamp_=JSON.stringify(had||0);
 if(team?.project!==S.project||!team.dirty&&team.from!==stamp_)team={project:S.project,from:stamp_,dirty:false,said:'',agent:team?.agent||'',areas:structuredClone(had?.areas||data.roles.areas),levels:structuredClone(had?.levels||data.roles.suggest)};
 if(!activeAgents().includes(team.agent))team.agent=activeAgents()[0]||'';
 return team}
const levelOf=(a,n)=>team.levels[a]?.[n]||0,mainOf=a=>Object.keys(team.levels[a]||{}).find(n=>levelOf(a,n)===3)||'';
function setLevel(a,n,v){
 const was=mainOf(a);team.said='';team.levels[a]={...team.levels[a],[n]:v};
 if(v===3&&was&&was!==n){team.levels[a][was]=2;team.said=team.areas.find(x=>x.id===a).name+' alanında '+was+' desteğe geçti.'}
 team.dirty=true;draw()}
function drawRoles(){
 const T=teamOf(),on=activeAgents(),names=data.roles.levels,saved=!!rolesOf(S.project),others=projects().filter(p=>p!==S.project&&rolesOf(p));
 if(!changed('roles',JSON.stringify([S.project,T,on,saved,others])))return;
 const kept=document.activeElement?.id;
 if(!S.project||!on.length)return put('v-roller',h('h1',{text:'Ekip ve roller'}),h('p',{class:'mut',text:'Önce en az bir LLM bağla ve proje oluştur.'}),button('LLM Bağla',()=>go('#kurulum'),'btn main'));
 const fresh=on.filter(n=>!T.areas.some(a=>levelOf(a.id,n))),n=T.agent;
 const note=a=>{const m=mainOf(a.id);return !m?(a.id==='lead'?'Ana yok':'Ana yok, iş tech lead\'e gider'):!on.includes(m)?m+' bağlı değil, işi '+(on.filter(x=>levelOf(a.id,x)).sort((x,y)=>levelOf(a.id,x)-levelOf(a.id,y))[0]||'tech lead')+' alır':''};
 const row=a=>{const v=levelOf(a.id,n),m=mainOf(a.id),show=h('span',{class:'level',text:names[v]});
  return h('div',{class:'role'},h('input',{type:'range',id:'rol-'+a.id,min:0,max:3,step:1,value:v,'aria-label':a.name,'aria-valuetext':names[v],oninput:e=>{show.textContent=names[e.target.value]},onchange:e=>setLevel(a.id,n,+e.target.value)}),
   h('span',{class:'grow'},h('b',{text:a.name}),h('small',{text:m&&m!==n?'Ana: '+m:note(a)})),show,
   !data.roles.areas.some(x=>x.id===a.id)?button(ic('x',14),()=>{T.areas=T.areas.filter(x=>x.id!==a.id);delete T.levels[a.id];T.dirty=true;draw()},'icon',{'aria-label':a.name+' alanını sil'}):h('span',{class:'gap'}))};
 const adds=e=>{e.preventDefault();const t=$('newArea').value.trim();if(!t)return;if(T.areas.some(a=>low(a.name)===low(t)))return toast('Bu alan zaten var.');
  if(T.areas.length>=24)return toast('En çok 24 alan olabilir.');const id='ozel-'+Date.now().toString(36);T.areas.push({id,name:t});T.levels[id]={};T.dirty=true;draw();$('rol-'+id)?.focus()};
 put('v-roller',h('h1',{text:'Ekip ve roller'}),h('p',{class:'mut',text:saved?'Bu projede işler bu düzene göre dağıtılır. Bir işte ajanı kendin seçersen o iş için senin seçimin geçerli olur.':'Aşağıdaki düzen bir öneridir. Kaydedene kadar hiçbir şey değişmez.'}),
  saved&&fresh.length>0&&h('div',{class:'panel'},h('b',{text:fresh.join(' ve ')+' için henüz rol yok'}),h('span',{class:'mut',text:'Sekmesinden kendin ayarlayabilir ya da önerilen dağılımı yükleyebilirsin.'})),
  h('div',{class:'team'},
   h('section',{class:'panel','aria-label':'Ajanın rolleri'},h('div',{class:'steps',role:'group','aria-label':'Ajan'},on.map(x=>h('button',{type:'button',class:'step',id:'ajan-'+x,'aria-pressed':String(x===n),onclick:()=>{T.agent=x;T.said='';draw()}},dot(x),x)),button(ic('plus',16),()=>go('#kurulum'),'step',{'aria-label':'LLM ekle',title:'LLM ekle'})),
    h('div',{class:'roles'},T.areas.map(row)),h('p',{class:'mut small',role:'status',text:T.said}),
    h('form',{class:'rowed',onsubmit:adds},h('input',{type:'text',class:'grow',id:'newArea',maxlength:40,autocomplete:'off',placeholder:'Kendi alanını ekle, örnek: Web sitesi','aria-label':'Yeni alan'}),h('button',{type:'submit',class:'btn',text:'Ekle'}))),
   h('section',{class:'panel','aria-label':'Kim neyi yapıyor'},h('h2',{text:'Kim neyi yapıyor?'}),
    h('div',{class:'scrollx'},h('table',{class:'matrix'},h('thead',{},h('tr',{},h('th',{scope:'col',text:'Alan'}),on.map(x=>h('th',{scope:'col'},dot(x),' '+x)))),
     h('tbody',{},T.areas.map(a=>h('tr',{},h('th',{scope:'row'},a.name,note(a)&&h('small',{class:'warn',text:note(a)})),on.map(x=>h('td',{class:'l'+levelOf(a.id,x),c:x,text:levelOf(a.id,x)?names[levelOf(a.id,x)]:'–'}))))))),
    h('p',{class:'mut small',text:'Ana işi yapar. Destek görüş verir ve en son devralır. Yedek, ananın kotası bitince ilk devralandır. Kapalı bu alanda iş almaz.'+(on.length<2?' Tek LLM bağlı olduğu için yazdığını inceleyecek başka ajan yok.':'')}))),
  h('div',{class:'rowed'},button(saved?'Değişiklikleri kaydet':'Bu düzeni kaydet',async e=>{e.target.disabled=true;if(await pano('roller',{areas:T.areas,levels:T.levels})){T.dirty=false;toast('Roller kaydedildi. Sıradaki işlerden itibaren geçerli.')}last.roles='';draw()},'btn main',{disabled:saved&&!T.dirty}),
   button('Önerilen dağılımı yükle',()=>{for(const a of data.roles.areas)T.levels[a.id]={...data.roles.suggest[a.id]};T.said='';T.dirty=true;draw()},'btn'),
   others.length>0&&h('select',{class:'slim','aria-label':'Başka projeden al',onchange:e=>{const from=rolesOf(e.target.value);if(!from)return;T.areas=structuredClone(from.areas);T.levels=structuredClone(from.levels);T.dirty=true;draw()}},h('option',{value:'',text:'Başka projeden al'}),others.map(p=>h('option',{value:p,text:p}))),
   T.dirty&&button('Vazgeç',()=>{team=null;draw()})));
 if(kept)$(kept)?.focus()}

/* ---- onaylar ---- */
const ask=p=>p.pack?'Değişikliği incele':p.file+' dosyasını incele';
// Sohbetten açılan değişiklik yanda görünür, sohbetteki yer kaybolmaz
function openProp(p){S.pick=p.proposal;S.view==='sohbet'?openPane('fark'):go('#onaylar')}
const RESULT={'Onayla':'Uygulandı','Reddet':'Reddedildi','Geri al':'Geri alındı'};
const packs=new Map(); // öneri -> dosya farkları
async function loadPack(id){
 if(packs.has(id))return;packs.set(id,null);
 try{const r=await fetch('/pack/'+id);packs.set(id,r.ok?await r.json():{error:true})}catch{packs.set(id,{error:true})}
 draw()}
/* Karar vermeden önce bilinmesi gerekenler: açık bulgular, sonradan gelen kararlar, ikinci göz */
function notesOf(e){
 const j=jobs.get(e.job),items=book().items,mine=items.filter(x=>x.type==='bulgu'&&x.draft&&x.job===e.job&&alive(x)),sent=j?.ev.findLast(x=>x.phase==='Gönderildi'&&x.target===e.who)?.at||e.at;
 return {bad:mine.filter(x=>x.level==='önemli'),small:mine.filter(x=>x.level!=='önemli'),later:propState(e)==='Bekliyor'?items.filter(x=>x.type==='karar'&&alive(x)&&(x.who==='Kullanıcı'||x.state==='onaylandı')&&new Date(x.at)>new Date(sent)):[],
  looks:data.events.filter(x=>x.ref_of===e.proposal),shot:data.events.findLast(x=>x.screen_of===e.proposal),shooting:!!data.shooting?.includes(e.proposal),looking:[...jobs.values()].find(j=>j.start.inspect===e.proposal&&!j.end)?.people[0]}}
const leftOut=new Map(); // öneri -> onaya alınmayan dosyalar
const picked=e=>e.files.map(f=>f.path).filter(p=>!leftOut.get(e.proposal)?.has(p));
const approveText=e=>{const n=e.pack?picked(e).length:1;return !e.pack||n===e.files.length?'Onayla':n?n+' dosyayı onayla':'Dosya seç'};
const listed=l=>h('ul',{},l.map(x=>h('li',{text:'#'+x.no+' '+x.text+(x.who!=='Kullanıcı'?' · '+x.who:'')})));
const propState=p=>RESULT[decisions.get(p.proposal)]||(data.splitting?.includes(p.proposal)?'Ayrılıyor':data.adapting?.includes(p.proposal)?'Uyarlanıyor':fresh[p.proposal]===false?'Eskidi':'Bekliyor');
/* Aynı ekran ya Onaylar sayfasında ya sağ panelde durur, ikisinde birden değil */
function drawApprovals(root){
 const other=$(root.id==='p-fark'?'v-onaylar':'p-fark');if(other.firstChild){other.replaceChildren();last.approvals=null}
 if([...root.querySelectorAll('form.remark textarea')].some(f=>f.value.trim())&&root.dataset.pick===S.project+S.pick){ // Yazılan yorum silinmesin, ama geçersiz kalan öneriye karar da verilmesin
  const p=data.events.find(x=>x.proposal===root.dataset.shown),foot=root.querySelector('.foot');
  if(foot&&p&&(renewed.has(p.proposal)||propState(p)!=='Bekliyor')&&!foot.dataset.old){foot.dataset.old='1';foot.inert=true;foot.firstChild.textContent='Bu değişiklik sen yazarken yenilendi veya karara bağlandı. Yorumunu kopyalayıp Vazgeç dersen güncel hali açılır.'}
  return}
 while(renewed.has(S.pick))S.pick=renewed.get(S.pick);
 const all=data.events.filter(e=>e.proposal&&e.project===S.project&&!renewed.has(e.proposal)).reverse(),wait=all.filter(p=>propState(p)==='Bekliyor'),rest=all.filter(p=>!wait.includes(p));
 let e=all.find(p=>p.proposal===S.pick)||wait[0];
 const others=projects().filter(p=>p!==S.project&&waitingProps(p).length),shutPast='gecmis'+(wait.length?'':'-kapali'),past=S.open.has(shutPast)===!!wait.length||e&&rest.includes(e),every=S.open.has('gecmis-hepsi'),older=every?rest:rest.filter((p,i)=>i<5||p===e);
 const key=JSON.stringify([root.id,S.project,e?.proposal,past,every,all.map(p=>p.proposal.slice(0,6)+propState(p)),others,e?.pack&&!!packs.get(e.proposal),e&&notesOf(e),e&&rulesOf(e).map(x=>x.no),!!running(jobs.get(e?.job)?.thread)]);if(!changed('approvals',key))return;
 const count=p=>{if(p.pack)return plus(sum(p));let a=0,d=0;for(const l of p.body.split('\n').slice(2)){if(l[0]==='+')a++;else if(l[0]==='-')d++}return '+'+a+' −'+d};
 const row=p=>h('button',{type:'button',class:'file','aria-current':p===e?'true':null,onclick:()=>{S.pick=p.proposal;draw()}},dot(p.who),h('span',{},p.file,h('small',{text:p.who+' · '+stamp(p.at)})),h('span',{text:propState(p)==='Bekliyor'?count(p):propState(p)}));
 const kids=[h('h1',{text:wait.length?wait.length+' onay bekliyor':'Onaylar'}),
  others.length>0&&h('div',{class:'rowed'},others.map(p=>button(p+' projesinde '+waitingProps(p).length+' onay var',()=>{setProject(p);draw()},'btn')))];
 if(!all.length)kids.push(h('p',{class:'mut',text:'Ajanlar bir dosyayı değiştirmek istediğinde önerileri burada görünür. Onaylamadan hiçbir dosya değişmez.'}));
 else{
  const s=e&&propState(e),j=e&&jobs.get(e.job),n=e&&notesOf(e);
  const decide=async(action,why)=>{
   if(action==='Geri al'&&!confirm(e.pack?e.files.length+' dosya bu değişiklikten önceki haline dönsün mü?':e.file+(e.revision==='new'?' kaldırılsın mı? Bu dosyayı öneri oluşturmuştu.':' önceki haline dönsün mü?')))return;
   const foot=document.querySelector('.approvals .foot');if(foot.inert)return;foot.inert=true; // Aynı öneriye iki kez karar gitmez
   const some=action==='Onayla'&&e.pack&&picked(e).length<e.files.length,ok=await act('decision',{id:e.proposal,action,why,...(some?{files:picked(e)}:{})});foot.inert=!!foot.dataset.old;if(!ok)return freshen();if(some){leftOut.delete(e.proposal);return toast('Seçtiğin dosyalar tek başına denetleniyor. Sorun yoksa uygulanır, kalanlar ayrı öneri olarak bekler.')}if(S.pick===e.proposal)S.pick='';await freshen();draw();
   if(action==='Onayla')toast(e.file+' güncellendi.','Geri al',()=>act('decision',{id:e.proposal,action:'Geri al'}).then(async ok=>{if(ok){toast(e.file+' önceki haline döndü.');await freshen();draw()}}));else toast(e.file+': '+RESULT[action].toLocaleLowerCase('tr')+'.')};
  const inspect=async()=>{const foot=document.querySelector('.approvals .foot');if(foot.inert)return;foot.inert=true;const id=await act('inspect',{id:e.proposal});foot.inert=!!foot.dataset.old;if(id)toast('İnceleme başladı. Sonucu burada görünecek.','Konuşmayı aç',()=>go('#job='+id))};
  const reject=()=>{const f=h('input',{type:'text',maxlength:300,placeholder:'Nedenini yazabilirsin','aria-label':'Ret nedeni',class:'grow'});
   const d=dialog('small','Reddet',h('h2',{text:'Reddedilsin mi?'}),h('p',{class:'mut',text:e.file+'. Bir neden yazarsan üç ajan da görür. Boş bırakabilirsin.'}),h('form',{class:'rowed',onsubmit:x=>{x.preventDefault();d.close();decide('Reddet',f.value.trim())}},f,h('button',{type:'submit',class:'btn main',text:'Reddet'}),button('Vazgeç',()=>d.close(),'btn')));f.focus()};
  kids.push(h('div',{class:'split'},h('div',{},wait.map(row),!wait.length&&h('p',{class:'mut',text:'Bekleyen öneri yok.'}),rest.length>0&&button((past?'Geçmişi gizle':'Geçmiş')+' · '+rest.length,()=>{if(past===!!wait.length)S.open.delete(shutPast);else S.open.add(shutPast);if(past&&rest.includes(e))S.pick='';draw()}),past&&older.map(row),past&&rest.length>5&&button(every?'Son beşini göster':'Tümünü göster',()=>toggle('gecmis-hepsi'))),
   h('div',{},e?[rulesOf(e).length>0&&h('div',{class:'rowed why'},h('span',{class:'mut small',text:'İlgili karar:'}),rulesOf(e).map(x=>button('#'+x.no+' '+clip(x.text,70),()=>trailDialog(x.no)))),e.warn&&h('section',{class:'notice','aria-label':'Kontrolde kalan bulgular'},h('b',{text:'Kontrolde açık bulgu kaldı'}),h('p',{text:e.warn})),!e.warn&&n.bad.length>0&&h('section',{class:'notice','aria-label':'Açık bulgular'},h('b',{text:'Bu değişiklikte açık bulgu var'}),listed(n.bad)),
     n.later.length>0&&h('details',{class:'notice',open:n.later.length<3},h('summary',{},h('b',{text:'Bu değişiklik hazırlandıktan sonra '+(n.later.length>1?n.later.length+' ':'')+'yeni karar geldi'})),listed(n.later)),
     n.small.length>0&&h('details',{class:'notice'},h('summary',{text:n.small.length+' küçük not'}),listed(n.small)),e.pack?packView(e,j,n):h('section',{class:'diff','aria-label':'Değişiklikler'},h('header',{},h('span',{text:e.file}),h('span',{class:'rowed'},/\.html$/i.test(e.file)&&button('Önizle',()=>preview(e)),button('Tam içerik',()=>dialog('','Tam içerik',h('b',{text:e.file}),h('pre',{class:'raw',text:e.proposed,style:'max-height:78vh;margin-top:12px'}))),j&&button('Konuşmayı aç',()=>openThread(j.thread)))),
     h('div',{class:'code',tabindex:0},e.body.split('\n').filter((l,i)=>i>1||!/^(---|\+\+\+)/.test(l)).map(l=>h('div',{class:l[0]==='+'?'add':l[0]==='-'?'del':l.startsWith('@@')?'at':'',text:l||' '})))),
    h('div',{class:'foot'},h('span',{class:'mut small grow',text:document.body.classList.contains('noapprove')?'Telefondan onay kapalı. Bilgisayardaki Ayarlar > Telefondan erişim bölümünden açabilirsin.':s==='Bekliyor'?(j?clip(title(j),110):'')+(j?' · ':'')+'Onayladıktan sonra geri alabilirsin.':s==='Eskidi'?(e.pack?'Kod':'Dosya')+' bu öneriden sonra değişti, artık uygulanamaz.':s==='Ayrılıyor'?'Seçtiğin dosyalar tek başına denetleniyor. Sorun yoksa birazdan uygulanır, kalanlar ayrı öneri olur.':s==='Uyarlanıyor'?'Kod değişti. Panel bu değişikliği güncel koda uyarlıyor, birazdan yenisi gelecek.':s+(vias.get(e.proposal)?' · '+vias.get(e.proposal):'')}),
     (s==='Bekliyor'||s==='Eskidi')&&button('Reddet',reject,'btn'),
     s==='Bekliyor'&&e.pack&&activeAgents().length>1&&!n.looks.length&&!n.looking&&!running(j?.thread)&&button('Başka ajana incelet',inspect,'btn'),
     (s==='Bekliyor'||s==='Eskidi')&&button(s==='Eskidi'&&e.pack?'Güncel kodla yeniden yap':reviseText(e),()=>s==='Bekliyor'&&remarksOf(e.proposal).length?sendRemarks(e):revise(e),'btn',{id:'reviseButton'}),s==='Bekliyor'&&button(approveText(e),()=>decide('Onayla'),'btn main',{id:'approve',disabled:e.pack&&!picked(e).length}),s==='Uygulandı'&&button('Geri al',()=>decide('Geri al'),'btn'))]:wait.length>0&&h('p',{class:'mut',text:'Listeden bir öneri seç.'}))))}
 const y=root.dataset.shown===(e?.proposal||'')?root.scrollTop:0;root.dataset.shown=e?.proposal||'';root.dataset.pick=S.project+S.pick;root.replaceChildren(...kids.flat().filter(Boolean));root.scrollTop=y}
const lineClass=l=>l[0]==='+'?'add':l[0]==='-'?'del':l.startsWith('@@')?'at':'';
/* Satır yorumları: gönderilene kadar yalnızca burada durur */
const remarks=new Map(),remarksOf=id=>remarks.get(id)||[];
function diffLines(t,e,path){
 if(!e)return h('div',{class:'code',tabindex:0},t.split('\n').map(l=>h('div',{class:lineClass(l),text:l||' '})));
 let a=0,b=0;const spots=[],kids=[];
 for(const l of t.split('\n')){
  const m=/^@@ -(\d+)\S* \+(\d+)/.exec(l),row=h('div',{class:lineClass(l),text:l||' '});kids.push(row);
  if(m){a=+m[1];b=+m[2];continue}if(!a&&!b||l[0]==='\\')continue;
  const spot={path,old:l[0]==='-',line:l[0]==='-'?a:b,code:l.slice(1)};if(l[0]!=='+')a++;if(l[0]!=='-')b++;
  row.classList.add('remarkable');spots.push([row,spot]);
  for(const r of remarksOf(e.proposal))if(r.path===path&&r.line===spot.line&&r.old===spot.old)kids.push(remarkView(e,r))}
 const find=new Map(spots);
 return h('div',{class:'code',tabindex:0,onclick:x=>{const row=x.target.closest('.remarkable');if(row&&find.has(row)&&!String(getSelection()))writeRemark(e,row,find.get(row))}},kids)}
function setRemarks(e,list){list.length?remarks.set(e.proposal,list):remarks.delete(e.proposal);const b=$('reviseButton');if(b)b.textContent=reviseText(e)}
const reviseText=e=>{const n=remarksOf(e.proposal).length;return n?(n>1?n+' yorumu':'Yorumu')+' gönder':'Düzeltme iste'};
const remarkView=(e,r)=>{const box=h('div',{class:'remark'},h('span',{class:'grow',text:r.text}),button(ic('x',14),()=>{setRemarks(e,remarksOf(e.proposal).filter(x=>x!==r));box.remove()},'icon',{'aria-label':'Yorumu sil'}));return box};
function writeRemark(e,row,spot){
 if(row.nextElementSibling?.matches('form.remark'))return row.nextElementSibling.querySelector('textarea').focus();
 const f=h('textarea',{rows:2,maxlength:500,placeholder:'Bu satır için ne değişsin?','aria-label':spot.path+' '+spot.line+'. satır için yorum'});
 const save=()=>{const text=f.value.trim();if(!text)return f.focus();if(renewed.has(e.proposal)||propState(e)!=='Bekliyor')return toast('Bu değişiklik artık geçerli değil. Yorumunu kopyala, Vazgeç deyince güncel hali açılır.');const r={...spot,text};setRemarks(e,[...remarksOf(e.proposal),r]);box.replaceWith(remarkView(e,r));draw()};
 f.onkeydown=x=>{if(x.key==='Escape'){x.stopPropagation();box.remove();draw()}else if(x.key==='Enter'&&!x.shiftKey&&!x.isComposing){x.preventDefault();save()}};
 const box=h('form',{class:'remark',onsubmit:x=>{x.preventDefault();save()}},f,h('div',{class:'rowed'},h('button',{type:'submit',class:'btn main',text:'Yorum ekle'}),button('Vazgeç',()=>{box.remove();draw()},'btn')));
 row.after(box);f.focus();box.scrollIntoView({block:'center'})}
async function sendRemarks(e){
 const j=jobs.get(e.job),list=remarksOf(e.proposal),who=activeAgents().includes(e.who)?e.who:activeAgents()[0];if(!j||!who)return;
 if(blocking(j.thread))return toast('Bu konuşmada iş sürüyor, bitince gönder.');
 const text='Hazırladığın değişikliğe satır yorumlarım var. Hepsini uygula:\n'+list.map((r,i)=>(i+1)+'. '+r.path+':'+r.line+(r.old?' (silinen satır)':'')+' `'+clip(r.code.trim(),100)+'`\n'+r.text).join('\n');
 if(text.length>3400)return toast('Yorumlar tek mesaja sığmıyor. Birkaçını silip iki seferde gönder.');
 const foot=document.querySelector('.approvals .foot');if(foot?.inert)return;if(foot)foot.inert=true;
 const id=await act('job',{project:e.project,text,mode:'Görev',people:[who],thread:j.thread,share:j.start.share!==false,code:true,web:false});if(foot)foot.inert=!!foot.dataset.old;
 if(id){remarks.delete(e.proposal);S.view='sohbet';go('#job='+id);loop()}}
/* Aynı değişikliğin sonraki mesajlarla yenilenmiş eski sürümleri, yeniden eskiye */
function versionsOf(e){
 const out=[],seen=new Set([e.proposal]);let grew=true;
 while(grew){grew=false;for(const [old,next] of renewed)if(seen.has(next)&&!seen.has(old)){seen.add(old);grew=true;const p=data.events.find(x=>x.proposal===old);if(p?.pack&&!p.part)out.push(p)}}
 return out.sort((a,b)=>data.events.indexOf(b)-data.events.indexOf(a))}
async function showVersion(p){
 const r=await fetch('/pack/'+p.proposal).then(r=>r.ok?r.json():null).catch(()=>null);
 const d=dialog('wideone','Önceki sürüm',h('div',{class:'rowed'},h('b',{class:'grow',text:'Önceki sürüm · '+stamp(p.at)}),button('Kapat',()=>d.close(),'btn')),r?h('section',{class:'diff'},fileDiffs(r)):h('p',{class:'mut',text:'Fark okunamadı.'}))}
const versionList=(e,list)=>h('details',{},h('summary',{text:'Önceki sürümler · '+list.length}),h('ul',{class:'plainlist'},list.map(p=>h('li',{class:'rowed'},h('span',{class:'grow',text:stamp(p.at)+' · '+p.who+' · '+p.files.length+' dosya '+plus(sum(p))}),button('Farkı gör',()=>showVersion(p),'btn'),button('Bu sürüme dön',async()=>{if(running(jobs.get(e.job)?.thread))return toast('Bu konuşmada iş sürüyor, bitince dön.');if(await act('back',{id:p.proposal})){remarks.delete(e.proposal);await freshen();draw();toast('Bekleyen değişiklik o sürüme döndü. Kodun değişmedi.')}},'btn')))));
/* Kanıt: testler, güvenlik, ikinci görüş, ekranın öncesi ve sonrası */
const verdictOf=t=>/^\W*GEÇTİ/.test(t)&&!/DÜZELT/.test(t.split('\n')[0]);
function proof(state,name,text,more){
 const body=[ic(state==='iyi'||state==='okundu'?'check':state==='kötü'?'alert':'dash',17),h('b',{text:name}),h('span',{class:'mut',text})];
 return more?h('details',{class:'proof '+state},h('summary',{},body),h('div',{class:'inner'},more)):h('div',{class:'proof '+state},body)}
function evidence(e,j,n){
 const test=(e.checks||[]).find(c=>c.name==='Testler'),ran=test&&!['çalışmadı','bitmedi'].includes(test.state)||n.shot?.shots?.length>0||e.files.every(f=>/\.(md|txt|png|jpe?g|webp|svg)$/i.test(f.path)),rows=[],g=e.guard,items=g?.items||[],scan=g?.scan||[],last=new Map();
 for(const c of e.checks||[])rows.push(proof(c.state==='hata'?'kötü':['çalışmadı','bitmedi'].includes(c.state)?'yok':'iyi',c.name,c.state==='hata'?c.new.length+' yeni hata':CHECK[c.state],c.new?.length?h('ul',{class:'plainlist'},c.new.map(t=>h('li',{text:t}))):null));
 if(!e.checks?.length)rows.push(proof('yok','Testler','Bu değişiklik için çalışan otomatik kontrol yok'));
 const good=items.filter(x=>['geçti','ilgisiz'].includes(x.state)).length,notes=scan.length>0&&h('ul',{class:'plainlist'},scan.map(x=>h('li',{text:x.file+':'+x.line+' · '+x.what})));
 rows.push(!g?proof('yok','Güvenlik ve gizlilik','Liste eklenmeden önce hazırlandı, denetlenmedi'):items.length?proof(good<items.length||scan.some(x=>x.block)?'kötü':g.note?'yok':'iyi','Güvenlik ve gizlilik',good+' / '+items.length+' madde geçti · '+g.by+(g.note?', '+g.note:'')+' baktı',h('ol',{class:'plainlist'},items.map(x=>h('li',{},h('b',{text:(GUARD[x.no-1]||x.no+'. madde')+': '}),x.state+(x.why?' · '+x.why:''))),notes)):proof(scan.some(x=>x.block)?'kötü':scan.length?'yok':'iyi','Güvenlik ve gizlilik',scan.length?scan.length+' not var':'Açıkta şifre yok, üyelik ve veriye dokunmuyor',notes||null));
 if(e.slot==='ekip'&&j)for(const x of j.ev)if(x.phase==='Yanıt'&&['Kod inceleme','QA'].includes(x.step))last.set(x.step,x);
 for(const [step,x] of last)rows.push(proof(verdictOf(x.body)?ran?'iyi':'okundu':'kötü',step,x.who+(verdictOf(x.body)?ran?' sorun bulmadı':' okudu, sorun görmedi':' düzeltilecek yer buldu'),md(x.body)));
 for(const l of n.looks){const a=jobs.get(l.job)?.ev.findLast(x=>x.phase==='Yanıt');rows.push(proof(l.good||/sorun bulmadı/.test(l.body)?'iyi':'kötü','İkinci görüş',l.body.replace(/\.$/,''),a?md(a.body):null))}
 if(n.looking)rows.push(proof('yok','İkinci görüş',n.looking+' şu an inceliyor'));
 else if(!last.size&&!n.looks.length)rows.push(proof('yok','İkinci görüş','Henüz başka ajan bakmadı'));
 const seen=e.files.some(f=>/\.(tsx|jsx)$/.test(f.path)&&!/__tests__|\.test\./.test(f.path)),shot=n.shot,able=data.screens?.includes(e.project)&&propState(e)==='Bekliyor';
 const take=able&&!n.shooting&&button(shot?'Yeniden çek':'Ekranı çek',async()=>{if(await act('shots',{id:e.proposal}))toast('Emülatörde önceki ve sonraki hali açılıyor. Birkaç dakika sürebilir.')},'btn');
 if(seen||shot)rows.push(shot?.shots?.length?h('div',{class:'screens'},shot.shots.map(x=>h('figure',{},h('figcaption',{},h('b',{text:x.name})),h('div',{class:'pair'},[['Önce',x.before],['Sonra',x.after]].map(([t,f])=>h('div',{},h('span',{class:'mut small',text:t}),f?h('button',{type:'button',class:'shot','aria-label':x.name+' '+t.toLocaleLowerCase('tr')+', büyüt',onclick:()=>zoom('/images/'+f,x.name+' · '+t)},h('img',{src:'/images/'+f,alt:x.name+' '+t.toLocaleLowerCase('tr'),loading:'lazy'})):h('span',{class:'none',text:'Bu ekran önce yoktu'}))))))):h('div',{class:'proof yok'},ic('dash',17),h('b',{text:'Ekran'}),h('span',{class:'mut',text:n.shooting?'Önceki ve sonraki hali çekiliyor…':shot?.why||(able?'Önceki ve sonraki hali henüz çekilmedi':'Bu projede ekran görüntüsü alınamıyor')}),take));
 return h('div',{class:'proofs'},!ran&&h('div',{class:'notice uyarı',role:'note'},h('b',{},ic('alert',17),'Kod çalıştırılmadı, yalnızca okundu'),h('p',{text:(test?'Testler çalıştırılamadı.':'Bu projede panelin çalıştırabildiği test yok.')+' Ajanlar kodu okuyarak değerlendirdi. Onaylamadan önce ne değiştiğine bak, uyguladıktan sonra kendin dene.'})),rows)}
const GUARD=['Açıkta şifre yok','Parola güvenli saklanıyor','Yetki sunucuda denetleniyor','Anonim kimlik gizli','Fotoğraf ve kişisel veri temiz','Gelen veri doğrulanıyor','Oturum güvenli','Deneme sınırı var'];
function packView(e,j,n){
 loadPack(e.proposal);const list=packs.get(e.proposal),waiting=propState(e)==='Bekliyor',older=waiting&&!e.part?versionsOf(e):[];
 const box=waiting&&e.files.length>1?f=>h('input',{type:'checkbox',class:'tick','aria-label':f.path+' onaya dahil',checked:!leftOut.get(e.proposal)?.has(f.path),onchange:x=>{const o=leftOut.get(e.proposal)||new Set();x.target.checked?o.delete(f.path):o.add(f.path);leftOut.set(e.proposal,o);const b=$('approve');if(b){b.textContent=approveText(e);b.disabled=!picked(e).length}}}):null;
 return h('section',{class:'diff','aria-label':'Değişiklikler'},h('header',{},h('span',{text:j?nameOf(j.thread):e.files.length+' dosyada değişiklik'}),j&&button('Konuşmayı aç',()=>openThread(j.thread))),
  h('div',{class:'about'},h('h3',{text:'Ne değişti, neden'}),e.adapted&&h('p',{class:'small',text:'Bu değişiklik hazırlandıktan sonra kod değişti. Panel ikisini birleştirdi ve kontrolleri yeniden çalıştırdı.'}),e.part&&h('p',{class:'small',text:'Seçimin sonrasında ayrılan dosyalar. Açıklama değişikliğin tamamı içindir.'}),e.body.replace(APPLIED,'').trim()?md(e.body.replace(APPLIED,'').trim()):h('p',{class:'mut',text:'Ajan açıklama yazmadı.'}),h('h3',{text:'Kanıt'}),evidence(e,j,n),e.files.some(f=>f.path.split('/').at(-1)==='package.json')&&h('p',{class:'small',text:'Paket listesi değişiyor. Onayladıktan sonra kod klasöründe npm install çalıştırman gerekir.'}),waiting&&older.length>0&&versionList(e,older),
   h('h3',{text:e.files.length+' dosya'+(box?' · istemediğinin işaretini kaldır':'')+(waiting&&j?' · yorum için satıra tıkla':'')})),
  list?.error?h('div',{class:'about rowed'},h('span',{class:'mut small',text:'Fark okunamadı.'}),button('Tekrar dene',()=>{packs.delete(e.proposal);loadPack(e.proposal);draw()})):list?fileDiffs(list,box,waiting&&j&&e):h('p',{class:'mut small about',text:'Fark yükleniyor…'}))}
function revise(e){
 if(e.pack){ // Aynı konuşma, bekleyen değişikliğin üzerinden sürer
  const stale=propState(e)==='Eskidi',t=jobs.get(e.job)?.thread;if(!t)return;S.view='sohbet';openThread(t);
  S.mode=0;for(const n of AGENTS)S.people[n]=n===e.who;const bad=notesOf(e).bad;addDraft(draftKey(),stale?'Kod bu arada değişti. Aynı işi güncel kodla yeniden yap.':bad.length?'Şu bulguları düzelt: '+bad.map(x=>'#'+x.no).join(', ')+'. ':'Şunu düzelt: ','\n\n');draw();$('draft').focus();return}
 const a=data.events.findIndex(x=>x.job===e.job&&x.who===e.who&&x.phase==='Yanıt');
 newTalk('Kaynaktaki öneride şunu düzelt: ');S.mode=0;S.file=e.file;S.source=a;if(jobs.get(e.job)?.start.share===false)S.share=false;for(const n of AGENTS)S.people[n]=n===e.who;draw()}
function preview(e){
 const f=h('iframe',{sandbox:'allow-scripts',referrerpolicy:'no-referrer',title:e.file+' önizleme',srcdoc:'<!doctype html><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'unsafe-inline\'; style-src \'unsafe-inline\'; img-src data:; base-uri \'none\'; form-action \'none\'">'+e.proposed});
 const d=dialog('preview','Taslak önizleme',h('div',{class:'rowed'},h('b',{class:'grow',text:e.file}),button('Telefon',()=>f.style.maxWidth='390px','btn'),button('Geniş',()=>f.style.maxWidth='100%','btn'),button('Kapat',()=>d.close(),'btn')),f)}

/* ---- günlük ---- */
function drawLog(){
 if(changed('logpage','1'))put('v-gunluk',h('div',{class:'rowed'},h('h1',{class:'grow',text:'Günlük'}),h('a',{class:'btn',href:'/report',download:'Rapor.md',text:'Raporu indir'})),
  h('div',{class:'rowed'},h('input',{type:'search',id:'logFind',placeholder:'Kayıtlarda ara','aria-label':'Kayıtlarda ara',style:'flex:1 1 220px',oninput:()=>draw()}),h('select',{id:'logWho','aria-label':'Kişi',style:'flex:0 1 180px',onchange:()=>draw()},['Herkes','Kullanıcı','Studio',...AGENTS].map(n=>h('option',{value:n,text:n})))),h('div',{id:'logList'}));
 const q=low($('logFind').value.trim()),w=$('logWho').value;if(!changed('logs',[data.events.length,q,w].join('|')))return;
 const list=data.events.map((e,i)=>[e,i]).filter(([e])=>(w==='Herkes'||e.who===w||e.target===w)&&(!q||low(e.title+' '+e.body).includes(q))).reverse(),open=new Set([...$('logList').querySelectorAll('details[open]')].map(d=>d.dataset.i));
 put('logList',list.slice(0,200).map(([e,i])=>h('details',{class:'rec','data-i':i,open:open.has(String(i)),ontoggle:x=>{const d=x.currentTarget;if(d.open&&!d.querySelector('.raw'))d.append(h('pre',{class:'raw',text:e.body||'İçerik yok.'}))}},h('summary',{},h('time',{text:stamp(e.at)}),h('span',{text:e.who}),h('span',{text:e.title+(e.target?' · '+e.target:'')})))),
  h('p',{class:'mut small',style:'padding-top:12px',text:list.length>200?list.length+' kayıttan son 200 tanesi. Aramayla daralt.':list.length?'':'Eşleşen kayıt yok.'}))}

/* ---- kod klasörü & yeni proje diyaloğu ---- */
function linkCode(){
 if(!S.project){go('#kurulum');return}
 const now=data.code?.[S.project],f=h('input',{type:'text',value:now?.path||'',placeholder:'~/Projelerim/Uygulama veya C:\\Projelerim\\Uygulama',style:'flex:1 1 320px'});
 const note=h('p',{class:'wrong',role:'alert',hidden:true}),project=S.project;
 const save=async v=>{try{await post('link',{project,path:v});d.close();await sync();toast(v?'Kod klasörü bağlandı.':'Kod klasörü ayrıldı.')}catch(e){note.textContent=e.message;note.hidden=false}};
 const d=dialog('small','Kod klasörü',h('h2',{text:S.project+' kod klasörü'}),h('p',{class:'mut',text:'Ajanlar bu klasörün kopyasında çalışır. Gerçek dosyalar yalnızca sen onaylayınca değişir.'}),
  h('form',{class:'rowed',onsubmit:e=>{e.preventDefault();save(f.value)}},f,h('button',{type:'submit',class:'btn main',text:now?'Kaydet':'Bağla'}),now&&button('Ayır',()=>save(''),'btn')),note);f.focus()}

/* ---- Ajan yetkisi ---- */
const ACCESS=[['oku','Yalnızca oku','Ajanlar kodu okur ve yanıt yazar, hiçbir değişiklik önermez.'],
 ['duzenle','Düzenle, onayla','Ajanlar kopyada değişiklik yapar, sen onaylayınca gerçek klasöre geçer. Komut çalıştıramazlar.'],
 ['komut','Düzenle, komut çalıştır, onayla','Ajanlar kopyada test ve komut da çalıştırıp işini kendisi dener. Değişiklikler yine senin onayını bekler.']];
function accessDialog(){
 const project=S.project,now=data.access?.[project]||'duzenle',wrong=h('p',{class:'wrong',role:'alert',hidden:true});
 const d=dialog('small','Ajan yetkisi',h('h2',{text:project+' için ajan yetkisi'}),h('div',{class:'stack'},ACCESS.map(([k,t,s])=>button([h('b',{text:t}),h('span',{class:'mut',text:s})],async()=>{try{await post('access',{project,level:k});d.close();await sync();toast('Ajan yetkisi: '+t)}catch(e){wrong.textContent=e.message;wrong.hidden=false}},'choice'+(k===now?' on':''),{'aria-pressed':String(k===now)}))),
  h('p',{class:'mut',style:'margin-top:16px',text:'Komutlar Codex’in korumalı alanında çalışır: gerçek klasörüne yazamaz ve internete çıkamaz, ama bilgisayarındaki dosyaları okuyabilir. İnternet açık işlerde Claude’a, her zaman da Gemini’ye komut kapalıdır.'+' Claude’un komutları için de Codex CLI kurulu olmalı.'}),now==='komut'&&!data.sealed&&h('p',{class:'wrong',text:'Windows Güvenlik Duvarı kapalı olduğu için komutlar şu an çalışmıyor. Windows Güvenliği’nden üç ağı da aç.'}),wrong,button('Kapat',()=>d.close(),'btn'))}

/* ---- Çalıştır: gerçek uygulamayı açar ---- */
async function runDialog(){
 const project=S.project,get=()=>fetch('/run?project='+encodeURIComponent(project)).then(r=>r.json());
 let x;try{x=await get();if(x.error)throw Error(x.error)}catch(e){return toast(e.message||'Komutlar okunamadı.')}
 const head=h('p',{class:'mut'}),wrong=h('p',{class:'wrong',role:'alert',hidden:true}),body=h('div'),log=h('div',{class:'runlog',tabindex:0,'aria-label':'Uygulama günlüğü'}),acts=h('div',{class:'rowed',style:'margin-top:16px'});
 let editing=!x.steps.length,shown='',timer;const fail=e=>{wrong.textContent=e.message;wrong.hidden=false};
 const go1=async(what,steps)=>{wrong.hidden=true;try{const id=await post('run',{project,do:what,steps});await sync();x=await get();paint(true);return id}catch(e){fail(e)}};
 const rows=()=>[...body.querySelectorAll('.runstep')].map((r,i)=>({name:x.steps[i]?.name||'',dir:r.children[0].value,cmd:r.children[1].value}));
 const row=s=>h('div',{class:'runstep'},h('input',{type:'text',value:s.dir,placeholder:'alt klasör','aria-label':'Alt klasör, boşsa projenin kendisi'}),h('input',{type:'text',value:s.cmd,placeholder:'örnek: npm run dev','aria-label':'Komut'}));
 function paint(force){
  const r=data.runs?.[project],up=r?.state==='açık'||r?.state==='açılıyor',key=JSON.stringify([r,editing]);
  if(force||key!==shown){shown=key;
   head.textContent=up?r.doing+'.':r?.state==='hata'?r.why+'.':'Gerçek kod klasöründeki uygulama açılır, onayladığın değişiklikler dahil. '+(x.android?'Emülatör kapalıysa o da açılır.':'');head.className=r?.state==='hata'?'wrong':'mut';
   if(up)editing=false;
   body.replaceChildren(...(up?[]:editing?[...x.steps,{dir:'',cmd:''}].slice(0,4).map(row):x.steps.map(s=>h('div',{class:'mut'},h('b',{text:s.name+': '}),(s.dir?s.dir+' klasöründe ':'')+s.cmd))));
   acts.replaceChildren(...[
    up?button('Durdur',()=>go1('stop'),'btn main'):editing?button('Kaydet ve çalıştır',async()=>{if(await go1('save',rows())){editing=false;go1('start')}},'btn main'):button(r?.state==='hata'?'Yeniden dene':'Çalıştır',()=>go1('start'),'btn main'),
    !up&&(editing?x.saved&&button('Kendiliğinden bul',async()=>{await go1('save',[]);editing=!x.steps.length;paint(true)},'btn'):button('Komutları düzenle',()=>{editing=true;paint(true)},'btn')),
    r?.url&&button('Önizle',()=>{box.close();openPane('onizleme')},'btn'),
    r?.url&&h('a',{class:'btn',href:r.url,target:'_blank',rel:'noopener',text:'Tarayıcıda aç'}),
    !up&&r?.phone&&button('Emülatörü kapat',()=>go1('stop'),'btn'),
    r&&r.state!=='açılıyor'&&x.log.length&&button('Günlüğü ekibe sor',()=>{box.close();compose('Uygulamayı çalıştırınca sorun çıktı. Nedenini bul ve düzelt.'+(r.why?'\nHata: '+r.why:'')+'\n\nGünlüğün sonu:\n'+x.log.slice(-40).join('\n').slice(-3000))},'btn'),
    button('Kapat',()=>box.close(),'btn')].filter(Boolean))}
  log.hidden=!x.log.length;const text=x.log.join('\n');if(log.textContent!==text){const end=log.scrollTop+log.clientHeight>=log.scrollHeight-30;log.textContent=text;if(end)log.scrollTop=log.scrollHeight}}
 const box=dialog('small','Uygulamayı çalıştır',h('h2',{text:project+' uygulaması'}),head,body,wrong,log,acts);paint(true);
 const tick=async()=>{if(!box.isConnected)return;try{await sync();x=await get();paint()}catch{}timer=setTimeout(tick,1500)};timer=setTimeout(tick,1000);
 box.addEventListener('close',()=>clearTimeout(timer));return go1}
/* ---- telefondan erişim ---- */
const REMOTE=()=>!!data?.phone?.remote;
function phoneDialog(){
 const box=h('div',{class:'stack'}),wrong=h('p',{class:'wrong',role:'alert',hidden:true});let shown='';
 const go1=async x=>{wrong.hidden=true;try{await post('phone',x);await sync();paint()}catch(e){wrong.textContent=e.message;wrong.hidden=false}};
 function paint(){const p=data.phone;if(!p||p.remote)return;const key=JSON.stringify(p);if(key===shown)return;shown=key;
  box.replaceChildren(...[
   p.on?h('p',{},'Telefonunda, aynı Wi-Fi ağındayken bu adresi aç: ',h('b',{text:p.address})):h('p',{class:'mut',text:'Aynı ev ağındaki telefonundan konuşmaları görür, mesaj yazar ve istersen onay verirsin. Ayarlar, terminal ve uygulama çalıştırma telefondan açılmaz.'}),
   !p.on&&p.why&&h('p',{class:'wrong',text:'Son erişim kapandı: '+p.why+'.'}),
   p.on&&(p.code?h('p',{},'Eşleme kodu: ',h('b',{class:'pin',text:p.code.slice(0,4)+' '+p.code.slice(4)}),h('span',{class:'mut small',text:' 5 dakika geçerli, tek kullanımlık'})):button('Yeni telefon için kod al',()=>go1({do:'code'}),'btn')),
   h('p',{class:'mut small',text:'Bağlantı şifrelenmez. Yalnızca güvendiğin ev ağında aç, kafe veya iş yeri ağında açma. Windows Güvenlik Duvarı izin sorarsa yalnızca özel ağlara izin ver. Panel kapanınca veya ağ değişince erişim kapanır.'}),
   h('label',{class:'rowed'},h('input',{type:'checkbox',checked:p.approve,onchange:e=>go1({do:'approve',on:e.target.checked})}),h('span',{text:'Telefondan onay ve reddetmeye izin ver'})),
   p.devices.length>0&&h('div',{class:'stack'},h('b',{text:'Eşlenmiş cihazlar'}),p.devices.map(d=>h('div',{class:'rowed'},h('span',{class:'grow',text:d.name+' · '+stamp(d.at*1000)}),button('Kaldır',()=>go1({do:'forget',id:d.id}),'btn')))),
   h('div',{class:'rowed'},button(p.on?'Erişimi kapat':'Erişimi aç',()=>go1({do:p.on?'off':'on'}),'btn'+(p.on?'':' main')),button('Kapat',()=>d.close(),'btn'))].filter(Boolean))}
 const d=dialog('small','Telefondan erişim',h('h2',{text:'Telefondan erişim'}),box,wrong);paint();
 const timer=setInterval(()=>d.isConnected?paint():clearInterval(timer),1000)}

/* ---- önizleme: çalışan uygulamanın sayfası panelin içinde ---- */
const LOCAL=/^http:\/\/(localhost|127\.0\.0\.1):\d+(\/|$)/;
const canShow=url=>LOCAL.test(url||'')&&new URL(url).origin!==location.origin;
function previewView(url){
 const root=new URL(url).origin,SIZE=[['Geniş',0],['Tablet',768],['Telefon',390]];let w=keep.get('previewWidth',0),now=url;
 // Sayfa kendi kökeninde çalışır: paneli okuyamaz, panele istek gönderemez, panelin adresini değiştiremez
 const frame=h('iframe',{src:url,title:'Uygulama önizlemesi',sandbox:'allow-scripts allow-same-origin allow-forms allow-modals allow-popups allow-downloads',referrerpolicy:'no-referrer'});
 const path=h('input',{type:'text',value:url.slice(root.length)||'/','aria-label':'Sayfa yolu',spellcheck:'false'}),out=h('a',{class:'btn',href:url,target:'_blank',rel:'noopener',text:'Tarayıcıda aç'});
 const open=()=>{const p=path.value.trim();let to;try{to=new URL(p||'/',root)}catch{return}if(to.origin!==root)return toast('Yalnızca '+root+' adresindeki sayfalar açılır.');now=to.href;path.value=now.slice(root.length);out.href=now;frame.src=now};
 const sizes=h('div',{class:'seg'}),paint=()=>{frame.style.width=w?w+'px':'100%';sizes.replaceChildren(...SIZE.map(([t,n])=>button(t,()=>{w=n;keep.set('previewWidth',n);paint()},'btn'+(n===w?' on':''),{'aria-pressed':String(n===w)})))};paint();
 return h('div',{class:'preview'},h('div',{class:'rowed'},h('form',{class:'rowed grow',onsubmit:e=>{e.preventDefault();open()}},h('span',{class:'mut small',text:root.slice(7)}),path),button('Yenile',open,'btn'),sizes,out),h('div',{class:'stage'},frame),
  h('p',{class:'mut small',text:'Sayfa boş kalıyorsa uygulama çerçeve içinde açılmayı engelliyor olabilir. O zaman tarayıcıda aç.'}))}

/* ---- proje kartı ---- */
async function cardDialog(){
 const project=S.project,load=()=>fetch('/card?project='+encodeURIComponent(project)).then(r=>r.json()).then(x=>{if(x.error)throw Error(x.error);return x});
 let x;try{x=await load()}catch(e){return toast(e.message||'Proje kartı açılamadı.')}
 const body=h('div',{class:'stack'}),wrong=h('p',{class:'wrong',role:'alert',hidden:true});let draft=null;
 const fail=e=>{wrong.textContent=e.message;wrong.hidden=false},send=async b=>{wrong.hidden=true;try{return await post('card',{project,mark:x.mark,...b})}catch(e){fail(e)}};
 const open=(w,name)=>async()=>{if(await send({do:'open',with:w}))toast(name+' açılıyor.')};
 const keepRows=()=>{draft=[...body.querySelectorAll('.cmdrow')].map(r=>({name:r.children[0].value,cmd:r.children[1].value,dir:r.children[2].value}))};
 const edit=list=>{draft=list;paint();const rows=body.querySelectorAll('.cmdrow');rows[rows.length-1]?.querySelector('input').focus()};
 const row=(s,i)=>h('div',{class:'cmdrow'},h('input',{type:'text',value:s.name,maxlength:30,placeholder:'Ad','aria-label':'Komutun adı'}),h('input',{type:'text',value:s.cmd,maxlength:500,spellcheck:'false',placeholder:'örnek: npm test','aria-label':'Komut'}),h('input',{type:'text',value:s.dir,spellcheck:'false',placeholder:'alt klasör','aria-label':'Alt klasör, boşsa projenin kendisi'}),button(ic('x'),()=>{keepRows();draft.splice(i,1);paint()},'icon',{'aria-label':(s.name||'Komut')+' satırını kaldır',title:'Kaldır'}));
 const line=s=>h('div',{class:'cmdline'},h('div',{class:'grow'},h('b',{text:s.name}),h('code',{text:s.cmd}),h('small',{class:'mut',text:s.dir?s.dir+' klasöründe':'projenin klasöründe'})),button('Çalıştır',async()=>{if(await send({do:'run',step:s})){d.close();openPane('terminal')}},'btn',{'aria-label':s.name+' komutunu çalıştır'}));
 function paint(){body.replaceChildren(...[
  h('div',{class:'rowed'},h('code',{class:'grow path',text:x.path}),button('Yolu kopyala',()=>copy(x.path),'btn')),
  h('div',{class:'rowed'},x.editors.map((e,i)=>button(e.name+' ile aç',open(e.id,e.name),'btn'+(i?'':' main'))),button('Klasörü aç',open('folder','Klasör'),'btn')),
  !x.editors.length&&h('p',{class:'mut small',text:'Bu bilgisayarda Cursor veya VS Code bulunamadı.'}),
  h('h3',{text:'Kayıtlı komutlar'}),
  ...(draft?[h('form',{class:'stack',onsubmit:async e=>{e.preventDefault();keepRows();if(await send({do:'save',steps:draft})){draft=null;try{x=await load()}catch(e){fail(e)}paint()}}},draft.map(row),
    h('div',{class:'rowed'},draft.length<12&&button('Satır ekle',()=>{keepRows();edit([...draft,{name:'',cmd:'',dir:''}])},'btn'),h('span',{class:'grow'}),button('Vazgeç',()=>{draft=null;wrong.hidden=true;paint()},'btn'),h('button',{type:'submit',class:'btn main',text:'Kaydet'})))]
   :[...x.commands.map(line),!x.commands.length&&h('p',{class:'mut small',text:'Sık kullandığın bir komutu kaydet, sonra tek tıkla terminalde çalıştır. Komutları yalnızca sen başlatırsın, ajanlar kullanamaz.'}),
    h('div',{class:'rowed'},x.ideas.map(s=>button([ic('plus',16),s.cmd+(s.dir?' ('+s.dir+')':'')],()=>edit([...x.commands,s]),'btn')),button(x.commands.length?'Düzenle':'Komut ekle',()=>edit(x.commands.length?x.commands.map(s=>({...s})):[{name:'',cmd:'',dir:''}]),'btn'))])
 ].filter(Boolean))}
 const d=dialog('small','Proje kartı',h('h2',{text:project}),body,wrong,h('div',{class:'rowed',style:'margin-top:16px'},h('span',{class:'grow'}),button('Kapat',()=>d.close(),'btn')));paint()}

/* ---- terminal: yalnızca kullanıcı yazar ---- */
/* Görünürken yenilenir; gizlenince komut ve yazılan satır durur, yeniden açılınca kaldığı yerden sürer */
function terminalView(project){
 let rev=-1,x={running:false,past:[]},timer,at=0,on=false,y=0,low=true,sending=false,asked=0,got=0;
 const get=()=>fetch('/terminal?project='+encodeURIComponent(project)+'&rev='+rev).then(r=>r.json()).then(r=>{if(r.error)throw Error(r.error);return r});
 const where=h('span',{class:'mut small grow'}),log=h('div',{class:'runlog term',tabindex:0,role:'log','aria-label':'Terminal çıktısı'}),input=h('input',{type:'text',autocomplete:'off',spellcheck:'false','aria-label':'Komut'}),wrong=h('p',{class:'wrong',role:'alert',hidden:true});
 const stop=button('Durdur',()=>go1('stop'),'btn');
 const seen=()=>log.offsetParent!==null;log.onscroll=()=>{if(seen()){y=log.scrollTop;low=y+log.clientHeight>=log.scrollHeight-30}};
 const load=async()=>{const n=++asked,now=await get();if(n<got)return;got=n;x=now; // Geç gelen eski yanıt yenisini ezmez
  const was=where.textContent;if(x.text!==null||was!==x.cwd){const end=log.scrollTop+log.clientHeight>=log.scrollHeight-30||rev<0;where.textContent=x.cwd;if(x.text!==null)log.textContent=x.text||'Komutlar projenin gerçek kod klasöründe, senin yetkinle çalışır. Ajanlar bu terminali kullanamaz.';if(end)log.scrollTop=log.scrollHeight}rev=x.rev;stop.disabled=!x.running;input.placeholder=x.running?'Program soru sorarsa cevabını yaz':'Komut yaz, Enter ile çalıştır'};
 const go1=async(what,text)=>{wrong.hidden=true;try{await post('terminal',{project,do:what,text});await load();return true}catch(e){wrong.textContent=e.message;wrong.hidden=false}};
 const root=h('div',{class:'termbox'},h('div',{class:'rowed'},where,stop),log,h('form',{onsubmit:async e=>{e.preventDefault();const t=input.value,was=x.running;if(sending||!was&&!t.trim())return;
  sending=true;try{await load();
  if(x.running!==was){wrong.textContent=was?'Program bu arada bitti, yazdığın gönderilmedi. Komut olarak çalıştırmak için yeniden Enter\'a bas.':'Bu arada bir komut çalışıyor, yazdığın gönderilmedi. Ona cevap olarak göndermek için yeniden Enter\'a bas.';wrong.hidden=false;return}
  input.value='';at=0;if(await go1(was?'say':'run',t))tick();else if(!input.value)input.value=t
  }catch(e){wrong.textContent=e.message;wrong.hidden=false}finally{sending=false}}},input),wrong,
  h('div',{class:'rowed'},button('Çıktıyı ekibe sor',()=>{const t=log.textContent.slice(-3000);if(rev<1||!t.trim())return;compose('Terminal çıktısına bak, sorunu bul ve düzelt.\n\n'+t)},'btn')));
 input.onkeydown=e=>{if(e.key==='ArrowUp'||e.key==='ArrowDown'){const p=x.past;if(!p.length)return;e.preventDefault();at=Math.max(0,Math.min(p.length,at+(e.key==='ArrowUp'?1:-1)));input.value=at?p[p.length-at]:''}
  else if(e.key==='c'&&e.ctrlKey&&x.running&&input.selectionStart===input.selectionEnd){e.preventDefault();go1('stop')}};
 const tick=async()=>{clearTimeout(timer);if(!seen()){on=false;return}on=true;try{await load();wrong.dataset.net&&(wrong.hidden=true,delete wrong.dataset.net)}catch(e){wrong.textContent=e.message||'Terminal okunamadı.';wrong.hidden=false;wrong.dataset.net='1'}clearTimeout(timer);timer=setTimeout(tick,x.running?300:1500)};
 return Object.assign(root,{wake(){if(!on)tick()},start:()=>input.focus(),back(){log.scrollTop=low?log.scrollHeight:y}})}

/* ---- sağ panel: sohbetin yanında değişiklikler, terminal ve önizleme ---- */
const PANES=[['fark','Değişiklikler'],['terminal','Terminal'],['onizleme','Önizleme']];
const narrow=matchMedia('(max-width:1000px)'),P={on:!narrow.matches&&keep.get('pane',false),tab:keep.get('paneTab','fark'),from:null,terms:new Map()};
/* Genişlik değişince sohbette okunan yer aynı kalsın */
function holdSpot(change){
 const box=$('scroll');if(S.view!=='sohbet'||!box.clientHeight)return change();
 const end=box.scrollTop+box.clientHeight>=box.scrollHeight-60,top=box.getBoundingClientRect().top,el=[...$('log').children,...$('now').children].find(x=>x.getBoundingClientRect().bottom>top);
 const a=el?.getBoundingClientRect(),part=a&&a.height?(top-a.top)/a.height:0;change();
 if(end)box.scrollTop=box.scrollHeight;else if(el?.isConnected){const b=el.getBoundingClientRect();box.scrollTop+=b.top+(part>0?part*b.height:top-a.top)-top}}
function openPane(tab){
 if(REMOTE())tab='fark';if(!$('pane').contains(document.activeElement)&&!P.on)P.from=document.activeElement;
 P.on=true;P.tab=tab;keep.set('pane',true);keep.set('paneTab',tab);holdSpot(draw);
 const view=tab==='terminal'&&P.terms.get(S.project);view&&view.isConnected?view.start():$('tab-'+tab)?.focus()}
function closePane(){
 P.on=false;keep.set('pane',false);holdSpot(draw);
 const back=P.from?.isConnected&&P.from!==document.body&&P.from.offsetParent?P.from:!$('showPane').hidden?$('showPane'):$('draft');P.from=null;back.focus({preventScroll:true})}
function drawPane(){
 const remote=REMOTE(),tab=remote?'fark':P.tab,show=P.on&&!!S.project&&!data.setup?.needsOnboarding&&!(tab==='fark'&&S.view==='onaylar'),code=!!data.code?.[S.project],r=data.runs?.[S.project];
 $('pane').hidden=!show;$('showPane').hidden=P.on||remote||!S.project||S.view!=='sohbet';setInert();
 if(!show)return;
 if(changed('paneTabs',[tab,remote]))put('paneTabs',PANES.filter(([k])=>!remote||k==='fark').map(([k,t])=>h('button',{type:'button',class:'seg1',role:'tab',id:'tab-'+k,'aria-selected':String(k===tab),'aria-controls':'p-'+k,tabindex:k===tab?0:-1,text:t,onclick:()=>openPane(k)})));
 for(const [k] of PANES)$('p-'+k).hidden=k!==tab;
 if(tab==='fark')return drawApprovals($('p-fark'));
 if(tab==='terminal'){
  if(changed('paneTerm',[S.project,code])){
   if(code&&!P.terms.has(S.project))P.terms.set(S.project,terminalView(S.project));
   put('p-terminal',code?P.terms.get(S.project):noCode('Terminal projenin kod klasöründe çalışır.'));P.terms.get(S.project)?.back()}
  return P.terms.get(S.project)?.wake()}
 // Aynı adres için çerçeve yeniden kurulmaz; uygulamadaki sayfa yerinde kalır
 if(changed('panePreview',[S.project,code,r?.url,r?.state,r?.phone]))put('p-onizleme',!code?noCode('Önizleme için önce kod klasörü gerekir.'):canShow(r?.url)?previewView(r.url):h('div',{class:'stack'},h('p',{class:'mut',text:r?.phone?'Bu uygulama emülatörde açık, panelin içinde gösterilemiyor.':r?.state==='açılıyor'?'Uygulama açılıyor, hazır olunca burada görünecek.':r?.state==='açık'?'Uygulama çalışıyor ama açılacak bir sayfa adresi vermedi.':'Uygulama çalışmıyor. Çalıştırınca sayfası burada açılır.'}),h('div',{},button('Uygulama penceresi',()=>$('runButton').click(),'btn'))))}
const noCode=t=>h('div',{class:'stack'},h('p',{class:'mut',text:t+' Bu projeye henüz klasör bağlı değil.'}),h('div',{},button('Kod klasörü bağla',linkCode,'btn')));
narrow.addEventListener('change',()=>data&&draw());
// Komutlar bir kez görülüp başlatıldıktan sonra düğme uygulamayı doğrudan açar
$('runButton').onclick=async()=>{const p=S.project,r=data.runs?.[p],known=keep.get('ran.'+p,false);rail(false);const run=await runDialog();if(run&&known&&(!r||r.state==='durdu'))run('start');if(run)keep.set('ran.'+p,true)};

function newProjectDialog(){
 const f=h('input',{type:'text',maxlength:48,placeholder:'Proje adı'}),code=h('input',{type:'text',placeholder:'Kod klasörü tam yolu (isteğe bağlı)'}),note=h('p',{class:'wrong',role:'alert',hidden:true});
 const d=dialog('small','Yeni proje',h('h2',{text:'Yeni proje oluştur'}),h('form',{class:'stack',onsubmit:async e=>{
  e.preventDefault();
  try{const created=await post('projects/add',{name:f.value.trim(),path:code.value.trim()});d.close();await sync();setProject(created);go('#yeni');toast('"'+created+'" hazır.')}
  catch(err){note.textContent=err.message;note.hidden=false}
 }},f,code,note,h('div',{class:'rowed'},h('button',{type:'submit',class:'btn main',text:'Oluştur'}),button('Vazgeç',()=>d.close(),'btn'))));
 f.focus();
}

async function shutDown(){
 const busy=[...jobs.values()].filter(j=>!j.end).length;
 if(!confirm('AI Studio sunucusu kapatılsın mı?'+(busy?' Süren '+busy+' iş yarıda kalır, sonraki açılışta sürdürebilirsin.':'')))return;
 try{await post('shutdown');offline=true;draw();toast('AI Studio kapatıldı. Bu sekmeyi kapatabilirsin.')}catch(e){toast(e.message)}
}

/* ---- üst menü çubuğu ---- */
const MAC=/Mac/.test(navigator.platform),KEY=MAC?'⌘':'Ctrl+';
// Düzen menüsü, menüye tıklanmadan önce yazılan alana uygulanır
let field=null;document.addEventListener('focusin',e=>{if(e.target.matches('textarea,input[type=text],input[type=search]'))field=e.target});
function edit(cmd){
 const f=field?.isConnected?field:null,picked=String(getSelection());if(f&&(cmd!=='copy'||!picked))f.focus();
 if(cmd==='find'){if(matchMedia('(max-width:820px)').matches)rail(true);else setSide(true);$('findTalk').hidden=false;$('findTalk').focus();return $('findTalk').select()}
 if(cmd==='paste'){if(!f)return toast('Önce yazacağın alana tıkla.');return navigator.clipboard.readText().then(t=>{f.focus();document.execCommand('insertText',false,t)}).catch(()=>toast(KEY+'V ile yapıştırabilirsin.'))}
 if(!document.execCommand(cmd)&&(cmd==='copy'||cmd==='cut'))toast('Önce bir metin seç.')}
function setSide(on){keep.set('side',on);document.body.classList.toggle('norail',!on)}
document.body.classList.toggle('norail',!keep.get('side',true));
const link=(icon,label,props)=>h('a',{class:'item',...props},ic(icon),h('span',{text:label}));
const short=(b,k)=>{b.append(h('kbd',{text:k}));return b};
const BAR=[
 ['Dosya',x=>[
  entry('plus','Yeni konuşma',x(()=>newTalk())),
  entry('board','Yeni proje',x(newProjectDialog)),
  S.project&&entry('code','Kod klasörü',x(linkCode),data.code?.[S.project]?.path||'Bağlı değil'),
  h('hr'),
  link('save','Raporu indir',{href:'/report',download:'Rapor.md',onclick:x()}),
  S.project&&link('file','İlerleme dosyası',{href:'/progress?project='+encodeURIComponent(S.project),target:'_blank',rel:'noopener',onclick:x()}),
  h('hr'),
  entry('stop','AI Studio’yu kapat',x(shutDown))]],
 ['Düzen',x=>[
  short(entry(null,'Geri al',x(()=>edit('undo'))),KEY+'Z'),
  short(entry(null,'Yinele',x(()=>edit('redo'))),MAC?'⇧⌘Z':'Ctrl+Y'),
  h('hr'),
  short(entry(null,'Kes',x(()=>edit('cut'))),KEY+'X'),
  short(entry(null,'Kopyala',x(()=>edit('copy'))),KEY+'C'),
  short(entry(null,'Yapıştır',x(()=>edit('paste'))),KEY+'V'),
  short(entry(null,'Tümünü seç',x(()=>edit('selectAll'))),KEY+'A'),
  h('hr'),
  entry(null,'Konuşmalarda ara',x(()=>edit('find')))]],
 ['Görünüm',x=>[
  ...VIEWS.slice(0,3).map(([k,t,i])=>entry(i,t,x(()=>k==='sohbet'?(S.thread?openThread(S.thread):go('#yeni')):go('#'+k)),null,{'aria-current':S.view===k?'true':null})),
  entry('log','Günlük',x(()=>go('#gunluk')),null,{'aria-current':S.view==='gunluk'?'true':null}),
  h('hr'),
  entry('menu',keep.get('side',true)?'Kenar çubuğunu gizle':'Kenar çubuğunu göster',x(()=>setSide(!keep.get('side',true)))),
  entry(null,'Yenile',x(()=>location.reload()))]],
 ['Ayarlar',x=>[
  entry('more','Bütün ayarlar',x(()=>go('#ayarlar'))),
  entry('plug','LLM Bağla',x(()=>go('#kurulum')),activeAgents().length?activeAgents().join(', ')+' bağlı':'Model bağla'),
  entry(data.paused?'play':'pause',data.paused?'Sırayı aç':'Sırayı duraklat',x(()=>act(data.paused?'resume':'pause'))),
  entry('phone','Telefondan erişim',x(phoneDialog),data.phone?.on?'Açık':'Kapalı')]],
 ['Yardım',x=>[
  entry('gift','Güncellemeleri denetle',x(checkUpdates)),
  entry('history','Sürüm seç',x(versionDialog),'Önceki bir sürüme de dönebilirsin'),
  h('hr'),
  entry('check','Bağlantı ve ortam denetimi',x(()=>go('#kurulum'))),
  entry('help','Hakkında',x(about))]]
];
/* ---- ayarlar sayfası: bütün tercihler tek yerde ---- */
function drawSettings(){
 const s=data.setup||{},part=S.part;
 if(!changed('ayarlar',[part,data.notify,data.awake,data.update?.auto,data.kit,data.phone,s,data.code,data.access,keep.get('ctrlGonder',false),keep.get('baslangic',-1)]))return;
 const was=$('v-ayarlar').contains(document.activeElement)?document.activeElement.id:'';
 // Yazı solda, denetim sağda. Uğraşan denetim sunucudan gelen gerçek duruma göre yeniden çizilir
 const row=(name,hint,...c)=>h('div',{class:'setrow'},h('div',{class:'grow'},h('b',{text:name}),hint&&h('p',{class:'mut small',text:hint})),h('div',{class:'rowed'},c));
 const again=p=>p.then(()=>{last.ayarlar='';draw()});
 const flip=(id,name,hint,on,set,off)=>row(name,hint,h('input',{type:'checkbox',class:'tick switch',role:'switch',id:'ayar-'+id,checked:!!on,disabled:!!off,'aria-label':name,onchange:e=>again(Promise.resolve(set(e.target.checked)))}));
 const pick=(id,name,hint,list,now,set)=>row(name,hint,h('select',{class:'slim',id:'ayar-'+id,'aria-label':name,onchange:e=>again(Promise.resolve(set(e.target.value)))},list.map(([v,t])=>h('option',{value:v,text:t,selected:String(v)===String(now)}))));
 const box=(title,...c)=>h('section',{class:'panel'},h('div',{class:'head'},h('b',{text:title})),...c.flat());
 const kit=(id,name,hint)=>row(name,hint,button(data.kit?.[id]?.ready?'Kurulu':'Kur',()=>kitSetup(id),'btn',{id:'ayar-'+id}));
 const quiet=data.notify?.quiet||[],kind=(k,name,hint)=>flip(k,name,hint,!quiet.includes(k),on=>act('settings',{hush:k,on:!on}),!data.notify?.on);
 const body={
  genel:()=>[box('Yazma',
    pick('gonder','Gönderme tuşu',keep.get('ctrlGonder',false)?'Enter yeni satır açar.':'Yeni satır için Shift + Enter.',[['0','Enter'],['1',(MAC?'⌘':'Ctrl')+' + Enter']],keep.get('ctrlGonder',false)?1:0,v=>keep.set('ctrlGonder',v==='1')),
    pick('mod','Yeni konuşmanın çalışma modu','Konuşma içinde her zaman değiştirebilirsin.',[[-1,'Son kullandığım'],...MODES.map(([n],i)=>[i,n])],keep.get('baslangic',-1),v=>{keep.set('baslangic',+v);if(!S.thread)habit()}),
    kit('ses','Sesle yazma','Konuşman bilgisayarında yazıya dönüşür.'),
    kit('anlam','Anlamına göre arama','Ajanlar eski kararları farklı sözcüklerle yazılmış olsa da bulur.')),
   box('Bilgisayar',
    flip('uyanik','İş sürerken uyanık tut',data.awake?.now?'Şu an bir iş sürüyor, bilgisayar kendiliğinden uyumaz.':'Yalnızca ajanlar çalışırken. Kota veya onay beklerken bilgisayar uyuyabilir.',data.awake?.on,on=>act('settings',{awake:on})),
    row('Telefondan erişim',data.phone?.on?'Açık':'Kapalı',button('Ayarla',phoneDialog,'btn',{id:'ayar-telefon'}))),
   box('Sürüm ve kayıtlar',
    flip('surum','Yeni sürümleri kendiliğinden denetle','Kurulu sürüm: '+(data.update?.version||''),data.update?.auto,on=>act('updates/auto',{on})),
    row('Güncelleme','',button('Şimdi denetle',checkUpdates,'btn',{id:'ayar-denetle'}),button('Sürüm seç',versionDialog,'btn',{id:'ayar-sec'})),
    row('Günlük','Ajanlara ne gönderildiği ve ne olduğu',button('Aç',()=>go('#gunluk'),'btn',{id:'ayar-gunluk'}),h('a',{class:'btn',href:'/report',download:'Rapor.md',text:'Raporu indir'})),
    row('AI Studio','Kapatınca süren işler durur.',button('Hakkında',about,'btn',{id:'ayar-hakkinda'}),button('Kapat',shutDown,'btn',{id:'ayar-kapat'})))],
  bildirimler:()=>[box('Masaüstü bildirimi',
    flip('bildirim','Bildirimler','Panel önde değilken haber verir. Konuşma metni bildirimde yazmaz.',data.notify?.on,on=>act('settings',{notify:on})),
    kind('bekliyor','Seni beklediğinde','Değişiklik, plan veya izin onayını bekliyor'),
    kind('bitti','İş bittiğinde','Senden bir şey beklenmese de'),
    kind('durdu','İş yarıda kaldığında','Hata veya kesinti'))],
  ajanlar:()=>[box('Bağlı modeller',AGENTS.map(n=>{const p=s.providers?.[n];return row(p?.label||n,p?.enabled?'Bağlı · '+p.mode.toUpperCase()+(p.model?' · '+p.model:''):'Bağlı değil')}),
     h('div',{class:'rowed'},button('LLM Bağla',()=>go('#kurulum'),'btn',{id:'ayar-bagla'}),button('Ekip ve roller',()=>go('#roller'),'btn',{id:'ayar-roller'}))),
   box('Çalışma',
    pick('es','Bir ajan aynı anda','Sayı arttıkça kota ve bellek daha hızlı harcanır.',[1,2,3].map(n=>[n,n+' konuşmada çalışsın']),s.parallel||2,v=>act('settings',{parallel:+v})),
    flip('ucretli','Kota biterse ücretli modele devret','Yalnızca API anahtarı eklediğin modeller kullanılır.',s.allowPaidFailover,on=>act('settings',{paid_failover:on})))],
  projeler:()=>[box('Projelerin',projects().map(p=>{const on=fn=>()=>{setProject(p);draw();fn()};return row(p,data.code?.[p]?.path||'Kod klasörü bağlı değil',
     button('Aç',on(()=>go('#yeni')),'btn'),button('Kod klasörü',on(linkCode),'btn'),data.code?.[p]&&button('Proje kartı',on(cardDialog),'btn'),data.code?.[p]&&button('Yetki',on(accessDialog),'btn'),
     button(ic('x',14),()=>{if(confirm('"'+p+'" projesi listeden kaldırılsın mı? Kod dosyalarına dokunulmaz.'))act('projects/remove',{name:p})},'icon',{'aria-label':p+' projesini listeden kaldır',title:'Listeden kaldır'}))}),
    h('div',{class:'rowed'},button('Yeni proje',newProjectDialog,'btn main',{id:'ayar-yeni'})))]}[part]();
 put('v-ayarlar',h('div',{class:'setpage'},h('h1',{text:'Ayarlar'}),h('div',{class:'steps',role:'group','aria-label':'Ayar bölümü'},PARTS.map(([k,t])=>h('button',{type:'button',class:'step',id:'bolum-'+k,'aria-pressed':String(k===part),onclick:()=>go('#ayarlar/'+k)},t))),body));
 if(was)$(was)?.focus()}
// Sol altta Ayarlar, LLM Bağla ve sıra düğmesi alt alta, aynı tasarımda
$('pause').before($('settingsSpot'),h('button',{type:'button',id:'team',onclick:()=>{rail(false);go('#roller')}}),h('button',{type:'button',id:'connect',onclick:()=>{rail(false);go('#kurulum')}}));
if(!TEST)$('settingsSpot').append($('updateSpot'));
put('settings',ic('tune',16),h('span',{text:'Ayarlar'}));$('settings').onclick=()=>{rail(false);go('#ayarlar')};
const barMenus=(TEST?BAR:[]).map(([name,fill])=>{
 const btn=h('button',{type:'button',class:'menutop',text:name,'aria-haspopup':'true','aria-expanded':'false'}),pop=h('div',{class:'pop',hidden:true});
 $('menus').append(h('div',{class:'hold'},btn,pop));
 const M=menu(btn,pop,M=>data?fill(fn=>()=>{M.close();fn?.()}):[h('div',{class:'mut small',style:'padding:8px 12px',text:'AI Studio sunucusuna bağlanılıyor…'})]);
 btn.addEventListener('pointerenter',e=>{if(e.pointerType==='mouse'&&pop.hidden&&barMenus.some(m=>!m.pop.hidden))M.open()});
 return M});
$('menus').addEventListener('keydown',e=>{if(!['ArrowLeft','ArrowRight','ArrowDown'].includes(e.key))return;
 const i=barMenus.findIndex(m=>m.btn===document.activeElement||!m.pop.hidden);if(i<0||e.key==='ArrowDown'&&!barMenus[i].pop.hidden)return;e.preventDefault();
 if(e.key==='ArrowDown')return barMenus[i].open();const open=!barMenus[i].pop.hidden,m=barMenus.at((i+(e.key==='ArrowRight'?1:-1))%barMenus.length);if(open)m.open();else m.btn.focus()});

/* ---- sürümler ---- */
let updateMenu,overTimer,mustDialog=null;
const noteText=s=>md((s||'').replace(/^\W*zorunlu güncelleme\W*/i,'').split(/^---$/m)[0].trim());
function drawUpdate(){
 const u=data.update;if(!u||!changed('update',JSON.stringify([u.latest,u.required,u.job,u.blocked,u.versions.length,u.checked,u.error,u.auto])))return;
 const n=u.latest;
 if(!n){$('updateSpot').replaceChildren();updateMenu&&menus.splice(menus.indexOf(updateMenu),1);updateMenu=null}
 else{
  if(!updateMenu){
   const btn=h('button',{type:'button',id:'updateButton','aria-haspopup':'true','aria-expanded':'false'},ic('gift')),pop=h('div',{class:'pop',id:'updateBox',hidden:true}),hold=h('div',{class:'hold'},btn,pop);
   put('updateSpot',hold);updateMenu=menu(btn,pop,updateBox);
   // Üstüne gelince açılır, ayrılınca kapanır; tıklama ve klavye de çalışır
   hold.addEventListener('pointerenter',e=>{if(e.pointerType==='mouse'){clearTimeout(overTimer);const f=document.activeElement;if(pop.hidden){updateMenu.open();f&&f!==document.body?f.focus():document.activeElement.blur()}}});
   hold.addEventListener('pointerleave',e=>{if(e.pointerType==='mouse')overTimer=setTimeout(()=>updateMenu?.close(),300)});
   btn.onclick=e=>{if(e.detail&&!pop.hidden)return;pop.hidden?updateMenu.open():updateMenu.close()}}
  updateMenu.btn.classList.toggle('must',u.required);updateMenu.btn.setAttribute('aria-label','Yeni bir sürüm mevcut: '+n.version);
  if(!updateMenu.pop.hidden)updateMenu.pop.replaceChildren(...updateBox())}
 if($('versionList'))put('versionList',versionRows());
 if(u.required&&!mustDialog?.isConnected)mustDialog=requiredDialog();
 else if(!u.required&&mustDialog){mustDialog.remove();mustDialog=null}
 if(mustDialog)mustDialog.querySelector('.go').replaceChildren(...goLine(u.latest))}
function goLine(v){
 const u=data.update,j=u.job,row=u.versions.find(x=>x.version===v.version);
 if(j&&!j.error)return [h('span',{class:'mut',role:'status',text:j.version+' · '+j.step+(j.step==='İndiriliyor'?' %'+j.percent:'')+'…'})];
 const back=!u.latest||v.version!==u.latest.version;
 return [row?.installable?button(j?.error&&j.version===v.version?'Yeniden dene':back?'Bu sürüme geç':'İndir ve kur',()=>install(v.version),back?'btn':'btn main'):v.page&&h('a',{class:back?'btn':'btn main',href:v.page,target:'_blank',rel:'noopener noreferrer',text:'İndirme sayfası'}),
  j?.error&&j.version===v.version&&h('p',{class:'wrong small',text:j.error})].filter(Boolean)}
function updateBox(){const u=data.update,n=u.latest;return [
 h('b',{text:'Yeni bir sürüm mevcut'}),h('div',{class:'mut small',text:'V'+n.version+' · Sende V'+u.version+(u.required?' · Zorunlu':'')}),
 h('div',{class:'vnotes'},noteText(clip2(n.notes))),
 h('div',{class:'rowed',style:'margin-top:12px;flex-wrap:wrap'},goLine(n),button('Tüm sürümler',()=>{updateMenu?.close();versionDialog()}))]}
const clip2=s=>{const l=s.split('\n');return l.length>8?l.slice(0,8).join('\n')+'\n- …':s};
async function install(v){
 try{await post('updates/install',{version:v});last.update='';await sync()}catch(e){toast(e.message)}}
async function checkUpdates(){
 toast('Denetleniyor…');try{const u=await post('updates/check',{});await sync();
  if(u.error)toast(u.error);else if(u.latest)toast('Yeni sürüm var: V'+u.latest.version,'Göster',versionDialog);else toast('En yeni sürümü kullanıyorsun: V'+u.version)}catch(e){toast(e.message)}}
function versionRows(){
 const u=data.update;if(!u.versions.length)return [h('p',{class:'mut',text:u.error||(u.checked?'Henüz yayımlanmış sürüm yok.':'Sürümler alınıyor…')})];
 return u.versions.map(v=>h('div',{class:'vrow'},h('div',{},h('b',{text:'V'+v.version}),h('span',{class:'mut small',text:v.date}),v.required&&h('span',{class:'badge',text:'Zorunlu'}),h('span',{class:'grow'}),
  v.current?h('span',{class:'badge ok',text:'Kullandığın sürüm'}):v.tooOld?h('span',{class:'mut small',text:'Zorunlu güncellemeden eski'}):goLine(v)),h('div',{class:'vnotes'},noteText(v.notes))))}
function versionDialog(){
 if($('versionList'))return;
 const u=data.update,d=dialog('small','Sürümler',h('h2',{text:'Sürümler'}),h('p',{style:'margin-bottom:0',class:'mut',text:u.blocked||'Bir sürüm seçtiğinde indirilir, denenir ve AI Studio o sürümle yeniden açılır. Projelerin ve konuşmaların yerinde kalır.'}),h('div',{id:'versionList'},versionRows()),h('div',{class:'rowed',style:'margin-top:16px'},h('span',{class:'grow'}),button('Kapat',()=>d.close(),'btn')));
 if(!u.checked)post('updates/check',{}).then(sync,()=>{})}
function requiredDialog(){
 const u=data.update,d=dialog('small','Zorunlu güncelleme',h('h2',{text:'Bu güncelleme zorunlu'}),h('p',{text:'Devam etmek için V'+u.latest.version+' sürümüne geçmen gerekiyor.'}),h('div',{class:'vnotes'},noteText(u.latest.notes)),h('div',{class:'rowed go',style:'margin-top:16px;flex-wrap:wrap'}));
 d.addEventListener('cancel',e=>e.preventDefault());
 // Tarayıcı ikinci Esc'te kutuyu yine de kapatabilir; gereklilik sürüyorsa yeniden açılır
 d.onclose=()=>{d.remove();if(mustDialog===d&&data.update?.required)mustDialog=requiredDialog()};d.addEventListener('click',e=>{if(e.target===d)e.stopImmediatePropagation()},true);
 d.append(h('div',{class:'rowed',style:'margin-top:10px'},button('AI Studio’yu kapat',shutDown)));return d}
function about(){const u=data.update,d=dialog('small','Hakkında',h('h2',{text:'AI Studio'}),h('p',{class:'mut',text:'Sürüm '+u.version+'. Bu bilgisayarda çalışır, verilerin '+(data.setup?.dataHome||'kendi klasöründe')+' klasöründe durur.'}),h('p',{class:'mut',text:'Lisans: PolyForm Noncommercial 1.0.0. Ticari kullanım ayrı lisans ister.'}),button('Kapat',()=>d.close(),'btn'))}

/* ---- menüler ---- */
menu($('projectButton'),$('projectMenu'),M=>[
 ...projects().map(p=>entry(null,p,()=>{M.close();setProject(p);if(S.view==='sohbet')go('#yeni');draw()},waitingProps(p).length?waitingProps(p).length+' onay bekliyor':null,{'aria-current':p===S.project?'true':null})),
 !REMOTE()&&entry('plus','Yeni proje oluştur',()=>{M.close();newProjectDialog()}),
 h('hr'),
 data.code?.[S.project]&&!REMOTE()&&entry('board','Proje kartı',()=>{M.close();cardDialog()},'Editörde aç, kayıtlı komutlar'),
 S.project&&!REMOTE()&&entry('code','Kod klasörü',()=>{M.close();linkCode()},data.code?.[S.project]?.path||'Bağlı değil. Ajanlar yalnızca metin üretir'),
 data.code?.[S.project]?.android&&entry('phone','Android Studio\'da aç',()=>{M.close();act('open',{project:S.project}).then(ok=>ok!==undefined&&toast('Android Studio açılıyor.'))}),
 data.code?.[S.project]&&!REMOTE()&&entry('lock','Ajan yetkisi',()=>{M.close();accessDialog()},ACCESS.find(a=>a[0]===(data.access?.[S.project]||'duzenle'))[1]),
 data.code?.[S.project]&&!REMOTE()&&entry('term','Terminal',()=>{M.close();openPane('terminal')},'Projenin klasöründe komut yaz'),
 S.project&&!REMOTE()&&h('a',{class:'item',href:'/progress?project='+encodeURIComponent(S.project),target:'_blank',rel:'noopener'},ic('file'),h('span',{text:'İlerleme dosyası'})),
]);
menu($('modeButton'),$('modeMenu'),M=>MODES.map(([n,t],i)=>entry(null,n,()=>{const swap=!S.mode!==!i;S.mode=i;keep.set('mode',i);if(swap){S.people=savedPeople();S.force={}}M.close();if(S.file&&(i===1||i===2||i===4)){S.file='';hintText('Bu modda dosya düzenlenmez.')}draw();$('draft').focus()},t,{'aria-current':i===S.mode?'true':null})));
menu($('more'),$('moreMenu'),M=>[
 entry('plus','Görsel veya video ekle',()=>{M.close();$('pick').click()},'Sürükleyip bırakabilir veya yapıştırabilirsin'),
 S.project&&entry('file','Dosya üzerinde çalış',async()=>{const project=S.project,list=await files();if(M.pop.hidden||S.project!==project)return;if(!list){M.close();return hintText('Dosyalar okunamadı.',true)}M.pop.replaceChildren(...[...list.map(f=>entry('file',f,()=>{S.file=f;if([1,2,4].includes(S.mode))S.mode=0;M.close();draw()})),entry('plus','Yeni dosya',()=>{S.file='+';if([1,2,4].includes(S.mode))S.mode=0;M.close();draw();$('newFile')?.focus()})]);M.pop.querySelector('button')?.focus()},'Seçtiğin dosya için öneri hazırlarlar'),
 h('hr'),
 !webOn()&&entry('globe','İnternette araştır',()=>{M.close();S.web=true;draw();$('draft').focus()},'Ajanlar bu işte arama yapıp sayfa okuyabilir'),
 entry('note','Yalnızca not bırak',()=>{M.close();send(true)},'Ekip hafızasına eklenir, ajan çağrılmaz',{disabled:locked()||!S.share||!S.project}),
 entry('lock',S.share?'Özel konuşma yap':'Ekiple paylaş',()=>{S.share=!S.share;M.close();draw()},S.share?'Mesajlar diğer konuşmalara aktarılmaz':'Mesajlar projedeki ekibe aktarılır',{disabled:locked()})
]);
put('openRail',ic('menu'));put('hideRail',ic('side'));put('showRail',ic('side'));put('showPane',ic('pane'));put('hidePane',ic('x'));
$('showPane').onclick=()=>openPane(P.tab);$('hidePane').onclick=closePane;
$('paneTabs').onkeydown=e=>{if(!['ArrowLeft','ArrowRight'].includes(e.key))return;e.preventDefault();const all=[...$('paneTabs').children],i=all.indexOf(document.activeElement);openPane(all.at((i+(e.key==='ArrowRight'?1:-1))%all.length).id.slice(4));$('tab-'+P.tab).focus()};
$('hideRail').onclick=()=>{setSide(false);$('showRail').focus()};$('showRail').onclick=()=>{setSide(true);$('hideRail').focus()};
put('newTalk',ic('plus'));put('more',ic('plus'));
$('openRail').onclick=()=>rail(true);$('shade').onclick=()=>{rail(false);$('openRail').focus()};$('newTalk').onclick=()=>newTalk();$('findTalk').oninput=()=>draw();
$('pause').onclick=()=>act(data.paused?'resume':'pause');

$('draft').value=(S.project&&drafts[S.project])||'';grow();
loop();
