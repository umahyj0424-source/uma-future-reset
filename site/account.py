"""Account search for RSCI 0.7.0; static benchmark, no win-rate claim."""
import json, collections, datetime, random, csv, functools
import deck_engine as d
import meta_validation as meta
import skill_economy as economy

# In-memory Korea calendar overlay; original files remain unchanged.
SCHEDULE=d.load('kr_schedule.json')
DEFAULT_START=SCHEDULE['default_start']
CARD_JP={i:c['release'] for i,c in d.C.items()}
EVENT_JP={ev:e['date'] for ev,e in d.E.items()}
CARD_STATUS={}
for i,c in d.C.items():
 jp=CARD_JP[i]; override=SCHEDULE['card_overrides'].get(str(i))
 if override:c['release']=override;CARD_STATUS[i]='announced'
 elif c.get('release_ko'):c['release']=c['release_ko'];CARD_STATUS[i]='recorded'
 elif jp>=SCHEDULE['anchor_jp']:
  c['release']=(datetime.date.fromisoformat(jp)+datetime.timedelta(days=SCHEDULE['forecast_offset_days'])).isoformat();CARD_STATUS[i]='estimated'
 else:c['release']='9999-12-31';CARD_STATUS[i]='unknown'
for ev,e in d.E.items():e['date']=SCHEDULE['event_dates'][ev]
meta.activate()
economy.activate()
def valid_ids(ev,ids):return all(d.C[i]['release']<=d.E[ev]['date'] for i in ids)
REF={}
TOP=d.load('top_decks.json')
BY_CASE=collections.defaultdict(list)
COVERAGE={}
for r in TOP:
 key=(r['event_id'],r['style']);BY_CASE[key];COVERAGE[key]=meta.status(*key)['coverage']
 if valid_ids(key[0],[x['support_id'] for x in r['deck']]):
  try:BY_CASE[key].append(d.evaluate(key[0],key[1],[(x['support_id'],x['lb']) for x in r['deck']]))
  except ValueError:pass
@functools.lru_cache(maxsize=None)
def ensure_ref(ev,k):
 rows=d.search(ev,k,width=32,top=8)
 with (d.DATA/'guide_deck_comparison.csv').open(encoding='utf-8-sig',newline='') as f:
  for row in csv.DictReader(f):
   if row['event_id']!=ev or row['style']!=d.STYLE[k]:continue
   ids=tuple(map(int,row['card_ids'].split(';')))
   if valid_ids(ev,ids):
    try:rows.append(d.evaluate(ev,k,[(i,4) for i in ids]))
    except ValueError:pass
 merged={tuple(sorted(x['support_id'] for x in r['deck'])):r for r in rows+BY_CASE[ev,k]}
 ranked=sorted(merged.values(),key=lambda r:r['raw_score'],reverse=True)
 if ranked and (ev,k) in meta.GUIDE_WISDOM:
  entry=meta.GUIDE_WISDOM[ev,k]
  for seed in ranked[:8]:
   old=next((x['support_id'] for x in seed['deck'] if x['type']=='intelligence'),None)
   if old is None:continue
   for cid in entry[0]+entry[1]:
    try:
     r=d.evaluate(ev,k,[(cid if x['support_id']==old else x['support_id'],x['lb']) for x in seed['deck']]);merged[tuple(sorted(x['support_id'] for x in r['deck']))]=r
    except ValueError:pass
  ranked=sorted(merged.values(),key=lambda r:r['raw_score'],reverse=True)
 if not ranked:raise ValueError('한국 참조 덱 없음: '+ev)
 REF[ev,k]=ranked[0]['raw_score'];BY_CASE[ev,k]=ranked[:10]
 return ranked

def catalog():
 return {'cards':[{'id':i,'char_id':c['char_id'],'name':c['name_ko'] or c['name_jp'],'name_jp':c['name_jp'],'title':c.get('title_ko') or c.get('title_ja') or '', 'type':c['type'],'rarity':c['rarity'],'release':c['release'],'release_jp':CARD_JP[i],'release_status':CARD_STATUS[i],'release_ko':c.get('release_ko')} for i,c in d.C.items()], 'events':[{'id':e,'date':x['date'],'date_jp':EVENT_JP[e],'date_status':'estimated','name':x['track_name'],'distance':x['race']['distance'],'ground':x['race']['ground'],'kind':x['kind']} for e,x in d.E.items()]}

def normalize_owned(owned):
 return {int(i):int(lb) for i,lb in owned.items() if int(i) in d.C and int(lb) in range(5)}


def effective_owned(payload,date):
 """Starting inventory plus dated cumulative limit-break plans; never downgrade."""
 start=payload.get('start',DEFAULT_START)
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
 ensure_ref(ev,k)
 f,minlb=d.FRIEND[ev]; date=d.E[ev]['date']; friend=[]
 if d.C[f]['release']>date:return None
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
    if lb>=0:rows[0].append((d.card_base(ev,cid,lb,shape)+economy.proxy(ev,k,cid,lb),cid,lb,0))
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
 start=payload.get('start',DEFAULT_START);cases=payload['cases']; gains=collections.defaultdict(dict)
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
 for ev,k in list(BY_CASE):
  if d.E[ev]['date']<start or (reviewed and COVERAGE[ev,k] not in ('reviewed_partial','supplemented_partial')):continue
  rows=ensure_ref(ev,k)
  f=d.FRIEND[ev][0]; seen={tuple(sorted(x['support_id'] for x in r['deck'])):r['raw_score'] for r in rows[:40]}
  for ids,raw in guide[ev,k]:
   if valid_ids(ev,ids):
    try:seen[ids]=d.evaluate(ev,k,[(i,4) for i in ids])['raw_score']
    except ValueError:pass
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
 start=payload.get('start',DEFAULT_START);datetime.date.fromisoformat(start)
 auto=bool(payload.get('auto_friend',True)); reviewed=bool(payload.get('reviewed_only',True))
 cases=tier_library(start,reviewed)
 ids=sorted({i for rows in cases.values() for cards,v in rows for i in cards if d.C[i]['release']<=start and d.C[i]['rarity']==3})
 scenario={d.FRIEND[ev][0] for ev,k in cases}
 normal=[i for i in ids if d.C[i]['type'] not in ('friend','group')]
 rng=random.Random(8041); accounts=[]
 for probability in (.30,.50,.70):
  for _ in range(20):accounts.append({i for i in ids if rng.random()<probability})
 sums=collections.defaultdict(float); perstyle=collections.defaultdict(lambda:collections.defaultdict(float)); affected=collections.defaultdict(set); hits=collections.Counter(); unlocks=collections.Counter(); eligible=collections.Counter(); eligible_style=collections.defaultdict(collections.Counter); trials=0; possible=0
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
    eligible[i]+=1;eligible_style[i][k]+=1;gain=max(0,improvements.get(i,0)-best)
    if gain>1e-8:
     sums[i]+=gain;perstyle[i][k]+=gain;affected[i].add(ev);hits[i]+=1
 # Per-event estimated inclusion share in unique near-optimal candidates.
 main=int(payload.get('main_style',0));main=main if main in range(5) else 0
 weight=lambda k:(.7 if k==main else .1) if main else .25
 event_cases=collections.defaultdict(list)
 for ev,k in cases:event_cases[ev].append(k)
 usage=collections.defaultdict(float); used=collections.defaultdict(set); main_used=collections.defaultdict(set); style_usage=collections.defaultdict(lambda:collections.defaultdict(float))
 for (ev,k),decks in cases.items():
  if not decks:continue
  best=max(v for _,v in decks);near=[ids for ids,v in decks if v>=best-2]
  w=weight(k)/sum(weight(j) for j in event_cases[ev])
  for i in normal:
   rate=sum(i in ids for ids in near)/len(near)
   if rate:
    usage[i]+=w*rate;used[i].add(ev);style_usage[i][k]+=rate
    if k==main:main_used[i].add(ev)
 result=[]
 for i in normal:
  den=sum(weight(k)*n for k,n in eligible_style[i].items());gain=sum(weight(k)*v for k,v in perstyle[i].items())/den if den else 0;tot=sum(style_usage[i].values());dominant=max(style_usage[i],key=style_usage[i].get,default=0);share=style_usage[i].get(dominant,0)/tot if tot else 0
  result.append({'id':i,'gain':round(gain,4),'eligible':eligible[i],'hits':hits[i],'unlocks':unlocks[i],'pvp':len(affected[i]),'style':dominant,'style_share':round(share,3),'expected_uses':round(usage[i],3),'use_count':len(used[i]),'main_use_count':len(main_used[i]),'use_events':sorted(used[i],key=lambda e:d.E[e]['date']),'usage_rate':round(usage[i]/max(1,len(event_cases)),5)})
 peak=max((r['gain'] for r in result),default=0)
 for r in result:r['index']=round(60*r['usage_rate']+(40*r['gain']/peak if peak else 0),3)
 top_index=max((r['index'] for r in result),default=0)
 for r in result:
  g=r['index'];r['tier']='unranked' if g<=0 or r['eligible']<5 else 'special' if r['style_share']>=.65 and g>=top_index*.25 else '1' if g>=top_index*.7 else '1.5' if g>=top_index*.4 else '2' if g>=top_index*.15 else 'conditional'
 result.sort(key=lambda r:(r['index'],r['expected_uses'],r['gain']),reverse=True)
 sr=[{'id':i,'available':d.C[i]['release']<=start,'min_lb':max(d.FRIEND[ev][1] for ev,k in cases if d.FRIEND[ev][0]==i),'events':sorted({ev for ev,k in cases if d.FRIEND[ev][0]==i})} for i in sorted(scenario)]
 all_ssr=sum(c['rarity']==3 and c['release']<=start and c['type'] not in ('friend','group') for c in d.C.values())
 return {'rows':result,'scenario':sr,'start':start,'accounts':len(accounts),'cases':len(cases),'decks':sum(len(x) for x in cases.values()),'comparable':trials,'possible':possible,'all_ssr':all_ssr,'candidate_ssr':len(normal),'peak':peak,'avg_owned':round(sum(map(len,accounts))/len(accounts),1),'auto_friend':auto,'reviewed_only':reviewed,'main_style':main,'event_count':len(event_cases),'main_coverage':sum(main in ks for ks in event_cases.values()) if main else len(event_cases),'top_index':top_index}


def audit_case(p):
 ev=p['event'];k=int(p['style']);rows=ensure_ref(ev,k);best=rows[0];a=meta.status(ev,k)
 guide=[]
 with (d.DATA/'guide_deck_comparison.csv').open(encoding='utf-8-sig',newline='') as f:
  for row in csv.DictReader(f):
   if row['event_id']!=ev or row['style']!=d.STYLE[k]:continue
   try:
    v=d.evaluate(ev,k,[(int(i),4) for i in row['card_ids'].split(';')]);guide.append(v)
   except ValueError:pass
 old=next((r for r in TOP if r['event_id']==ev and r['style']==k),None)
 a.update(best=best,old_wis=next((x['name'] for x in old['deck'] if x['type']=='intelligence'),None) if old else None,guide_count=len(guide),guide_best=round(100*max((x['raw_score'] for x in guide),default=0)/best['raw_score'],2) if guide else None)
 a['wisdom_evidence']=meta.compare_wisdom(ev,k,best)
 return a

def dispatch(op,payload):
 p=json.loads(payload)
 return json.dumps({'catalog':lambda:catalog(),'case':lambda:analyze_case(p),'screen':lambda:screen(p),'reroll':lambda:reroll_tiers(p),'audit':lambda:audit_case(p)}[op](),ensure_ascii=False)
