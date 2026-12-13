import random
import unittest
from src.activity_scheduler_candidate import Control, State, run
from src.m0 import Rejected


def oracle(s, end, controls):
    # Separate immutable row-based oracle, no candidate helper or active index.
    rows = [list(row) for row in zip(s.reserve, s.surface, s.rates)]
    journal = []
    for t in range(s.tick + 1, end + 1):
        receipts = []
        for c in controls:
            if c.tick != t: continue
            a = rows[c.region]
            if c.kind == 'rate':
                receipts.append(('rate', c.region, a[2], c.value)); a[2] = c.value
            else:
                take = c.value if a[1] >= c.value else a[1]
                a[1] -= take; rows[c.target][1] += take
                receipts.append(('cross', c.region, c.target, c.value, take))
        for i, (r, w, d) in enumerate(rows):
            if d > 0:
                left = max(r-d, 0); rows[i] = [left, w+r-left, d]
                receipts.append(('demand', i, d, r-left))
        journal.append((t, tuple(receipts)))
    return State(end, *(tuple(col) for col in zip(*rows))), tuple(journal)


def fixture(seed, n=16, end=12, density=.25):
    rng = random.Random(seed)
    s = State(0, tuple(rng.randrange(40) for _ in range(n)), tuple(rng.randrange(30) for _ in range(n)), tuple(rng.randrange(1, 5) if rng.random() < density else 0 for _ in range(n)))
    c = []
    for t in range(1, end+1):
        for _ in range(2):
            i = rng.randrange(n); j = (i+rng.randrange(1,n))%n
            c.append(Control(t, 'rate', i, rng.randrange(5)))
            c.append(Control(t, 'cross', i, rng.randrange(50), j))
    return s, tuple(c)


class Activity(unittest.TestCase):
    def test_oracle(self):
        for seed in range(80):
            s,c = fixture(seed, density=(seed%3)/2)
            expected = oracle(s, 12, c)
            for mode in (False,True):
                out = run(s,12,c,indexed=mode)
                self.assertEqual(out[:2], expected)
                self.assertEqual(sum(out[0].reserve)+sum(out[0].surface),sum(s.reserve)+sum(s.surface))
                self.assertTrue(all(x>=0 for x in out[0].reserve+out[0].surface))

    def test_camera_and_resume(self):
        s,c = fixture(42)
        base = run(s,12,c)
        for path in (tuple((t,0) for t in range(1,13)), tuple((t,15) for t in range(1,13)), tuple((t,t%16) for t in range(1,13))):
            a = run(s,12,c,path,indexed=True)
            self.assertEqual(a[:2], base[:2])
            for t,i,r,w,d in a[2]:
                expected = oracle(s,t,c)[0]
                self.assertEqual((r,w,d),(expected.reserve[i],expected.surface[i],expected.rates[i]))
        x = run(s,6,tuple(k for k in c if k.tick<=6),indexed=True)
        y = run(x[0],12,tuple(k for k in c if k.tick>6),indexed=True)
        self.assertEqual((y[0],x[1]+y[1]),base[:2])

    def test_zero_and_offscreen(self):
        s = State(0,(5,0),(0,3),(0,0))
        self.assertEqual(run(s,3,indexed=True)[1],((1,()),(2,()),(3,())))
        c = (Control(1,'cross',1,9,0),Control(1,'rate',0,4),Control(2,'rate',0,5))
        a = run(s,3,c,((3,1),),indexed=True)
        self.assertEqual(a[0].surface,(8,0))
        self.assertEqual(a[1][-1][1],(('demand',0,5,0),))

    def test_reject(self):
        s = State(0,(1,2),(0,0),(1,0))
        for c in (Control(0,'rate',0,1),Control(1,'cross',0,1,0),Control(1,'rate',0,-1),Control(1,'rate',True,1),Control(2,'rate',0,1)):
            with self.assertRaises(Rejected): run(s,1,(c,),indexed=True)
        with self.assertRaises(Rejected): run(s,1,views=((1,2),))
