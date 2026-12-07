import unittest
from deck_engine import *
class DeckTest(unittest.TestCase):
 def setUp(self):
  self.refs=load('reference_decks.json');self.r=next(x for x in self.refs if x['event_id']=='CM-40' and x['style']==2);self.d=[(x['support_id'],x['lb']) for x in self.r['deck']]
 def test_reference(self):
  for r in self.refs:
   x=evaluate(r['event_id'],r['style'],[(c['support_id'],c['lb']) for c in r['deck']]);self.assertAlmostEqual(x['raw_score'],r['raw_score'],places=4)
 def test_duplicate_card(self):
  with self.assertRaisesRegex(ValueError,'distinct'):evaluate('CM-40',2,self.d[:-1]+[self.d[0]])
 def test_duplicate_character(self):
  other=next(cid for cid,c in C.items() if c['char_id']==C[self.d[0][0]]['char_id'] and cid!=self.d[0][0] and c['release']<=E['CM-40']['date']);
  with self.assertRaisesRegex(ValueError,'character'):evaluate('CM-40',2,self.d[:-1]+[(other,4)])
 def test_trainee(self):
  with self.assertRaisesRegex(ValueError,'character'):evaluate('CM-40',2,self.d,trainee=C[self.d[0][0]]['char_id'])
 def test_release(self):
  with self.assertRaisesRegex(ValueError,'unreleased'):evaluate('CM-40',2,self.d[:-1]+[(30327,4)])
 def test_friend_lb(self):
  with self.assertRaisesRegex(ValueError,'scenario'):evaluate('CM-40',2,[(cid,2 if cid==30257 else lb) for cid,lb in self.d])
 def test_lower_lb(self):
  x=evaluate('CM-40',2,[(cid,0 if cid!=30257 else lb) for cid,lb in self.d]);self.assertLess(x['raw_score'],self.r['raw_score'])
 def test_skill_family(self):
  a=(25,True,101,1,'core');b=(12.5,True,102,2,'white');val,rows=score_union({1:max(a,b,key=lambda x:x[0])});self.assertEqual(val,25);self.assertEqual(len(rows),1)
 def test_owned_skill(self):
  ids=tuple(sorted(cid for cid,lb in self.d));v,_=skills('CM-40',2,ids);families=tuple(sorted({f for cid in ids for opt in options('CM-40',2,cid) for f in opt}));self.assertGreater(v,0);self.assertEqual(skills('CM-40',2,ids,families)[0],0)
 def test_gold_options(self):
  for ev,k,cid in B:
   ms={m['skill_id'] for m in B[ev,k,cid]['matches'] if m['path']=='event' and m['rarity_factor']==1}
   for opt in options(ev,k,cid):
    selected={x[2] for x in opt.values()}&ms
    self.assertTrue(len(selected)<=1 or any(selected<=g for g in BUNDLES.get(cid,[])))
 def test_deck_condition(self):
  a=dynamic(30264,4,('speed','speed','power','guts','intelligence','friend'));b=dynamic(30264,4,('speed','power','power','guts','intelligence','friend'));self.assertNotEqual(a['normal_gain_by_type'],b['normal_gain_by_type'])
 def test_unsupported_shape(self):
  ids=[cid for cid,c in C.items() if c['type']=='speed' and c['release']<=E['CM-40']['date']];seen=set();d=[]
  for cid in ids:
   if C[cid]['char_id'] not in seen:seen.add(C[cid]['char_id']);d.append((cid,4))
   if len(d)==5:break
  with self.assertRaisesRegex(ValueError,'archetype'):evaluate('CM-40',2,d+[(30257,4)])
if __name__=='__main__':unittest.main(verbosity=2)
