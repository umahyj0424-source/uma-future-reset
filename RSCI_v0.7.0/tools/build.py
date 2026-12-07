import csv,sqlite3,collections,itertools
from deck_engine import *
MAPPING=dict(zip(['speed_almond_eye','speed_still_in_love','guts_stay_gold','power_tamamo_cross','wisdom_symboli_rudolf','friend_tucker_brine','power_mejiro_ardan','wisdom_mejiro_mcqueen','speed_admire_groove','wisdom_daring_tact','speed_dream_journey','wisdom_durandal','power_buena_vista','guts_hishi_amazon','guts_curren_chan','speed_calstone_light_o','power_ks_miracle','power_nishino_flower','speed_tokai_teio_onsen','speed_line_craft','guts_fuji_kiseki_new','guts_fuji_kiseki_old','guts_orfevre','wisdom_daring_heart','wisdom_ikuno_dictus','wisdom_taiki_shuttle','friend_hoshina','wisdom_win_variation','stamina_fenomeno','stamina_air_shakur','stamina_mejiro_mcqueen','power_fine_motion'],[30242,30215,30264,30256,30233,30257,30234,30172,30265,30248,30246,30268,30250,30223,30237,30267,30195,30208,30275,30253,30271,30219,30187,30254,30238,30218,30276,30261,30279,30226,30022,30283]))
def save(n,o): (DATA/n).write_text(json.dumps(o,ensure_ascii=False,indent=2),encoding='utf-8')
def write(n,rows):
 with (DATA/n).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
meta=collections.defaultdict(list);errors=[]
for case in load('meta_templates.json')['cases']:
 ev=next(e for e,x in E.items() if x['date'][:7]==case['month']);k=next(i for i,s in STYLE.items() if s==case['style'])
 for t in case['templates']:
  for combo in itertools.product(*[[MAPPING[x['card']] for x in sl] for sl in t['slots']]):
   try:r=evaluate(ev,k,[(cid,4) for cid in combo]);r.update(source=case['source'],template_id=case['id']+'-'+t['id'],guide_grade=t['grade']);meta[ev,k].append(r)
   except ValueError as exc:errors.append({'case':case['id'],'template':t['id'],'ids':';'.join(map(str,combo)),'reason':str(exc)})
refs=[];alltop=[];flat=[];comparisons=[];meta_flat=[]
for ev in E:
 for k in STYLE:
  candidates=search(ev,k); guide=meta[ev,k]; results=candidates+guide; ref=max(results,key=lambda x:x['raw_score']);ref={**ref,'reference_kind':'best found: beam shortlist + reconstructed guide decks','relative_score':100.0};refs.append(ref)
  ranked={}
  for r in sorted(results,key=lambda r:-r['raw_score']):
   ids=tuple(sorted(x['support_id'] for x in r['deck']));ranked.setdefault(ids,r)
  for rank,r in enumerate(list(ranked.values())[:10],1):
   r={**r,'rank':rank,'relative_score':round(100*r['raw_score']/ref['raw_score'],3)};alltop.append(r);flat.append({'event_id':ev,'style':STYLE[k],'rank':rank,'score':r['relative_score'],'raw_score':r['raw_score'],'base':r['base'],'skill_bonus':r['skill_bonus'],'naive_card_bonus':r['naive_card_bonus'],'archetype':'+'.join(r['archetype']),'card_ids':';'.join(str(x['support_id']) for x in r['deck']),'cards':' / '.join(x['name'] for x in r['deck']),'coverage':r['coverage'],'provisional':r['provisional']})
  for r in guide:
   rel=round(100*r['raw_score']/ref['raw_score'],3);meta_flat.append({'event_id':ev,'style':STYLE[k],'template':r['template_id'],'grade':r['guide_grade'],'relative_score':rel,'raw_score':r['raw_score'],'base':r['base'],'skill_bonus':r['skill_bonus'],'cards':' / '.join(x['name'] for x in r['deck']),'card_ids':';'.join(str(x['support_id']) for x in r['deck']),'source':r['source']})
  comparisons.append({'event_id':ev,'style':STYLE[k],'coverage':ref['coverage'],'candidate_count':len(candidates),'guide_decks':len(guide),'best_guide_relative':round(100*max(r['raw_score'] for r in guide)/ref['raw_score'],3) if guide else None,'reference_raw':ref['raw_score'],'reference_cards':' / '.join(x['name'] for x in ref['deck'])})
 print(ev,'done',flush=True)
save('reference_decks.json',refs);save('top_decks.json',alltop);write('top_decks.csv',flat);write('guide_deck_comparison.csv',meta_flat);write('coverage_report.csv',comparisons);save('guide_mapping.json',MAPPING);save('guide_errors.json',errors)
for name,ev,k in [('middle','CM-40',2),('short','CM-41',2),('long','CM-43',2)]:
 r=next(x for x in refs if x['event_id']==ev and x['style']==k);q={'event_id':ev,'style':k,'deck':[{'id':x['support_id'],'lb':x['lb']} for x in r['deck']]};(ROOT/'examples'/f'{name}.json').write_text(json.dumps(q,indent=2),encoding='utf-8');
 if meta[ev,k]:
  a=min(meta[ev,k],key=lambda r:r['raw_score']);(ROOT/'examples'/f'{name}_alternative.json').write_text(json.dumps({'event_id':ev,'style':k,'deck':[{'id':x['support_id'],'lb':x['lb']} for x in a['deck']]},indent=2),encoding='utf-8')
path=DATA/'deck_scores.sqlite';path.unlink(missing_ok=True);con=sqlite3.connect(path)
for table,rows in [('top_decks',flat),('guide_deck_comparison',meta_flat),('coverage_report',comparisons)]:
 keys=list(rows[0]); con.execute('create table '+table+' ('+', '.join('"'+k+'" '+('REAL' if any(isinstance(r[k],float) for r in rows) else 'INTEGER' if all(isinstance(r[k],int) for r in rows) else 'TEXT') for k in keys)+')');con.executemany('insert into '+table+' values ('+','.join('?' for _ in keys)+')',[[r[k] for k in keys] for r in rows])
con.commit();assert con.execute('pragma integrity_check').fetchone()[0]=='ok';con.close()
assert len(refs)==32 and all(len(x['deck'])==6 for x in refs);assert all(0<=x['score']<=100 for x in flat);assert all(len({C[x['support_id']]['char_id'] for x in r['deck']})==6 for r in alltop);assert all(C[x['support_id']]['release']<=E[r['event_id']]['date'] for r in alltop for x in r['deck']);
save('summary.json',{'events':len(E),'cases':len(refs),'reviewed_partial':sum(r['coverage']=='reviewed_partial' for r in refs),'top_rows':len(flat),'guide_combinations':len(meta_flat),'guide_excluded':len(errors),'candidate_evaluations':sum(x['candidate_count'] for x in comparisons),'sqlite_integrity':'ok','reference':'approximate; 8 cards/type, beam 32, guide combinations included','common_anchors':A,'skill_weights':{'core':25,'S':8,'core_decay':[1,.7,.4],'support_decay':[1,1,.75,.75,.5,.5,.25,.25]}})
print((DATA/'summary.json').read_text())
