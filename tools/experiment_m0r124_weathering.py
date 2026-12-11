import json,random,statistics,time,sys
from fractions import Fraction as F
from src.weathering_candidate import step

R=('rock','soil','mobile','deposit','crop','export','amendment')
M={'mineral':(28,32,0,0,0),'carbon':(0,0,1,0,0),'nitrogen':(0,0,0,1,0),'phosphorus':(0,0,0,0,1)}
P={'fragment':('rock','soil'),'erode':('soil','mobile'),'settle':('mobile','deposit'),'uptake':('soil','crop'),'harvest':('crop','export'),'return':('crop','soil'),'amend':('amendment','soil')}
def fixture(r):
    s={(a,m):r.randrange(1000000) for a in R for m in M};g={a:(r.randrange(1,100000),r.randrange(500,4000),r.randrange(900000)) for a in ('rock','soil','deposit')};available=s.copy();events=[]
    for i in range(30):
        kind=r.choice(tuple(P));m='mineral' if kind=='fragment' else r.choice(tuple(M)[1:] if kind in ('uptake','harvest','return','amend') else tuple(M));a,b=P[kind];n=r.randrange(available[a,m]+1);available[a,m]-=n;events.append((str(i),kind,m,n))
    return s,g,events,0,1000000000

def oracle(args,rec):
    s,g,events,start,end=args;after=s.copy()
    for _,kind,m,n in events:
        a,b=P[kind];after[a,m]-=n;after[b,m]+=n
    assert rec['after_packets']==[[*k,v] for k,v in sorted(after.items())]
    assert rec['before_packets']==[[*k,v] for k,v in sorted(s.items())]
    for stocks,key in ((s,'before'),(after,'after')):
        totals=dict.fromkeys(('Si','O','C','N','P'),0)
        for (a,m),n in stocks.items():
            for e,v in zip(totals,M[m]):totals[e]+=n*v
        assert rec['element_'+key+'_ng']==totals
        for a,(area,density,porosity) in g.items():
            kg=sum(F(n*sum(M[m]),10**12) for (b,m),n in stocks.items() if a==b)
            depth=kg/density/(1-F(porosity,10**6))/F(area,10**6)*10**9
            assert rec['thickness_'+key+'_nm'][a]==[depth.numerator,depth.denominator]
    assert not any(rec['element_residual_ng'].values()) and rec['dry_mass_residual_ng']==0

def explicit():
    s={(a,m):0 for a in R for m in M};s['rock','mineral']=10**11;s['soil','nitrogen']=100;s['amendment','nitrogen']=30
    g={'rock':(10**6,3000,0),'soil':(10**6,2500,400000),'deposit':(10**6,2500,400000)};out=[]
    seq=[[('a','fragment','mineral',10**10),('b','uptake','nitrogen',40)],[('c','erode','mineral',5*10**9),('d','harvest','nitrogen',40)], [('e','settle','mineral',5*10**9)],[],[('f','amend','nitrogen',30)]]
    for i,ev in enumerate(seq):
        a=(s,g,ev,i,i+1);rec=step(*a);oracle(a,rec);out.append(rec);s={(r,m):n for r,m,n in rec['after_packets']}
    assert out[2]['thickness_after_nm']['deposit']==[200000,1]
    assert out[2]['after_packets']==out[3]['after_packets']
    assert s['soil','nitrogen']==90 and s['export','nitrogen']==40
    return out

def science():
    r=random.Random(124);results=[]
    for _ in range(200):
        a=fixture(r);x=step(*a);oracle(a,x);assert x==step(*a,indexed=False);results.append(x)
    return dict(cases=results,explicit=explicit(),scope='synthetic mechanical transfer, no chemistry or terrain feedback')

def cost():
    r=random.Random(124);data=[fixture(r) for _ in range(200)];a=[step(*x) for x in data];assert a==[step(*x,indexed=False) for x in data];pairs=[]
    for i in range(5):
        row={}
        for v in ((False,True) if i%2==0 else (True,False)):
            t=time.perf_counter_ns();out=[step(*x,indexed=v) for x in data];row[str(v)]=time.perf_counter_ns()-t;assert out==a
        pairs.append(row)
    ratios=[p['True']/p['False'] for p in pairs];med=statistics.median(ratios);faster=sum(x<1 for x in ratios)
    return dict(pairs_ns=pairs,median_ratio=med,faster_pairs=faster,screen=med<=.9 and faster>=4)
if __name__=='__main__':print(json.dumps(cost() if sys.argv[1:] == ['cost'] else science(),sort_keys=True,separators=(',',':')))
