'use strict';
const $=id=>document.getElementById(id);
const E=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const styles=['','도주','선행','선입','추입'];
const types={speed:['스피드','#4b93c9'],stamina:['스태미나','#cc6868'],power:['파워','#c6a04e'],guts:['근성','#c87998'],intelligence:['지능','#459b83'],friend:['친구','#849e59'],group:['그룹','#987ab3']};
const type=t=>types[t]||[t,'#a5b5ad'];
let catalog=[],events=[],byId={},owned={},limit=60,busy=false,results=[],snapshot=null;
try{owned=JSON.parse(localStorage.getItem('rsci-owned-v080')||'{}')||{};if(typeof owned!=='object'||Array.isArray(owned))owned={};}catch(_){owned={}}
const worker=new Worker('./site/worker.js');let seq=0;const pending=new Map();
worker.onmessage=e=>{const m=e.data;if(m.status){$('status').textContent=m.status;return}const p=pending.get(m.id);if(p){pending.delete(m.id);m.error?p.reject(Error(m.error)):p.resolve(m.result)}};
worker.onerror=e=>{for(const p of pending.values())p.reject(Error(e.message||'Worker 오류'));pending.clear();$('status').textContent='실행 환경 오류: '+(e.message||'페이지를 다시 열어 주세요')};
function call(op,payload={}){return new Promise((resolve,reject)=>{const id=++seq;pending.set(id,{resolve,reject});worker.postMessage({id,op,payload})})}
function tab(name){document.querySelectorAll('main section.panel').forEach(x=>x.classList.toggle('hidden',x.id!==name));document.querySelectorAll('nav button').forEach(x=>x.classList.toggle('active',x.dataset.tab===name))}
document.querySelectorAll('nav button').forEach(x=>x.onclick=()=>tab(x.dataset.tab));
const fmt=v=>v==null?'—':Number(v).toFixed(2);
const label=c=>c?c.name+' '+c.title:'알 수 없는 카드';
function setBusy(v){busy=v;for(const id of ['analyze','rerun','sample','clear','start','style','threshold'])$(id).disabled=v||!catalog.length;document.querySelectorAll('#cards select,#owned button,#ranking button').forEach(x=>x.disabled=v)}
function changed(){try{localStorage.setItem('rsci-owned-v080',JSON.stringify(owned))}catch(_){};if(snapshot||results.length){$('status').textContent='보유 카드 변경됨 · 재분석 필요';snapshot=null;results=[];$('matrix').innerHTML='';$('metrics').innerHTML='';$('detail').innerHTML='';$('ranking').textContent='계정을 다시 분석하세요.';$('trial').innerHTML=''}render()}
function render(){
 const active=Object.entries(owned).filter(([i,l])=>byId[i]&&Number.isInteger(Number(l))&&Number(l)>=0&&Number(l)<=4);
 $('count').textContent=active.length;$('owned').innerHTML=active.map(([i,l])=>'<span class="chip">'+E(byId[i].name)+' · '+E(type(byId[i].type)[0])+' '+l+'돌 <button aria-label="카드 제거" data-remove="'+i+'" '+(busy?'disabled':'')+'>×</button></span>').join('')||'<small>아직 등록한 카드가 없습니다.</small>';
 const q=$('query').value.trim().toLowerCase(),t=$('type').value,r=$('rarity').value,start=$('start').value;
 const filtered=catalog.filter(c=>c.release<=start&&(!q||[c.name,c.title,c.id].join(' ').toLowerCase().includes(q))&&(!t||c.type===t)&&(!r||c.rarity===Number(r))).sort((a,b)=>Number(b.id in owned)-Number(a.id in owned)||b.release.localeCompare(a.release)||b.id-a.id);
 $('cards').innerHTML=filtered.slice(0,limit).map(c=>'<article class="support '+(c.id in owned?'active':'')+'" style="--type:'+type(c.type)[1]+'"><small>'+['','R','SR','SSR'][c.rarity]+' · '+type(c.type)[0]+' · '+c.id+'</small><strong>'+E(c.name)+'</strong><small>'+E(c.title)+'</small><select aria-label="'+E(label(c))+' 돌파" data-card="'+c.id+'" '+(busy?'disabled':'')+'>'+[-1,0,1,2,3,4].map(l=>'<option value="'+l+'" '+((owned[c.id]??-1)==l?'selected':'')+'>'+(l<0?'미보유':l===0?'명함':l+'돌')+'</option>').join('')+'</select></article>').join('');
 $('more').classList.toggle('hidden',filtered.length<=limit);
 $('selection-note').textContent=active.length+'장 등록 · '+active.filter(([i])=>byId[i].release>start).length+'장 시작일 이후 제외';
 document.querySelectorAll('[data-remove]').forEach(b=>b.onclick=()=>{delete owned[b.dataset.remove];changed()});
 document.querySelectorAll('[data-card]').forEach(s=>s.onchange=()=>{if(+s.value<0)delete owned[s.dataset.card];else owned[s.dataset.card]=+s.value;changed()});
}
for(const id of ['query','type','rarity'])$(id).oninput=()=>{limit=60;render()};
$('start').onchange=()=>{limit=60;changed()};$('style').onchange=()=>{if(snapshot||results.length){snapshot=null;results=[];$('metrics').innerHTML='';$('matrix').innerHTML='';$('detail').innerHTML='';$('ranking').textContent='계정을 다시 분석하세요.';$('trial').innerHTML=''}};
$('threshold').onchange=()=>{if(snapshot)renderResults()};
$('more').onclick=()=>{limit+=60;render()};$('clear').onclick=()=>{if(confirm('등록 카드를 모두 제거할까요?')){owned={};changed()}};
$('sample').onclick=()=>{owned={30242:4,30215:4,30256:4,30264:4,30233:4,30257:3};$('start').value='2025-08-24';changed()};
function eventLabel(e){return e.date.slice(2,7).replace('-','.')+' '+e.name+' '+e.distance+'m '+(e.ground===2?'더트':'잔디')+' · '+e.kind}
function score(r){return r&&r.best?r.best.relative_score:null}
function average(rs){return rs.length?rs.reduce((a,r)=>a+(score(r)??0),0)/rs.length:0}
function renderResults(){
 const target=Math.max(0,Math.min(150,Number($('threshold').value)||90));const valid=results.filter(r=>score(r)!=null);const activeEvents=events.filter(e=>results.some(r=>r.event===e.id));const eventBest=activeEvents.map(e=>{const vs=results.filter(r=>r.event===e.id&&score(r)!=null).map(score);return vs.length?Math.max(...vs):null});
 $('metrics').innerHTML=[['선택 조합 평균',fmt(average(results))],['목표 달성 대회',eventBest.filter(v=>v!=null&&v>=target).length+'/'+activeEvents.length],['편성 발견',valid.length+'/'+results.length],['목표 달성 조합',results.filter(r=>score(r)!=null&&score(r)>=target).length+'/'+results.length]].map(([a,b])=>'<div class="metric"><small>'+E(a)+'</small><strong>'+E(b)+'</strong></div>').join('');
 $('matrix').innerHTML='<table><thead><tr><th>PvP (일본)</th>'+styles.slice(1).map(s=>'<th>'+s+'</th>').join('')+'</tr></thead><tbody>'+activeEvents.map(e=>'<tr><th>'+E(eventLabel(e))+'</th>'+[1,2,3,4].map(k=>{const r=results.find(x=>x.event===e.id&&x.style===k);const v=score(r);const col=v==null?'#edf0ed':v>=95?'#d0ebd8':v>=90?'#e0efdc':v>=80?'#f5ebc9':'#f1d9d4';return '<td>'+(r?'<button data-case="'+e.id+'|'+k+'" style="--cell:'+col+'">'+(v==null?'미발견':fmt(v))+(r.best&&r.best.coverage!=='reviewed'?'<small>조사: '+E(r.best.coverage)+'</small>':'')+'</button>':'—')+'</td>'}).join('')+'</tr>').join('')+'</tbody></table><small>미발견 조합은 평균 계산 시 0으로 처리합니다. 기준 덱을 초과하면 100점 이상도 가능합니다.</small>';
 document.querySelectorAll('[data-case]').forEach(b=>b.onclick=()=>{const [id,k]=b.dataset.case.split('|');detail(results.find(r=>r.event===id&&r.style===+k))});
}
function detail(r){const el=$('detail');if(!r)return;if(!r.best){el.innerHTML='<div class="detail"><h3>지원하는 편성에서 덱을 찾지 못했습니다.</h3><p>친구 카드 최소 돌파 및 렌탈 1장, 덱 유형 제한을 확인하세요.</p></div>';return}
 const d=r.best;el.innerHTML='<div class="detail"><h3>'+E(eventLabel(events.find(e=>e.id===r.event)))+' · '+styles[r.style]+'</h3><p>렌탈 포함 '+fmt(d.relative_score)+'점 · 렌탈 없이 '+fmt(r.no_rental?.relative_score)+'점 · 기본 '+fmt(d.base)+' + 스킬 '+fmt(d.skill_bonus)+'</p><div class="deck">'+d.deck.map(c=>'<div class="slot '+(c.support_id===d.rental_id?'rental':'')+'" style="--type:'+type(c.type)[1]+'"><strong>'+E(c.name)+'</strong><small>'+type(c.type)[0]+' · '+c.lb+'돌'+(c.support_id===d.rental_id?' · 렌탈':'')+'</small><small>'+E(byId[c.support_id]?.title)+'</small></div>').join('')+'</div><p>인정 스킬: '+E(d.skills.map(s=>s.name+' (+'+s.points+')').join(' · ')||'등록 없음')+'</p><small>스킬 조사 '+E(d.coverage)+' · '+(d.provisional?'잠정 효과 포함':'표준 벤치마크')+'</small></div>'}
async function run(){
 if(busy||!catalog.length)return;setBusy(true);tab('results');$('ranking').textContent='계산 중…';$('trial').innerHTML='';$('detail').innerHTML='';results=[];snapshot=null;
 const start=$('start').value,chosen=Number($('style').value),account={...owned};
 const jobs=events.filter(e=>e.date>=start).flatMap(e=>(chosen?[chosen]:[1,2,3,4]).map(style=>({event:e.id,style})));
 try{if(!jobs.length)throw Error('선택한 시작일 이후의 PvP 데이터가 없습니다.');
  for(const j of jobs){$('status').textContent='계정 덱 탐색 '+(results.length+1)+'/'+jobs.length;results.push(await call('case',{...j,owned:account,start}));renderResults()}
  const ranks=await call('screen',{owned:account,start,cases:results});snapshot={start,owned:account,jobs,base:average(results)};rank(ranks);$('status').textContent='분석 완료 · '+results.length+'개 조합';
 }catch(e){$('status').textContent='분석 오류: '+e.message;$('ranking').textContent='분석을 완료하지 못했습니다.';}finally{setBusy(false)}
}
function rank(rows){
 const groups=[['우선 후보',x=>x.gain>=2],['추가 후보',x=>x.gain>=1&&x.gain<2],['조건부',x=>x.gain<1]];
 $('ranking').innerHTML='<p>상위 저장 덱 기준 예비 개선량 · 선택한 PvP·각질 평균점수 변화. +2/+1점 경계는 임시값이며 일반 리세계 티어가 아닙니다.</p>'+(!rows.length?'<p>저장 덱에서 한 장 추가로 개선되는 후보를 찾지 못했습니다. 전체 후보 검색 결과가 아니므로 아래에서 직접 시험할 수 있습니다.</p>':groups.map(([g,f])=>'<div class="tierrow"><h3>'+g+'</h3><div class="rankcards">'+(rows.filter(f).map(r=>'<button data-trial="'+r.id+'">'+E(byId[r.id]?.name)+' · '+E(type(byId[r.id]?.type)[0])+'<small>'+E(byId[r.id]?.title)+'</small><strong>+'+fmt(r.gain)+'점 · '+r.cases+'조합</strong><small>풀돌 추가 재탐색</small></button>').join('')||'<small>후보 없음</small>')+'</div></div>').join(''))+'<label>직접 시험할 카드<select id="manual">'+catalog.filter(c=>c.release<=snapshot.start&&(snapshot.owned[c.id]??-1)<4).sort((a,b)=>b.rarity-a.rarity||b.release.localeCompare(a.release)).map(c=>'<option value="'+c.id+'">'+E(label(c))+' · '+E(type(c.type)[0])+'</option>').join('')+'</select></label><button id="manual-run" class="secondary">선택 카드 풀돌 추가 재탐색</button>';
 document.querySelectorAll('[data-trial]').forEach(b=>b.onclick=()=>trial(+b.dataset.trial));$('manual-run').onclick=()=>{if($('manual').value)trial(+$('manual').value)};
}
async function trial(id){
 if(busy||!snapshot||!byId[id])return;setBusy(true);const s=snapshot;const a={...s.owned,[id]:4},rs=[];
 try{for(const j of s.jobs){$('status').textContent='획득 후 덱 재탐색 '+(rs.length+1)+'/'+s.jobs.length;rs.push(await call('case',{...j,owned:a,start:s.start}))}
 const gain=average(rs)-s.base;$('trial').innerHTML='<div class="detail"><h3>'+E(label(byId[id]))+' · 풀돌 추가 시험</h3><p>기존 '+fmt(s.base)+' → '+fmt(average(rs))+'점 · 변화 '+(gain>=0?'+':'')+fmt(gain)+'점</p><p>렌탈 제약 포함 재탐색 결과이며 근사 탐색 때문에 작은 편차가 발생할 수 있습니다.</p><div class="table-wrap"><table><thead><tr><th>PvP</th><th>각질</th><th>전</th><th>후</th></tr></thead><tbody>'+rs.map((r,i)=>'<tr><th>'+E(eventLabel(events.find(e=>e.id===r.event)))+'</th><td>'+styles[r.style]+'</td><td>'+fmt(score(results[i]))+'</td><td>'+fmt(score(r))+'</td></tr>').join('')+'</tbody></table></div></div>';$('status').textContent='추가 카드 분석 완료';
 }catch(e){$('status').textContent='추가 분석 오류: '+e.message}finally{setBusy(false)}
}
$('analyze').onclick=run;$('rerun').onclick=run;
(async()=>{try{const c=await call('catalog');catalog=c.cards;events=c.events;byId=Object.fromEntries(catalog.map(x=>[x.id,x]));owned=Object.fromEntries(Object.entries(owned).filter(([i,l])=>byId[i]&&Number.isInteger(Number(l))&&Number(l)>=0&&Number(l)<=4).map(([i,l])=>[i,Number(l)]));$('type').innerHTML+=Object.entries(types).map(([k,v])=>'<option value="'+k+'">'+v[0]+'</option>').join('');render();setBusy(false);$('status').textContent='준비 완료 · '+catalog.length+'장 · '+events.length+'개 PvP'}catch(e){$('status').textContent='데이터 로드 실패: '+e.message+' · 새로고침하거나 CDN 연결을 확인하세요.'}})();
