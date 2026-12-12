import unittest,random,copy
from src.m0 import Rejected
from src.scheduler_receipt_candidate import initial,step,replay_queries
from tools.experiment_m0r119_exchange import fixture
from tools.experiment_m0r148_scheduler import science,command,chain

class Scheduler(unittest.TestCase):
    def test_science(self):self.assertEqual(science()['windows'],300)
    def test_conflicts(self):
        reg,stocks,p,w,v,t,e=fixture(random.Random(148));s=initial(reg,w,v,t,stocks,(t+1,t+2))
        p=[dict(x,start=t,end=t+1) for x in p];c=command(s,'a',t+1,p);before=copy.deepcopy(c);n,r=step(reg,s,c);self.assertEqual(c,before)
        self.assertEqual(step(reg,n,c),(n,r));pin=n.pin
        for bad in (dict(c,end=t+2),dict(c,id='b'),dict(c,id='b',state_pin=n.pin),command(n,'b',t+2,[dict(x,version=n.version,start=t+1,end=t+2,amount=0) for x in p])):
            with self.assertRaises(Rejected):step(reg,n,bad)
        self.assertEqual(n.pin,pin)
    def test_deadline_and_owner(self):
        reg,stocks,p,w,v,t,e=fixture(random.Random(149));s=initial(reg,w,v,t,stocks,(t+1,));pin=s.pin
        with self.assertRaises(Rejected):step(reg,s,command(s,'a',t+2,[]))
        q=dict(p[0],start=t,end=t+1,source_owner='MAP')
        with self.assertRaises(Rejected):step(reg,s,command(s,'a',t+1,[q]))
        self.assertEqual(s.pin,pin)
    def test_lookup(self):
        _,s,_=chain(random.Random(150));keys=['0','2','missing','0'];self.assertEqual(replay_queries(s,keys,indexed=True),replay_queries(s,keys,indexed=False));self.assertIsNone(replay_queries(s,keys)[2])
