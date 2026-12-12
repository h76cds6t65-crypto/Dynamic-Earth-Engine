import json,random,statistics,sys,time
from fractions import Fraction
from src.ocean_layers_candidate import step

def fixture(r):
    s={k:dict(water_ng=r.randrange(100,10000),salt_ng=r.randrange(100),heat_nj=r.randrange(10000)) for k in ('upper','lower','river')};s['river']['salt_ng']=0
    swap=r.randrange(1+min(sum(s[k][q] for q in ('water_ng','salt_ng')) for k in ('upper','lower')))
    fresh=r.randrange(s['river']['water_ng']+1);air=r.randrange(10000)
    # positive heat boundary can never compete with advective ocean donor
    flux=r.randrange(air+1)
    return s,air,swap,fresh,flux,0,1

def oracle(args):
    s,air,swap,fresh,flux,start,end=args
    after={k:dict(v) for k,v in s.items()}; rows=[]
    for a,b,m in [('upper','lower',swap),('lower','upper',swap),('river','upper',fresh)]:
        v=s[a];total=v['water_ng']+v['salt_ng'];f=Fraction(m,total) if total else Fraction(0)
        exact=[v['salt_ng']*f,v['heat_nj']*f]; salt,heat=map(int,exact);water=m-salt
        assert all(0<=x-int(x)<1 for x in exact)
        for k,q in zip(('water_ng','salt_ng','heat_nj'),(water,salt,heat)):
            after[a][k]-=q;after[b][k]+=q
        rows.append((water,salt,heat))
    after['upper']['heat_nj']+=flux
    return after,air-flux,rows

def science():
    r=random.Random(130);out=[]
    for _ in range(200):
        a=fixture(r); x=step(*a,integer=False); y=step(*a,integer=True); assert x==y
        s,air,p=oracle(a); assert x['stocks']==s and x['air_nj']==air
        assert [(v['water_ng'],v['salt_ng'],v['heat_nj']) for v in x['parcels']]==p
        assert all(v['residual']==0 for v in x['ledgers'].values());out.append(x)
    return out

def cost():
    args=fixture(random.Random(130));assert step(*args,integer=False)==step(*args,integer=True);rows=[]
    for i in range(5):
        row={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(300):step(*args,integer=mode)
            row[str(mode)]=time.perf_counter_ns()-t
        rows.append(row)
    ratios=[r['True']/r['False'] for r in rows];median=statistics.median(ratios);wins=sum(x<1 for x in ratios)
    return dict(rows=rows,median_ratio=median,faster_pairs=wins,adopt=median<=.9 and wins>=4)

if __name__=='__main__':print(json.dumps(cost() if sys.argv[1:]==['cost'] else science(),sort_keys=True,separators=(',',':')))
