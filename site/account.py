"""Account search for RSCI 0.7.0; static benchmark, no win-rate claim."""
import json, collections
import deck_engine as d

REF={(r['event_id'],r['style']):r['raw_score'] for r in d.load('reference_decks.json')}
TOP=d.load('top_decks.json')
BY_CASE=collections.defaultdict(list)
for r in TOP: BY_CASE[r['event_id'],r['style']].append(r)

def catalog():
 return {'cards':[{'id':i,'char_id':c['char_id'],'name':c['name_ko'] or c['name_jp'],'title':c.get('title_ko') or c.get('title_ja') or '', 'type':c['type'],'rarity':c['rarity'],'release':c['release'],'release_ko':c.get('release_ko')} for i,c in d.C.items()], 'events':[{'id':e,'date':x['date'],'name':x['track_name'],'distance':x['race']['distance'],'ground':x['race']['ground'],'kind':x['kind']} for e,x in d.E.items()]}

def normalize_owned(owned):
 return {int(i):int(lb) for i,lb in owned.items() if int(i) in d.C and int(lb) in range(5)}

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
 ev=payload['event']; k=int(payload['style']); owned=normalize_owned(payload['owned']); start=payload.get('start','2025-08-24');owned={i:lb for i,lb in owned.items() if d.C[i]['release']<=start}
 best=solve(ev,k,owned,True); no=solve(ev,k,owned,False)
 if no and (not best or no['raw_score']>best['raw_score']):best=no
 return {'event':ev,'style':k,'best':best,'no_rental':no}

def screen(payload):
 """Only stored full-LB reference candidates. Screening, not an exhaustive marginal search."""
 owned=normalize_owned(payload['owned']); start=payload.get('start','2025-08-24');owned={i:lb for i,lb in owned.items() if d.C[i]['release']<=start};cases=payload['cases']; gains=collections.defaultdict(dict)
 for case in cases:
  ev,k=case['event'],int(case['style']); baseline=(case.get('best') or {}).get('relative_score',0)
  for row in BY_CASE[ev,k]:
   missing=[x['support_id'] for x in row['deck'] if owned.get(x['support_id'],-1)<x['lb']]
   if len(missing)>2:continue
   relative=100*row['raw_score']/REF[ev,k];gain=max(0,relative-baseline)
   if gain<=0:continue
   for i in missing:
    if d.C[i]['release']<=start:gains[i][ev,k]=max(gain,gains[i].get((ev,k),0))
 return sorted([{'id':i,'gain':round(sum(v.values())/max(1,len(cases)),3),'cases':len(v)} for i,v in gains.items()],key=lambda x:(x['gain'],x['cases']),reverse=True)

def dispatch(op,payload):
 p=json.loads(payload)
 return json.dumps({'catalog':lambda:catalog(),'case':lambda:analyze_case(p),'screen':lambda:screen(p)}[op](),ensure_ascii=False)
