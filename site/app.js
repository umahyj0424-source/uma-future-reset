'use strict';
const $=id=>document.getElementById(id);
const E=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const styles=['','도주','선행','선입','추입'];
const types={speed:['스피드','#4b93c9'],stamina:['스태미나','#cc6868'],power:['파워','#c6a04e'],guts:['근성','#c87998'],intelligence:['지능','#459b83'],friend:['친구','#849e59'],group:['그룹','#987ab3']};
const type=t=>types[t]||[t,'#a5b5ad'];
let catalog=[],events=[],byId={},owned={},plans={},limit=60,busy=false,results=[],snapshot=null;
try{owned=JSON.parse(localStorage.getItem('rsci-owned-v080')||'{}')||{};if(typeof owned!=='object'||Array.isArray(owned))owned={};}catch(_){owned={}}
try{plans=JSON.parse(localStorage.getItem('rsci-plans-v081')||'{}')||{};if(typeof plans!=='object'||Array.isArray(plans))plans={}}catch(_){plans={}}
const releaseLabel=c=>({estimated:'예상',announced:'공지 일정',unknown:'미확인',recorded:'DB 기록'}[c.release_status]||'미확인');
function migratePlans(){
 if(localStorage.getItem('rsci-plan-calendar')==='KR')return;
 const original=JSON.stringify(plans);
 try{localStorage.setItem('rsci-plans-jp-backup',original)}catch(_){}
 for(const [id,ps] of Object.entries(plans)){
  const c=byId[id];if(!c||!Array.isArray(ps))continue;
  plans[id]=ps.flatMap(p=>{
   if(!p||!p.date||c.release_status==='unknown')return [];
   const old=new Date(p.date+'T00:00:00Z');if(!Number.isFinite(old.getTime()))return [];
   const shifted=new Date(old.getTime()+476*86400000).toISOString().slice(0,10);
   return [{date:p.date===c.release_jp?c.release:shifted<c.release?c.release:shifted,lb:p.lb}];
  });
 }
 try{localStorage.setItem('rsci-plans-v081',JSON.stringify(plans));localStorage.setItem('rsci-plan-calendar','KR')}catch(_){}
}
const worker=new Worker('./site/worker.js?v=084');let seq=0;const pending=new Map();
worker.onmessage=e=>{const m=e.data;if(m.status){$('status').textContent=m.status;return}const p=pending.get(m.id);if(p){pending.delete(m.id);m.error?p.reject(Error(m.error)):p.resolve(m.result)}};
worker.onerror=e=>{for(const p of pending.values())p.reject(Error(e.message||'Worker 오류'));pending.clear();$('status').textContent='실행 환경 오류: '+(e.message||'페이지를 다시 열어 주세요')};
function call(op,payload={}){return new Promise((resolve,reject)=>{const id=++seq;pending.set(id,{resolve,reject});worker.postMessage({id,op,payload})})}
function tab(name){document.querySelectorAll('main section.panel').forEach(x=>x.classList.toggle('hidden',x.id!==name));document.querySelectorAll('nav button').forEach(x=>x.classList.toggle('active',x.dataset.tab===name));if(name==='reroll'&&catalog.length&&!busy&&tierKey()!==lastTierKey)runTier()}
document.querySelectorAll('nav button').forEach(x=>x.onclick=()=>tab(x.dataset.tab));
const fmt=v=>v==null?'—':Number(v).toFixed(2);
const label=c=>c?c.name+' '+c.title:'알 수 없는 카드';
function setBusy(v){busy=v;for(const id of ['analyze','rerun','sample','clear','start','style','threshold','tier-run','tier-auto','tier-reviewed','tier-main','tier-png','audit-run'])$(id).disabled=v||!catalog.length;document.querySelectorAll('#cards select,#cards input,#cards button,#owned button,#ranking button').forEach(x=>x.disabled=v||x.hasAttribute('data-future-current'));$('tier-png').disabled=v||!lastTier}
function changed(){lastTierKey='';lastTier=null;$('tier-png').disabled=true;try{localStorage.setItem('rsci-owned-v080',JSON.stringify(owned));localStorage.setItem('rsci-plans-v081',JSON.stringify(plans))}catch(_){};if(snapshot||results.length){$('status').textContent='보유 카드 변경됨 · 재분석 필요';snapshot=null;results=[];$('matrix').innerHTML='';$('metrics').innerHTML='';$('detail').innerHTML='';$('ranking').textContent='계정을 다시 분석하세요.';$('trial').innerHTML=''}render()}
function lbText(l){return l<0?'미보유':l===0?'명함':l+'돌'}
function planned(id){return Array.isArray(plans[id])?plans[id]:[]}
function render(){
 const active=Object.entries(owned).filter(([i,l])=>byId[i]&&Number.isInteger(Number(l))&&Number(l)>=0&&Number(l)<=4);
 const steps=Object.entries(plans).flatMap(([i,rows])=>byId[i]&&Array.isArray(rows)?rows.map(p=>({i,...p})):[]);
 $('count').textContent=active.length+'장 · 계획 '+steps.length+'건';$('owned').innerHTML=(active.map(([i,l])=>'<span class="chip">'+E(byId[i].name)+' · '+E(type(byId[i].type)[0])+' '+lbText(l)+' '+(byId[i].release>$('start').value?'(시작일 이후 · 현재 보유 제외) ':'')+'<button aria-label="카드 제거" data-remove="'+i+'" '+(busy?'disabled':'')+'>×</button></span>').join('')+steps.sort((a,b)=>a.date.localeCompare(b.date)).map(p=>'<span class="chip planned"><strong>예정</strong> '+E(byId[p.i].name)+' · '+E(type(byId[p.i].type)[0])+' · 획득 예정일 '+E(p.date)+' / '+lbText(p.lb)+' <button aria-label="계획 삭제" data-plan-remove="'+p.i+'|'+E(p.date)+'" '+(busy?'disabled':'')+'>×</button></span>').join(''))||'<small>아직 등록한 카드가 없습니다.</small>';
 const q=$('query').value.trim().toLowerCase(),t=$('type').value,r=$('rarity').value,start=$('start').value;
 const filtered=catalog.filter(c=>(!q||[c.name,c.title,c.id,c.name_jp||''].join(' ').toLowerCase().includes(q))&&(!t||c.type===t)&&(!r||c.rarity===Number(r))).sort((a,b)=>Number(b.id in owned||planned(b.id).length>0)-Number(a.id in owned||planned(a.id).length>0)||Number(a.release>start)-Number(b.release>start)||b.release.localeCompare(a.release)||b.id-a.id);
 $('cards').innerHTML=filtered.slice(0,limit).map(c=>{
  const future=c.release>start,ps=planned(c.id),date=c.release>start?c.release:start;
  return '<article class="support '+(c.id in owned||ps.length?'active ':'')+(future?'future':'')+'" style="--type:'+type(c.type)[1]+'"><small>'+['','R','SR','SSR'][c.rarity]+' · '+type(c.type)[0]+' · '+c.id+'</small><strong>'+E(c.name)+'</strong><small>'+E(c.title)+'</small><small class="'+(future?'future-label':'')+'">'+(future?'미래 출시 · ':'한국 출시 · ')+(c.release_status==='unknown'?'미확인':E(c.release))+' · '+releaseLabel(c)+'</small><div class="lb-line"><label>현재 돌파<select aria-label="'+E(label(c))+' 현재 돌파" data-card="'+c.id+'" '+(future?'data-future-current disabled':busy?'disabled':'')+'>'+[-1,0,1,2,3,4].map(l=>'<option value="'+l+'" '+((future?-1:owned[c.id]??-1)==l?'selected':'')+'>'+lbText(l)+'</option>').join('')+'</select></label><details class="plan-editor"><summary>＋ 획득 / 돌파 계획'+(ps.length?' ('+ps.length+')':'')+'</summary><label>획득 예정일 (한국 · 출시일과 별개)<input type="date" data-date="'+c.id+'" min="'+E(c.release)+'" value="'+E(date)+'" '+(busy?'disabled':'')+'></label><label>목표 총 돌파<select data-lb="'+c.id+'" '+(busy?'disabled':'')+'>'+[0,1,2,3,4].map(l=>'<option value="'+l+'" '+(l===4?'selected':'')+'>'+lbText(l)+'</option>').join('')+'</select></label><button class="secondary" data-add-plan="'+c.id+'" '+(busy?'disabled':'')+'>계획 저장</button></details></div>'+ps.map(p=>'<small class="future-label">'+'획득 예정일 '+E(p.date)+' → '+lbText(p.lb)+'</small>').join('')+'</article>'
 }).join('');
 $('more').classList.toggle('hidden',filtered.length<=limit);
 $('selection-note').textContent=active.length+'장 보유 · 계획 '+steps.length+'건 · '+active.filter(([i])=>byId[i].release>start).length+'장 현재 보유 제외';
 document.querySelectorAll('[data-remove]').forEach(b=>b.onclick=()=>{delete owned[b.dataset.remove];changed()});
 document.querySelectorAll('[data-card]').forEach(s=>s.onchange=()=>{if(+s.value<0)delete owned[s.dataset.card];else owned[s.dataset.card]=+s.value;changed()});
 document.querySelectorAll('[data-plan-remove]').forEach(b=>b.onclick=()=>{const [id,date]=b.dataset.planRemove.split('|');plans[id]=planned(id).filter(p=>p.date!==date);if(!plans[id].length)delete plans[id];changed()});
 document.querySelectorAll('[data-add-plan]').forEach(b=>b.onclick=()=>{if(busy)return;const id=b.dataset.addPlan,c=byId[id],date=document.querySelector('[data-date="'+id+'"]').value,lb=+document.querySelector('[data-lb="'+id+'"]').value;if(c.release_status==='unknown'||!date||date<c.release){alert(c.release_status==='unknown'?'한국 출시일 미확인 카드입니다.':'한국 출시일 '+c.release+' 이후로 지정하세요.');return}const prior=Math.max(c.release<=start?(owned[id]??-1):-1,...planned(id).filter(p=>p.date<date).map(p=>p.lb));if(lb<prior){alert('목표 돌파는 이전 돌파보다 낮을 수 없습니다.');return}plans[id]=[...planned(id).filter(p=>p.date!==date),{date,lb}].sort((a,b)=>a.date.localeCompare(b.date));changed()});
}
for(const id of ['query','type','rarity'])$(id).oninput=()=>{limit=60;render()};
$('start').onchange=()=>{limit=60;changed()};$('style').onchange=()=>{if(snapshot||results.length){snapshot=null;results=[];$('metrics').innerHTML='';$('matrix').innerHTML='';$('detail').innerHTML='';$('ranking').textContent='계정을 다시 분석하세요.';$('trial').innerHTML=''}};
$('threshold').onchange=()=>{if(snapshot)renderResults()};
$('more').onclick=()=>{limit+=60;render()};$('clear').onclick=()=>{if(confirm('등록 카드와 획득 계획을 모두 제거할까요?')){owned={};plans={};changed()}};
$('sample').onclick=()=>{plans={};owned={30242:4,30215:4,30256:4,30264:4,30233:4,30257:3};$('start').value='2026-12-13';changed()};
function eventLabel(e){return e.date.slice(2,7).replace('-','.')+' '+e.name+' '+e.distance+'m '+(e.ground===2?'더트':'잔디')+' · '+e.kind+' (예상)'}
function score(r){return r&&r.best?r.best.relative_score:null}
function average(rs){return rs.length?rs.reduce((a,r)=>a+(score(r)??0),0)/rs.length:0}
function renderResults(){
 const target=Math.max(0,Math.min(150,Number($('threshold').value)||90));const valid=results.filter(r=>score(r)!=null);const activeEvents=events.filter(e=>results.some(r=>r.event===e.id));const eventBest=activeEvents.map(e=>{const vs=results.filter(r=>r.event===e.id&&score(r)!=null).map(score);return vs.length?Math.max(...vs):null});
 $('metrics').innerHTML=[['선택 조합 평균',fmt(average(results))],['목표 달성 대회',eventBest.filter(v=>v!=null&&v>=target).length+'/'+activeEvents.length],['편성 발견',valid.length+'/'+results.length],['목표 달성 조합',results.filter(r=>score(r)!=null&&score(r)>=target).length+'/'+results.length]].map(([a,b])=>'<div class="metric"><small>'+E(a)+'</small><strong>'+E(b)+'</strong></div>').join('');
 $('matrix').innerHTML='<table><thead><tr><th>PvP (한국)</th>'+styles.slice(1).map(s=>'<th>'+s+'</th>').join('')+'</tr></thead><tbody>'+activeEvents.map(e=>'<tr><th>'+E(eventLabel(e))+'</th>'+[1,2,3,4].map(k=>{const r=results.find(x=>x.event===e.id&&x.style===k);const v=score(r);const col=v==null?'#edf0ed':v>=95?'#d0ebd8':v>=90?'#e0efdc':v>=80?'#f5ebc9':'#f1d9d4';return '<td>'+(r?'<button data-case="'+e.id+'|'+k+'" style="--cell:'+col+'">'+(v==null?'미발견':fmt(v))+(r.best&&r.best.coverage!=='reviewed'?'<small>조사: '+E(r.best.coverage)+'</small>':'')+'</button>':'—')+'</td>'}).join('')+'</tr>').join('')+'</tbody></table><small>미발견 조합은 평균 계산 시 0으로 처리합니다. 기준 덱을 초과하면 100점 이상도 가능합니다.</small>';
 document.querySelectorAll('[data-case]').forEach(b=>b.onclick=()=>{const [id,k]=b.dataset.case.split('|');detail(results.find(r=>r.event===id&&r.style===+k))});
}
function detail(r){const el=$('detail');if(!r)return;if(!r.best){el.innerHTML='<div class="detail"><h3>지원하는 편성에서 덱을 찾지 못했습니다.</h3><p>친구 카드 최소 돌파 및 렌탈 1장, 덱 유형 제한을 확인하세요.</p></div>';return}
 const d=r.best;el.innerHTML='<div class="detail"><h3>'+E(eventLabel(events.find(e=>e.id===r.event)))+' · '+styles[r.style]+'</h3><p>렌탈 포함 '+fmt(d.relative_score)+'점 · 렌탈 없이 '+fmt(r.no_rental?.relative_score)+'점 · 기본 '+fmt(d.base)+' + 순 스킬 '+fmt(d.skill_bonus)+' − 역할 미충족 '+fmt(d.role_penalty)+'</p><p>비교용 Pt 예산 '+fmt(d.economy?.budget)+' · 사용 '+fmt(d.economy?.spent)+' · SP 생산 지수 '+fmt(d.economy?.sp_index)+' · 역할 중복 제거 '+fmt(d.economy?.role_overlap_removed)+'점 (실제 육성 Pt 아님)</p><div class="deck">'+d.deck.map(c=>'<div class="slot '+(c.support_id===d.rental_id?'rental':'')+'" style="--type:'+type(c.type)[1]+'"><strong>'+E(c.name)+'</strong><small>'+type(c.type)[0]+' · '+c.lb+'돌'+(c.support_id===d.rental_id?' · 렌탈':planned(c.support_id).some(p=>p.date<=events.find(e=>e.id===r.event).date&&p.lb>(owned[c.support_id]??-1))?' · 획득 계획 적용':'')+'</small><small>SP '+fmt(c.sp_index)+' · 힌트 Lv+'+fmt(c.hint_level)+' / '+fmt(c.hint_rate)+'%</small><small>'+E(byId[c.support_id]?.title)+'</small></div>').join('')+'</div><p>인정 스킬: '+E(d.skills.map(s=>s.name+' (+'+s.points+' / 추정 '+s.cost+'Pt)').join(' · ')||'등록 없음')+'</p><p>역할 평가: '+E((d.roles||[]).map(r=>r.name+' ('+Math.round(r.coverage*100)+'%, −'+fmt(r.penalty)+')').join(' · ')||'검증된 역할 규칙 없음')+'</p><small>스킬 조사 '+E(d.coverage)+' · '+(d.provisional?'잠정 효과 포함':'표준 벤치마크')+'</small></div>'}
async function run(){
 if(busy||!catalog.length)return;setBusy(true);tab('results');$('ranking').textContent='계산 중…';$('trial').innerHTML='';$('detail').innerHTML='';results=[];snapshot=null;
 const start=$('start').value,chosen=Number($('style').value),account={...owned},plan=JSON.parse(JSON.stringify(plans));
 const jobs=events.filter(e=>e.date>=start).flatMap(e=>(chosen?[chosen]:[1,2,3,4]).map(style=>({event:e.id,style})));
 try{if(!jobs.length)throw Error('선택한 시작일 이후의 PvP 데이터가 없습니다.');
  for(const j of jobs){$('status').textContent='계정 덱 탐색 '+(results.length+1)+'/'+jobs.length;results.push(await call('case',{...j,owned:account,plans:plan,start}));renderResults()}
  const ranks=await call('screen',{owned:account,plans:plan,start,cases:results});snapshot={start,owned:account,plans:plan,jobs,base:average(results)};rank(ranks);$('status').textContent='분석 완료 · '+results.length+'개 조합';
 }catch(e){$('status').textContent='분석 오류: '+e.message;$('ranking').textContent='분석을 완료하지 못했습니다.';}finally{setBusy(false)}
}
function rank(rows){
 const groups=[['우선 후보',x=>x.gain>=2],['추가 후보',x=>x.gain>=1&&x.gain<2],['조건부',x=>x.gain<1]];
 $('ranking').innerHTML='<p>상위 저장 덱 기준 예비 개선량 · 선택한 PvP·각질 평균점수 변화. +2/+1점 경계는 임시값이며 일반 리세계 티어가 아닙니다.</p>'+(!rows.length?'<p>저장 덱에서 한 장 추가로 개선되는 후보를 찾지 못했습니다. 전체 후보 검색 결과가 아니므로 아래에서 직접 시험할 수 있습니다.</p>':groups.map(([g,f])=>'<div class="tierrow"><h3>'+g+'</h3><div class="rankcards">'+(rows.filter(f).map(r=>'<button data-trial="'+r.id+'">'+E(byId[r.id]?.name)+' · '+E(type(byId[r.id]?.type)[0])+'<small>'+E(byId[r.id]?.title)+'</small><strong>+'+fmt(r.gain)+'점 · '+r.cases+'조합</strong><small>풀돌 추가 재탐색</small></button>').join('')||'<small>후보 없음</small>')+'</div></div>').join(''))+'<label>직접 시험할 카드<select id="manual">'+catalog.filter(c=>c.release<=snapshot.start&&(snapshot.owned[c.id]??-1)<4).sort((a,b)=>b.rarity-a.rarity||b.release.localeCompare(a.release)).map(c=>'<option value="'+c.id+'">'+E(label(c))+' · '+E(type(c.type)[0])+'</option>').join('')+'</select></label><button id="manual-run" class="secondary">선택 카드 풀돌 추가 재탐색</button>';
 document.querySelectorAll('[data-trial]').forEach(b=>b.onclick=()=>trial(+b.dataset.trial));$('manual-run').onclick=()=>{if($('manual').value)trial(+$('manual').value)};
}
async function trial(id){
 if(busy||!snapshot||!byId[id])return;setBusy(true);const s=snapshot;const a={...s.owned,[id]:4},rs=[];
 try{for(const j of s.jobs){$('status').textContent='획득 후 덱 재탐색 '+(rs.length+1)+'/'+s.jobs.length;rs.push(await call('case',{...j,owned:a,plans:s.plans,start:s.start}))}
 const gain=average(rs)-s.base;$('trial').innerHTML='<div class="detail"><h3>'+E(label(byId[id]))+' · 풀돌 추가 시험</h3><p>기존 '+fmt(s.base)+' → '+fmt(average(rs))+'점 · 변화 '+(gain>=0?'+':'')+fmt(gain)+'점</p><p>렌탈 제약 포함 재탐색 결과이며 근사 탐색 때문에 작은 편차가 발생할 수 있습니다.</p><div class="table-wrap"><table><thead><tr><th>PvP</th><th>각질</th><th>전</th><th>후</th></tr></thead><tbody>'+rs.map((r,i)=>'<tr><th>'+E(eventLabel(events.find(e=>e.id===r.event)))+'</th><td>'+styles[r.style]+'</td><td>'+fmt(score(results[i]))+'</td><td>'+fmt(score(r))+'</td></tr>').join('')+'</tbody></table></div></div>';$('status').textContent='추가 카드 분석 완료';
 }catch(e){$('status').textContent='추가 분석 오류: '+e.message}finally{setBusy(false)}
}


let lastTierKey='',lastTier=null;
const tierGroups=[['1','1티어','#faebba'],['1.5','1.5티어','#e9e1f8'],['2','2티어','#e5f2e7'],['special','각질 특화','#dfe8f6'],['conditional','조건부','#edf0f4']];
function tierKey(){return [$('start').value,$('tier-auto').checked,$('tier-reviewed').checked,$('tier-main').value].join('|')}
function tierProfile(t){return t.main_style?styles[t.main_style]+' 메인 (70%)':'각질 균등'}
async function runTier(){
 if(busy||!catalog.length)return;
 const key=tierKey();lastTier=null;setBusy(true);$('tier-board').textContent='한국 일정 기준 후보 덱 및 가상 계정 비교 중…';
 try{
 const t=await call('reroll',{start:$('start').value,auto_friend:$('tier-auto').checked,reviewed_only:$('tier-reviewed').checked,main_style:+$('tier-main').value});
 $('tier-date').textContent=t.start+' 기준 · 한국 일정 · '+tierProfile(t)+' · '+t.event_count+'개 PvP';
 $('tier-stats').innerHTML=[['평가 PvP',t.event_count],['메인 각질 조사',t.main_coverage+'/'+t.event_count],['비교 가능 표본',t.comparable+'/'+t.possible],['후보 SSR',t.candidate_ssr+'/'+t.all_ssr]].map(([a,b])=>'<div class="metric"><small>'+E(a)+'</small><strong>'+E(b)+'</strong></div>').join('');
 const card=r=>{
  const c=byId[r.id];const names=r.use_events.map(id=>events.find(e=>e.id===id)?.date.slice(5,7)+'월').join(', ');
  return '<article class="tier-card" style="--type:'+type(c.type)[1]+'"><div class="type-icon">'+E(type(c.type)[0].slice(0,1))+'</div><div><small>SSR · '+E(type(c.type)[0])+'</small><strong>'+E(c.name)+'</strong><small>'+E(c.title)+'</small><b>RSCI '+fmt(r.index)+' · +'+fmt(r.gain)+'점</b><small>예상 채용 '+fmt(r.expected_uses)+'/'+t.event_count+'회 · 채용 가능 '+r.use_count+'회'+(t.main_style?' · 메인 '+r.main_use_count+'회':'')+'</small><small>가능 대회: '+E(names||'없음')+'</small><small>개선 '+r.hits+'/'+r.eligible+' · 신규 편성 '+r.unlocks+' · '+(r.style?styles[r.style]+' '+Math.round(r.style_share*100)+'%':'각질 근거 없음')+'</small></div></article>';
 };
 const scenario=r=>{const c=byId[r.id];return '<article class="tier-card scenario-card" style="--type:'+type(c.type)[1]+'"><div class="type-icon">友</div><div><strong>'+E(c.name)+'</strong><small>한국 출시일 '+E(c.release)+' '+releaseLabel(c)+' · '+(r.available?'시작 시 확보 가능':'미래 출시')+'</small><b>모델 기준 '+lbText(r.min_lb)+' 이상</b><small>'+r.events.length+'개 PvP · '+(r.available?'일반 점수와 별도':t.auto_friend?'미래 풀돌 확보 가정':'자동 확보 안 함')+'</small></div></article>'};
 $('tier-board').innerHTML=tierGroups.map(([key,name])=>'<div class="poster-row"><h3 class="tier-label tier-'+key.replace('.','-')+'">'+name+'</h3><div class="poster-cards">'+(t.rows.filter(r=>r.tier===key).map(card).join('')||'<span class="empty-tier">조건을 충족한 카드 없음</span>')+'</div></div>').join('')+'<div class="poster-row"><h3 class="tier-label scenario">시나리오</h3><div class="poster-cards">'+(t.scenario.map(scenario).join('')||'<span>해당 없음</span>')+'</div></div>';
 $('tier-unranked').innerHTML='<details><summary>미분류 및 평가 범위 ('+(t.all_ssr-t.candidate_ssr)+'종 후보 밖 · '+t.rows.filter(r=>r.tier==='unranked').length+'종 후보 내 미분류)</summary><p>후보 밖 카드는 탐색한 덱에 등장하지 않아 비교하지 못했습니다. 미분류는 낮은 티어라는 뜻이 아닙니다.</p><div class="poster-cards">'+t.rows.filter(r=>r.tier==='unranked').map(card).join('')+'</div></details><p>후보 덱 '+t.decks+'개, 고정 난수 계정 '+t.accounts+'개(후보 카드 보유율 30/50/70%, 평균 '+t.avg_owned+'장). 최고점에서 2점 이내 후보 덱의 카드 포함 비율을 각질 비중으로 합산하여 예상 채용 횟수를 계산합니다. RSCI = 채용률 60점 + 가중 평균 계정 개선량(후보 최고값 대비) 40점. 메인 각질 70%, 나머지 각 10%, 균등은 각 25%이며 조사된 각질 내 재정규화합니다. 1/1.5/2티어 경계는 최고 RSCI의 70/40/15%, 비가중 채용 성향이 한 각질에 65% 이상 집중되고 최고 RSCI의 25% 이상이면 각질 특화로 분리합니다. 기준 편성 미발견 표본의 신규 해금은 평균에 포함하지 않습니다. 실측 사용률 또는 승률이 아닙니다.</p>';
 lastTier=t;lastTierKey=key;$('status').textContent='리세계 티어표 계산 완료 · '+t.comparable+'개 비교 가능 표본';
 }catch(e){$('tier-board').textContent='티어 계산 오류: '+e.message;$('status').textContent='티어 계산 오류'}finally{setBusy(false)}
}
function exportTierPNG(){
 const t=lastTier;if(!t)return;
 const groups=tierGroups.map(([k,n,c])=>({name:n,color:c,rows:t.rows.filter(r=>r.tier===k)}));
 groups.push({name:'시나리오',color:'#f9e2dc',rows:t.scenario,scenario:true});
 const W=1280,pad=44,labelW=150,cw=248,ch=110,cols=4,cardX=pad+labelW+16;
 const height=b=>Math.max(ch,Math.ceil(b.rows.length/cols)*ch)+20;
 const H=226+groups.reduce((s,b)=>s+height(b)+14,0)+126;
 const cv=document.createElement('canvas');cv.width=W;cv.height=H;const c=cv.getContext('2d');if(!c)return;
 const rect=(x,y,w,h,color,r=14)=>{c.fillStyle=color;c.beginPath();if(c.roundRect)c.roundRect(x,y,w,h,r);else c.rect(x,y,w,h);c.fill()};
 function tx(s,x,y,size,color='#243a4a',bold=false,max=Infinity){c.font=(bold?'700 ':'400 ')+size+'px "Malgun Gothic", "Apple SD Gothic Neo", sans-serif';c.fillStyle=color;c.textBaseline='top';s=String(s);if(c.measureText(s).width>max){while(s.length&&c.measureText(s+'…').width>max)s=s.slice(0,-1);s+='…'}c.fillText(s,x,y)}
 const grad=c.createLinearGradient(0,0,W,H);grad.addColorStop(0,'#e4f1fc');grad.addColorStop(1,'#b6d8ef');c.fillStyle=grad;c.fillRect(0,0,W,H);
 tx('UMA FUTURE RESET  /  RSCI v0.8.4',pad,30,23,'#426c8f',true);
 tx('한국 서버 리세계 티어표',pad,72,46,'#17354f',true);
 tx(t.start+' 기준  ·  '+tierProfile(t)+'  ·  '+t.event_count+'개 PvP  ·  예상 일정',pad,138,24,'#31556f');
 tx('채용 빈도 60% + 계정 개선량 40%  /  모델 추정치 · 실측 사용률 아님',pad,176,19,'#426c8f');
 let y=226;
 for(const b of groups){
  const h=height(b);rect(pad,y,labelW,h,b.color);tx(b.name,pad+16,y+20,25,'#243a4a',true,labelW-30);rect(cardX-6,y,W-cardX-pad+6,h,'#fffdfc');
  if(!b.rows.length)tx('해당 카드 없음',cardX+10,y+24,20,'#82939e');
  b.rows.forEach((r,i)=>{
   const card=byId[r.id],x=cardX+(i%cols)*cw,yy=y+10+Math.floor(i/cols)*ch;
   rect(x,yy,cw-10,ch-8,'#f2f6f4',9);rect(x,yy,7,ch-8,type(card.type)[1],4);
   tx(card.name,x+15,yy+9,21,'#24413b',true,cw-30);tx(type(card.type)[0]+' · '+card.title,x+15,yy+35,14,'#60796f',false,cw-30);
   if(b.scenario){tx('모델 기준 '+lbText(r.min_lb)+' 이상',x+15,yy+57,17,'#176b50',true,cw-30);tx(card.release+' · '+releaseLabel(card),x+15,yy+80,13,'#60796f',false,cw-30)}
   else{tx('RSCI '+fmt(r.index)+' · +'+fmt(r.gain)+'점',x+15,yy+56,17,'#176b50',true,cw-30);tx('채용 '+fmt(r.expected_uses)+'/'+t.event_count+'회 · 가능 '+r.use_count+'회',x+15,yy+80,13,'#60796f',false,cw-30)}
  });y+=h+14;
 }
 tx('후보 덱 '+t.decks+'개 · 가상 계정 '+t.accounts+'개 · 비교 가능 '+t.comparable+'/'+t.possible+' · 메인 조사 '+t.main_coverage+'/'+t.event_count,pad,y+8,17,'#31556f',false,W-2*pad);
 tx('미분류 제외 · 미래 친구 '+(t.auto_friend?'풀돌 가정':'미확보 가정')+' · 2026년 12월 말오스 미평가',pad,y+36,17,'#31556f',false,W-2*pad);
 tx('비공식 팬 분석 / umahyj0424-source.github.io/uma-future-reset/',pad,y+64,16,'#426c8f');
 cv.toBlob(blob=>{if(!blob){alert('PNG 생성 실패');return}const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='UMA_RSCI_KR_'+t.start+'_'+(t.main_style?styles[t.main_style]:'전체')+'.png';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)},'image/png');
}
$('tier-png').onclick=exportTierPNG;
$('tier-run').onclick=runTier;
for(const id of ['tier-auto','tier-reviewed','tier-main'])$(id).onchange=()=>{lastTierKey='';runTier()};


const coverageName=s=>({reviewed_partial:'공략 부분 조사',supplemented_partial:'추가 공략 부분 조사',baseline_partial:'기초 규칙 · 검증 부족'}[s]||s);

function wisdomCheck(w){
 if(!w)return '<small>비교 출처 미확보</small>';
 const labels={preferred:'우선 추천 일치',alternative:'대체 추천 일치',mismatch:'모델과 공략 차이',unavailable:'대체 후보 편성 불가'};
 return '<strong>'+E(labels[w.match])+'</strong><small>'+E(w.scope==='scenario'?'시나리오 일반 근거':'대회별 공략 근거')+'</small><small>'+E(w.note)+'</small><small>'+E(w.swaps.map(s=>s.name+' '+(s.delta>=0?'+':'')+fmt(s.delta)+' 원점').join(' / '))+'</small><a href="'+E(w.source)+'" target="_blank" rel="noopener">출처</a>';
}

async function auditAll(){
 if(busy||!catalog.length)return;
 setBusy(true);const out=[];const jobs=events.flatMap(e=>[1,2,3,4].map(style=>({event:e.id,style})));
 const render=()=>{$('audit-table').innerHTML='<table><thead><tr><th>대회 / 각질</th><th>지능 (구 일본→신 한국)</th><th>새 기준 덱</th><th>스킬 링크 추가/제외</th><th>공략 덱 비교</th><th>지능 공략 대조</th><th>검증 범위</th></tr></thead><tbody>'+out.map(a=>'<tr><th>'+E(eventLabel(events.find(e=>e.id===a.event)))+' · '+styles[a.style]+'</th><td>'+E(a.old_wis)+' → '+E(a.best.deck.find(c=>c.type==='intelligence')?.name||'없음')+'</td><td>'+E(a.best.deck.map(c=>c.name).join(' / '))+'<small>역할 감점 −'+fmt(a.best.role_penalty)+' · Pt '+fmt(a.best.economy?.spent)+'/'+fmt(a.best.economy?.budget)+'</small></td><td>+'+a.added+' / −'+a.removed+'</td><td>'+(a.guide_count?a.guide_count+'개 · 최고 '+fmt(a.guide_best)+'점':'완성 편성 자료 없음')+'</td><td>'+wisdomCheck(a.wisdom_evidence)+'</td><td>'+E(coverageName(a.coverage))+'<small>'+E(a.roles.join(' / '))+'</small>'+(a.source?'<a href="'+E(a.source)+'" target="_blank" rel="noopener">참고 공략</a>':'')+'</td></tr>').join('')+'</tbody></table>'};
 try{for(const j of jobs){$('status').textContent='검증표 계산 '+(out.length+1)+'/'+jobs.length;out.push(await call('audit',j));render()}$('status').textContent='32개 검증표 계산 완료 · 공략 일치율/승률 검증과는 다름'}catch(e){$('status').textContent='검증 오류: '+e.message}finally{setBusy(false)}
}
$('audit-run').onclick=auditAll;

$('analyze').onclick=run;$('rerun').onclick=run;
(async()=>{try{const c=await call('catalog');catalog=c.cards;events=c.events;byId=Object.fromEntries(catalog.map(x=>[x.id,x]));try{migratePlans()}catch(_){}plans=Object.fromEntries(Object.entries(plans).filter(([id,ps])=>byId[id]&&Array.isArray(ps)).map(([id,ps])=>[id,ps.filter(p=>p&&/^\d{4}-\d{2}-\d{2}$/.test(p.date)&&p.date>=byId[id].release&&Number.isInteger(p.lb)&&p.lb>=0&&p.lb<=4)]));owned=Object.fromEntries(Object.entries(owned).filter(([i,l])=>byId[i]&&Number.isInteger(Number(l))&&Number(l)>=0&&Number(l)<=4).map(([i,l])=>[i,Number(l)]));$('type').innerHTML+=Object.entries(types).map(([k,v])=>'<option value="'+k+'">'+v[0]+'</option>').join('');render();setBusy(false);$('status').textContent='준비 완료 · '+catalog.length+'장 · '+events.length+'개 PvP'}catch(e){$('status').textContent='데이터 로드 실패: '+e.message+' · 새로고침하거나 CDN 연결을 확인하세요.'}})();
