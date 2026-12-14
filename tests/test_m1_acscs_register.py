"""Manufactured support integral, strict rejects, and v0 compatibility."""
import unittest,random,json
from dataclasses import replace
from m1_acscs_register import Strip,Window,FineReceipt,synchronize


def fixture(low=200):
    # Integral of rate 2*x + 4*t over x=[0,4), t=[0,6): 384 ng.
    w=Window('f','a','b','sand',7,0,4,0,6,low,(Strip('p',0,1),Strip('q',1,4)))
    rs=[]
    for s in w.strips:
        for a,b in [(0,1),(1,3),(3,6)]:
            m=(s.hi**2-s.lo**2)*(b-a)+2*(b*b-a*a)*(s.hi-s.lo)
            rs.append(FineReceipt(f'{s.owner}{a}',w.id,s.owner,w.quantity,w.epoch,s.lo,s.hi,a,b,m))
    return w,rs

class RegisterTests(unittest.TestCase):
    def test_integral_and_signs(self):
        rows=[]
        for low in (200,384,500):
            w,rs=fixture(low);s,r=synchronize({'a':1000,'b':0},[w],rs)
            self.assertEqual(s,{'a':616,'b':384});self.assertEqual(r[0]['reference'],384)
            self.assertEqual(r[0]['applied'],384-low);self.assertEqual(r[0]['unresolved_ng'],0)
            rows.append(dict(low=low,reference=384,applied=r[0]['applied'],final=s,residual=sum(s.values())-1000))
        print('manufactured='+json.dumps(rows,sort_keys=True))
    def test_limiter(self):
        w,rs=fixture(200);s,r=synchronize({'a':300,'b':0},[w],rs,upper={'a':300,'b':250})
        self.assertEqual(s,{'a':50,'b':250});self.assertEqual(r[0]['unresolved_ng'],134)
    def test_permutation(self):
        w,rs=fixture();s={'a':1000,'b':0};want=synchronize(s,[w],rs)
        self.assertEqual(want,synchronize(s,[replace(w,strips=w.strips[::-1])],rs[::-1]))
    def test_reject_receipts(self):
        w,rs=fixture();s={'a':1000,'b':0}
        bad=[rs[:-1],rs+[rs[0]],rs+[replace(rs[0],id='extra')]]
        for changes in ({'face':'other'},{'owner':'other'},{'quantity':'water'},{'epoch':8},{'lo':-1},{'hi':2},{'start':-1},{'end':7},{'mass':-1},{'mass':True}):
            bad.append([replace(rs[0],**changes)]+rs[1:])
        bad.extend([[replace(rs[1],start=2)]+rs[:1]+rs[2:],[replace(rs[1],start=0)]+rs[:1]+rs[2:]])
        for r in bad:
            with self.assertRaises(ValueError):synchronize(s,[w],r)
        self.assertEqual(len(bad),15)
    def test_reject_windows(self):
        w,rs=fixture();s={'a':1000,'b':0}
        for ws in ([],[w,w],[replace(w,strips=())],[replace(w,strips=(Strip('p',0,2),Strip('q',1,4)))],[replace(w,strips=(Strip('p',0,1),Strip('q',2,4)))],[replace(w,strips=(Strip('p',0,1),Strip('p',1,4)))],[replace(w,end=0)],[w,replace(w,id='g',epoch=8)]):
            with self.assertRaises(ValueError):synchronize(s,ws,rs)
    def test_batch(self):
        w,rs=fixture(200);v=replace(w,id='g',right='c');ts=[replace(r,id='g'+r.id,face='g') for r in rs]
        s={'a':500,'b':0,'c':0};x,r=synchronize(s,[w,v],rs+ts)
        self.assertEqual(x,{'a':0,'b':250,'c':250});self.assertEqual([y['unresolved_ng'] for y in r],[134,134])
        self.assertEqual((x,r),synchronize(s,[v,w],ts+rs))
        with self.assertRaises(ValueError):synchronize(s,[w,v],rs+[replace(t,id=r.id) for t,r in zip(ts,rs)])
    def test_random_tilings(self):
        rng=random.Random(1214);count=0
        for i in range(500):
            xs=sorted({0,20}|set(rng.sample(range(1,20),rng.randrange(1,10))))
            strips=tuple(Strip(str(j),a,b) for j,(a,b) in enumerate(zip(xs,xs[1:])))
            w=Window('f','a','b','sand',i,0,20,0,20,rng.randrange(800),strips);rs=[]
            for st in strips:
                ts=sorted({0,20}|set(rng.sample(range(1,20),rng.randrange(1,10))))
                for a,b in zip(ts,ts[1:]):
                    rs.append(FineReceipt(str(len(rs)),w.id,st.owner,w.quantity,w.epoch,st.lo,st.hi,a,b,2*(st.hi-st.lo)*(b-a)))
            count+=len(rs);rng.shuffle(rs)
            s,r=synchronize({'a':1000,'b':0},[w],rs)
            self.assertEqual(s,{'a':200,'b':800});self.assertEqual(r[0]['reference_ng'],800)
            self.assertEqual(len(r[0]['fine_ids']),len(rs))
        print('random='+json.dumps(dict(tilings=500,receipts=count),sort_keys=True))

if __name__=='__main__':unittest.main()
