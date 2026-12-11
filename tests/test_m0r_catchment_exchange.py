import unittest, random
from src.catchment_exchange import exchange, rain_mass_ng
from src.m0 import Rejected, MAX

class Catchment(unittest.TestCase):
    def test_rain(self):
        self.assertEqual(rain_mass_ng(1000000,1000),10**12) # 1 mm over 1 m² -> 1 kg
        self.assertEqual(rain_mass_ng(1,0),0)
        for a,d in [(0,1),(1,-1),(True,1),(1,True),(MAX,MAX)]:
            with self.assertRaises(Rejected): rain_mass_ng(a,d)
    def test_finite_chain(self):
        s={'cloud':100,'surface':10,'river':0,'ocean':0};e=[('rain','cloud','surface',20),('runoff','surface','river',10)]
        r=exchange(s,e,0,1);self.assertEqual(r['after_ng'],{'cloud':80,'surface':20,'river':10,'ocean':0});self.assertEqual(s['surface'],10)
        with self.assertRaises(Rejected):exchange(s,e+[('early','river','ocean',1)],0,1)
    def test_branch_and_reverse(self):
        s={'a':20,'b':10,'c':5};e=[('x','a','b',12),('y','a','c',8),('z','b','a',10)]
        r=exchange(s,e,0,3);self.assertEqual(r['after_ng'],{'a':10,'b':12,'c':13});self.assertEqual(r,exchange(s,e[::-1],0,3,indexed=False))
    def test_reject(self):
        s={'a':1,'b':MAX};cases=[([('x','a','b',1)],0,1),([('x','a','b',2)],0,1),([('x','a','c',0)],0,1),([('x','a','a',0)],0,1),([('x','a','b',0)]*2,0,1),([('x','a','b',True)],0,1),([],0,0),([],1,0),([],True,2)]
        for e,a,b in cases:
            with self.assertRaises(Rejected):exchange(s,e,a,b)
        self.assertEqual(s,{'a':1,'b':MAX})
    def test_seeded(self):
        rng=random.Random(107)
        for i in range(200):
            s={str(k):rng.randrange(1000) for k in range(8)};rem=dict(s);e=[]
            for j in range(24):
                a,b=rng.sample(list(s),2);m=rng.randrange(rem[a]+1);rem[a]-=m;e.append((str(j),a,b,m))
            r=exchange(s,e,i,i+1);self.assertEqual(r,exchange(s,e[::-1],i,i+1,indexed=False));self.assertEqual(sum(r['after_ng'].values()),sum(s.values()))
    def test_zero(self):
        self.assertEqual(exchange({'a':0},[],0,1)['after_ng'],{'a':0})
