/* Pinned runtime. Existing Python engine is the scoring authority. */
let runtime, init;
const root=new URL('../',self.location.href);
const base='https://cdn.jsdelivr.net/pyodide/v0.26.4/full/';
async function setup(){
 if(init)return init;
 init=(async()=>{
  self.postMessage({status:'Python 실행 환경 로드 중'});
  importScripts(base+'pyodide.js');
  runtime=await loadPyodide({indexURL:base});
  const files=['tools/deck_engine.py','tools/conditional_engine.py','data/cards_normalized.json','data/performance_profiles.json','data/pvp_card_bonuses.json','data/pvp_events.json','data/benchmark_config.json','data/normalization_anchors.json','data/reference_decks.json','data/top_decks.json','data/guide_deck_comparison.csv'];
  for(const dir of ['/rsci','/rsci/tools','/rsci/data'])runtime.FS.mkdir(dir);
  let done=0;
  await Promise.all(files.map(async p=>{
   const r=await fetch(new URL('RSCI_v0.7.0/'+p,root));if(!r.ok)throw Error(p+': '+r.status);
   runtime.FS.writeFile('/rsci/'+p,new Uint8Array(await r.arrayBuffer()));
   self.postMessage({status:'기존 DB 로드 '+(++done)+'/'+files.length});
  }));
  const a=await fetch(new URL('site/account.py?v=084',root));if(!a.ok)throw Error('account.py: '+a.status);
  runtime.FS.writeFile('/rsci/tools/account.py',new Uint8Array(await a.arrayBuffer()));
  const m=await fetch(new URL('site/meta_validation.py?v=084',root));if(!m.ok)throw Error('meta_validation.py: '+m.status);runtime.FS.writeFile('/rsci/tools/meta_validation.py',new Uint8Array(await m.arrayBuffer()));
  const econ=await fetch(new URL('site/skill_economy.py?v=084',root));if(!econ.ok)throw Error('skill_economy.py: '+econ.status);runtime.FS.writeFile('/rsci/tools/skill_economy.py',new Uint8Array(await econ.arrayBuffer()));
  const s=await fetch(new URL('site/kr_schedule.json?v=082',root));if(!s.ok)throw Error('kr_schedule.json: '+s.status);runtime.FS.writeFile('/rsci/data/kr_schedule.json',new Uint8Array(await s.arrayBuffer()));
  await runtime.runPythonAsync("import sys\nsys.path.insert(0, '/rsci/tools')\nimport account");
 })();
 return init;
}
self.onmessage=async e=>{
 const {id,op,payload}=e.data;
 try{
  await setup();
  runtime.globals.set('_op',op);runtime.globals.set('_payload',JSON.stringify(payload||{}));
  const result=await runtime.runPythonAsync('account.dispatch(_op, _payload)');
  self.postMessage({id,result:JSON.parse(result)});
 }catch(err){self.postMessage({id,error:String(err)});}
};
