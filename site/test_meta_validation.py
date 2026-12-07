"""Run on a checkout: python site/test_meta_validation.py."""
import pathlib,sys,shutil,math
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'RSCI_v0.7.0'/'tools'))
import deck_engine as d
# Match browser worker layout without changing tracked original data.
target=d.DATA/'kr_schedule.json'
existed=target.exists()
if not existed:shutil.copyfile(ROOT/'site'/'kr_schedule.json',target)
try:
 import account as a
 import meta_validation as m
 import skill_economy as e
 assert e.hint_discount(5)==.4 and e.hint_discount(3)==.3
 assert e.hint_data(30227,4)[0]>=e.hint_data(30141,4)[0]
 assert not m.legal('CM-40',1,202821)
 assert m.legal('CM-43',1,202821)
 assert not m.legal('CM-40',2,201271)
 assert not m.legal('CM-44',3,203322)
 assert not m.legal('CM-44',1,204191)
 assert m.legal('CM-45',1,204191)
 for ev in d.E:
  assert any(x['skill_id']==201271 for x in d.B[ev,1,30227]['matches'])
  if ev!='CM-43':assert all(x['skill_id']!=202821 for x in d.B[ev,1,30227]['matches'])
 for option in d.options('CM-43',1,30227):
  ids={x[2] for x in option.values()}
  assert not {201271,202821}<=ids
 for key,row in d.B.items():
  assert all(m.legal(key[0],key[1],x['skill_id']) for x in row['matches'])
 n=0
 for ev in d.E:
  for k in d.STYLE:
   audit=a.audit_case({'event':ev,'style':k});r=audit['best'];ids=[x['support_id'] for x in r['deck']]
   assert len(set(ids))==6 and a.valid_ids(ev,ids)
   assert r['model_version']=='0.8.4'
   assert math.isclose(r['raw_score'],r['base']+r['skill_bonus']-r['role_penalty'],abs_tol=.0002)
   assert all(m.legal(ev,k,x['skill_id']) for x in r['skills'])
   assert all(x['penalty']>=0 and 0<=x['coverage']<=1 for x in r['roles'])
   q=r['economy'];assert sum(s['cost'] for s in r['skills'])==q['spent']<=q['budget']
   assert len({s['family_id'] for s in r['skills']})==len(r['skills'])
   assert q['role_overlap_removed']>=0 and math.isclose(sum(s['points'] for s in r['skills']),r['skill_bonus'],abs_tol=.0002)
   n+=1
   print(ev,k,'wisdom',audit['old_wis'],'->',next(x['name'] for x in r['deck'] if x['type']=='intelligence'),'guide',audit['guide_count'],audit['guide_best'],'links',audit['added'],audit['removed'],flush=True)
 assert n==32
 for ev in ('CM-40','CM-41'):
  best=a.ensure_ref(ev,1)[0];wis=next(x['support_id'] for x in best['deck'] if x['type']=='intelligence')
  for cid in (30141,30227):
   try:r=d.evaluate(ev,1,[(cid if x['support_id']==wis else x['support_id'],x['lb']) for x in best['deck']]);print('ECON',ev,cid,'base',r['base'],'skill',r['skill_bonus'],'penalty',r['role_penalty'],'raw',r['raw_score'],'economy',r['economy'],flush=True)
   except ValueError as err:print('ECON unavailable',ev,cid,str(err),flush=True)
 assert len(m.GUIDE_WISDOM)==17
 for (ev,k),entry in m.GUIDE_WISDOM.items():
  x=a.audit_case({'event':ev,'style':k})['wisdom_evidence'];assert x and x['match'] in ('preferred','alternative','mismatch','unavailable')
  print('GUIDE_WISDOM',ev,k,x['scope'],x['match'],[(s['name'],s['delta']) for s in x['swaps']],flush=True)
 # Account search with sample roster, including rental and actual new score.
 res=a.analyze_case({'event':'CM-40','style':1,'start':'2026-12-13','owned':{'30242':4,'30227':4,'30264':4,'30256':4,'30257':4,'30233':4}})
 assert res['best'] and res['best']['model_version']=='0.8.4'
 for style in (0,1,2,3,4):
  t=a.reroll_tiers({'start':'2026-12-13','main_style':style,'auto_friend':True,'reviewed_only':True})
  assert t['cases']>0 and t['rows'] and t['main_style']==style
  assert all(0<=r['usage_rate']<=1.00001 and 0<=r['expected_uses']<=t['event_count']+.001 and r['index']>=0 for r in t['rows'])
  print('TIER',style,'cases',t['cases'],'coverage',t['main_coverage'],'decks',t['decks'],'top',[(d.C[r['id']]['name_ko'],r['tier'],r['index']) for r in t['rows'][:3]],flush=True)
 print('PASS 32 cases, account smoke test and five tier profiles',flush=True)
finally:
 if not existed:target.unlink(missing_ok=True)
