"""RSCI 0.8.3 skill availability/role audit. Static proxy, not a race simulator."""
import collections, functools, itertools
import deck_engine as d

# Explicit equality gates extracted from existing skill master conditions:
# only reject when all alternative branches require the same class.
GATES={}
for attr, groups in {
 'style':{1:[200531,200532,200541,200542,201242,201252,201262,201271,201272,202392,202821,202822,203262,203272,203402,203482],2:[201312,201322,201342,201901,201902,202372,202481,202482,202761,202771,202772,203421,203422,203441,203442,203491,203492,203711,203712,204001,204002,204012],3:[200591,200592,200601,200602,201382,201392,202151,202152,202421,202422,202622,202641,203322,203452,203591,203592,203812,203831,203832,203911,203912,204022],4:[200641,200642,201452,201453,201462,202021,202492,202881,202882,202901,202902,202922,202972,203522,203582,203761,203762,203892,203902]},
 'distance':{1:[200962,200972,202041,202042,203452,203482,203491,203492,203881,203882,203892,203911,203912],2:[200681,200682,201032,201042,201051,201052,201071,201072,201082,202671,202672,203352,203541,203542],3:[201102,201112,202692,203141,203402,203441,203442,203522,203812,203831,203832,203861,203862,204031],4:[200751,200752,201172,201182,202011,202012,202421,202422,202481,202482,202562,202682,202771,202772,202821,202822,202972,203262,203731,204022],(1,2):[202401,202402,203041,203042],(3,4):[202661,202662,203252,203512,203661],(2,3):[202741,202742,203791,203792]},
 'ground':{2:[201672,202951,202952,202841,202842,203091,203093,203103,203982,204191]}
}.items():
 for vals,ids in groups.items():
  for sid in ids:GATES.setdefault(sid,{})[attr]=vals if isinstance(vals,tuple) else (vals,)

def distance(ev):
 n=d.E[ev]['race']['distance'];return 1 if n<=1400 else 2 if n<=1800 else 3 if n<=2400 else 4

def legal(ev,k,sid):
 race=d.E[ev]['race'];course=d.E[ev]['course'];facts={'style':k,'distance':distance(ev),'ground':race['ground']}
 if any(facts[a] not in vals for a,vals in GATES.get(sid,{}).items()):return False
 if sid in (201342,203322,203902,202172) and not any(x['slope']<0 for x in course.get('slopes',[])):return False
 return True

# Source-specific role hypotheses, penalty in raw deck units, not measured win rates.
# A family can be covered by different cards; inherited/character skills not assumed.
# Values are intentionally soft, not forced-card requirements.
def roles(ev,k):
 out=[]
 def add(name,ids,p):out.append((name,tuple(ids),p))
 if k==1:
  add('초반 가속: 선수 필승 계열',[200531],14)
  add('초반 가속: 터다지기 계열',[201601],8)
  add('선두 경쟁: 톱 러너/탈출술 계열',[201271,200541],16 if ev in ('CM-40','CM-41','CM-42') else 8)
  if ev=='CM-43':add('장거리 종반 가속: 만리일공',[202821],12)
  if ev in ('CM-42','LoH-14'):add('마일 가속: 하이 볼티지',[202671],8)
  # LoH concentration is valuable for top-ranking, not mandatory for platinum 4.
  if ev in ('LoH-13','LoH-14'):add('출발 안정성: 컨센트레이션',[200431],6)
 else:
  # One alternative group per confirmed core acceleration role; no assumption for missing cases.
  R={('CM-40',2):[203441,201342],('CM-40',3):[203831,203322],('CM-40',4):[203902],
     ('CM-41',2):[201901,203491],('CM-41',3):[200601,202401],('CM-41',4):[202401,203892],
     ('CM-42',2):[202671,201901],('CM-42',3):[202401,202671,203322],('CM-42',4):[202401,202671],
     ('CM-43',2):[202481,203711],('CM-43',3):[202421],('CM-43',4):[200641],
     ('LoH-14',2):[204162,203711],('LoH-14',3):[202671],('LoH-14',4):[200641,202671],
     ('CM-44',2):[203711],('CM-44',3):[203831],('CM-44',4):[200641],
     ('CM-45',2):[203441],('CM-45',3):[203831]}
  if (ev,k) in R:add('공략 기반 종반 가속 후보',R[ev,k],10)
  if k==3 and ev not in ('CM-44','CM-45'):
   add('선입 중반 속도: 신속 과감',[200591],8)
   add('선입 종반 속도: 독립독보',[203591],8)
  if k==4 and ev not in ('CM-43','CM-44','CM-45'):
   add('추입 직선 속도: 월영일섬',[201453],8)
   add('추입 종반 속도: 즉단즉결',[203761],8)
 return out

# Recover source routes from the existing v0.5.1 match table. Explicit supplements
# are exact card_skill_links.json ID joins (event vs hint); never invent routes.
ROUTES=collections.defaultdict(dict);META={}
for row in d.B.values():
 for m in row['matches']:
  sid=m['skill_id'];META[sid]=m
  old=ROUTES[sid].get(row['support_id'])
  if old is None or m['route_factor']>old['route_factor']:ROUTES[sid][row['support_id']]=m
def supplement(sid,family,name,rarity,category,event=(),hint=()):
 META.setdefault(sid,dict(skill_id=sid,family_id=family,name=name,rarity_factor=1 if rarity==2 else .5,category=category))
 for path,ids in [('hint',hint),('event',event)]:
  for cid in ids:
   if cid not in d.C:continue
   m={**META[sid],'path':path,'route_factor':1 if path=='event' else .7}
   if cid not in ROUTES[sid] or m['route_factor']>=ROUTES[sid][cid]['route_factor']:ROUTES[sid][cid]=m

supplement(200531,200531,'선수 필승',2,'acceleration',[30026,30066,30115,30210,30277])
supplement(200532,200531,'앞장서기',1,'acceleration',[],[30210,30026,30307,10051,30112,30107,10004,30181,30060,10145,20062])
supplement(201601,201601,'터다지기',1,'acceleration',[],[30307,10145,30322])
supplement(201271,201271,'톱 러너',2,'speed',[30107,30181,30227,30298])
supplement(201272,201271,'선두 프라이드',1,'speed',[30298],[30298,30026])
supplement(200541,200541,'탈출술',2,'speed',[30008,30071,30166,30252])
supplement(200542,200541,'빠른 걸음',1,'speed',[],[30298])
# The old table did not pair white 急ぎ足 with gold 脱出術. Correct family.
for cid,m in ROUTES[200542].items():m['family_id']=200541
META[200542]['family_id']=200541
supplement(201242,201242,'도주 직선○',1,'speed',[20009,30027,30116,30227],[20100,30298,20009])
supplement(201252,201252,'도주 코너○',1,'speed',[20063,30115],[30298])
supplement(201262,201262,'위험 회피',1,'other',[20062,30008,30040,30149,30296],[10055,10087,10148,20055,20075,30028,30148,30204,30227,30288,30298,30316])
supplement(200452,200452,'포지션 센스',1,'other',[30017,30067,30277],[10003,10050,10059,10097,10135,10145,20023,20028,20046,20047,20070,30003,30045,30058,30065,30111,30121,30140,30167,30179,30210,30252,30267,30277,30307])
supplement(200431,200431,'컨센트레이션',2,'other',[30021,30062,30149,30237,30298])
supplement(200432,200431,'집중력',1,'other',[10021,10032,20007,20009,30002,30017,30021,30059,30066,30085,30107,30121,30141,30277],[10002,10005,10055,10088,10100,10102,20071,30002,30024,30028,30062,30076,30107,30121,30134,30148,30149,30185,30189,30205,30235,30237,30288,30298])
supplement(202821,202821,'만리일공',2,'acceleration',[30227,30307])
supplement(202822,202821,'망설임 없음',1,'acceleration',[],[30307,10145,30227])
supplement(203262,203262,'각오를 굳히고',1,'acceleration',[30307],[30227])
supplement(202951,202951,'모래의 개척자',2,'speed',[30211])
supplement(202952,202951,'파이오니어',1,'speed',[30211,30249],[30249])
for m in ROUTES[202952].values():m['family_id']=202951
META[202952]['family_id']=202951
supplement(202841,202841,'모래의 묘수',2,'recovery_mixed',[30211])
supplement(202842,202841,'모래 털기',1,'recovery_mixed',[10110,30211,30222,30251],[10090,30182,30212])
supplement(203272,203272,'선봉대장',1,'speed',[],[30227])
# Gold event choice: fixed 月影一閃 + one of 電光石火 / 即断即決.
d.BUNDLES[30268]=[{201453,202401},{201453,203761}]
# Published Forever Young paired event options, not four simultaneously.
d.BUNDLES[30289]=[{202831,204191},{201612,204181}]

SOURCES={
 'CM-40':'https://umamusumelabo.com/beginner/mujintou-support-ranking',
 'CM-41':'https://kamigame.jp/umamusume/page/387940124215756088.html',
 'LoH-13':'https://umamusumelabo.com/ikusei/loh-nigeikusei-202511',
 'CM-42':'https://note.com/umamusume_sui/n/n8fbc14a165a4',
 'CM-43':'https://note.com/umamusume_sui/n/n4bc8b6adb8ca',
 'LoH-14':'https://umamusumelabo.com/ikusei/loh-nige-202602',
 'CM-44':'https://note.com/yasu_20/n/ne329b9e7c634',
 'CM-45':'https://umamusumelabo.com/ikusei/chanmi-nigeikusei-202604'}
# Generic skill-availability supplements do not turn an unreviewed case into a reviewed guide.
def additions(ev,k):
 a={};dist=distance(ev)
 def put(ids,grade):
  for i in ids:
   if legal(ev,k,i):a[i]=grade
 put({1:[200962,200972],2:[201032,201042],3:[201102,201112],4:[201172,201182]}[dist],'S')
 if d.E[ev]['race']['ground']==2:put([203093,203103],'S')
 if k==1:
  put([200531,200532,201601,201602],'core')
  put([201271,201272,200541,200542,201242,201252,201262,200452,203272],'S')
  put([201662,201661],'A')
  if dist==4:put([202821,202822],'core');put([203262],'S')
  if dist==2:put([202671,202672],'S')
  if ev in ('LoH-13','LoH-14'):put([200431,200432],'S')
  if ev=='LoH-13':put([202951,202952,202841,202842],'S')
 elif k==2:put([201312,201322],'S')
 elif k==3:put([201382,201392,200591,200592,203591,203592],'S')
 else:put([201452,201453,203761,203762],'S')
 return a

GRADE={'B':0,'A':1,'S':2,'core':3}
REMOVED=collections.Counter();ADDED=collections.Counter()
CASE_COVERAGE={}
def install():
 for (ev,k,cid),row in d.B.items():
  old=row['coverage'];CASE_COVERAGE[ev,k]=old
  if old=='reviewed_partial':coverage=old
  elif k==1 and ev in ('CM-42','CM-43'):coverage='supplemented_partial'
  else:coverage='baseline_partial'
  row['coverage']=coverage
  ms={}
  for m in row['matches']:
   sid=m['skill_id']
   if not legal(ev,k,sid):REMOVED[ev,k]+=1;continue
   m=dict(m)
   if sid==200542:m['family_id']=200541
   if sid==202952:m['family_id']=202951
   ms[sid]=m
  for sid,grade in additions(ev,k).items():
   src=ROUTES[sid].get(cid)
   if not src:continue
   m={**src,'grade':grade,'origin':'v083_skill_baseline'}
   if sid in ms:
    if GRADE[ms[sid]['grade']]>=GRADE[grade]:continue
   else:ADDED[ev,k]+=1
   ms[sid]=m
  row['matches']=list(ms.values())
  # Search proxy from real option combinations, not old saved individual bonus.
  # Recalculate after all rows updated below.
 d.options.cache_clear();d.skills.cache_clear()
 for (ev,k,cid),row in d.B.items():
  opts=d.options(ev,k,cid)
  row['bonus']=max((d.score_union(opt)[0]+role_credit(ev,k,opt,())[0] for opt in opts),default=0)

# Cache availability separately; otherwise role loop inside beam search is expensive.
@functools.lru_cache(None)
def assessed(ev,k):
 return tuple((name,fs,p) for name,fs,p in roles(ev,k) if any(m['family_id'] in fs and d.C[cid]['release']<=d.E[ev]['date'] for sid,links in ROUTES.items() if legal(ev,k,sid) for cid,m in links.items()))
def role_credit(ev,k,union,owned):
 rows=[];credit=0
 for name,fs,p in assessed(ev,k):
  v=max([1. for f in fs if f in owned]+[(1. if META.get(union[f][2],{}).get('rarity_factor',.5)==1 else .5)* (1. if ROUTES[union[f][2]].get(union[f][3],{}).get('path')=='event' else .7) for f in fs if f in union],default=0.)
  credit+=v*p;rows.append(dict(name=name,coverage=round(v,2),penalty=round((1-v)*p,3)))
 return credit,rows
@functools.lru_cache(maxsize=100000)
def combined(ev,k,ids,owned=()):
 best=(-float('inf'),0,[],[])
 excluded=set(owned)
 for opts in itertools.product(*(d.options(ev,k,cid) for cid in ids)):
  u={}
  for opt in opts:
   for f,x in opt.items():
    if f not in excluded and (f not in u or x[0]>u[f][0]):u[f]=x
  val,rows=d.score_union(u);_,rr=role_credit(ev,k,u,owned);net=val-sum(x['penalty'] for x in rr)
  if net>best[0]:best=(net,val,rows,rr)
 return best

def skills(ev,k,ids,owned_families=()):
 _,v,rows,_=combined(ev,k,ids,owned_families);return v,rows
ORIGINAL=d.evaluate
def evaluate(ev,k,deck,owned_families=(),trainee=None):
 r=ORIGINAL(ev,k,deck,owned_families,trainee)
 _,_,_,rr=combined(ev,k,tuple(sorted(i for i,lb in deck)),tuple(sorted(set(owned_families))))
 penalty=round(sum(x['penalty'] for x in rr),4)
 r.update(role_penalty=penalty,roles=rr,raw_score=round(r['base']+r['skill_bonus']-penalty,4),model_version='0.8.3')
 return r
def activate():
 install();d.skills=skills;d.evaluate=evaluate

def status(ev,k):
 return dict(event=ev,style=k,coverage=d.B[ev,k,d.FRIEND[ev][0]]['coverage'],original_coverage=CASE_COVERAGE[ev,k],added=ADDED[ev,k],removed=REMOVED[ev,k],roles=[x[0] for x in assessed(ev,k)],source=SOURCES[ev] if k==1 else None)

# External card-slot checks: candidate sets from textual guide recommendations.
# "scenario" evidence is weaker than event-specific and is not a correctness assertion.
GUIDE_WISDOM={
 ('CM-40',1):([30227],[],'scenario','무인도 도주 일반 추천; 해당 대회 확정 아님','https://umamusumelabo.com/beginner/mujintou-support-ranking'),
 ('CM-41',1):([30227],[],'scenario','무인도 일반 추천; 단거리 지능 0장 편성도 가능해 이 모델의 편성 제약에 유의','https://umamusumelabo.com/beginner/mujintou-support-ranking'),
 ('LoH-13',1):([30211],[30227],'event','상위권 코파노 리키, 플래4 다스카 대체','https://umamusumelabo.com/ikusei/loh-nigeikusei-202511'),
 ('CM-42',1):([30227],[],'event','한신 마일 도주 지능 추천','https://note.com/umamusume_sui/n/n8fbc14a165a4'),
 ('CM-43',1):([30261],[30227],'event','장거리 윈바 우선, 다스카 대체','https://note.com/umamusume_sui/n/n4bc8b6adb8ca'),
 ('LoH-14',1):([30149],[30227,30238],'event','상위권 컨센트레이션 필요; 자체 컨센트레이션/미채용 시 다스카 또는 이쿠노','https://umamusumelabo.com/ikusei/loh-nige-202602'),
 ('CM-44',1):([30289],[],'event','Dreams 시나리오에서 포에버 영 추천','https://note.com/umamusume_sui/n/neb28dce96e79'),
 ('CM-45',1):([30289],[],'event','더트 진화 및 훈련 성능','https://umamusumelabo.com/ikusei/chanmi-nigeikusei-202604'),
 ('CM-40',3):([30248],[30233],'event','기존 공략 선입 추천/대체','https://umamusumelabo.com/ikusei/chanmi-sasiikusei-202509'),
 ('CM-42',3):([30248],[],'event','한신 마일 선입 전용 금스킬 2종 및 달려 내려가기','https://umamusumelabo.com/ikusei/chanmimile-sasiikusei-202512'),
 ('CM-42',4):([30268],[],'event','추입 뒤랑달 우선; 육성 본체와 중복 불가','https://note.com/umamusume_sui/n/n8fbc14a165a4'),
 ('CM-43',2):([30261],[],'event','장거리 선행 지능 윈바 우선','https://note.com/umamusume_sui/n/n4bc8b6adb8ca'),
 ('CM-43',3):([30261],[30248],'event','장거리 윈바 또는 선입 데어링 택트','https://note.com/umamusume_sui/n/n4bc8b6adb8ca'),
 ('CM-43',4):([30261],[30201],'event','장거리 윈바, 미보유 시 타이신','https://note.com/umamusume_sui/n/n4bc8b6adb8ca'),
 **{('CM-44',k):([30289],[],'event','Dreams 기본 지능 포에버 영 추천','https://note.com/umamusume_sui/n/neb28dce96e79') for k in (2,3,4)}
}
def compare_wisdom(ev,k,best):
 entry=GUIDE_WISDOM.get((ev,k))
 if not entry:return None
 preferred,alternative,scope,note,source=entry
 old=next((x['support_id'] for x in best['deck'] if x['type']=='intelligence'),None)
 if old is None:return None
 swaps=[]
 for cid in preferred+alternative:
  if cid not in d.C or d.C[cid]['release']>d.E[ev]['date']:continue
  try:
   r=d.evaluate(ev,k,[(cid if x['support_id']==old else x['support_id'],x['lb']) for x in best['deck']])
   swaps.append(dict(id=cid,name=d.C[cid]['name_ko'],delta=round(r['raw_score']-best['raw_score'],3),kind='preferred' if cid in preferred else 'alternative'))
  except ValueError:pass
 return dict(scope=scope,note=note,source=source,preferred=preferred,alternative=alternative,swaps=swaps,match='preferred' if old in preferred else 'alternative' if old in alternative else 'mismatch' if swaps else 'unavailable')
