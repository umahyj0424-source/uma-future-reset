"""Account search for RSCI 0.7.0; static benchmark, no win-rate claim."""
import json, collections, datetime, random, csv, functools
import deck_engine as d

REF={(r['event_id'],r['style']):r['raw_score'] for r in d.load('reference_decks.json')}
TOP=d.load('top_decks.json')
BY_CASE=collections.defaultdict(list)
for r in TOP: BY_CASE[r['event_id'],r['style']].append(r)

def catalog():
 return {'cards':[{'id':i,'char_id':c['char_id'],'name':c['name_ko'] or c['name_jp'],'name_jp':c['name_jp'],'title':c.get('title_ko') or c.get('title_ja') or '', 'type':c['type'],'rarity':c['rarity'],'release':c['release'],'release_ko':c.get('release_ko')} for i,c in d.C.items()], 'events':[{'id':e,'date':x['date'],'name':x['track_name'],'distance':x['race']['distance'],'ground':x['race']['ground'],'kind':x['kind']} for e,x in d.E.items()]}

def normalize_owned(owned):
 return {int(i):int(lb) for i,lb in owned.items() if int(i) in d.C and int(lb) in range(5)}


def effective_owned(payload,date):
 """Starting inventory plus dated cumulative limit-break plans; never downgrade."""
 start=payload.get('start','2025-08-24')
 owned={i:lb for i,lb in normalize_owned(payload['owned']).items() if d.C[i]['release']<=start and d.C[i]['release']<=date}
 for key,steps in payload.get('plans',{}).items():
  i=int(key)
  if i not in d.C or not isinstance(steps,list):continue
  for step in steps:
   try:
    when=step['date'];lb=int(step['lb']);datetime.date.fromisoformat(when)
   except (ValueError,TypeError,KeyError):continue
   if 0<=lb<=4 and d.C[i]['release']<=when<=date:owned[i]=max(owned.get(i,-1),lb)
 return owned

def solve(ev,k,owned,rental=True,width=16,top=6):
 f,minlb=d.FRIEND[ev]; date=d.E[ev]['date']; friend=[]
 if owned.get(f,-1)>=minlb: friend.append((owned[f],0))
 if rental and owned.get(f,-1)<4: friend.append((4,1))
 if not friend:return None
 best=None; seen=set()
 for shape in d.shapes(ev):
  pools={}
  for t in set(shape[:-1]):
   rows=[[],[]]
   for cid,c in d.C.items():
    if c['type']!=t or c['release']>date or c['char_id']==d.C[f]['char_id']:continue
    lb=owned.get(cid,-1)
    if lb>=0:rows[0].append((d.card_base(ev,cid,lb,shape)+d.B.get((ev,k,cid),{}).get('bonus',0),cid,lb,0))
    if rental and lb<4:rows[1].append((d.card_base(ev,cid,4,shape)+d.B.get((ev,k,cid),{}).get('bonus',0),cid,4,1))
   pools[t]=sorted(rows[0],reverse=True)[:max(top,12)]+sorted(rows[1],reverse=True)[:top]
  for flb,fr in friend:
   beam=[(0,(),fr,frozenset([d.C[f]['char_id']]))]
   for t in shape[:-1]:
    nxt={}
    for v,ids,used,chars in beam:
     for score,cid,lb,r in pools[t]:
      char=d.C[cid]['char_id']
      if used+r>int(rental) or char in chars:continue
      key=tuple(sorted(ids+((cid,lb,r),)))
      nxt[key]=(v+score,key,used+r,chars|{char})
    beam=[]
    for u in range(int(rental)+1):beam.extend(sorted((x for x in nxt.values() if x[2]==u),key=lambda x:x[0],reverse=True)[:width])
    if not beam:break
   for _,ids,used,_ in beam:
    items=tuple(sorted(ids+((f,flb,fr),)))
    if items in seen:continue
    seen.add(items)
    r=d.evaluate(ev,k,[(i,lb) for i,lb,_ in items]);r['rental_id']=next((i for i,lb,z in items if z),None)
    if best is None or (r['raw_score'],r['rental_id'] is None)>(best['raw_score'],best['rental_id'] is None):best=r
 for row in BY_CASE[ev,k]:
  ids=[x['support_id'] for x in row['deck']]
  for rent in [None]+(ids if rental else []):
   items=tuple(sorted((i,4 if i==rent else owned.get(i,-1),int(i==rent)) for i in ids))
   if any(lb<0 for i,lb,z in items) or items in seen:continue
   seen.add(items)
   try:r=d.evaluate(ev,k,[(i,lb) for i,lb,z in items])
   except ValueError:continue
   r['rental_id']=rent
   if best is None or (r['raw_score'],rent is None)>(best['raw_score'],best['rental_id'] is None):best=r
 if best:
  best['relative_score']=round(100*best['raw_score']/REF[ev,k],3)
  best['reference_raw']=REF[ev,k]
 return best

def analyze_case(payload):
 ev=payload['event']; k=int(payload['style']); owned=effective_owned(payload,d.E[ev]['date'])
 best=solve(ev,k,owned,True); no=solve(ev,k,owned,False)
 if no and (not best or no['raw_score']>best['raw_score']):best=no
 return {'event':ev,'style':k,'best':best,'no_rental':no,'effective_owned':owned}

def screen(payload):
 """Only stored full-LB reference candidates. Screening, not an exhaustive marginal search."""
 start=payload.get('start','2025-08-24');cases=payload['cases']; gains=collections.defaultdict(dict)
 for case in cases:
  ev,k=case['event'],int(case['style']); owned=effective_owned(payload,d.E[ev]['date']); baseline=(case.get('best') or {}).get('relative_score',0)
  for row in BY_CASE[ev,k]:
   missing=[x['support_id'] for x in row['deck'] if owned.get(x['support_id'],-1)<x['lb']]
   if len(missing)>2:continue
   relative=100*row['raw_score']/REF[ev,k];gain=max(0,relative-baseline)
   if gain<=0:continue
   for i in missing:
    if d.C[i]['release']<=start:gains[i][ev,k]=max(gain,gains[i].get((ev,k),0))
 return sorted([{'id':i,'gain':round(sum(v.values())/max(1,len(cases)),3),'cases':len(v)} for i,v in gains.items()],key=lambda x:(x['gain'],x['cases']),reverse=True)



@functools.lru_cache(maxsize=3)
def tier_library(start,reviewed):
 """Full-LB saved, guide and deterministic same-type swap candidates, scored by v0.7.0."""
 guide=collections.defaultdict(list)
 with (d.DATA/'guide_deck_comparison.csv').open(encoding='utf-8-sig',newline='') as f:
  for row in csv.DictReader(f):
   key=(row['event_id'],next(k for k,v in d.STYLE.items() if v==row['style']))
   guide[key].append((tuple(sorted(map(int,row['card_ids'].split(';')))),float(row['raw_score'])))
 out={}
 for (ev,k),rows in BY_CASE.items():
  if d.E[ev]['date']<start or (reviewed and rows[0]['coverage']!='reviewed_partial'):continue
  f=d.FRIEND[ev][0]; seen={tuple(sorted(x['support_id'] for x in r['deck'])):r['raw_score'] for r in rows}
  for ids,raw in guide[ev,k]:seen[ids]=max(raw,seen.get(ids,0))
  def add(ids):
   key=tuple(sorted(ids))
   if key in seen:return
   try:seen[key]=d.evaluate(ev,k,[(i,4) for i in key])['raw_score']
   except ValueError:pass
  for shape in d.shapes(ev):
   pools={t:sorted((i for i,c in d.C.items() if c['type']==t and c['rarity']==3 and c['release']<=min(start,d.E[ev]['date']) and c['char_id']!=d.C[f]['char_id']),key=lambda i:(d.card_base(ev,i,4,shape)+d.B.get((ev,k,i),{}).get('bonus',0),i),reverse=True)[:8] for t in set(shape[:-1])}
   for offset in range(4):
    used={d.C[f]['char_id']};seed=[f]
    for n,t in enumerate(shape[:-1]):
     pool=pools[t];shift=(offset+n%2) if offset else 0;ordered=pool[shift:]+pool[:shift]
     i=next((i for i in ordered if d.C[i]['char_id'] not in used),None)
     if i is None:break
     seed.append(i);used.add(d.C[i]['char_id'])
    if len(seed)!=6:continue
    add(seed)
    for pos,i in enumerate(seed[1:],1):
     for j in pools[d.C[i]['type']][:5]:
      if j==i or d.C[j]['char_id'] in {d.C[x]['char_id'] for n,x in enumerate(seed) if n!=pos}:continue
      alt=seed.copy();alt[pos]=j;add(alt)
  out[ev,k]=[(set(ids),100*raw/REF[ev,k]) for ids,raw in seen.items()]
 return out

def reroll_tiers(payload):
 """Restricted candidate-library marginal values, NOT exhaustive account optimization.
 Synthetic rosters sampled once at the start; full-LB cards, one full-LB rental.
 Only comparisons with a feasible baseline contribute to score. Unlocks counted separately.
 """
 start=payload.get('start','2025-08-24');datetime.date.fromisoformat(start)
 auto=bool(payload.get('auto_friend',True)); reviewed=bool(payload.get('reviewed_only',True))
 cases=tier_library(start,reviewed)
 ids=sorted({i for rows in cases.values() for cards,v in rows for i in cards if d.C[i]['release']<=start and d.C[i]['rarity']==3})
 scenario={d.FRIEND[ev][0] for ev,k in cases}
 normal=[i for i in ids if d.C[i]['type'] not in ('friend','group')]
 rng=random.Random(8041); accounts=[]
 for probability in (.30,.50,.70):
  for _ in range(20):accounts.append({i for i in ids if rng.random()<probability})
 sums=collections.defaultdict(float); perstyle=collections.defaultdict(lambda:collections.defaultdict(float)); affected=collections.defaultdict(set); hits=collections.Counter(); unlocks=collections.Counter(); eligible=collections.Counter(); trials=0; possible=0
 for (ev,k),decks in cases.items():
  f,minlb=d.FRIEND[ev]; future_auto={f} if auto and d.C[f]['release']>start else set()
  for account in accounts:
   possible+=1; have=account|future_auto
   gaps=[(cards-have,v) for cards,v in decks]; feasible=[v for miss,v in gaps if len(miss)<=1]; best=max(feasible,default=None)
   improvements={}
   for missing,v in gaps:
    if len(missing)!=2:continue
    for i in missing:
     if i in normal:improvements[i]=max(v,improvements.get(i,0))
   if best is None:
    for i in improvements:unlocks[i]+=1
    continue
   trials+=1
   for i in normal:
    if i in have:continue
    eligible[i]+=1;gain=max(0,improvements.get(i,0)-best)
    if gain>1e-8:
     sums[i]+=gain;perstyle[i][k]+=gain;affected[i].add(ev);hits[i]+=1
 result=[]
 for i in normal:
  gain=sums[i]/max(1,eligible[i]);tot=sums[i];dominant=max(perstyle[i],key=perstyle[i].get,default=0);share=perstyle[i].get(dominant,0)/tot if tot else 0
  result.append({'id':i,'gain':round(gain,4),'eligible':eligible[i],'hits':hits[i],'unlocks':unlocks[i],'pvp':len(affected[i]),'style':dominant,'style_share':round(share,3)})
 peak=max((r['gain'] for r in result),default=0)
 for r in result:
  g=r['gain']
  r['tier']='unranked' if g<=0 or r['eligible']<5 else 'special' if r['style_share']>=.65 and g>=peak*.25 else '1' if g>=peak*.7 else '1.5' if g>=peak*.4 else '2' if g>=peak*.15 else 'conditional'
 result.sort(key=lambda r:(r['gain'],r['hits']),reverse=True)
 sr=[{'id':i,'available':d.C[i]['release']<=start,'min_lb':max(d.FRIEND[ev][1] for ev,k in cases if d.FRIEND[ev][0]==i),'events':sorted({ev for ev,k in cases if d.FRIEND[ev][0]==i})} for i in sorted(scenario)]
 all_ssr=sum(c['rarity']==3 and c['release']<=start and c['type'] not in ('friend','group') for c in d.C.values())
 return {'rows':result,'scenario':sr,'start':start,'accounts':len(accounts),'cases':len(cases),'decks':sum(len(x) for x in cases.values()),'comparable':trials,'possible':possible,'all_ssr':all_ssr,'candidate_ssr':len(normal),'peak':peak,'avg_owned':round(sum(map(len,accounts))/len(accounts),1),'auto_friend':auto,'reviewed_only':reviewed}

def dispatch(op,payload):
 p=json.loads(payload)
 return json.dumps({'catalog':lambda:catalog(),'case':lambda:analyze_case(p),'screen':lambda:screen(p),'reroll':lambda:reroll_tiers(p)}[op](),ensure_ascii=False)
