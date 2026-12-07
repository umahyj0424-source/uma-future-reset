"""Static deck benchmark. No training simulation or win-rate claim."""
import json, pathlib, math, itertools, collections, functools, argparse
from conditional_engine import evaluate_card, STATS, STAT_IDS
ROOT=pathlib.Path(__file__).resolve().parents[1]; DATA=ROOT/'data'
def load(n): return json.loads((DATA/n).read_text(encoding='utf-8-sig'))
C={x['support_id']:x for x in load('cards_normalized.json')}; P={(x['support_id'],x['lb']):x for x in load('performance_profiles.json')}; E={x['event_id']:x for x in load('pvp_events.json')}; B={(x['event_id'],x['style'],x['support_id']):x for x in load('pvp_card_bonuses.json')}
CFG=load('benchmark_config.json'); TYPES=STATS[:5]; AN=load('normalization_anchors.json')['components']; A={k:max(a[k] for a in AN.values()) for k in ('FT','NT','SP','FR')}
FRIEND={'CM-40':(30257,3),'CM-41':(30257,3),'LoH-13':(30276,0),'CM-42':(30276,0),'CM-43':(30276,0),'LoH-14':(30276,0),'CM-44':(30290,4),'CM-45':(30290,4)} # Dreams conservative comparison assumption, not verified minimum
BUNDLES={30242:[{200361,200331}],30256:[{202551,203361},{202551,203661}],30264:[{202721,203851},{202721,203861}],30261:[{203731,200751}],30248:[{203591,200591}]}
STYLE={1:'도주',2:'선행',3:'선입',4:'추입'}
# explicit scenario archetype hypotheses, not exhaustive; the friend slot is fixed.
def shapes(ev):
 d=E[ev]['race']['distance']; base=[(2,0,1,1,1),(1,0,2,1,1),(1,0,1,2,1),(2,0,2,0,1)] if d<=1600 else [(2,1,1,0,1),(1,1,1,1,1),(2,0,1,1,1),(1,0,2,1,1),(2,0,2,0,1)]
 if d>=2400:base=[(2,1,1,0,1),(1,2,1,0,1),(1,1,1,1,1),(2,2,0,0,1)]
 if ev in ('CM-44','CM-45'):base=[(2,1,1,0,1),(1,1,1,1,1),(2,0,1,1,1)]
 return [tuple(t for t,n in zip(TYPES,s) for _ in range(n))+('friend',) for s in base]
def statweights(ev):
 d=E[ev]['race']['distance'];return dict(zip(TYPES,[1,.45 if d<1400 else .65 if d<=1800 else .9 if d<2400 else 1.25,1,.85,1]))
@functools.lru_cache(None)
def dynamic(cid,lb,shape):
 p=P[cid,lb]; c=C[cid]
 if not any(r['type'] in (103,105,120) for r in c['unique_rules']):return p
 def test(t,late,friend):
  ctx={'bond':80 if late else 40,'deck_types':list(shape),'training_type':t,'fans':200000 if late else 10000,'friendship_count':5 if late else 0,'energy':100,'max_energy':100,'total_bond':480 if late else 240,'participant_count':1,'facility_level':5 if late else 2,'any_friendship':friend,'learned_skill_counts':{x:5 if late else 0 for x in ('speed','acceleration','heal','recovery','passive')},'total_facility_levels':25 if late else 10}
  for r in c['unique_rules']:
   if r['type']==116:ctx['learned_skill_counts'][r['params']['skill_category']]=5 if late else 0
  e=evaluate_card(c,lb,ctx,allow_candidate=True)['effective_known']; f=(1+e.get('1',0)/100) if friend else 1; factor=(1+.2*(1+e.get('2',0)/100))*(1+e.get('8',0)/100)*f*1.05
  return {s:round((v+e.get(str(STAT_IDS[s]),0))*factor-v*1.2,6) if v else 0 for s,v in zip(STATS,CFG['base_vectors'][t])}
 ft=test(c['type'],True,True); nt={t:{s:(a[s]+b[s])/2 for s in STATS} for t in TYPES for a,b in [(test(t,False,False),test(t,True,False))]};sp=.5*ft['skill_pt']+.5*sum(x['skill_pt'] for x in nt.values())/5
 return {**p,'friendship_gain':ft,'normal_gain_by_type':nt,'raw_metrics':{**p['raw_metrics'],'SP':sp}}
@functools.lru_cache(None)
def card_base(ev,cid,lb,shape):
 p=dynamic(cid,lb,shape);w=statweights(ev); f=p['friendship_gain']; n=p['normal_gain_by_type']; m=p['raw_metrics']; ft=sum(f[s]*w[s] for s in TYPES);nt=sum(sum(v[s]*w[s] for s in TYPES) for v in n.values())/5
 return 100*(.45*ft/A['FT']+.20*nt/A['NT']+.20*m['SP']/A['SP']+.15*m['FR']/A['FR'])
def points(m):return (25 if m['grade']=='core' else 8*{'S':1,'A':.6,'B':.3}[m['grade']])*m['route_factor']*m['rarity_factor']
@functools.lru_cache(None)
def options(ev,k,cid):
 ms=B.get((ev,k,cid),{}).get('matches',[]);gold={m['skill_id'] for m in ms if m['path']=='event' and m['rarity_factor']==1}; choices=[set()]+[{i} for i in sorted(gold)]+[g&gold for g in BUNDLES.get(cid,[]) if len(g&gold)>1];opts=[]
 for ch in choices:
  row={}
  for m in ms:
   if m['skill_id'] in gold and m['skill_id'] not in ch:continue
   f=m['family_id'];v=points(m)
   if f not in row or v>row[f][0]:row[f]=(v,m['grade']=='core',m['skill_id'],cid,m['name'])
  opts.append(row)
 # Empty/gold options dominated by a superset with equal or stronger values can be pruned.
 return tuple(r for i,r in enumerate(opts) if not any(i!=j and all(f in q and q[f][0]>=v[0] and q[f][1]==v[1] for f,v in r.items()) and (len(q)>len(r) or any(q[f][0]>v[0] for f,v in r.items()) or (q==r and j<i)) for j,q in enumerate(opts))) or ({},)
def score_union(u):
 core=sorted((x for x in u.values() if x[1]),reverse=True);sup=sorted((x for x in u.values() if not x[1]),reverse=True)
 rows=[]; family_by_skill={x[2]:f for f,x in u.items()}
 for ls,ws in ((core,[1,.7,.4]),(sup,[1,1,.75,.75,.5,.5,.25,.25])):
  for x,w in zip(ls,ws):rows.append({'skill_id':x[2],'family_id':family_by_skill[x[2]],'support_id':x[3],'name':x[4],'core':x[1],'raw_points':x[0],'points':round(x[0]*w,4)})
 return sum(r['points'] for r in rows),rows
@functools.lru_cache(maxsize=100000)
def skills(ev,k,ids,owned_families=()):
 best=(-1,[]);excluded=set(owned_families)
 for opts in itertools.product(*(options(ev,k,cid) for cid in ids)):
  u={}
  for opt in opts:
   for f,x in opt.items():
    if f not in excluded and (f not in u or x[0]>u[f][0]):u[f]=x
  val,rows=score_union(u)
  if val>best[0]:best=(val,rows)
 return best

def evaluate(ev,k,deck,owned_families=(),trainee=None):
 if ev not in E or k not in STYLE:raise ValueError('invalid event/style')
 if len(deck)!=6 or len({cid for cid,lb in deck})!=6:raise ValueError('six distinct cards required')
 if any(cid not in C or lb not in range(5) for cid,lb in deck):raise ValueError('invalid ID/LB')
 if any(C[cid]['release']>E[ev]['date'] for cid,lb in deck):raise ValueError('unreleased card')
 chars=[C[cid]['char_id'] for cid,lb in deck];
 if len(set(chars))!=6 or trainee in chars:raise ValueError('duplicate/trainee character')
 f,minlb=FRIEND[ev]; friends=[(cid,lb) for cid,lb in deck if C[cid]['type'] in ('friend','group')]
 if len(friends)!=1 or friends[0][0]!=f or friends[0][1]<minlb:raise ValueError('scenario slot not supported or below benchmark LB')
 shape=tuple(t for t in TYPES for _ in range(sum(C[cid]['type']==t for cid,lb in deck)))+('friend',)
 if shape not in shapes(ev):raise ValueError('unsupported archetype (not proof deck is invalid in game)')
 bases=[{'support_id':cid,'lb':lb,'name':P[cid,lb]['name'],'type':C[cid]['type'],'base':round(card_base(ev,cid,lb,shape),4) if cid!=f else None,'status':P[cid,lb]['status']} for cid,lb in deck];base=sum(x['base'] or 0 for x in bases);bonus,rows=skills(ev,k,tuple(sorted(cid for cid,lb in deck)),tuple(sorted(set(owned_families))));naive=sum(B.get((ev,k,cid),{}).get('bonus',0) for cid,lb in deck)
 return dict(event_id=ev,style=k,deck=bases,archetype=list(shape),base=round(base,4),skill_bonus=round(bonus,4),naive_card_bonus=round(naive,4),raw_score=round(base+bonus,4),skills=rows,scenario_card=f,scenario_lb=friends[0][1],scenario_min_lb=minlb,coverage=B[ev,k,f]['coverage'],provisional=any(x['status']!='benchmark' for x in bases if x['type']!='friend'))

def search(ev,k,width=32,top=8,owned_families=(),trainee=None):
 f,_=FRIEND[ev]; result=[]
 for shape in shapes(ev):
  pools={}
  for t in set(shape)-{'friend'}:
   candidates=[cid for cid,c in C.items() if c['type']==t and c['release']<=E[ev]['date'] and c['char_id'] not in (trainee,C[f]['char_id'])];pools[t]=sorted(candidates,key=lambda cid:(card_base(ev,cid,4,shape)+B[ev,k,cid]['bonus'],cid),reverse=True)[:top]
  beam=[(0,())]
  for t in shape[:-1]:
   nxt={}
   for v,ids in beam:
    used={C[cid]['char_id'] for cid in ids}
    for cid in pools[t]:
     if C[cid]['char_id'] in used:continue
     key=tuple(sorted(ids+(cid,)));nxt[key]=v+card_base(ev,cid,4,shape)+B[ev,k,cid]['bonus']
   beam=sorted(((v,ids) for ids,v in nxt.items()),reverse=True)[:width]
  result.extend(evaluate(ev,k,[(cid,4) for cid in ids]+[(f,4)],owned_families,trainee) for _,ids in beam)
 return sorted(result,key=lambda r:r['raw_score'],reverse=True)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('request');ap.add_argument('-o','--output');a=ap.parse_args();req=json.loads(pathlib.Path(a.request).read_text(encoding='utf-8-sig'));ev=req['event_id'];k=req['style'];own=tuple(req.get('owned_skill_families',[])); trainee=req.get('trainee_char_id');r=evaluate(ev,k,[(x['id'],x['lb']) for x in req['deck']],own,trainee)
 if own or trainee is not None:ref=search(ev,k,owned_families=own,trainee=trainee)[0];label='context-specific beam reference'
 else:ref=next(x for x in load('reference_decks.json') if x['event_id']==ev and x['style']==k);label='stored beam + guide reference'
 r['reference_raw']=ref['raw_score'];r['relative_score']=round(100*r['raw_score']/ref['raw_score'],3);r['reference_kind']=label;r['reference_exceeded']=r['relative_score']>100;r['note']='static index, not win rate; >100 means reference exceeded; scenario effects not scored; lower-LB friend accepted only above policy threshold; missing skill data not proof of no value'
 text=json.dumps(r,ensure_ascii=False,indent=2);print(text) if not a.output else pathlib.Path(a.output).write_text(text,encoding='utf-8')
if __name__=='__main__':main()
