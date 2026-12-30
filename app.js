'use strict';
/* AI Studio Public Arayüzü — dinamik LLM Bağla kurulum ekranı, hazır promptlar ve yerel proje yönetimi. */
const $=id=>document.getElementById(id);
const AGENTS=['Codex','Claude','Gemini'];
const MODES=[
 ['Görev','Seçtiğin ajanlar aynı işi ayrı ayrı yapar'],
 ['Grup sohbeti','Sırayla konuşurlar, sonraki öncekileri okur'],
 ['Tartışma','İki tur: öneri, sonra eleştiri ve oylama'],
 ['Autopilot','Ekip işi bölüşür: plan, yazma, inceleme, düzeltme'],
 ['Hedef','Ekip hedefi görevlere böler, sen planı onaylarsın, işler sırayla yürür']
];
const CLOSED=['Bitti','İptal','Kesildi'];
const ICON={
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
 menu:'M4 7h16M4 12h16M4 17h16',
 stop:'M7 7h10v10H7z',
 pause:'M9 6v12M15 6v12',
 lock:'M6 11h12v9H6zM9 11V8a3 3 0 0 1 6 0v3',
 log:'M5 6h14M5 12h14M5 18h9',
 save:'M12 4v11M7 11l5 5 5-5M5 20h14',
 note:'M5 4h14v11l-5 5H5zM14 20v-5h5',
 code:'M8 7l-5 5 5 5M16 7l5 5-5 5M13.5 5l-3 14',
 more:'M6 12h.01M12 12h.01M18 12h.01',
 alert:'M12 5v9M12 18.5h.01',
 dash:'M7 12h10',
 gift:'M12 4v10M8 10.5l4 4 4-4M5 16v4h14v-4',
 history:'M4 12a8 8 0 1 0 2.5-5.8M4 4v4h4M12 8v4l3 2',
 help:'M9 9.5a3 3 0 1 1 4 2.8c-.7.3-1 .8-1 1.7M12 17.5h.01',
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
const habit=()=>{S.mode=keep.get('mode',0);S.people={Codex:true,Claude:true,Gemini:true,...keep.get('people')}};habit();
const drafts=keep.get('drafts',{}),attached={};
const atts=()=>{if(!S.project)return [];if(!attached[S.project])attached[S.project]=[];return attached[S.project]};

function ensureProjectSelection(){
 const list=projects();
 if(!list.length){S.project='';return}
 if(!list.includes(S.project)){S.project=list[0];keep.set('project',S.project)}
}

/* ---- sunucu ---- */
async function post(path,body,raw){
 let r;try{r=await fetch('/'+path,{method:'POST',headers:{'X-Studio':'1'},body:raw?body:body===undefined?undefined:JSON.stringify(body)})}catch{throw Error('Sunucuya ulaşılamadı. AI Studio açık mı?')}
 if(!r.ok)throw Error('Sunucu işlemi kabul etmedi ('+r.status+')');
 const j=await r.json();if(j.error)throw Error(j.error);return j.id}
async function act(path,body){try{const id=await post(path,body);await sync();return id}catch(e){toast(e.message)}}

let turn=0,applied=0,timer;
async function sync(){
 const mine=++turn;let d;
 try{const r=await fetch('/events',{headers:data&&boot?{'X-Since':boot+':'+data.events.length}:{}});if(!r.ok)throw Error();d=await r.json()}
 catch{if(mine<applied)return;offline=true;if(data)draw();else{put('banner',h('div',{},'AI Studio sunucusuna bağlanılamıyor. Klasördeki Baslat.cmd veya Baslat.command dosyasını aç.'));$('banner').hidden=false}return}
 if(mine<applied)return;applied=mine;const first=!data;
 if(d.prompts)promptsCache=d.prompts;
 if(d.start&&data&&d.boot===boot)d.events=data.events.slice(0,d.start).concat(d.events);
 const prior=data,grown=!data||d.boot!==boot||d.events.length!==data.events.length;boot=d.boot;
 if(version&&version!==d.version){if(unsaved())newVersion=true;else return location.reload()}
 version=d.version;d.skew=d.now*1000-Date.now();data=d;offline=false;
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
 if(activeAgents().some(n=>{const at=data.quota?.[n]?.at;return !at||Date.now()-new Date(at)>600000}))post('quota').then(loop,()=>{});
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
const waitsOf=j=>data.waits.filter(w=>w.job===j.id),working=j=>Object.values(data.seats).some(s=>s[0]===j.id),WITHOUT={Codex:"Codex'siz",Claude:"Claude'suz",Gemini:"Gemini'siz"};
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
document.addEventListener('keydown',e=>{if(e.key!=='Escape'||document.querySelector('dialog[open]'))return;const m=menus.find(m=>!m.pop.hidden);if(m){m.close();m.btn.focus()}else if(voice)stopVoice(true);else if(card){const a=$('agent-'+cardFor);hideCard();a.focus()}else if($('rail').classList.contains('open')){rail(false);$('openRail').focus()}});
const entry=(icon,label,fn,note,more={})=>h('button',{type:'button',class:'item',onclick:fn,...more},icon&&ic(icon),h('span',{},label,note&&h('small',{text:note})));
function rail(on){$('rail').classList.toggle('open',on);$('shade').hidden=!on;$('openRail').setAttribute('aria-expanded',on);$('main').inert=$('topbar').inert=on;if(on)$('rail').querySelector('button').focus()}
matchMedia('(min-width:821px)').addEventListener('change',e=>{if(e.matches)rail(false)});
function dialog(cls,label,...kids){const d=h('dialog',{class:cls,'aria-label':label},...kids);d.addEventListener('click',e=>{if(e.target===d)d.close()});d.onclose=()=>d.remove();document.body.append(d);d.showModal();return d}
function zoom(src,label,video){const d=dialog('',label,h('div',{class:'rowed'},h('span',{class:'grow',text:label}),button('Kapat',()=>d.close(),'btn')),video?h('video',{src,controls:true,autoplay:true}):h('img',{src,alt:label}))}

/* ---- ajan kartı ---- */
let card=null,cardFor='',cardTimer,pinned=false;
function meter(n,q,key,label){
 const v=q?.[key];if(typeof v!=='number')return null;const reset=q[key+'Reset'],past=reset&&reset*1000<Date.now();
 return h('div',{class:'meter'+(v<FLOOR[n]?' low':''),c:n},h('span',{text:label}),h('b',{text:past?'yenilendi':'%'+v+' kaldı'}),h('i',{},(()=>{const b=h('b');b.style.width=(past?100:v)+'%';return b})()),reset&&h('small',{text:past?'Yeni değer sonraki kontrolde gelir':'Yenilenme: '+stamp(reset*1000)}))}
function cardBody(n){
 const q=data.quota?.[n],[text,,l]=status(n),held=data.held.includes(n),off=data.off.includes(n),j=l&&jobs.get(l.job);
 if(off)return [
  h('h3',{},dot(n,false),n,h('span',{class:'mut small',text:'Bağlı değil'})),
  h('p',{class:'mut small',text:n+' şu an etkin değil. Kendi CLI aboneliğini veya API anahtarını bağlayabilirsin.'}),
  button(n+' Bağla',()=>{hideCard();go('#kurulum')},'btn main')
 ];
 return [h('h3',{},dot(n,!!l),n,h('span',{class:'mut small',text})),
  j&&h('div',{class:'small'},h('span',{class:'mut',text:'Şu an: '}),button(title(j),()=>{hideCard();openThread(j.thread)},'quiet')),
  meter(n,q,'week','Haftalık'),meter(n,q,'five','5 saatlik'),
  q?.note&&h('div',{class:'mut small',text:q.note}),
  q?.error&&h('div',{class:'mut small',text:'Son okuma: '+q.error}),
  h('div',{class:'rowed'},h('span',{class:'mut grow',text:data.quotaBusy?'Kontrol ediliyor…':q?.at?'Son kontrol: '+stamp(q.at):''}),button('Yenile',()=>act('quota'),'quiet',{disabled:data.quotaBusy})),
  h('div',{class:'rowed'},button(held?n+' devam etsin':n+' beklesin',()=>act((held?'release/':'hold/')+n),'btn'),button('Ayarlar',()=>{hideCard();go('#kurulum')},'btn'))].filter(Boolean)}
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
const VIEWS=[['sohbet','Sohbet','chat'],['isler','İşler','board'],['onaylar','Onaylar','check'],['kurulum','LLM Bağla','plug']];
function go(hash){if(location.hash===hash)route();else location.hash=hash}
function route(){
 const s=decodeURIComponent(location.hash.slice(1)),was=S.view+S.tab;rail(false);
 const id=/^job=([\w-]+)$/.exec(s)?.[1]||(!s&&new URLSearchParams(location.search).get('job'));
 if(s==='kurulum'||(data?.setup?.needsOnboarding&&!id)){S.view='kurulum'}
 else if(id&&jobs.has(id)){const j=jobs.get(id);setProject(j.project);S.view='sohbet';enter(j.thread)}
 else if(s==='kararlar'){S.view='isler';S.tab='defter'}
 else if(s==='oneriler'){S.view='isler';S.tab='fikir'}
 else if(['isler','onaylar','gunluk'].includes(s)){S.view=s;if(s==='isler')S.tab='akis'}
 else{S.view='sohbet';if((s==='yeni'||!s)&&S.thread)enter('')}
 draw();if(S.view==='sohbet')$('scroll').scrollTop=$('scroll').scrollHeight;else if(was!==S.view+S.tab)$('v-'+S.view).scrollTop=0}
addEventListener('hashchange',()=>data&&route());
const openThread=t=>{const j=ofThread(t).at(-1);if(j)go('#job='+j.id)};
function enter(t){
 if(S.thread===t&&t)return;S.thread=t;S.force={};S.share=true;S.code=true;hintText('');
 if(!t)habit();const j=ofThread(t).findLast(j=>j.mode!=='Not');if(!j)return;
 S.mode=Math.max(0,MODES.findIndex(m=>m[0]===j.mode));if(S.mode===4)S.mode=3;if(!['Autopilot','Hedef'].includes(j.mode))for(const n of AGENTS)S.people[n]=j.people.includes(n);
 setSource(-1);S.file=''}
function setProject(p){
 if(!p||p===S.project)return;stopVoice();saveDraft();S.project=p;keep.set('project',p);S.thread='';S.file='';S.source=-1;S.pick='';S.edit=0;$('draft').value=drafts[p]||'';grow();strip();readBook()}
function newTalk(text){
 if(data?.setup?.needsOnboarding){go('#kurulum');return toast('Önce en az bir LLM bağla ve proje oluştur.')}
 S.source=-1;S.file='';enter('');if(text!==undefined){$('draft').value=text;saveDraft();grow()}S.view='sohbet';draw();rail(false);go('#yeni');$('draft').focus()}

/* ---- çizim ---- */
const last={};
function changed(id,key){key=JSON.stringify(key);if(last[id]===key)return false;last[id]=key;return true}
function draw(){
 if(!data)return;
 drawRail();drawBanner();drawUpdate();
 for(const v of ['sohbet','isler','onaylar','gunluk','kurulum'])$('v-'+v).hidden=S.view!==v;
 if(S.view==='sohbet')drawTalk();
 else if(S.view==='isler')drawBoard();
 else if(S.view==='onaylar')drawApprovals();
 else if(S.view==='kurulum')drawSetup();
 else drawLog();
 if(card){const key=cardKey();if(card.dataset.key!==key){const f=card.contains(document.activeElement);card.replaceChildren(...cardBody(cardFor));card.dataset.key=key;if(f)card.querySelector('button')?.focus()}}
 const n=waitingProps(S.project).length;document.title=(n?'('+n+') ':'')+'AI Studio'}

function drawRail(){
 const list=projects(),here=S.project?waitingProps(S.project).length:0,needSetup=data.setup?.needsOnboarding;
 const projLabel=S.project||'Proje oluştur';
 if(changed('project',projLabel))put('projectButton',h('span',{text:projLabel}),ic('down',16));
 if(changed('views',S.view+here+'.'+needSetup))put('views',VIEWS.map(([k,t,i])=>h('button',{type:'button',class:'tab',onclick:()=>k==='sohbet'?(S.thread?openThread(S.thread):go('#yeni')):go('#'+k),'aria-current':S.view===k?'page':null},ic(i),h('span',{text:t}),k==='onaylar'&&here>0&&h('span',{class:'count',text:here}),k==='kurulum'&&needSetup&&h('span',{class:'count',text:'!'}))));
 $('topTitle').textContent=S.view==='sohbet'?(S.project||'AI Studio'):S.view==='gunluk'?'Günlük':VIEWS.find(v=>v[0]===S.view)?.[1]||'AI Studio';
 const find=low($('findTalk').value.trim()),talks=new Map();
 for(const j of jobs.values())if(j.project===S.project){const m=meta(j.thread),t=talks.get(j.thread)||{id:j.thread,name:title(j),text:title(j)+' '+(m.group||''),busy:false,real:false,group:m.group||'',closed:!!m.closed};t.real=t.real||j.mode!=='Not';t.text+=' '+j.start.body;t.busy=t.busy||!j.end;t.at=j.ev.at(-1).at;talks.delete(j.thread);talks.set(j.thread,t)}
 const tlist=[...talks.values()].reverse().filter(t=>find?low(t.text).includes(find):t.real||t.id===S.thread),
  shut=find?[]:tlist.filter(t=>t.closed&&t.id!==S.thread),seenList=tlist.filter(t=>!shut.includes(t)),groups=[...new Set(seenList.map(t=>t.group).filter(Boolean))].sort((a,b)=>a.localeCompare(b,'tr')),folded=keep.get('kapali-gruplar',[]);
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
 if(changed('pause',data.paused))put('pause',ic(data.paused?'play':'pause',16),data.paused?'Sırayı aç':'Sırayı duraklat');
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
 if(changed('banner',JSON.stringify(lines.map(l=>l[0])))){put('banner',lines.map(([t,b,f])=>h('div',{},h('span',{text:t}),b&&button(b,f,'btn'))));$('banner').hidden=!lines.length}}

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
    setupTests[n]={ok:true,text:enableTarget?(n+' etkinleştirildi ('+draft.mode.toUpperCase()+').'):(n+' devre dışı bırakıldı.')};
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

 const projNameInput=h('input',{type:'text',maxlength:48,placeholder:'Örnek: Mobil Uygulamam','aria-label':'Proje adı',value:projDraft.name,oninput:e=>{projDraft.name=e.target.value},style:'flex:1 1 200px'});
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
     h('label',{class:'rowed small mut'},
      h('input',{type:'checkbox',class:'tick',checked:!!setup.allowPaidFailover,onchange:async e=>{
       await act('settings',{paid_failover:e.target.checked});last.setup='';drawSetup();
      }}),
      'Kota biterse işi ücretli API anahtarlı modele devret'
     )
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

   h('section',{class:'panel'},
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
function drawBrief(on){
 if(!S.project){put('brief');return}
 const busy=[...jobs.values()].filter(j=>j.project===S.project&&!j.end).length,wait=waitingProps(S.project).length,bugs=book().items.filter(x=>alive(x)&&x.type==='bulgu').length;
 if(!changed('brief',[on,busy,wait,bugs]))return;
 put('brief',on&&[[busy,'süren iş','#isler'],[wait,'onay bekliyor','#onaylar'],[bugs,'açık bulgu','#kararlar']].filter(x=>x[0]).map(([n,t,to])=>h('button',{type:'button',class:'pill',onclick:()=>go(to)},h('b',{text:n}),' '+t)))}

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
  h('div',{class:'tags'},h('span',{text:stamp(e.at)}),e.who!=='Kullanıcı'&&h('span',{text:e.who}),e.via&&h('span',{text:e.via}),e.phase==='Not'&&h('span',{text:'Ekip hafızasına not'}),e.file&&h('span',{text:'Dosya: '+e.file}),e.code&&h('span',{text:e.code+' kodu'}),e.share===false&&h('span',{text:'Özel'}),e.sourceJob&&jobs.has(e.sourceJob)&&h('span',{},'Kaynak: '+e.sourceWho)))}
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
  else if(e.phase==='İptal')out.push(line('Bu işi durdurdun.'));
  else if(e.phase==='Kesildi')out.push(cut(j,e));
  else if(!['Kontrol','Bitti','Oturum'].includes(e.phase))out.push(h('details',{},h('summary',{text:e.phase+' · '+e.who}),h('pre',{class:'raw',text:e.body})))}
 for(const p of j.props)if(p.pack&&!renewed.has(p.proposal))out.push(packCard(p));
 return out}
const sum=p=>p.files.reduce((s,f)=>[s[0]+f.add,s[1]+f.cut],[0,0]),plus=([a,c])=>'+'+a+' −'+c;
function packCard(p){
 return h('section',{class:'panel pack','aria-label':'Kod değişikliği'},h('div',{class:'head'},h('b',{text:p.files.length+' dosyada değişiklik'}),h('span',{class:'mut small',text:propState(p)})),
  h('ul',{},p.files.slice(0,5).map(f=>h('li',{},h('span',{text:f.path}),h('span',{class:'mut',text:f.kind==='değişti'?plus([f.add,f.cut]):f.kind}))),p.files.length>5&&h('li',{class:'mut',text:'ve '+(p.files.length-5)+' dosya daha'})),
  h('div',{},button(decisions.has(p.proposal)?'Kararı gör':'İncele',()=>openProp(p),decisions.has(p.proposal)?'btn':'btn main')))}
const votes=s=>Object.fromEntries([...s.matchAll(/(Codex|Claude|Gemini)(?:': | )(\d+)/g)].map(m=>[m[1],m[2]]));
function cut(j,e){
 const lastJob=ofThread(j.thread).at(-1)===j;
 return h('div',{class:'say'},line('İş yarıda kaldı. '+e.body,true),lastJob&&h('div',{},button('Devam et',async()=>{const id=await act('retry',{job:j.id});if(id)go('#job='+id)},'btn main')))}
const heldView=e=>h('section',{class:'panel','aria-label':'Güvenlik kontrolü'},h('b',{text:'Güvenlik ve gizlilik kontrolünden geçmedi'}),h('ul',{class:'plainlist'},e.body.split('\n').slice(1).filter(Boolean).map(t=>h('li',{text:t}))));
function answer(j,e,sent){
 const prop=j.props.find(p=>p.who===e.who),index=data.events.indexOf(e),id=j.id+e.who+index;
 return h('article',{class:'say'},h('div',{class:'name'},dot(e.who),e.who,h('small',{text:[e.step,e.seconds&&Math.round(e.seconds)+' sn'].filter(Boolean).join(' · ')})),
  j.start.file?h('div',{class:'rowed'},h('span',{text:prop?j.start.file+' için yeni sürüm hazırladı.':j.start.file+' için değişiklik önermedi.'}),prop&&button(decisions.has(prop.proposal)?'Kararı gör':'İncele',()=>openProp(prop),'btn')):md(e.body),wrote(e),
  h('div',{class:'acts'},button('Kopyala',()=>copy(e.body)),!j.start.file&&button('Göreve çevir',()=>toTask(j.thread)),button('Ayrıntılar',()=>toggle(id),'quiet',{'aria-expanded':String(S.open.has(id))})),
  S.open.has(id)&&h('div',{class:'panel small'},h('span',{class:'mut',text:[e.model,sent?.effort||e.effort,stamp(e.at),sent?.context&&'eklenen ekip mesajı: '+sent.context.length].filter(Boolean).join(' · ')}),
   sent&&h('details',{},h('summary',{text:'Ajana giden tam metin'}),h('pre',{class:'raw',text:sent.body}))))}
function wrote(e){
 const list=(noted.get(e.job+e.slot)||[]).filter(x=>x.who===e.who||x.via===e.who);if(!list.length)return null;
 const text=list.map(x=>x.entry==='durum'?'#'+x.on+' '+(x.state==='açık'?'yeniden açıldı':x.state):{karar:'karar',bulgu:'bulgu',itiraz:'itiraz'}[x.entry]+' #'+x.no);
 return h('button',{type:'button',class:'quiet told',onclick:()=>go('#kararlar')},ic('note',16),'Ekibe iletildi: '+text.join(', '))}
function toggle(id){if(!S.open.delete(id))S.open.add(id);draw()}
async function copy(t){
 try{await navigator.clipboard.writeText(t)}
 catch{const f=h('textarea',{value:t,class:'hidden','aria-hidden':'true'}),was=document.activeElement;document.body.append(f);f.select();const ok=document.execCommand('copy');f.remove();was?.focus();if(!ok)return toast('Kopyalanamadı. Metni seçip Ctrl+C veya Cmd+C ile kopyala.')}
 toast('Panoya kopyalandı.')}

function pilot(j){
 const steps=[];for(const e of j.ev){if(e.phase==='Yanıt'){const s=steps.findLast(s=>s.e.phase===e.step&&!s.a);if(s)s.a=e;continue}if(['Sırada','Kontrol','Bitti','Medium izni','Efor kararı','Oturum','Yeniden','Sürüyor','Bekliyor','Devam','Güvenlik'].includes(e.phase))continue;steps.push({e})}
 const open=steps.findIndex((s,i)=>S.open.has(j.id+'#'+i)),s=steps[open],end=j.ev.findLast(e=>['Sonuç','Kesildi','İptal'].includes(e.phase));
 return h('section',{class:'panel','aria-label':'Ekip çalışması'},h('div',{class:'head'},h('b',{text:'Ekip çalışması'}),h('span',{class:'mut small',text:j.end?(j.end.phase==='Bitti'?'Tamamlandı':j.end.phase==='İptal'?'Durduruldu':'Yarıda kaldı'):'Sürüyor'})),
  h('div',{class:'steps'},steps.map((x,i)=>h('button',{type:'button',class:'step','aria-expanded':String(i===open),onclick:()=>{steps.forEach((_,k)=>k!==i&&S.open.delete(j.id+'#'+k));toggle(j.id+'#'+i)}},x.e.target&&dot(x.e.target),x.e.phase))),
  s&&h('div',{class:'say'},s.e.target&&h('div',{class:'name'},dot(s.a?.who||s.e.target),s.a?.who||s.e.target,h('small',{text:[s.a?.model,s.a?.effort,s.a?.seconds&&Math.round(s.a.seconds)+' sn'].filter(Boolean).join(' · ')})),
   ['Geliştirme','Düzeltme','Planlama'].includes(s.e.phase)&&s.a&&!(j.start.code&&s.e.phase!=='Planlama')?h('pre',{class:'raw',text:s.a.body}):s.e.target?(s.a?md(s.a.body):line('Yanıt bekleniyor.')):md(s.e.body),s.a&&wrote(s.a)),
  end&&h('div',{class:'say'},md(end.phase==='Kesildi'?'İş yarıda kaldı. '+end.body:end.phase==='İptal'?'Bu işi durdurdun.':end.body.split('\n')[0])),
  h('div',{class:'rowed'},j.props.map(p=>!renewed.has(p.proposal)&&button(decisions.has(p.proposal)?p.file+' kararını gör':ask(p),()=>openProp(p),'btn')),
   j.end?.phase==='Kesildi'&&ofThread(j.thread).at(-1)===j&&button('Devam et',async()=>{const id=await act('retry',{job:j.id});if(id)go('#job='+id)},'btn main')))}

function drawNow(list){
 const key=JSON.stringify(list.map(j=>[j.id,ticketOf(j)?.ticket,waitText(j),parked(j),data.idle.includes(j.id),j.ev.at(-1).phase,data.live.filter(l=>l.job===j.id).map(l=>l.who)]));
 const again=changed('now',S.thread+key);
 if(again)put('now',list.map(j=>{
  const lives=data.live.filter(l=>l.job===j.id),askT=ticketOf(j),wait=parked(j)&&!askT,stuck=stuckOf(j);
  const who=j.mode==='Autopilot'?lives.map(l=>l.who):crewOf(j);
  return h('section',{class:'panel','aria-label':'Süren iş'},h('div',{class:'head'},h('b',{text:lives.length?'Şu an çalışıyor':askT?'İznini bekliyor':wait?stuck?.why==='kotası bitti'?'Kota bekleniyor':'Sırada':'Hazırlanıyor'}),h('span',{class:'rowed'},wait&&stuck&&!data.idle.includes(j.id)&&button(WITHOUT[stuck.who]+' sürdür',()=>act('without',{job:j.id,who:stuck.who}),'btn'),data.idle.includes(j.id)&&button('Beklemeden bitir',()=>act('finish',{job:j.id}),'btn'),button('Durdur',()=>act('cancel',{job:j.id}),'btn'))),
   wait&&line(waitText(j)),!wait&&!lives.length&&!askT&&line(data.paused?waitText(j):'Bağlantı kontrol ediliyor…'),
   askT&&h('div',{class:'say'},h('span',{text:askT.target+' daha derin düşünmek istiyor. '+askT.body}),h('div',{class:'rowed'},button('Bir kez izin ver',()=>act('effort',{id:askT.ticket,choice:'medium'}),'btn main'),button('Normal devam etsin',()=>act('effort',{id:askT.ticket,choice:'low'}),'btn'))),
   (lives.length?who:[]).map(n=>h('div',{class:'say'},h('div',{class:'name'},dot(n,lives.some(l=>l.who===n)),n,h('small',{'data-job':j.id,'data-who':n,'aria-live':'off'})),h('div',{class:'live','data-text':j.id+n,hidden:true,tabindex:0,'aria-live':'off'}))))}));
 for(const s of $('now').querySelectorAll('[data-job]')){const j=jobs.get(s.dataset.job),phase=j.mode==='Autopilot'&&j.ev.findLast(e=>e.target===s.dataset.who)?.phase,step=phase?phase+' · ':'';const t=agentText(j,s.dataset.who);s.textContent=step+(liveOf(j.id,s.dataset.who)?.doing?t:t.toLocaleLowerCase('tr'))}
 let grew=false;
 for(const b of $('now').querySelectorAll('[data-text]')){const l=data.live.find(l=>l.job+l.who===b.dataset.text),t=l?(l.size>l.text.length?'…':'')+l.text:'';if(b.dataset.now!==t){const end=b.scrollTop+b.clientHeight>=b.scrollHeight-30;b.dataset.now=t;b.replaceChildren(md(t));b.hidden=!t;if(end)b.scrollTop=b.scrollHeight;grew=true}}
 return again||grew}

/* ---- yazma kutusu ---- */
const codeOf=()=>!S.file&&S.code!==false&&data.code?.[S.project]?.name||'';
const locked=()=>!!S.thread&&ofThread(S.thread).some(j=>j.start.share===false);
const chosen=()=>activeAgents().filter(n=>S.people[n]&&(!blocked(n)||S.force[n]));
const canReply=()=>ofThread(S.thread).some(j=>j.mode!=='Not'&&(j.end||data.idle.includes(j.id)));
function drawComposer(){
 const enabled=activeAgents(),auto=S.mode>2,busy=blocking(S.thread),who=chosen(),pend=atts().some(a=>a.state!=='hazır');
 if(changed('mode',S.mode))put('modeButton',MODES[S.mode][0],ic('down',14));
 if(changed('people',JSON.stringify([S.mode,who,enabled,AGENTS.map(blocked)])))put('people',
  auto?h('span',{class:'mut small',text:S.mode===4?'Önce plan hazırlanır, onayınla başlar':'Bağlı ekip ('+enabled.join(', ')+')'})
  :enabled.map(n=>h('button',{type:'button',class:'pill who',c:n,'aria-pressed':String(who.includes(n)),onclick:()=>{const on=who.includes(n);S.people[n]=!on;S.force[n]=!on;keep.set('people',{...S.people});draw()}},h('span',{class:'dot'}),n))
 );
 const src=data.events[S.source],priv=locked()||!S.share,code=codeOf();
 if(changed('chips',JSON.stringify([S.file,S.source,priv,locked(),code])))put('chips',
  code&&h('span',{class:'chip'},ic('code',15),h('span',{text:code+' kodu'}),button(ic('x',14),()=>{S.code=false;draw()},'icon',{'aria-label':'Bu işte kodu kullanma'})),
  src&&h('span',{class:'chip'},h('span',{text:'Kaynak: '+src.who+' · '+clip(src.body,40)}),button(ic('x',14),()=>setSource(-1),'icon',{'aria-label':'Kaynağı kaldır'})),
  S.file&&h('span',{class:'chip'},ic('file',15),S.file==='+'?h('input',{type:'text',id:'newFile',value:S.newFile,placeholder:'örnek: fikirler.md','aria-label':'Yeni dosyanın adı',oninput:e=>S.newFile=e.target.value}):h('span',{text:S.file+' düzenlenecek'}),button(ic('x',14),()=>{S.file='';draw()},'icon',{'aria-label':'Dosyayı kaldır'})),
  priv&&h('span',{class:'chip'},ic('lock',15),h('span',{text:locked()?'Özel konuşma':'Bu konuşma özel olacak'}),!locked()&&button(ic('x',14),()=>{S.share=true;draw()},'icon',{'aria-label':'Ekiple paylaş'})));
 const need=S.mode===1||S.mode===2||S.mode===3?2:1,stop=!!busy;
 const enough=S.mode===3?enabled.length>=2:S.mode===4?enabled.length>=1:who.length>=need;
 if(changed('send',stop)){put('send',ic(stop?'stop':'up'));$('send').setAttribute('aria-label',stop?'Süren işi durdur':'Gönder')}
 if(changed('mic',!!voice))put('mic',ic(voice?'stop':'mic'));$('mic').setAttribute('aria-pressed',String(!!voice));
 if($('kitBox')&&changed('kit',JSON.stringify(data.kit)))put('kitBody',kitBody());
 $('send').disabled=S.sending||!stop&&(pend||!enough);
 if(!hinted){const n=$('draft').value.length;
  $('hint').className='';$('hint').textContent=stop?'Bu konuşmada iş sürüyor.':pend?'Dosyalar hazırlanıyor…':!enough?(need===2?'Bu mod en az 2 bağlı LLM ister (LLM Bağla menüsünden ekleyebilirsin).':'En az bir bağlı ajan seç.'):n>3000?n+' / 3500 karakter':code?'Değişiklikler önce onayına gelir; onayın olmadan gerçek kod değişmez.':''}}
let hinted=false,hintTimer;
function hintText(t,bad){clearTimeout(hintTimer);hinted=!!t;$('hint').textContent=t;$('hint').className=bad?'bad':'';if(t)hintTimer=setTimeout(()=>{hinted=false;if(data)draw()},8000)}
function setSource(i){S.source=i;if(jobs.get(data.events[i]?.job)?.start.share===false)S.share=false;draw()}
function grow(){const d=$('draft');d.style.height='auto';d.style.height=Math.max(32,d.scrollHeight)+'px'}
function saveDraft(){if(S.project){drafts[S.project]=$('draft').value;keep.set('drafts',drafts)}}
const unsaved=()=>!!$('draft').value.trim()||!!$('newRule')?.value.trim()||S.edit>0||Object.values(attached).some(l=>l.length)||!!voice;
async function files(){if(!S.project)return null;try{const r=await fetch('/files?project='+encodeURIComponent(S.project)),list=await r.json();return r.ok&&Array.isArray(list)?list:null}catch{return null}}

async function send(isNote){
 const text=$('draft').value.trim();if(S.sending)return;if(!text)return hintText('Önce mesajını yaz.',true);
 if(!S.project){go('#kurulum');return toast('Önce bir proje oluştur.')}
 const project=S.project,list=atts(),sent=[...list];if(blocking(S.thread)&&!isNote)return;
 if(!isNote&&sent.some(a=>a.state!=='hazır'))return hintText('Dosyaların hazırlanmasını bekle.',true);
 const x=isNote?{project,text}:{project,text,mode:MODES[S.mode][0],people:chosen(),thread:canReply()?S.thread:'',share:S.share&&!locked(),code:S.code!==false};
 if(!isNote){
  if(S.source>=0)x.source=S.source;
  if(S.file&&(S.mode===0||S.mode===3)){x.file=S.file==='+'?S.newFile.trim():S.file;if(!x.file)return hintText('Yeni dosyanın adını yaz.',true)}
  if(sent.length)x.media=sent.map(a=>a.type==='image'?{type:'image',name:a.name,file:a.file}:{type:'video',name:a.name,file:a.file,seconds:a.seconds,frames:a.frames})}
 S.sending=true;drawComposer();
 try{
  const id=await post(isNote?'note':'job',x);
  if(S.project===project&&$('draft').value.trim()===text){$('draft').value='';grow()}else if(S.project!==project)drafts[project]='';
  if(!isNote){for(const a of sent)discard(list,a);strip();S.source=-1;S.file='';S.newFile=''}
  saveDraft();await sync();if(S.project===project)go('#job='+id);if(isNote)toast('Not ekip hafızasına eklendi.')
 }catch(e){hintText(e.message,true)}finally{S.sending=false;draw();loop()}}
$('composer').onsubmit=e=>e.preventDefault();
$('send').onclick=()=>{const j=blocking(S.thread);if(j)act('cancel',{job:j.id});else send()};
$('draft').oninput=()=>{grow();saveDraft();hinted=false;drawComposer()};
$('draft').onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing&&(e.ctrlKey||e.metaKey||!e.shiftKey&&matchMedia('(pointer:fine)').matches)){e.preventDefault();if(!$('send').disabled&&!blocking(S.thread))send()}};

/* ---- görsel ve video ---- */
function strip(){
 put('strip',atts().map(a=>{
  const pic=h('button',{type:'button',class:'pic',onclick:()=>zoom(a.url,a.name,a.type==='video')},a.type==='video'&&ic('play',24));
  if(a.thumb)pic.style.backgroundImage=`url("${a.thumb}")`;
  return h('div',{class:'att'},pic,h('small',{text:a.state==='hazır'?a.name:a.state,title:a.name}),button(h('span',{},ic('x',14)),()=>{discard(atts(),a);strip();if(data)draw()},'x',{'aria-label':a.name+' kaldır'}))}))}
function discard(list,a){a.gone=true;a.request?.abort();a.part?.request?.abort();URL.revokeObjectURL(a.url);const i=list.indexOf(a);if(i>=0)list.splice(i,1)}
function upload(path,body,a,progress){return new Promise((ok,no)=>{const x=new XMLHttpRequest();a.request=x;x.open('POST','/upload/'+path);x.setRequestHeader('X-Studio','1');
 if(progress)x.upload.onprogress=e=>e.lengthComputable&&progress(Math.round(100*e.loaded/e.total));
 x.onload=()=>{try{const j=JSON.parse(x.responseText);j.error?no(Error(j.error)):ok(j.id)}catch{no(Error('Yüklenemedi'))}};x.onerror=()=>no(Error('Sunucuya ulaşılamadı'));x.onabort=()=>no(Error(''));x.send(body)})}
const once=(v,name,ms=15000)=>new Promise((ok,no)=>{const t=setTimeout(()=>no(Error('Video okunamadı')),ms);v.addEventListener(name,()=>{clearTimeout(t);ok()},{once:true});v.addEventListener('error',()=>{clearTimeout(t);no(Error('MP4 veya WebM dene'))},{once:true})});
async function framesOf(a){const v=h('video',{preload:'auto'});try{return await takeFrames(a,v)}finally{v.removeAttribute('src');v.load()}}
async function takeFrames(a,v){
 v.muted=true;const ready=once(v,'loadeddata');v.src=a.url;await ready;
 if(!isFinite(v.duration)){const s=once(v,'seeked');v.currentTime=1e7;await s}
 const long=isFinite(v.duration)?v.duration:v.currentTime;if(!long)throw Error('Video boş');
 const n=Math.min(10,Math.max(3,Math.ceil(long/2))),scale=Math.min(1,1280/Math.max(v.videoWidth,v.videoHeight)),c=h('canvas',{width:Math.max(1,Math.round(v.videoWidth*scale)),height:Math.max(1,Math.round(v.videoHeight*scale))}),g=c.getContext('2d'),out=[];
 for(let i=0;i<n&&!a.gone&&!a.stop;i++){
  const t=long*(i+.5)/n,s=once(v,'seeked');v.currentTime=t;await s;g.drawImage(v,0,0,c.width,c.height);
  const blob=await new Promise(r=>c.toBlob(r,'image/jpeg',.86));if(!i){a.thumb=c.toDataURL('image/jpeg',.6);strip()}
  out.push({file:await upload('image',blob,a.part={}),t:Math.round(t*10)/10})}
 a.seconds=Math.round(long*10)/10;a.frames=out}
async function addFiles(fileList){
 if(!S.project)return toast('Önce bir proje oluştur.');
 const project=S.project,list=atts(),bad=[];
 for(const f of fileList){
  const type=/^image\/(png|jpeg|webp)$/.test(f.type)?'image':/^video\/(mp4|webm|quicktime)$/.test(f.type)||/\.mov$/i.test(f.name)?'video':'';
  if(!type){bad.push(f.name+': yalnızca PNG, JPG, WebP, MP4, MOV ve WebM');continue}
  if(list.length>=8){bad.push('En fazla 8 dosya');break}
  if(f.size>(type==='video'?200e6:10e6)){bad.push(f.name+': boyut sınırı aşıldı');continue}
  const url=URL.createObjectURL(f),a={type,name:f.name||'Görsel',url,thumb:type==='image'?url:'',state:'Yükleniyor'};list.push(a);
  const show=t=>{a.state=t;if(S.project===project)strip()};
  (async()=>{
   try{
    if(type==='image')a.file=await upload('image',f,a);
    else{const p=upload('video',f,a,n=>show('Yükleniyor %'+n));p.catch(()=>{a.stop=true});await framesOf(a);a.file=await p}
    show('hazır')}
   catch(e){if(!a.gone){discard(list,a);if(e.message)hintText(a.name+': '+e.message,true);if(S.project===project)strip()}}
   if(data)draw()})()}
 strip();if(data)draw();if(bad.length)hintText(bad.join(' · '),true)}
$('pick').onchange=e=>{addFiles([...e.target.files]);e.target.value=''};
addEventListener('paste',e=>{const f=[...e.clipboardData?.files||[]];if(f.length&&S.view==='sohbet'){e.preventDefault();addFiles(f)}});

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
 if(!v.parts.length)return;const parts=v.parts,spoke=v.spoke,project=v.project;v.parts=[];v.size=0;v.quiet=0;v.spoke=false;if(!spoke)return;
 turning++;queue=queue.then(async()=>{try{if(v.dropped)return;const t=await post('speech',wav(parts),true);if(t&&!v.dropped){v.wrote=true;if(S.project===project)insert(t);else later(project,t)}}catch(e){hintText(e.message,true)}finally{turning--;if(!voice&&!turning&&!v.wrote&&!v.dropped)hintText('Konuşma duyulmadı. Mikrofonu kontrol edip yeniden dene.',true);last.voice='';voiceBar()}})}
async function startVoice(){
 if(!data.speech)return voiceSetup();
 let stream;try{stream=await navigator.mediaDevices.getUserMedia({audio:{channelCount:1,echoCancellation:true,noiseSuppression:true,autoGainControl:true}})}
 catch(e){return hintText(e.name==='NotAllowedError'?'Mikrofon izni verilmedi. Tarayıcının veya sistemin mikrofon izinlerini kontrol et.':'Mikrofon bulunamadı.',true)}
 const ctx=new AudioContext({sampleRate:16000}),node=ctx.createScriptProcessor(4096,1,1),v=voice={stream,ctx,node,parts:[],size:0,quiet:0,spoke:false,floor:.01,at:Date.now(),project:S.project,wrote:false,dropped:false};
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
function later(p,t){const old=drafts[p]||'';drafts[p]=old+(old&&!/\s$/.test(old)?' ':'')+t;keep.set('drafts',drafts)}
/* Kurulu değilse: ne kadar indirileceği söylenir, kullanıcı isterse indirilir */
function kitBody(){const k=data.kit.ses;return [
 k.ready?h('p',{text:'Sesle yazma hazır. Mikrofon düğmesine basıp konuşabilirsin.'}):h('p',{class:'mut',text:'Sesini bu bilgisayarda yazıya çevirir, ses kaydın dışarı gönderilmez. Bir kez '+Math.round(k.size/1e6)+' MB indirilir (Whisper modeli, Hugging Face ve GitHub).'}),
 !k.ready&&k.need&&h('p',{},'Önce Terminal’de şunu çalıştır: ',h('code',{text:k.need})),
 k.error&&h('p',{class:'wrong',role:'alert',text:k.error}),
 h('div',{class:'rowed'},!k.ready&&(k.busy?h('span',{class:'mut',role:'status',text:'İndiriliyor · %'+k.percent}):k.percent!==100&&button(k.error?'Yeniden dene':'İndir ve kur',()=>act('kit',{name:'ses'}),'btn main')),button('Kapat',()=>$('kitBox').close(),'btn'))].filter(Boolean)}
function voiceSetup(){if($('kitBox'))return;const d=dialog('small','Sesle yazma',h('h2',{text:'Sesle yazma'}),h('div',{id:'kitBody'},kitBody()));d.id='kitBox'}
let starting=false;
$('mic').onclick=async()=>{if(voice)return stopVoice();if(starting)return;starting=true;try{await startVoice()}finally{starting=false}};

/* ---- işler & defter ---- */
const seg=(text,hash,on,n)=>h('button',{type:'button',class:'step',onclick:()=>go(hash),'aria-pressed':String(on)},text,n>0&&h('span',{class:'mut',text:n}));
function jobsFrame(){
 const n=book().items.filter(x=>alive(x)&&x.type!=='karar').length,f=openIdeas().length;
 if(changed('jobsFrame',S.tab)){last.board=last.ledger=last.ideas=last.jobsHead='';put('v-isler',h('div',{id:'jobsHead',class:'rowed'}),h('div',{id:'jobsBody'}));
  if(S.tab==='defter')put('jobsBody',h('form',{class:'rowed add',onsubmit:async e=>{e.preventDefault();const f=$('newRule'),t=f.value.trim();if(!t||f.disabled||!S.project)return;f.disabled=true;const id=await act('ledger',{project:S.project,action:'karar',text:t});f.disabled=false;if(id){f.value='';toast('Karar deftere yazıldı.')}f.focus()}},
   h('input',{type:'text',id:'newRule',maxlength:400,autocomplete:'off',placeholder:'Ekibin uyacağı bir karar yaz','aria-label':'Yeni karar'}),h('button',{type:'submit',class:'btn main',text:'Karar ekle'})),h('div',{id:'ledgerList'}))}
 if(changed('jobsHead',S.tab+n+'.'+f))put('jobsHead',h('h1',{text:'İşler'}),h('div',{class:'steps grow',role:'group'},seg('Akış','#isler',S.tab==='akis'),seg('Kararlar ve bulgular','#kararlar',S.tab==='defter',n),seg('Öneriler','#oneriler',S.tab==='fikir',f)),h('button',{type:'button',class:'btn main',onclick:()=>newTalk()},ic('plus'),'Yeni iş'))}
const mark=(action,no,more={},project=S.project)=>act('ledger',{project,action,no,...more});
function undoable(action,x,said){const p=S.project;mark(action,x.no).then(ok=>ok&&toast('#'+x.no+' '+said,'Geri al',()=>mark('aç',x.no,{},p)))}
function fixIt(x){newTalk('#'+x.no+' numaralı bulguyu düzelt: '+x.text)}
const packOf=x=>waitingProps(S.project).find(p=>p.pack&&p.job===x.job);
function entryCard(x){
 const items=book().items,against=items.filter(y=>y.type==='itiraz'&&y.on===x.no&&y.state==='açık'),p=x.type==='bulgu'&&x.draft&&packOf(x);
 return h('article',{class:'entry'},h('p',{},h('span',{class:'mut',text:'#'+x.no+' '}),x.text),
  h('div',{class:'mut small',text:[x.who,stamp(x.at)].filter(Boolean).join(' · ')}),
  against.map(y=>h('div',{class:'against'},h('p',{},h('b',{text:y.who+' itiraz etti: '}),y.text),h('div',{class:'rowed'},button('Kalsın',()=>mark('kalsın',y.no),'btn'),button('Kapat',()=>mark(x.type==='karar'?'kaldır':'kapat',x.no),'btn')))),
  h('div',{class:'acts'},x.type==='karar'?[!against.length&&button('Kaldır',()=>undoable('kaldır',x,'kaldırıldı.'))]:[p?button('Değişikliği incele',()=>openProp(p)):x.state==='açık'&&button('Düzelttir',()=>fixIt(x)),!against.length&&button('Kapat',()=>undoable('kapat',x,'kapandı.'))],
   x.thread&&ofThread(x.thread).length>0&&button('Konuşmayı aç',()=>openThread(x.thread))))}
function drawLedger(){
 if(!S.project){put('ledgerList',h('div',{class:'none',text:'Önce bir proje oluştur.'}));return}
 const {items,news}=book(),live=items.filter(alive);
 const key=JSON.stringify([S.project,items,news]);if(!changed('ledger',key))return;
 const mineToo=x=>x.who==='Kullanıcı'||x.state==='onaylandı',group=(name,list,none)=>(list.length>0||none)&&h('section',{class:'lane'},h('h2',{text:name+(list.length?' · '+list.length:'')}),list.map(entryCard),!list.length&&h('div',{class:'none',text:none}));
 put('ledgerList',h('div',{class:'board two'},
  h('div',{class:'lane'},group('Kararların',live.filter(x=>x.type==='karar'&&mineToo(x)),'Buraya yazdığın kararlar bağlı ajanların her isteminde yer alır.'),group('Ekibin kararları',live.filter(x=>x.type==='karar'&&!mineToo(x)))),
  h('div',{class:'lane'},group('Önemli bulgular',live.filter(x=>x.type==='bulgu'&&x.level==='önemli'),'Açık bulgular kapanana kadar izlenir.'),group('Küçük bulgular',live.filter(x=>x.type==='bulgu'&&x.level!=='önemli')))))}

const pano=(action,more={},project=S.project)=>act('board',{project,action,...more});
const TEAM='Ekip',faces=n=>n===TEAM?activeAgents().map(a=>dot(a)):[dot(n)];
const todoOf=t=>board().todos.findLast(x=>x.run===t),mineOnly=l=>l.filter(x=>x.project===S.project);
const retryJob=async j=>{const id=await act('retry',{job:j.id});if(id)go('#job='+id)};
const waitingPlans=()=>mineOnly(board().plans).filter(p=>['öneri','onaylandı','durdu'].includes(p.state));
function stage(t){
 const list=ofThread(t),j=list.at(-1),open=list.flatMap(x=>x.props).filter(p=>!decisions.has(p.proposal)),good=open.filter(p=>fresh[p.proposal]!==false);
 if(!j.end){
  if(ticketOf(j))return ['you','İznini bekliyor',[button('İzni gör',()=>openThread(t),'btn main')]];
  if(!parked(j))return ['run','Çalışıyor',[]];
  return ['wait',waitText(j),[]]}
 if(good.length)return ['you',good.length+' öneri onayını bekliyor',[button('İncele',()=>openProp(good[0]),'btn main')]];
 if(j.end.phase==='Kesildi')return ['you','Yarıda kaldı',[button('Devam et',()=>retryJob(j),'btn main')]];
 return ['done','',[]]}
function isTask(t){
 const list=ofThread(t),j=list.at(-1);if(list.every(x=>x.mode==='Not'))return false;
 if(j.mode==='Hedef'&&board().plans.some(p=>p.thread===t))return false;
 return !j.end||!!meta(t).task||list.some(x=>x.mode==='Autopilot'||x.start.file||x.start.todo||x.props.length)}
function taskCard(t){
 const j=ofThread(t).at(-1),[lane,next,acts]=stage(t),people=crewOf(j);
 return h('article',{class:'task'},h('button',{type:'button',class:'open',onclick:()=>openThread(t),text:nameOf(t)}),
  h('div',{class:'rowed small mut'},people.map(n=>dot(n)),h('span',{text:people.join(', ')}),h('span',{class:'when',text:stamp(j.ev.at(-1).at)})),
  next&&h('p',{class:'next',text:next}),h('div',{class:'rowed'},acts))}
function todoCard(x){
 return h('article',{class:'task'},h('b',{text:x.title}),h('p',{class:'mut small',text:x.text}),
  h('div',{class:'rowed'},button('Başlat',()=>pano('başlat',{id:x.id}),'btn main'),button('Kapat',()=>pano('kapat',{id:x.id}),'quiet')))}
const SAID={bekliyor:'Sırada',sürüyor:'Yapılıyor',onayda:'Onayda',kaldı:'Yarıda kaldı',bitti:'Bitti',atlandı:'Atlandı',kapandı:'Atlandı',reddedildi:'Uygulanmadı'};
const picker=(value,fn,label)=>h('select',{'aria-label':label,class:'slim',onchange:e=>fn(e.target.value)},[TEAM,...activeAgents()].map(n=>h('option',{value:n,text:n,selected:n===value})));
function planCard(p){
 const name=meta(p.thread).name||'Plan';
 if(p.state==='öneri'){
  if(S.plan?.id!==p.id)S.plan={id:p.id,tasks:p.tasks.map(t=>({...t}))};
  const T=S.plan;
  return h('section',{class:'panel plan'},h('div',{class:'head'},h('b',{text:name+' · onayını bekliyor'})),p.summary&&h('p',{text:p.summary}),
   h('ol',{class:'plantasks'},T.tasks.map((t,i)=>h('li',{},h('span',{class:'no',text:i+1}),h('span',{class:'grow',text:t.title}),picker(t.agent,v=>{t.agent=v},'Sorumlu')))),
   h('div',{class:'rowed'},button('Planı onayla ve başlat',()=>pano('plan',{id:p.id,tasks:T.tasks}),'btn main'),button('Vazgeç',()=>pano('vazgeç',{id:p.id}),'quiet')))}
 const list=mineOnly(board().todos).filter(x=>x.plan===p.id).sort((a,b)=>a.no-b.no),done=list.filter(x=>['bitti','atlandı','kapandı'].includes(x.state)).length;
 return h('section',{class:'panel plan'},h('div',{class:'head'},h('b',{text:name}),h('span',{class:'mut small',text:done+' / '+list.length+' bitti'})),
  h('ol',{class:'plantasks'},list.map(x=>h('li',{},h('span',{class:'no',text:x.no}),h('span',{class:'grow',text:x.title}),h('span',{class:'mut small',text:SAID[x.state]})))))}
function goalTalk(j){
 const out=[mine(j.start)],p=board().plans.find(p=>p.job===j.id);
 if(p)out.push(h('section',{class:'panel'},h('b',{text:p.tasks.length+' görevlik plan'}),p.summary&&h('p',{text:p.summary}),button('Planı İşler sayfasında gör',()=>go('#isler'),'btn main')));
 return out}
function toTask(t){
 const name=h('input',{type:'text',maxlength:80,value:meta(t).name||'',placeholder:'Kısa ad'}),text=h('textarea',{rows:4,maxlength:3000,value:'Bu konuşmada vardığımız sonucu uygula.'}),project=S.project;let agent=TEAM;
 const d=dialog('small','Göreve çevir',h('h2',{text:'Göreve çevir'}),h('form',{class:'stack',onsubmit:async e=>{e.preventDefault();try{await post('board',{project,action:'görev',title:name.value.trim(),text:text.value.trim(),agent,thread:t,start:true});d.close();await sync();go('#isler')}catch(err){toast(err.message)}}},name,text,picker(TEAM,v=>{agent=v},'Sorumlu'),h('div',{class:'rowed'},h('button',{type:'submit',class:'btn main',text:'Şimdi başlat'}),button('Vazgeç',()=>d.close(),'btn'))))}
let floating=null;
function closeFloat(){floating?.remove();floating=null}
document.addEventListener('pointerdown',e=>{if(floating&&!floating.contains(e.target)&&!e.target.closest('.dots'))closeFloat()});
function talkMenu(btn,t){
 const again=floating?.dataset.t===t.id;closeFloat();if(again)return;
 const go_=fn=>()=>{closeFloat();fn()};
 floating=h('div',{class:'pop free',role:'menu'},entry(null,'Adını değiştir',go_(()=>askText('Konuşmanın adı',t.name,'Yeni ad',nm=>pano('ad',{thread:t.id,name:nm})))),entry(null,t.closed?'Arşivden çıkar':'Arşivle',go_(()=>pano('arşiv',{thread:t.id,on:!t.closed}))));
 floating.dataset.t=t.id;document.body.append(floating);const r=btn.getBoundingClientRect();floating.style.left=Math.max(8,Math.min(r.right-20,innerWidth-floating.offsetWidth-8))+'px';floating.style.top=Math.max(8,r.bottom+4)+'px'}
function askText(title,value,label,fn){const f=h('input',{type:'text',maxlength:60,value,'aria-label':label}),d=dialog('small',title,h('h2',{text:title}),h('form',{class:'rowed',style:'margin-top:16px',onsubmit:e=>{e.preventDefault();const v=f.value.trim();if(!v)return;d.close();fn(v)}},f,h('button',{type:'submit',class:'btn main',text:'Kaydet'}),button('Vazgeç',()=>d.close(),'btn')));f.focus()}

function drawBoard(){
 jobsFrame();if(S.tab==='defter')return drawLedger();if(S.tab==='fikir')return drawIdeas();
 const threads=[...new Set([...jobs.values()].filter(j=>j.project===S.project).map(j=>j.thread))].filter(isTask);
 const live=threads.filter(t=>!meta(t).closed),lanes={wait:[],run:[],you:[],done:[]};for(const t of live)lanes[stage(t)[0]].push(t);
 const todos=mineOnly(board().todos).filter(x=>x.state==='bekliyor'&&!x.plan),plans=waitingPlans();
 const lane=(name,cards,none)=>h('section',{class:'lane'},h('h2',{text:name+(cards.length?' · '+cards.length:'')}),cards,!cards.length&&h('div',{class:'none',text:none}));
 put('jobsBody',plans.length>0&&h('div',{class:'plans'},plans.map(planCard)),h('div',{class:'board'},
  lane('Seni bekliyor',lanes.you.map(taskCard),'Bekleyen onay yok.'),
  lane('Yapılıyor',lanes.run.map(taskCard),'Şu an çalışan yok.'),
  lane('Bekliyor',[...lanes.wait.map(taskCard),...todos.map(todoCard)],'Sırada iş yok.'),
  lane('Bitti',lanes.done.slice(0,8).map(taskCard),'Biten işler burada görünür.')))}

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

/* ---- onaylar ---- */
const ask=p=>p.pack?'Değişikliği incele':p.file+' dosyasını incele';
function openProp(p){S.pick=p.proposal;go('#onaylar')}
const RESULT={'Onayla':'Uygulandı','Reddet':'Reddedildi','Geri al':'Geri alındı'};
const packs=new Map();
async function loadPack(id){
 if(packs.has(id))return;packs.set(id,null);
 try{const r=await fetch('/pack/'+id);packs.set(id,r.ok?await r.json():{error:true})}catch{packs.set(id,{error:true})}
 draw()}
const propState=p=>RESULT[decisions.get(p.proposal)]||(fresh[p.proposal]===false?'Eskidi':'Bekliyor');
const diffLines=t=>h('div',{class:'code',tabindex:0},(t||'').split('\n').map(l=>h('div',{class:l[0]==='+'?'add':l[0]==='-'?'del':l.startsWith('@@')?'at':'',text:l||' '})));
const fileDiffs=list=>list.map((f,i)=>h('details',{open:list.length<4||!i},h('summary',{},h('span',{class:'grow',text:f.path}),h('span',{class:'mut',text:plus([f.add,f.cut])})),f.binary?h('p',{class:'mut small about',text:'İkili dosya'}):diffLines(f.diff)));
function packView(e,j){
 loadPack(e.proposal);const list=packs.get(e.proposal);
 return h('section',{class:'diff'},h('header',{},h('span',{text:j?nameOf(j.thread):e.files.length+' dosyada değişiklik'}),j&&button('Konuşmayı aç',()=>openThread(j.thread))),
  h('div',{class:'about'},e.body?md(e.body):h('p',{class:'mut',text:'Açıklama yok.'})),
  list?.error?h('p',{class:'mut small about',text:'Fark okunamadı.'}):list?fileDiffs(list):h('p',{class:'mut small about',text:'Fark yükleniyor…'}))}
function drawApprovals(){
 while(renewed.has(S.pick))S.pick=renewed.get(S.pick);
 const all=data.events.filter(e=>e.proposal&&e.project===S.project&&!renewed.has(e.proposal)).reverse(),wait=all.filter(p=>propState(p)==='Bekliyor'),rest=all.filter(p=>!wait.includes(p));
 let e=all.find(p=>p.proposal===S.pick)||wait[0];
 const past=S.open.has('gecmis')||e&&rest.includes(e);
 const key=JSON.stringify([S.project,e?.proposal,past,all.map(p=>p.proposal.slice(0,6)+propState(p)),e?.pack&&!!packs.get(e.proposal)]);if(!changed('approvals',key))return;
 const row=p=>h('button',{type:'button',class:'file','aria-current':p===e?'true':null,onclick:()=>{S.pick=p.proposal;draw()}},dot(p.who),h('span',{},p.file,h('small',{text:p.who+' · '+stamp(p.at)})),h('span',{text:propState(p)}));
 const kids=[h('h1',{text:wait.length?wait.length+' onay bekliyor':'Onaylar'})];
 if(!all.length)kids.push(h('p',{class:'mut',text:'Ajanlar dosya değişikliği önerdiğinde burada görünür. Onaylamadan hiçbir dosya değişmez.'}));
 else{
  const s=e&&propState(e),j=e&&jobs.get(e.job);
  const decide=async action=>{const ok=await act('decision',{id:e.proposal,action});if(ok){await freshen();draw()}};
  kids.push(h('div',{class:'split'},
   h('div',{},wait.map(row),!wait.length&&h('p',{class:'mut',text:'Bekleyen öneri yok.'}),rest.length>0&&button((past?'Geçmişi gizle':'Geçmiş')+' · '+rest.length,()=>{toggle('gecmis')}),past&&rest.map(row)),
   h('div',{},e?[
    e.pack?packView(e,j):h('section',{class:'diff'},h('header',{},h('span',{text:e.file})),diffLines(e.body)),
    h('div',{class:'foot'},
     (s==='Bekliyor'||s==='Eskidi')&&button('Reddet',()=>decide('Reddet'),'btn'),
     s==='Bekliyor'&&button('Onayla',()=>decide('Onayla'),'btn main'),
     s==='Uygulandı'&&button('Geri al',()=>decide('Geri al'),'btn'))
   ]:h('p',{class:'mut',text:'Listeden bir öneri seç.'}))))}
 put('v-onaylar',kids)}

/* ---- günlük ---- */
function drawLog(){
 if(changed('logpage','1'))put('v-gunluk',h('div',{class:'rowed'},h('h1',{class:'grow',text:'Günlük'}),h('a',{class:'btn',href:'/report',download:'Rapor.md',text:'Raporu indir'})),
  h('div',{class:'rowed'},h('input',{type:'search',id:'logFind',placeholder:'Kayıtlarda ara',style:'flex:1 1 220px',oninput:()=>draw()})),h('div',{id:'logList'}));
 const q=low($('logFind').value.trim());if(!changed('logs',[data.events.length,q].join('|')))return;
 const list=data.events.map((e,i)=>[e,i]).filter(([e])=>!q||low(e.title+' '+e.body).includes(q)).reverse();
 put('logList',list.slice(0,200).map(([e,i])=>h('details',{class:'rec','data-i':i,ontoggle:x=>{const d=x.currentTarget;if(d.open&&!d.querySelector('.raw'))d.append(h('pre',{class:'raw',text:e.body||'İçerik yok.'}))}},h('summary',{},h('time',{text:stamp(e.at)}),h('span',{text:e.who}),h('span',{text:e.title})))))}

/* ---- kod klasörü & yeni proje diyaloğu ---- */
function linkCode(){
 if(!S.project){go('#kurulum');return}
 const now=data.code?.[S.project],f=h('input',{type:'text',value:now?.path||'',placeholder:'~/Projelerim/Uygulama veya C:\\Projelerim\\Uygulama',style:'flex:1 1 320px'});
 const note=h('p',{class:'wrong',role:'alert',hidden:true}),project=S.project;
 const save=async v=>{try{await post('link',{project,path:v});d.close();await sync();toast(v?'Kod klasörü bağlandı.':'Kod klasörü ayrıldı.')}catch(e){note.textContent=e.message;note.hidden=false}};
 const d=dialog('small','Kod klasörü',h('h2',{text:S.project+' kod klasörü'}),h('p',{class:'mut',text:'Ajanlar bu klasörün kopyasında çalışır. Gerçek dosyalar yalnızca sen onaylayınca değişir.'}),
  h('form',{class:'rowed',onsubmit:e=>{e.preventDefault();save(f.value)}},f,h('button',{type:'submit',class:'btn main',text:now?'Kaydet':'Bağla'}),now&&button('Ayır',()=>save(''),'btn')),note);f.focus()}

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
 if(cmd==='find'){if(matchMedia('(max-width:820px)').matches)rail(true);else setSide(true);$('findTalk').focus();return $('findTalk').select()}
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
  entry('plug','LLM Bağla ve Ayarlar',x(()=>go('#kurulum')),activeAgents().length?activeAgents().join(', ')+' bağlı':'Model bağla'),
  entry(data.paused?'play':'pause',data.paused?'Sırayı aç':'Sırayı duraklat',x(()=>act(data.paused?'resume':'pause'))),
  entry('mic','Sesle yazma',x(voiceSetup),data.kit?.ses.ready?'Kurulu':'Kurulu değil'),
  h('hr'),
  entry(data.update?.auto?'check':'x','Yeni sürümleri kendiliğinden denetle',x(()=>act('updates/auto',{on:!data.update?.auto})),data.update?.auto?'Açık':'Kapalı')]],
 ['Yardım',x=>[
  entry('gift','Güncellemeleri denetle',x(checkUpdates)),
  entry('history','Sürüm seç',x(versionDialog),'Önceki bir sürüme de dönebilirsin'),
  h('hr'),
  entry('check','Bağlantı ve ortam denetimi',x(()=>go('#kurulum'))),
  entry('help','Hakkında',x(about))]]
];
const barMenus=BAR.map(([name,fill])=>{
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
 entry('plus','Yeni proje oluştur',()=>{M.close();newProjectDialog()}),
 h('hr'),
 S.project&&entry('code','Kod klasörü',()=>{M.close();linkCode()},data.code?.[S.project]?.path||'Bağlı değil'),
]);
menu($('modeButton'),$('modeMenu'),M=>MODES.map(([n,t],i)=>entry(null,n,()=>{S.mode=i;keep.set('mode',i);M.close();if(S.file&&(i===1||i===2||i===4)){S.file='';hintText('Bu modda dosya düzenlenmez.')}draw();$('draft').focus()},t,{'aria-current':i===S.mode?'true':null})));
menu($('more'),$('moreMenu'),M=>[
 entry('plus','Görsel veya video ekle',()=>{M.close();$('pick').click()},'Sürükleyip bırakabilir veya yapıştırabilirsin'),
 S.project&&entry('file','Dosya üzerinde çalış',async()=>{const project=S.project,list=await files();if(M.pop.hidden||S.project!==project)return;if(!list){M.close();return hintText('Dosyalar okunamadı.',true)}M.pop.replaceChildren(...[...list.map(f=>entry('file',f,()=>{S.file=f;if([1,2,4].includes(S.mode))S.mode=0;M.close();draw()})),entry('plus','Yeni dosya',()=>{S.file='+';if([1,2,4].includes(S.mode))S.mode=0;M.close();draw();$('newFile')?.focus()})]);M.pop.querySelector('button')?.focus()},'Seçtiğin dosya için öneri hazırlarlar'),
 h('hr'),
 entry('note','Yalnızca not bırak',()=>{M.close();send(true)},'Ekip hafızasına eklenir, ajan çağrılmaz',{disabled:locked()||!S.share||!S.project}),
 entry('lock',S.share?'Özel konuşma yap':'Ekiple paylaş',()=>{S.share=!S.share;M.close();draw()},S.share?'Mesajlar diğer konuşmalara aktarılmaz':'Mesajlar projedeki ekibe aktarılır',{disabled:locked()})
]);
put('openRail',ic('menu'));put('newTalk',ic('plus'));put('more',ic('plus'));
$('openRail').onclick=()=>rail(true);$('shade').onclick=()=>{rail(false);$('openRail').focus()};$('newTalk').onclick=()=>newTalk();$('findTalk').oninput=()=>draw();
$('pause').onclick=()=>act(data.paused?'resume':'pause');

$('draft').value=(S.project&&drafts[S.project])||'';grow();
loop();
