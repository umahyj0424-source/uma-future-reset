"""Conditional effect evaluator; no network or third-party dependencies.
Outputs known components separately from unknowns, never assigns a score to an incomplete deck.
"""
import json, pathlib, collections, math, argparse
ROOT=pathlib.Path(__file__).resolve().parents[1]
STATS=['speed','stamina','power','guts','intelligence','skill_pt']
STAT_IDS=dict(zip(STATS,[3,4,5,6,7,30])); TYPES=set(STATS[:5]+['friend','group'])
TRAIN_IDS={1,2,3,4,5,6,7,8,27,28,30,31}; MULT={1,27,28}
class Missing(ValueError):pass

def need(c,k):
 if k not in c or c[k] is None:raise Missing(k)
 return c[k]
def bounded(v,lo,hi,key):
 if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not lo<=v<=hi:raise ValueError(key)
 return v
def count(c,k,hi=10**9):
 v=bounded(need(c,k),0,hi,k)
 if int(v)!=v:raise ValueError(k)
 return int(v)
def bond(c):return bounded(need(c,'bond'),0,100,'bond')
def types(c):
 d=need(c,'deck_types');
 if len(d)!=6 or any(t not in TYPES for t in d):raise ValueError('deck_types requires 6 valid types')
 return d

def evaluate_rule(r,c,level):
 t=r['type'];p=r['params']; out={'type':t,'index':r['index'],'kind':r['kind'],'status':'active','bonuses':{},'actions':[]}
 def add(i,v):
  if i==41:
   for j in range(3,8):add(j,v)
  else:
   if i is None:raise ValueError('unknown effect ID')
   k=str(i);out['bonuses'][k]=out['bonuses'].get(k,0)+v
 def action(kind,**kw):out['actions'].append({'kind':kind,**kw})
 def off():out['status']='inactive'
 def partial(reason,**kw):out.update(status='partial',reason=reason,**kw)
 if level<max(1,r['unlock_level']):off();out['reason']='locked';return out
 try:
  if r['kind']=='constant':add(t,p['amount'])
  elif t==101:
   if bond(c)>=p['bond_min']:
    for b in p['bonuses']:add(b['effect_id'],b['amount'])
   else:off()
  elif t==102:
   if bond(c)>=p['bond_min'] and need(c,'training_type')!=need(c,'card_type'):add(8,p['amount'])
   else:off()
  elif t==103:
   if len(set(types(c)))>=p['distinct_min']:add(8,p['amount'])
   else:off()
  elif t==104:add(8,min(p['cap'],count(c,'fans')//p['fans_per_step']))
  elif t==105:
   d=types(c); extra=p['friend_group_each_stat']*sum(x in ('friend','group') for x in d)
   for j,s in enumerate(STATS[:5],9):add(j,d.count(s)*p['per_type']+extra)
  elif t==106:add(p['effect_id'],min(p['max_count'],count(c,'friendship_count'))*p['per_count'])
  elif t==107:
   en=bounded(need(c,'energy'),0,120,'energy')
   if en<=30:add(1,15)
   elif en==100:add(1,5)
   else:partial('exact energy curve not verified',effect_id=1,known_range=[0,15])
  elif t==108:
   en=bounded(need(c,'max_energy'),1,120,'max_energy')
   if en<100:partial('maximum energy below reference range',effect_id=p['effect_id'])
   else:add(p['effect_id'],min(20,5+math.floor((en-100)/4)*3))
  elif t==109:add(p['effect_id'],min(p['cap'],count(c,'total_bond',600)//p['bond_per_step']))
  elif t==110:add(p['effect_id'],min(5,count(c,'participant_count',6))*p['per_count'])
  elif t==111:add(p['effect_id'],bounded(need(c,'facility_level'),1,5,'facility_level')*p['per_count'])
  elif t==112:action('zero_failure_chance',probability=p['probability_percent']/100,scope='current_facility_if_present')
  elif t==113:
   b=need(c,'any_friendship')
   if not isinstance(b,bool):raise ValueError('any_friendship must be bool')
   if b:add(p['effect_id'],p['amount'])
   else:off()
  elif t==114:
   en=bounded(need(c,'energy'),0,120,'energy'); a=p['raw_parameters']
   if en==0:add(p['effect_id'],a[0])
   elif en>=100:add(p['effect_id'],a[1])
   else:partial('intermediate energy curve not verified',effect_id=p['effect_id'],known_range=[a[0],a[1]])
  elif t==115:action('initial_bond_all',amount=p['amount'],effect_id=p['effect_id'])
  elif t==116:
   counts=need(c,'learned_skill_counts');key=p['skill_category'];n=count(counts,key);add(p['effect_id'],min(p['max_count'],n)*p['per_count'])
  elif t==117:add(p['effect_id'],min(p['cap'],count(c,'total_facility_levels',25)))
  elif t==118:
   if bond(c)>=p['bond_min']:action('dual_placement',extra_locations=p['extra_locations']);partial('placement probability not verified')
   else:off()
  elif t==119:
   if bond(c)>=p['bond_min']:action('deck_appearance',raw_parameter=p['raw_appearance_parameter'],raw_mode=p['raw_mode']);partial('appearance probability mapping not verified')
   else:off()
  elif t==120:
   if bond(c)>=p['bond_min']:
    d=types(c)
    for s,j in STAT_IDS.items():add(j,min(p['cap_per_effect'],p['per_card']*(sum(x in ('friend','group') for x in d) if s=='skill_pt' else d.count(s))))
   else:off()
  elif t==121:action('global_training_bond',global_amount=p['global_bond'],same_facility_amount=p['same_facility_bond'])
  elif t==122:action('next_turn_specialty',effect_id=p['effect_id'],amount=p['amount'],duration_turns=1,scope='other_participants')
  else:out.update(status='unsupported',reason='no verified numeric formula')
 except Missing as e:out.update(status='missing_context',reason=str(e))
 return out

def load_cards():return {c['support_id']:c for c in json.loads((ROOT/'data/cards_normalized.json').read_text(encoding='utf-8'))}

def evaluate_card(card,lb,context,allow_candidate=False):
 if lb not in range(5):raise ValueError('limit_break must be 0..4')
 level={1:20,2:25,3:30}[card['rarity']]+5*lb;c={**context,'card_type':card['type']}
 if 'deck_types' in c and card['type'] not in types(c):raise ValueError('card type absent from deck')
 base={};issues=[];provisional=[]
 for k,r in card['base_by_lb'][str(lb)].items():
  v=r['value']
  if v is None:
   issues.append({'kind':'base_conflict','effect_id':k});
   if allow_candidate:v=r['gametora_candidate'];provisional.append(k)
  elif r['status']=='candidate_unverified':provisional.append(k)
  if v is not None:base[k]=v
 rr=[evaluate_rule(r,c,level) for r in card['unique_rules']];u=collections.defaultdict(float)
 for r in rr:
  for k,v in r['bonuses'].items():u[k]+=v
  if r['status'] not in ('active','inactive'):issues.append({'kind':r['status'],'rule_type':r['type'],'reason':r.get('reason')})
 # Keep multiplicative layers separate; display effective percentages only as derived values.
 eff={k:base.get(k,0)+u.get(k,0) for k in base.keys()|u.keys()}
 for k in map(str,MULT):
  if k in eff:
   a,b=base.get(k,0)/100,u.get(k,0)/100
   eff[k]=round(100*((1+a)*(1+b)-1 if k=='1' else 1-(1-a)*(1-b)),10)
 return {'support_id':card['support_id'],'name':card['name_ko'] or card['name_jp'],'level':level,'base':base,'unique':dict(u),'effective_known':eff,'rules':rr,'actions':[a for r in rr for a in r['actions']],'issues':issues,'provisional_effect_ids':provisional,'complete_numeric':not issues,'notes':['effective_known is partial if issues exist; not a game-verified training result','placement, hints and event effects are not simulated']}

def deck_evaluate(cards,request):
 deck=request['deck']; ids=[x['id'] for x in deck]
 if len(deck)!=6 or len(set(ids))!=6:raise ValueError('six distinct support IDs required')
 selected=[cards[i] for i in ids]; chars=[x['char_id'] for x in selected if x['type']!='group']
 if len(chars)!=len(set(chars)):raise ValueError('duplicate character')
 if request.get('trainee_char_id') in chars:raise ValueError('trainee character conflict')
 ctx=dict(request.get('context',{})); ctx['deck_types']=[c['type'] for c in selected]
 part=request.get('participants',[]);friend=request.get('friendships',[])
 if len(set(part))!=len(part) or not set(part)<=set(ids) or not set(friend)<=set(part) or len(set(friend))!=len(friend):raise ValueError('invalid participants/friendships')
 ctx.update(participant_count=len(part),any_friendship=bool(friend))
 if all('bond' in x for x in deck):ctx['total_bond']=sum(bounded(x['bond'],0,100,'bond') for x in deck)
 for i in friend:
  x=deck[ids.index(i)]; t=cards[i]['type'];
  if t=='friend' or (t!='group' and (ctx.get('training_type')!=t or x.get('bond',-1)<80)):raise ValueError('invalid friendship for card '+str(i))
 results=[evaluate_card(c,x['lb'],{**ctx,**{k:x[k] for k in ('bond','friendship_count') if k in x}},request.get('allow_candidate',False)) for c,x in zip(selected,deck)]
 initial_bond={str(i):results[j]['effective_known'].get('14',0) for j,i in enumerate(ids)}; init_stats={s:sum(r['effective_known'].get(str(j),0) for r in results) for j,s in enumerate(STATS[:5],9)}; init_sp=sum(r['effective_known'].get('32',0) for r in results)
 actions=[]
 for r in results:
  i=r['support_id']
  for a in r['actions']:
   k=a['kind']; b={**a,'source_id':i}
   if k=='initial_bond_all':
    initial_bond={j:min(100,v+a['amount']) for j,v in initial_bond.items()}
   elif k=='next_turn_specialty':
    if i not in part:continue
    b['target_ids']=[j for j in part if j!=i]
   elif k=='global_training_bond':b['target_amounts']={str(j):a['same_facility_amount'] if i in part else a['global_amount'] for j in part}
   elif k=='zero_failure_chance' and i not in part:continue
   actions.append(b)
 active=[r for r in results if r['support_id'] in part]; summed={str(k):sum(r['effective_known'].get(str(k),0) for r in active) for k in TRAIN_IDS-MULT}
 friendship_factor=math.prod(1+r['effective_known'].get('1',0)/100 for r in active if r['support_id'] in friend)
 cost_factor=math.prod(1-r['effective_known'].get('28',0)/100 for r in active);fail_factor=math.prod(1-r['effective_known'].get('27',0)/100 for r in active)
 zero_chances=[a['probability'] for a in actions if a['kind']=='zero_failure_chance'];out={'cards':results,'initial_stats_known':init_stats,'initial_sp_known':init_sp,'initial_bond_known':initial_bond,'training_known':{'additive':summed,'friendship_factor':friendship_factor,'energy_cost_factor':cost_factor,'failure_factor':fail_factor,'zero_failure_chances':zero_chances},'state_actions':actions,'complete_numeric':all(r['complete_numeric'] for r in results),'provisional':any(r['provisional_effect_ids'] for r in results),'limitations':['not a complete scenario simulation','group member identity conflicts not yet checked','state actions must be applied by the caller only after actual training; no cross-turn simulation','specialty probability and event expected value not calculated']}
 # Optional generic training preview; base values explicitly provided by caller, not scenario defaults.
 if 'training_base' in request:
  b=request['training_base']; growth=request.get('growth_percent',{});mood=bounded(need(ctx,'mood'),-2,2,'mood');people=bounded(request.get('training_people_count',len(part)),len(part),10,'training_people_count')
  if not set(b)<=set(STATS) or any(not isinstance(v,(int,float)) or v<0 or not math.isfinite(v) for v in b.values()):raise ValueError('invalid training_base')
  if not set(growth)<=set(STATS[:5]) or any(not isinstance(v,(int,float)) or not math.isfinite(v) or v<0 for v in growth.values()):raise ValueError('invalid growth_percent')
  def calculate(s,v):
   if not v:return 0
   return math.floor((v+summed.get(str(STAT_IDS[s]),0))*(1+growth.get(s,0)/100)*(1+0.1*mood*(1+summed['2']/100))*(1+summed['8']/100)*friendship_factor*(1+0.05*people)+1e-9)
  out['generic_training_preview']={s:calculate(s,v) for s,v in b.items()} if out['complete_numeric'] else None
  out['preview_note']='Generic base formula, caller-supplied base; no scenario modifiers/caps/rounding validation; no final deck score.'
 return out

def main():
 ap=argparse.ArgumentParser();ap.add_argument('request');ap.add_argument('-o','--output');a=ap.parse_args();req=json.loads(pathlib.Path(a.request).read_text(encoding='utf-8-sig'));cards=load_cards();res=deck_evaluate(cards,req) if 'deck' in req else evaluate_card(cards[req['id']],req['lb'],req.get('context',{}),req.get('allow_candidate',False));text=json.dumps(res,ensure_ascii=False,indent=2);print(text) if not a.output else pathlib.Path(a.output).write_text(text,encoding='utf-8')
if __name__=='__main__':main()
