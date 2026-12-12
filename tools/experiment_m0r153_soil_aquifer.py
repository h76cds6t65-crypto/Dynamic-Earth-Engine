import json,random,statistics,sys,time
from fractions import Fraction as F
from src.m0 import digest
from src.natural import NS
from src.soil_aquifer_interface import step
from tools.experiment_m0r118_infiltration import check as infiltration_reference
from tools.experiment_m0r117_aquifer import verify as aquifer_reference


def forcing(s,df=None,recharge=0,pump=0):
    return dict(support=s['support'],version=s['version'],start=s['tick'],end=s['tick']+NS,pin=digest(s),deficit=df,recharge=recharge,pump=pump)


def fixture(r,wet):
    area=10**5;depth=10**8;p=400000;df=r.randrange(p+1);cap=area*depth*p//10**6;soil=cap-area*depth*df//10**6
    s=dict(support=['synthetic','local','column','ns'],version=0,tick=0,config=[area,depth,p,r.randrange(10**7),r.randrange(10**5),[10**10,10**10],[0,0],[r.randrange(1000),100,100],[10**15,10**15]],stocks=dict(surface=r.randrange(10**12),soil=soil,A=r.randrange(10**12,10**13),B=r.randrange(10**12,10**13),pumped=0),event=None,cumulative=0)
    return s,forcing(s,df if wet else None,0 if wet else r.randrange(soil+1),r.randrange(10**10))


def check(s,f):
    a=step(s,f);assert a==step(s,f,integer=True)
    b=s['stocks'];area,depth,p,suction,k,storage,datum,geometry,caps=s['config'];t,end=f['start'],f['end'];df=f['deficit'];q=0
    if df is not None:
        prior=0 if s['event'] is None else s['event'][1]
        q=infiltration_reference((dict(surface=b['surface'],soil=prior),area,depth,df,suction,k,t,end))['accepted_ng']
    recharge,pump=f['recharge'],f['pump'];proxy=dict(A=b['A'],B=b['B'],surface=b['soil'],pumped=b['pumped'])
    aquifer_reference((proxy,storage,datum,geometry,recharge,pump,t,end),a['aquifer'])
    h=[F(d)+F(b[x],z) for d,x,z in zip(datum,('A','B'),storage)];darcy=int(F(geometry[0]*geometry[1],geometry[2])*(h[0]-h[1])*F(end-t,NS))
    out=dict(surface=b['surface']-q,soil=b['soil']+q-recharge,A=b['A']+recharge-pump-darcy,B=b['B']+darcy,pumped=b['pumped']+pump)
    n=a['state'];assert n['stocks']==out and sum(out.values())==sum(b.values()) and n['cumulative']==s['cumulative']+q and a['receipt']['residual_ng']==0
    assert a['aquifer']['head_after_mm']==[[x.numerator,x.denominator] for x in (F(d)+F(out[k],z) for d,k,z in zip(datum,('A','B'),storage))]
    return a


def science():
    r=random.Random(153);rows=[]
    def add(s,f):
        a=check(s,f);rows.append(dict(inputs=[s,f],result=a));return a['state']
    for i in range(200):add(*fixture(r,i%2==0))
    s,f=fixture(r,True);df=f['deficit'];n=add(s,f);n=add(n,forcing(n,df));old=n['cumulative'];soil=n['stocks']['soil'];n=add(n,forcing(n,recharge=soil));assert n['event'] is None and n['cumulative']==old and n['stocks']['soil']==0
    n=add(n,forcing(n,n['config'][2]));assert n['cumulative']>=old
    s,f=fixture(r,True);s['stocks']['surface']=0;add(s,forcing(s,f['deficit']))
    s['stocks']['soil']=s['config'][0]*s['config'][1]*s['config'][2]//10**6;add(s,forcing(s,0))
    s,f=fixture(r,False);kg=10**12;s['config']=[10**6,10**8,1000000,0,0,[kg,kg],[0,0],[0,1,1],[200*kg,200*kg]];s['stocks']=dict(surface=0,soil=10*kg,A=100*kg,B=0,pumped=0)
    n=add(s,forcing(s,recharge=10*kg,pump=30*kg));assert n['stocks']['A']==80*kg and n['stocks']['soil']==0
    return dict(cases=len(rows),ponded_cases=sum(x['result']['ponded'] is not None for x in rows),rows=rows)


def cost():
    r=random.Random(154);args=[fixture(r,i%2==0) for i in range(40)];ref=[step(*x) for x in args];pairs=[]
    for i in range(5):
        p={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(5):assert [step(*x,integer=mode) for x in args]==ref
            p[str(mode)]=time.perf_counter_ns()-t
        pairs.append(p)
    ratios=[p['True']/p['False'] for p in pairs];return dict(pairs_ns=pairs,median_ratio=statistics.median(ratios),faster=sum(x<1 for x in ratios),adopt=statistics.median(ratios)<=.95 and sum(x<1 for x in ratios)>=4)

if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))
