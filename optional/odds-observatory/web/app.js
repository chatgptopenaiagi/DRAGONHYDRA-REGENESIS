'use strict';
const $=s=>document.getElementById(s), nodes=(tag,text,cls)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n};
const fmt=(n,d=4)=>n==null?'—':Number(n).toFixed(d), pct=n=>n==null?'—':(n*100).toFixed(2)+'%', missing='Not sealed – awaiting laboratory run';
const ord=['static_poisson','dynamic_poisson','dynamic_dc','davidson','elo','ensemble','monte_carlo','bayes_team','frequency','uniform','policy'];
let moments=null;let v=null,f=null,model='dynamic_dc',audit=null,active='models',fetchSerial=0,nativeBusy=false,publication='',health={};
const label=k=>f?.models[k]?.title??'Adaptive policy', signed=n=>n==null?'—':(n>=0?'+':'')+n.toExponential(3);
function hint(){return f?'Config '+f.configuration_sha256+'\nCutoff '+f.cutoff_utc+'\nForecast '+f.receipt+(f.supplement?'\nReplay '+f.supplement.sha256:''):''}
function show(title,body){$('dialogTitle').textContent=title;$('dialogBody').textContent=body;if(!$('dialog').open)$('dialog').showModal()}
function native(type,more={}){if(!window.chrome?.webview){msg('This operation needs the native Observatory window.');return}
 if(nativeBusy){msg('A local operation is already running.');return}nativeBusy=true;msg('Running '+type+'…');window.chrome.webview.postMessage({type,receipt:f?.receipt??'',model,publication,...more})}
function msg(t){$('message').textContent=t}
async function api(name,rest='',opts={}){const r=await fetch('?api='+name+rest,{cache:'no-store',...opts});if(!r.ok)throw Error((await r.json()).error||'Local SQL request failed');return r}
function tab(id){active=id;for(const a of document.querySelectorAll('nav button')){a.setAttribute('aria-selected',a.dataset.tab===id);$(a.dataset.tab).hidden=a.dataset.tab!==id}}
async function load(){
 const prev=f?.receipt;const res=await api('view');publication=res.headers.get('X-DHR-Publication');v=await res.json();health=await (await api('health')).json();
 $('sealCount').textContent=v.rows.length+' fixtures / '+v.ledger.model_records+' forecasts';$('ledger').textContent='● Ledger seal verified';$('ledger').className='green';$('ledger').title=v.ledger.head;
 const league=$('league'),val=league.value;league.replaceChildren();for(const k of ['All leagues',...new Set(v.rows.map(r=>r.league))])league.add(new Option(k.toUpperCase(),k));if([...league.options].some(o=>o.value===val))league.value=val;
 filter(prev);msg('Verified SQL publication '+publication.slice(0,12)+' · '+health.sql+' · '+health.cache);
}
function filter(prefer){if(!v)return;const cur=typeof prefer==='string'?prefer:f?.receipt;const now=Date.now();
 const rows=v.rows.filter(r=>{let days=(Date.parse(r.scheduled_utc)-now)/86400000;return ($('phaseFilter').selectedIndex===0 || $('phaseFilter').value===phase(r) || ($('phaseFilter').value==='Abstain'&&!r.gate.retained) || ($('phaseFilter').value==='Missing supplement'&&!r.supplement))&&($('league').selectedIndex===0||r.league===$('league').value)&&(!$('retained').checked||r.gate.retained)&&[true,days>=0&&days<=2,days>=0&&days<=7,days>=0&&days<=30,days<0][$('window').selectedIndex]});
 $('fixtureCount').textContent=rows.length+' OF '+v.rows.length+' SEALED FIXTURES';const list=$('fixtureList');list.replaceChildren();
 for(const r of rows){const b=nodes('button',undefined,'fixture');b.dataset.receipt=r.receipt;b.append(nodes('time',r.scheduled_utc.substring(0,16).replace('T',' ')+' UTC'),nodes('em',r.league.toUpperCase()),nodes('b',r.names.join('  /  ')),nodes('small',phase(r)+' · Covered · '+(r.gate.retained?'Retained':'Abstain'),r.gate.retained?'green':'amber'));b.onclick=()=>select(r);b.onkeydown=e=>{if(['ArrowDown','ArrowUp'].includes(e.key)){e.preventDefault();const n=e.key==='ArrowDown'?b.nextElementSibling:b.previousElementSibling;if(n){n.focus();n.click()}}};list.append(b)}
 select(rows.find(x=>x.receipt===cur)??rows[0]??null);
}
function phase(r){return r.phase==='Open'&&Date.parse(r.scheduled_utc)<=Date.now()?'Locked':r.phase}
async function select(row){
 const turn=++fetchSerial;f=row;audit=null;moments=null;for(const b of $('fixtureList').children)b.setAttribute('aria-pressed',b.dataset.receipt===row?.receipt);
 if(!row){$('game').textContent='No matching fixtures';for(const id of ['fixtureMeta','numbers','modelRows','modelEvidence','heat','leading','decisionText','bars','calibration','traceRows','metrics','cards','clocks','config','modelLabel','moments','witnessRows'])$(id).replaceChildren();$('mcp').textContent='○ MCP unchecked';$('mcp').className='';return}
 $('game').textContent=f.names.join('  vs  ');$('fixtureMeta').textContent=f.league.toUpperCase()+'  /  '+f.scheduled_utc.slice(0,16).replace('T',' ')+' UTC  /  '+new Date(f.scheduled_utc).toLocaleString()+' local  /  '+phase(f);
 const n=$('numbers');n.replaceChildren();for(const [a,b,c] of [['History coverage',f.history_n+' matches',''],['Total variation',fmt(f.gate.tv),''],['Outcome gate',f.gate.retained?'Retained':'Abstain',f.gate.retained?'green':'amber']]){let d=nodes('div');d.append(nodes('small',a),nodes('strong',b,c));n.append(d)}
 $('clocks').textContent='Acquired '+f.source_acquired_utc+'   /   Cutoff '+f.cutoff_utc;
 $('config').textContent='Receipt '+f.receipt+'  ·  Config '+f.configuration_sha256+'  ·  MC draws '+v.config.mc_draws+'  ·  seed '+f.seed_exact;
 for(const e of ['numbers','modelRows','bars','heat','metrics','cards','calibration','traceRows','config','clocks','leading'])$(e).title=hint();
 render();try{const r=await (await api('audit','&receipt='+f.receipt)).json();if(turn===fetchSerial){audit=r.audit;moments=r.moments;render();if(!nativeBusy)msg('Verified SQL publication '+publication.slice(0,12)+' · '+health.sql+' · '+health.cache)}}catch(e){if(turn===fetchSerial)msg(e.message)}
}
function status(k){const witnesses=audit?.models?.[k]??{};if(Object.values(witnesses).some(x=>x.status==='contradiction'))return ['Contradiction','red'];
 if((k==='ensemble'||k==='policy')&&!f.gate.retained)return ['Gate abstains','amber'];const d=f.models[k]?.diagnostic;
 if(d?.engine?.startsWith('SciPy'))return [Object.values(witnesses).some(x=>x.status==='pass')?'Witness passed':'SciPy verified','green'];
 return [k==='policy'?'Outcome retained':d?.engine??'Sealed H/D/A',k==='policy'?'green':'']}
function render(){
 if(!f)return;const m=f.models[model],d=m?.diagnostic,top=d?.top??[],grid=d?.grid;
 const tb=$('modelRows');tb.replaceChildren();for(const k of ord.filter(k=>f.models[k]||k==='policy')){const x=f.models[k],r=nodes('tr');r.className=k===model?'sel':'';r.tabIndex=0;r.setAttribute('aria-selected',k===model);r.dataset.key=k;const [st,cl]=status(k);
 for(const [i,val] of [label(k),pct(x?.p.Home),pct(x?.p.Draw),pct(x?.p.Away),st,x?.diagnostic?.top?.map(z=>z.home+'–'+z.away+' '+pct(z.p)).join('  /  ')??'—',fmt(x?.brier),fmt(x?.log_loss),fmt(x?.entropy_bits)].entries())r.append(nodes('td',val,i===4?cl:''));
 const pick=()=>{model=k;render();$('detail').open=true};r.onclick=pick;r.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();pick();document.querySelector('tr.sel')?.focus()}if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();let el=e.key==='ArrowDown'?r.nextElementSibling:r.previousElementSibling;el?.focus();}};tb.append(r)}
 $('modelEvidence').textContent=label(model)+'\n'+(m?Object.entries(m.p).map(([k,n])=>k+' '+n).join('   '):'Policy uses ensemble H/D/A evidence.')+'\n'+hint();
 $('modelLabel').textContent=label(model)+' · regular-time full score';const h=$('heat');h.replaceChildren();for(let i=-1;i<6;i++)for(let j=-1;j<6;j++){
 let cell=nodes('div',i<0?(j<0?'H/A':j):j<0?i:(grid?pct(grid[i][j]):'—'),i<0||j<0?'axis':'cell');
 if(i>=0&&j>=0&&grid){const p=grid[i][j];cell.style.background='rgba(57,173,149,'+(.06+.76*p/(top[0]?.p||1))+')';if(top[0]?.home===i&&top[0]?.away===j)cell.classList.add('best');cell.title=i+'–'+j+'   '+p+'\n'+hint()}h.append(cell)}
 const ms=moments?.[model];$('moments').textContent=ms?'Expected goals H '+fmt(ms.home,3)+' / A '+fmt(ms.away,3)+' · visible mass '+pct(ms.visible)+' · outside '+pct(ms.outside):'Scoreline moments unavailable for this model.';$('moments').title=hint();
 $('leading').textContent=top.length?top[0].home+' – '+top[0].away+'   '+pct(top[0].p):missing;
 $('decisionText').textContent=!f.gate.retained?'Abstain – insufficient agreement or high entropy.':'Outcome gate retained. No preregistered exact-score policy has retained a scoreline.';
 const bars=$('bars');bars.replaceChildren();if(top.length){const head=nodes('div',undefined,'barrow');head.append(nodes('span','Model'),...top.map(q=>nodes('b',q.home+'–'+q.away)));bars.append(head);
 for(const k of ord.filter(k=>f.models[k])){const g=f.models[k].diagnostic?.grid;const row=nodes('div',undefined,'barrow');row.append(nodes('span',label(k)));for(const z of top){let p=g?.[z.home]?.[z.away];const t=nodes('span');if(p!=null){t.textContent=pct(p);const track=nodes('span',undefined,'bar'),fill=nodes('i');fill.style.width=(p*100)+'%';track.append(fill);t.append(track);t.title=String(p)+'\n'+hint()}else t.textContent='—';row.append(t)}bars.append(row)}}else bars.append(nodes('p',missing));
 $('mcp').textContent=audit?'● MCP receipt '+audit.checked.slice(11,19)+' UTC':'○ MCP unchecked';const checks=Object.values(audit?.models??{}).flatMap(group=>Object.values(group));const failed=checks.some(c=>c.status==='contradiction'),partial=checks.some(c=>c.status!=='pass');$('mcp').className=failed?'red':partial?'amber':checks.length?'green':'';if(partial)$('mcp').textContent+=failed?' · contradiction':' · partial';
 drawHistory();buildCards();buildTrace();buildMetrics();buildWitnesses();
}
const svgNS='http://www.w3.org/2000/svg';
function shape(el,name,attrs){const n=document.createElementNS(svgNS,name);for(const [k,val] of Object.entries(attrs))n.setAttribute(k,val);el.append(n);return n}
function chart(parent,points,type){
 const s=document.createElementNS(svgNS,'svg');s.setAttribute('viewBox','0 0 260 100');s.setAttribute('class',type==='cal'?'reliability':'spark');s.setAttribute('role','img');s.setAttribute('aria-label',type==='cal'?'Observed versus forecast draw frequency':'Elo rating trajectory');parent.append(s);
 if(type==='cal'){shape(s,'path',{d:'M18 8 V85 H251 M18 85 L251 8',stroke:'#587180',fill:'none','stroke-dasharray':'3 3'});for(const p of points){let dot=shape(s,'circle',{cx:18+p.mean_p*233,cy:85-p.frequency*77,r:4,fill:'#71dfc3'});shape(dot,'title',{}).textContent='p '+p.mean_p+' observed '+p.frequency+' n '+p.n}return}
 if(points.length<2)return;const ys=points.flatMap(p=>p.slice(1)),lo=Math.min(...ys),hi=Math.max(...ys);
 for(const [col,color] of [[1,'#71dfc3'],[2,'#a4afd9']])shape(s,'polyline',{points:points.map((p,i)=>(i*250/(points.length-1)+5)+','+(88-(p[col]-lo)*75/(hi-lo||1))).join(' '),stroke:color,'stroke-width':3,fill:'none'});
}
function hist(){const k={static_poisson:'poisson',elo:'elo',frequency:'frequency',ensemble:'ensemble',uniform:'uniform'}[model];return f.league==='bl1'&&k?v.history.models[k]:null}
function drawHistory(){const p=$('calibration'),r=hist();p.replaceChildren();if(!r){p.append(nodes('p',missing+' · comparable league holdout.'));return}
 p.append(nodes('p','Bundesliga 2018–19 · '+v.history.n+' scored · Draw reliability. '+(model==='uniform'?'Uniform baseline.':'Earlier model configuration; retrospective comparator.')));const bins=r.calibration.Draw.bins;chart(p,bins,'cal');
 const usable=bins.filter(b=>b.n>0&&Number.isFinite(b.frequency));
 if(usable.length){p.append(nodes('small','Observed draw rate by probability bin'));
 const svg=document.createElementNS(svgNS,'svg');svg.setAttribute('class','spark');svg.setAttribute('viewBox','0 0 260 45');svg.setAttribute('role','img');svg.setAttribute('aria-label','Observed draw frequency for each populated forecast probability bin');p.append(svg);
 for(const [i,b] of usable.entries()){const x=8+i*244/Math.max(1,usable.length-1),y=40-35*b.frequency;shape(svg,'line',{x1:x,y1:40,x2:x,y2:y,stroke:'#678b91'});const dot=shape(svg,'circle',{cx:x,cy:y,r:3,fill:'#71dfc3'});shape(dot,'title',{}).textContent='Mean forecast '+b.mean_p+', observed '+b.frequency+', n '+b.n}}
 p.title=v.history.hash+'\n'+hint();}
function card(title,value,source,need=false,draw=null){
 const d=nodes('article',undefined,'card');d.tabIndex=0;d.append(nodes('strong',title),nodes('div',value),nodes('p',source));if(draw)draw(d);
 if(need){const b=nodes('button','Request in Commander');b.onclick=()=>native('queue',{ability:title});d.append(b)}d.title=hint();$('cards').append(d);}
function samplingOverlay(parent){
 const empirical=f.models.monte_carlo?.diagnostic,analytic=f.models.dynamic_poisson?.diagnostic;
 if(!empirical?.grid||!analytic?.top)return;
 parent.append(nodes('small','Dynamic Poisson (line) and empirical Monte Carlo (dot)'));
 const svg=document.createElementNS(svgNS,'svg');svg.setAttribute('viewBox','0 0 280 80');svg.setAttribute('role','img');svg.setAttribute('aria-label','Score probabilities for the three leading dynamic Poisson cells');svg.setAttribute('class','reliability');parent.append(svg);
 for(const [i,z] of analytic.top.entries()){
   const y=15+i*24,mc=empirical.grid[z.home]?.[z.away];if(mc==null)continue;
   const end=p=>55+Math.min(1,p)*210;
   shape(svg,'text',{x:2,y:y+4,fill:'#d5e6eb','font-size':12}).textContent=z.home+'–'+z.away;
   const line=shape(svg,'line',{x1:55,y1:y,x2:end(z.p),y2:y,stroke:'#71dfc3','stroke-width':4});
   shape(line,'title',{}).textContent='Poisson '+z.p;
   const dot=shape(svg,'circle',{cx:end(mc),cy:y,r:3.5,fill:'#c8aeff'});shape(dot,'title',{}).textContent='Empirical '+mc;
   shape(svg,'text',{x:130,y:y+4,fill:'#b4c8d1','font-size':11}).textContent=pct(z.p)+' / '+pct(mc);
 }
}
function buildCards(){const p=$('cards');p.replaceChildren();const m=f.models[model],d=m?.diagnostic,el=f.supplement?.elo;let cs=audit?.models?.[model];
 card('Elo trajectories',el?'Home '+fmt(el.home,2)+' · Away '+fmt(el.away,2):missing,'Post-issue rating replay · Home mint / Away lavender',!el,el?p=>chart(p,el.points,'elo'):null);
 card('Poisson goal rates',d?.rates?'λ '+fmt(d.rates[0],6)+' · μ '+fmt(d.rates[1],6):missing,'Selected model · full verification grid in receipt',!d?.rates);
 if(d?.grid){const b=nodes('button','Inspect full score grid');b.onclick=()=>show(label(model)+' · full score matrix',hint()+'\n\n'+d.grid.map((r,i)=>i+'   '+r.map(x=>Number(x).toPrecision(6)).join('   ')).join('\n'));p.lastChild.append(b)}
 const dc=f.models.dynamic_dc?.diagnostic;card('Dixon–Coles correction',dc?'τ 00 / 01 / 10 / 11   '+dc.tau.map(x=>fmt(x,6)).join('  /  '):missing,'ρ '+v.config.rho+' · sealed dynamic rates and independent SciPy cell check',!dc);
 card('Davidson draw',pct(f.models.davidson?.p.Draw),'Strength-adjusted draw · sealed H/D/A vector',!f.models.davidson);
 card('Monte Carlo ensemble',v.config.mc_draws+' draws · seed '+f.seed_exact,'Seeded Poisson sample. Empirical cells and smoothed outcome vector have distinct definitions. ',!f.models.monte_carlo?.diagnostic,samplingOverlay);
 card('Calibration',hist()?'Historical draw reliability · '+v.history.n+' fixtures':missing,hist()?'DHR-BL-001 · retrospective same-league comparator':'Same league and model evidence required',!hist(),hist()?p=>chart(p,hist().calibration.Draw.bins,'cal'):null);
 const full=v.metrics[f.league].full[model],ret=v.metrics[f.league].retained_metrics[model];card('Brier and log loss',full?.n?'Full '+fmt(full.brier)+' / '+fmt(full.log_loss)+' · Retained '+fmt(ret.brier)+' / '+fmt(ret.log_loss):missing,'Prospective full and retained sets; outcomes must be confirmed.',!full?.n);
 card('Information entropy',m?fmt(m.entropy_bits,7)+' bits':fmt(f.gate.normalized_entropy,6)+' normalized','Sealed outcome distribution');
 card('Model disagreement','TV '+fmt(f.gate.tv,7)+' · JS '+fmt(f.gate.js_bits,7)+' bits','Davidson versus dynamic Dixon–Coles');
 card('Temporal integrity',f.source_acquired_utc+' → '+f.cutoff_utc,'Source publication time unknown · local UTC');
 const delta=d?.diff?Object.entries(d.diff).map(([k,x])=>k+' '+signed(x)).join(' · '):null;
 card('Cross-engine verification',cs?Object.entries(cs).map(([k,x])=>k+' '+x.status+' '+Object.entries(x.diff??{}).map(([y,z])=>y+' '+signed(z)).join(' / ')).join('\n'):delta??missing,(d?.engine??'Fixture-specific scientific evidence')+' · independent minus sealed. SymPy, PostgreSQL, SQL Server and CUDA lack fixture-level numerical witnesses.',!cs);
 card('Numerical stability',missing,'No fixture-specific catastrophic-cancellation study is sealed. Fixture contradictions remain available in the log.',true);
 card('MCP results',audit?'verify_fixture · '+audit.checked:missing,audit?'Bounded fixture tool · protocol '+audit.protocol:'Run independent verification for this fixture.',!audit);
 card('Exact-score policy',missing,'The registered abstention gate applies to Home/Draw/Away.',true);
}
function buildWitnesses(){
 const target=$('witnessRows');target.replaceChildren();const d=f.models[model]?.diagnostic;
 const rows=[
 ['Outcome-label contradiction',d?.diff?Object.entries(d.diff).map(([k,x])=>k+' '+signed(x)).join(' · '):missing,'Independent minus sealed · tolerance 1e-10','Cross-engine verification'],
 ['Symbolic verification',missing,'No fixture-specific symbolic verification receipt. HIST-001 verifies a separate Dixon–Coles mass identity.','Cross-engine verification'],
 ['Distribution visualization',d?.grid?d.grid.length+' × '+d.grid[0].length+' source cells':missing,'Full-time scoreline distribution. The 6 × 6 view preserves the original probabilities.','Poisson goal rates'],
 ['Brier score',fmt(f.models[model]?.brier),'Multiclass squared error · available after a confirmed outcome.','Brier and log loss'],
 ['Logarithmic loss',fmt(f.models[model]?.log_loss),'Negative natural log of the assigned truth probability.','Brier and log loss'],
 ['Numerical stability',missing,'Catastrophic-cancellation checks need a fixture-level witness.','Numerical stability']];
 for(const [title,value,note,ability] of rows){const item=nodes('article',undefined,'trace');item.title=hint();item.append(nodes('strong',title),nodes('p',value),nodes('small',note));if(value===missing||value==='—'){const b=nodes('button','Request in Commander');b.onclick=()=>native('queue',{ability});item.append(b)}target.append(item)}
}
let historicalRisk;
async function drawRisk(){try{historicalRisk??=await(await api('risk-history')).json();const pts=historicalRisk.curves.curves[$('riskRule').value],p=$('riskChart');p.replaceChildren();
 const s=document.createElementNS(svgNS,'svg');s.setAttribute('viewBox','0 0 350 115');s.setAttribute('class','reliability');s.setAttribute('role','img');s.setAttribute('aria-label','Mean Brier versus retained coverage');p.append(s);
 const max=Math.max(...pts.map(r=>r[2]),.01);shape(s,'path',{d:'M12 5V100H342',stroke:'#587180',fill:'none'});shape(s,'polyline',{points:pts.map(r=>(12+r[1]*330)+','+(99-90*r[2]/max)).join(' '),stroke:'#71dfc3','stroke-width':2,fill:'none'});
 p.append(nodes('small','Coverage 0–100% · mean Brier 0–'+fmt(max,3)+' · '+pts.length+' ranked fixtures'));$('riskIntervals').hidden=false;}catch(e){msg(e.message)}}
$('loadRisk').onclick=$('riskRule').onchange=drawRisk;$('riskIntervals').onclick=()=>show('Dynamic Probability Lab · paired uncertainty',JSON.stringify(historicalRisk.uncertainty,null,2));
function buildTrace(){const t=$('traceRows');t.replaceChildren();for(const [a,b] of [['Coverage',f.history_n+' eligible prior matches · minimum 30 · passed at issuance'],['Normalized entropy',fmt(f.gate.normalized_entropy,8)+' > '+f.gate.entropy_limit+' · '+(f.gate.entropy_block?'abstain':'pass')],['Total variation',fmt(f.gate.tv,8)+' > '+f.gate.tv_limit+' · '+(f.gate.tv_block?'abstain':'pass')],['Numerical stability','No separate instability threshold in this registered policy. Independent discrepancies appear in the verification log.'],['Outcome decision',f.decision],['Exact-score decision','No registered exact-score retention rule.']]){const d=nodes('div',undefined,'trace');d.append(nodes('strong',a),nodes('p',b));t.append(d)}}
function buildMetrics(){const t=$('metrics'),c=v.metrics[f.league];t.replaceChildren();t.append(nodes('p',f.league.toUpperCase()+' · '+c.issued+' issued · '+c.retained+' gate-retained · '+c.scored+' scored · coverage '+pct(c.coverage)));
 const table=nodes('table'),tr=nodes('tr');for(const s of ['Model / set','Scored n','Brier','Log-loss','ECE'])tr.append(nodes('th',s));table.append(tr);for(const k of ord.filter(k=>f.models[k]))for(const [set,d] of [['Full',c.full[k]],['Retained',c.retained_metrics[k]]]){const r=nodes('tr');for(const n of [label(k)+' / '+set,d.n,fmt(d.brier),fmt(d.log_loss),fmt(d.ece)])r.append(nodes('td',n));table.append(r)}const w=nodes('div',undefined,'tablewrap');w.append(table);t.append(w);}
for(const b of document.querySelectorAll('nav button'))b.onclick=()=>tab(b.dataset.tab);
$('commander').onclick=()=>native('commander');$('interpret').onclick=()=>f&&native('interpret');
$('league').onchange=$('window').onchange=$('phaseFilter').onchange=$('retained').onchange=()=>filter();$('closeDialog').onclick=()=>$('dialog').close();
$('verify').onclick=()=>f&&native('verify');$('replay').onclick=()=>native('replay');$('openCenter').onclick=()=>native('center');$('requests').onclick=()=>native('requests');$('export').onclick=()=>f&&native('export');$('log').onclick=()=>f&&show('Fixture contradiction log',[...f.alerts,...Object.entries(audit?.models??{}).flatMap(([m,c])=>Object.entries(c).filter(([,x])=>x.status!=='pass').map(([e,x])=>m+' · '+e+' · '+x.status))].join('\n')||'No recorded fixture-specific contradictions.\n'+hint());
$('import').onclick=()=>{if(f)$('file').click()};$('file').onchange=async()=>{try{let file=$('file').files[0];if(!file||file.size>131072)throw Error('CSV exceeds limit');const selected=f.receipt,source=publication,csv=await file.text(),r=await(await api('import','&receipt='+selected,{method:'POST',body:csv})).json();if(f?.receipt!==selected||publication!==source)throw Error('Fixture changed. Select the CSV again.');native('import',{csv,hash:r.csv_sha256})}catch(e){msg(e.message)}finally{$('file').value=''}};
window.chrome?.webview?.addEventListener('message',async e=>{nativeBusy=false;const r=e.data;if(r.error){msg(r.error);return}if(r.type==='verify'||r.type==='replay'||r.type==='import')await load();if(r.body)show(r.title??r.type,r.body);msg(r.message??'Completed.')});
document.addEventListener('keydown',e=>{if(e.key==='F5'){e.preventDefault();if(f)native('verify')}if(e.key==='F6'){e.preventDefault();$('fixtureList').querySelector('button')?.focus()}if(e.key==='F7'){e.preventDefault();tab('models');$('modelRows').querySelector('tr')?.focus()}});
tab('models');load().catch(e=>{msg(e.message);$('ledger').textContent='● SQL evidence unavailable';$('ledger').className='red';window.chrome?.webview?.postMessage({type:'offline-ledger'})});
