'use strict';
const $=id=>document.getElementById(id), names=['Home','Draw','Away'], num=n=>Number(n).toLocaleString('en-US'), pct=n=>n==null?'—':(100*n).toFixed(1)+'%';
const node=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n};
let edition='',menu,group,key,page=0,activeRow=null,sourcePage=0,sourceList=null,fields=null,issued=0,quoteRequest=0,recordRequest=0,selectedTab='matches';
function message(s){$('status').textContent=s}
async function read(id){const response=await fetch('?api=history&key='+encodeURIComponent(id)+(edition?'&edition='+edition:''),{cache:'no-store'});if(!response.ok)throw Error('Historical view '+response.status+' · '+id);const h=response.headers.get('X-DHR-History');if(edition&&h!==edition)throw Error('Historical edition changed');edition=h;return response.json()}
function act(fn){return (...args)=>Promise.resolve().then(()=>fn(...args)).catch(e=>message(e.message))}
function options(id,items,preferred){const s=$(id);s.replaceChildren();for(const [value,label] of items)s.add(new Option(label,value));if(items.some(i=>i[0]===preferred))s.value=preferred}
function table(parent,labels,rows,select=null){
 const t=node('table'),thead=node('thead'),h=node('tr');for(const l of labels)h.append(node('th',l));thead.append(h);t.append(thead);const body=node('tbody');
 for(const [i,vals] of rows.entries()){const tr=node('tr');for(const [j,v] of vals.entries()){const c=node('td');if(j===0&&select){const b=node('button',v);b.onclick=act(()=>{for(const r of body.children)r.classList.remove('active');tr.classList.add('active');return select(i)});c.append(b)}else c.textContent=v??'—';tr.append(c)}body.append(tr)}t.append(body);$(parent).replaceChildren(t);return body;
}
function showRaw(cols,vals){table('values',['Original field','Recorded value'],cols.map((v,i)=>[v,vals[i]??'']));if(!$('dialog').open)$('dialog').showModal()}
function svg(tag,attrs){const n=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);return n}
function plot(id,series,labels,limit=0){
 const s=svg('svg',{viewBox:'0 0 340 120',role:'img','aria-label':labels.join(', ')});s.append(svg('path',{d:'M15 4V103H331',stroke:'#516977',fill:'none'}));const hi=limit||Math.max(1,...series.flat().map(v=>v[1]));
 for(const [j,points] of series.entries()){const color=['#78e2c3','#bbb3fa'][j];const pts=points.map(([l,n],i)=>[20+305*i/Math.max(1,points.length-1),100-90*n/hi,l,n]);s.append(svg('polyline',{points:pts.map(p=>p[0]+','+p[1]).join(' '),stroke:color,'stroke-width':2.4,fill:'none'}));
 for(const [x,y,l,n] of pts){const p=svg('circle',{cx:x,cy:y,r:3,fill:color}),tip=svg('title',{});tip.textContent=labels[j]+' · '+l+' · '+n.toFixed(3);p.append(tip);s.append(p)}}
 const foot=node('small');if(series[0]?.length)foot.textContent=series[0][0][0]+'  —  '+series[0][series[0].length-1][0];$(id).replaceChildren(s,foot);
}
async function init(){
 edition='';sourceList=null;menu=await read('menu');const i=menu.inventory;
 $('summary').textContent=num(i.unique_matches)+' unique matches across '+i.countries+' countries and '+i.competitions+' competitions';
 $('quality').textContent=num(i.physical_files)+' inbox files · Verified in both SQL stores';$('edition').textContent='Historical edition '+edition.slice(0,16)+' · local research';
 $('completeness').textContent=num(i.source_observations)+' distinct-source observations · '+num(i.rejected_observations)+' flagged · '+num(i.missing_cells)+' missing cells · '+num(i.missing_half_time)+' matches missing half-time scores · '+num(i.duplicate_clean_observations)+' clean overlapping rows · '+i.rejected_files.length+' rejected files';
 const cs=[...new Set(menu.cohorts.map(c=>c[0]))];options('country',cs.map(v=>[v,v]),cs.includes('England')?'England':cs[0]);await country();message('Verified historical edition loaded');
}
const compNames={E0:'Premier League',E1:'Championship',E2:'League One',E3:'League Two',EC:'National League',D1:'Bundesliga',D2:'2. Bundesliga',I1:'Serie A',SP1:'La Liga',F1:'Ligue 1',SC0:'Premiership'};
async function country(){const ds=[...new Set(menu.cohorts.filter(c=>c[0]===$('country').value).map(c=>c[1]))];options('division',ds.map(d=>[d,compNames[d]?d+' · '+compNames[d]:d]),ds.includes('E0')?'E0':ds[0]);await division()}
async function division(){const seasons=menu.cohorts.filter(c=>c[0]===$('country').value&&c[1]===$('division').value).sort((a,b)=>b[2].localeCompare(a[2]));options('season',seasons.map(c=>[c[3],c[2]]),seasons.find(c=>c[2]==='2024/2025')?.[3]);await season()}
async function season(){
 const turn=++issued;key=$('season').value;const g=await read('cohort-'+key);if(turn!==issued)return;group=g;page=0;
 const o=$('outcomes');o.replaceChildren();for(const [i,n] of g.outcomes.entries()){const el=node('div');el.className='metric';const label=node('div');label.append(node('span',names[i]),node('strong',pct(g.distribution[i])+' · '+num(n)));const t=node('span');t.className='track';const bar=node('i');bar.style.width=pct(g.distribution[i]);t.append(bar);el.append(label,t);o.append(el)}
 const heat=$('heat');heat.replaceChildren();const cells=new Map(g.heat.map(([h,a,c])=>[h+','+a,c])),max=Math.max(1,...g.heat.map(v=>v[2]));
 for(let h=-1;h<=5;h++)for(let a=-1;a<=5;a++){const c=cells.get(h+','+a)||0,n=node('span',h<0?(a<0?'H/A':a):a<0?h:c);n.className=h<0||a<0?'axis':'cell';if(h>=0&&a>=0){n.style.background='rgba(87,204,172,'+(.06+.65*c/max)+')';n.title=h+'–'+a+' · '+c+' observations';}heat.append(n)}
 $('heatnote').textContent='Match counts · rows home, columns away · '+num(g.n)+' fixtures';
 plot('trends',[g.months.map(([m,n,h])=>[m,h/n]),g.months.map(([m,n,h,a])=>[m,a/n])],['Home goals per match','Away goals per match']);
 $('goals').replaceChildren(...g.goals.map(([k,n])=>{const d=node('span',k+' goals · '+n);d.className='goal';return d}));
 calibration();options('team',g.teams.map(t=>[t[4],t[0]]));await results();if(selectedTab==='teams')await team();
}
function calibration(){const rows=group.market.filter(v=>v[0]===$('calSide').selectedIndex);if(!rows.length){$('cal').textContent='No complete quotes for this market.';return}plot('cal',[rows.map(v=>[v[1]/10+' bin · n='+v[4],v[2]]),rows.map(v=>[v[1]/10+' bin · n='+v[4],v[3]])],['Market probability','Observed frequency'],1)}
async function results(){const k=key,p=page;const rows=await read('page-'+k+'-'+p);if(key!==k||page!==p)return;$('paging').textContent=(p+1)+' / '+group.pages;$('prev').disabled=!p;$('next').disabled=p+1>=group.pages;
 const body=table('results',['Date','Home','Away','HT','FT'],rows.map(r=>[r[0],r[1],r[2],r[5]==null?'—':r[5]+'–'+r[6],r[3]+'–'+r[4]]),i=>match(rows[i]));body.firstChild?.classList.add('active');if(rows.length)await match(rows[0])}
async function match(row){const q=++quoteRequest;activeRow=null;$('rawMatch').disabled=true;$('matchName').textContent=row[1]+' / '+row[2];const evidence=await read('odds-'+row[7]+'-'+row[8]);if(q!==quoteRequest)return;activeRow=evidence;$('rawMatch').disabled=false;$('quoteNote').textContent=row[0]+' · decimal 1X2 prices · quote timestamp unavailable';
 if(!evidence.markets.length){$('odds').textContent='Market data unavailable for this source row.';return}
 table('odds',['Source / stage','H','D','A','Overround','Normalized H / D / A'],evidence.markets.map(r=>[r.source,r.decimal.H,r.decimal.D,r.decimal.A,pct(r.overround),r.normalized?['H','D','A'].map(k=>pct(r.normalized[k])).join(' / '):'Incomplete']))}
async function team(){const t=group.teams.find(t=>t[4]===$('team').value);if(!t)return;const rows=await read('team-'+t[4]);if(t[4]!==$('team').value)return;$('teamMetrics').textContent=t[0]+' · '+t[1]+' matches · '+t[2].toFixed(2)+' scored per match · '+t[3].toFixed(2)+' conceded per match · attack index '+(group.strength[t[4]][0]?.toFixed(2)??'—')+' · concession index '+(group.strength[t[4]][1]?.toFixed(2)??'—')+' (league average 1.00)';table('teamGames',['Date','Opponent','Scored','Conceded'],rows)}
async function sources(){if(!sourceList){sourceList=await read('sources');options('source',sourceList.map(r=>[r[0],r[1][0][0]+' · '+num(r[2])+' observations']))}sourcePage=0;await source()}
async function source(){const sid=$('source').value,turn=++recordRequest;const f=await read('fields-'+sid);if(turn!==recordRequest)return;fields=f;$('custody').textContent=f.paths.map(p=>p[0]+' ('+p[1]+')').join(' · ')+' · SHA-256 '+f.sha256;
 await sourceRows()}
async function sourceRows(){const sid=$('source').value,p=sourcePage;let rows;try{rows=await read('raw-'+sid+'-'+p)}catch(e){if(!e.message.includes('404'))throw e;rows=[]}
 if(sid!==$('source').value||p!==sourcePage)return;$('sourcePage').textContent='Source records '+(p*30+2)+'–'+(p*30+31);$('backSrc').disabled=p===0;$('nextSrc').disabled=!rows.length;
 table('records',['CSV record','Quality','Recorded fields'],rows.map(r=>[r[0],r[1].join(', ')||'Valid',r[2].slice(0,8).join(' · ')]),i=>showRaw(fields.columns.map(c=>c.name),rows[i][2]))}
async function research(){const r=await read('research');$('protocol').textContent=r.competition+' · initialized '+r.training+' · evaluated '+r.evaluation+' · prior dates only, all same-day matches issued together · reconstructed clock';table('metrics',['Model','Matches','Brier','Log-loss','Entropy (bits)'],Object.entries(r.metrics).map(([k,v])=>[k,v.n,v.brier.toFixed(6),v.log_loss.toFixed(6),v.entropy_bits.toFixed(6)]));table('witness',['Engine','Verification'],Object.entries(r.witnesses).map(([k,v])=>[k,v.max_difference==null?'Symbolic net mass correction = '+v.dc_mass_correction:'Maximum absolute difference '+v.max_difference.toExponential(3)]))}
async function tab(k){selectedTab=k;for(const b of document.querySelectorAll('[data-view]')){const z=b.dataset.view;b.setAttribute('aria-selected',z===k);$(z).hidden=z!==k}if(k==='sources')await sources();if(k==='teams')await team();if(k==='research')await research()}
for(const b of document.querySelectorAll('[data-view]'))b.onclick=act(()=>tab(b.dataset.view));for(const [id,fn] of [['country',country],['division',division],['season',season],['team',team],['calSide',calibration],['source',()=>{sourcePage=0;return source()}]])$(id).onchange=act(fn);
$('prev').onclick=act(()=>{page--;return results()});$('next').onclick=act(()=>{page++;return results()});$('backSrc').onclick=act(()=>{sourcePage--;return sourceRows()});$('nextSrc').onclick=act(()=>{sourcePage++;return sourceRows()});$('rawMatch').onclick=()=>activeRow&&showRaw(activeRow.columns,activeRow.raw);$('close').onclick=()=>$('dialog').close();
$('import').onclick=()=>{if(!window.chrome?.webview)return message('Open the native Observatory launcher');$('import').disabled=true;message('Checking the local inbox and verified edition…');window.chrome.webview.postMessage({type:'history-import'})};
window.chrome?.webview?.addEventListener('message',act(async e=>{$('import').disabled=false;if(e.data.error)return message(e.data.error);if(e.data.type==='history-import'){await init();message(e.data.message)}}));
act(init)();
