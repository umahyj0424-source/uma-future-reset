"""Static skill-economy proxy; not an actual育成 simulation."""
import functools,itertools,collections,math
import deck_engine as d
import meta_validation as m
WEIGHTS={'FT':.35,'NT':.15,'SP':.35,'FR':.15}
DISCOUNT=(0,.10,.20,.30,.35,.40)
WHITE_COST=150
GOLD_COST=300
BUDGET_BASE=450
BUDGET_PER_SP=45
@functools.lru_cache(None)
def card_base(ev,cid,lb,shape):
 p=d.dynamic(cid,lb,shape);w=d.statweights(ev)
 raw={'FT':sum(p['friendship_gain'][s]*w[s] for s in d.TYPES),'NT':sum(sum(v[s]*w[s] for s in d.TYPES) for v in p['normal_gain_by_type'].values())/5,'SP':p['raw_metrics']['SP'],'FR':p['raw_metrics']['FR']}
 return 100*sum(WEIGHTS[k]*raw[k]/d.A[k] for k in WEIGHTS)
def hint_discount(level):return DISCOUNT[max(0,min(5,int(level)))]
@functools.lru_cache(None)
def hint_data(cid,lb):
 p=d.P[cid,lb]
 return min(5,1+int(p.get('hint_level') or 0)),min(.90,.55+.0025*max(0,float(p.get('hint_rate_bonus') or 0)))
def quality(x):return (x[0],x[6]*x[7],-x[5],-x[3])
@functools.lru_cache(None)
def option_rows(ev,k,cid,lb):
 ms=d.B.get((ev,k,cid),{}).get('matches',[])
 gold={x['skill_id'] for x in ms if x['path']=='event' and x['rarity_factor']==1}
 choices=[set()]+[{i} for i in sorted(gold)]+[g&gold for g in d.BUNDLES.get(cid,[]) if len(g&gold)>1]
 level,availability=hint_data(cid,lb);out=[]
 for ch in choices:
  row={}
  for x in ms:
   sid=x['skill_id']
   if sid in gold and sid not in ch:continue
   hint=x['path']=='hint';rarity=x['rarity_factor']
   reliability=availability if hint else float(x['route_factor'])
   cost=math.ceil((GOLD_COST if rarity==1 else WHITE_COST)*(1-hint_discount(level) if hint else 1))
   val=d.points(x)/max(.0001,x['route_factor'])*reliability
   item=(val,x['grade']=='core',sid,cid,x['name'],cost,reliability,rarity,level if hint else 0)
   f=x['family_id']
   if f not in row or quality(item)>quality(row[f]):row[f]=item
  if row not in out:out.append(row)
 return tuple(r for r in out if not any(len(q)>len(r) and all(q.get(f)==x for f,x in r.items()) for q in out)) or ({},)
def score(ev,k,u,owned):
 gross,rows=d.score_union({f:x[:5] for f,x in u.items()})
 roles=[];overlap=collections.defaultdict(float)
 for name,fs,p in m.assessed(ev,k):
  v,f=max([(1.,f) for f in fs if f in owned]+[(u[f][6]*u[f][7],f) for f in fs if f in u],default=(0.,None))
  if f in u and f not in owned:overlap[f]+=v*p
  roles.append(dict(name=name,coverage=round(v,4),penalty=round((1-v)*p,4)))
 removed=0
 for r in rows:
  f=r['family_id'];x=u[f];cut=min(r['points'],overlap.get(f,0));removed+=cut
  r.update(gross_points=r['points'],points=round(r['points']-cut,4),role_overlap=round(cut,4),cost=x[5],hint_level=x[8],availability_proxy=round(x[6],4))
 counted={r['family_id'] for r in rows}
 for f,x in u.items():
  if f not in counted:rows.append(dict(skill_id=x[2],family_id=f,support_id=x[3],name=x[4],core=x[1],raw_points=x[0],gross_points=0,points=0,role_overlap=0,cost=x[5],hint_level=x[8],availability_proxy=round(x[6],4)))
 penalty=round(sum(r['penalty'] for r in roles),4);bonus=round(sum(r['points'] for r in rows),4)
 return bonus-penalty,bonus,rows,roles,round(gross,4),round(removed,4)
@functools.lru_cache(maxsize=30000)
def budget_for(ev,deck,shape):
 sp=sum(d.dynamic(i,lb,shape)['raw_metrics']['SP'] for i,lb in deck if d.C[i]['type'] in d.TYPES)
 initial=sum(d.P[i,lb].get('initial_sp') or 0 for i,lb in deck)
 return max(0,round(BUDGET_BASE+BUDGET_PER_SP*sp+initial)),round(sp,4)
def buy(ev,k,u,owned,budget):
 # Greedy proxy, ranking by value per estimated Pt, then actual net improvement.
 chosen={};left=budget;roles=m.assessed(ev,k)
 def priority(it):
  f,x=it;credit=sum(x[6]*x[7]*p for _,fs,p in roles if f in fs and not set(fs)&set(owned))
  return (max(x[0],credit)/x[5],max(x[0],credit),-f)
 current=score(ev,k,chosen,owned)
 for f,x in sorted(u.items(),key=priority,reverse=True):
  if x[5]>left:continue
  trial={**chosen,f:x};candidate=score(ev,k,trial,owned)
  if candidate[0]<=current[0]+1e-8:continue
  chosen=trial;current=candidate;left-=x[5]
 return current,budget-left,len(u)
@functools.lru_cache(maxsize=30000)
def combined(ev,k,deck,budget,owned):
 excluded=set(owned);best=None;seen=set()
 for opts in itertools.product(*(option_rows(ev,k,i,lb) for i,lb in deck)):
  u={}
  for opt in opts:
   for f,x in opt.items():
    if f not in excluded and (f not in u or quality(x)>quality(u[f])):u[f]=x
  key=tuple(sorted(u.items()))
  if key in seen:continue
  seen.add(key)
  result,spent,count=buy(ev,k,u,owned,budget)
  rank=(result[0],-spent)
  if best is None or rank>best[0]:best=(rank,result,spent,count)
 return best[1:]
def evaluate(ev,k,deck,owned_families=(),trainee=None):
 # Reuse original legality and base assembly, replace its skill score.
 r=m.ORIGINAL(ev,k,deck,owned_families,trainee)
 deck=tuple(sorted(deck));shape=tuple(r['archetype']);budget,sp=budget_for(ev,deck,shape)
 (net,bonus,skills,roles,gross,overlap),spent,count=combined(ev,k,deck,budget,tuple(sorted(set(owned_families))))
 penalty=round(sum(x['penalty'] for x in roles),4)
 r.update(skill_bonus=bonus,skills=skills,roles=roles,role_penalty=penalty,raw_score=round(r['base']+bonus-penalty,4),model_version='0.8.4',economy={'budget':budget,'spent':spent,'sp_index':sp,'gross_skill_bonus':gross,'role_overlap_removed':overlap,'available_families':count,'purchased_families':len(skills),'estimated_costs':True})
 for x in r['deck']:
  i,lb=x['support_id'],x['lb'];p=d.P[i,lb]
  x.update(sp_index=round(d.dynamic(i,lb,shape)['raw_metrics']['SP'],4) if x['type'] in d.TYPES else None,hint_level=p.get('hint_level'),hint_rate=p.get('hint_rate_bonus'))
 return r
@functools.lru_cache(None)
def proxy(ev,k,cid,lb):
 return max((score(ev,k,o,())[0] for o in option_rows(ev,k,cid,lb)),default=0)+sum(p for _,_,p in m.assessed(ev,k))
def activate():
 d.card_base=card_base
 d.skills=lambda ev,k,ids,owned_families=():(0,[])
 d.evaluate=evaluate
 for (ev,k,cid),r in d.B.items():r['bonus']=proxy(ev,k,cid,4)
