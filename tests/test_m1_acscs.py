"""Analytic passive transport and deterministic ledger tests (not coastal M1)."""
import unittest, random, math, json
from fractions import Fraction
from m1_acscs import Face,correct

def minmod(a,b):
    return (1 if a>0 else -1)*min(abs(a),abs(b)) if a*b>0 else 0

def exact(n,kind,t):
    scale=10**9/n
    if kind=="smooth":
        return [scale*(1+0.5*n*(math.cos(2*math.pi*(i/n-t))-math.cos(2*math.pi*((i+1)/n-t)))/(2*math.pi)) for i in range(n)]
    return [scale*(1 if 0.25<=((i+0.5)/n-t)%1<0.5 else 0) for i in range(n)]

def simulate(n,kind,enabled):
    keys=list(map(str,range(n)))
    s=dict(zip(keys,map(round,exact(n,kind,0))))
    total=sum(s.values()); selected=applied=0
    bound=max(s.values()); max_res=0
    for _ in range(n//2):
        faces=[]
        for i,k in enumerate(keys):
            v=s[k]; slope=minmod(v-s[keys[(i-1)%n]],s[keys[(i+1)%n]]-v)
            low=round(Fraction(v,2)); ref=round(Fraction(v,2)+Fraction(slope,8))
            faces.append(Face(k,k,keys[(i+1)%n],low,ref if enabled else low))
        s,r=correct(s,faces,upper=dict.fromkeys(keys,bound+1))
        selected+=sum(x["requested"]!=0 for x in r); applied+=sum(x["applied"]!=0 for x in r)
        max_res=max(max_res,abs(sum(s.values())-total))
    truth=exact(n,kind,0.25)
    return dict(n=n,case=kind,corrected=enabled,mae=sum(abs(s[k]-v) for k,v in zip(keys,truth))/n/(10**9/n),min_ng=min(s.values()),max_ng=max(s.values()),mass_residual_ng=max_res,selected=selected,applied=applied)

class Tests(unittest.TestCase):
    def test_uniform(self):
        s={"a":100,"b":100}
        t,r=correct(s,[Face("1","a","b",20,20),Face("2","b","a",20,20)])
        self.assertEqual(t,s);self.assertTrue(all(x["applied"]==0 for x in r))
    def test_both_signs(self):
        t,r=correct({"a":20,"b":10,"c":0},[Face("1","a","b",4,8),Face("2","b","c",5,2)])
        self.assertEqual(t,{"a":12,"b":16,"c":2});self.assertEqual([x["applied"] for x in r],[4,-3])
    def test_competition(self):
        f=[Face("1","a","b",2,20),Face("2","a","c",2,20)]
        t,r=correct({"a":10,"b":0,"c":0},f,upper={"a":10,"b":4,"c":10})
        self.assertEqual(t,{"a":1,"b":4,"c":5});self.assertEqual(r[0]["applied"],2)
    def test_no_incoming_credit(self):
        s={"a":20,"b":0,"c":0}
        t,r=correct(s,[Face("1","a","b",10,10),Face("2","b","c",0,8)])
        self.assertEqual(t,{"a":10,"b":10,"c":0});self.assertEqual(r[1]["applied"],0)
    def test_threshold(self):
        t,r=correct({"a":10,"b":0},[Face("1","a","b",3,4)],threshold=2)
        self.assertEqual(t,{"a":7,"b":3})
    def test_reject(self):
        s={"a":2,"b":0}; f=Face("1","a","b",1,1)
        for faces in ([f,f],[Face("2","a","b",3,3)],[Face("2","a","b",0,-1)],[Face("2","a","x",0,1)],[Face("2","a","a",0,0)]):
            with self.assertRaises(ValueError):correct(s,faces)
    def test_random(self):
        rng=random.Random(12014)
        for _ in range(1000):
            s={str(i):rng.randrange(100) for i in range(8)}
            available=s.copy();f=[]
            for i in range(24):
                a,b=rng.sample(list(s),2); low=rng.randrange(available[a]+1); available[a]-=low
                f.append(Face(str(i),a,b,low,rng.randrange(100)))
            t,r=correct(s,f);rng.shuffle(f)
            self.assertEqual((t,r),correct(s,f));self.assertEqual(sum(t.values()),sum(s.values()))
            for k in s:self.assertLessEqual(sum(x["flux"] for x in r if x["left"]==k),s[k])
            for x in r:self.assertTrue(min(x["low"],x["reference"])<=x["flux"]<=max(x["low"],x["reference"]))
    def test_analytic(self):
        rows=[simulate(n,k,c) for k in ("smooth","pulse") for n in (32,64,128) for c in (False,True)]
        self.assertTrue(all(x["mass_residual_ng"]==0 and x["min_ng"]>=0 for x in rows))
        smooth=[x for x in rows if x["case"]=="smooth"]
        for a,b in zip(smooth[::2],smooth[1::2]):self.assertLess(b["mae"],a["mae"])
        self.assertGreater(smooth[1]["mae"],smooth[3]["mae"]);self.assertGreater(smooth[3]["mae"],smooth[5]["mae"])
        print(json.dumps(rows,sort_keys=True))

if __name__=="__main__":unittest.main()
