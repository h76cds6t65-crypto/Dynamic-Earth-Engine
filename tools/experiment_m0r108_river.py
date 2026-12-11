import json,math,random,statistics,time,sys
from fractions import Fraction
from src.river_network_candidate import RiverPlan,step
NS=10**9
KG=10**12

def oracle(rows,s,dt):
    after=dict(s); transfers={}
    for k,d,tau in rows:
        if d is not None:
            amount=int(Fraction(s[k]*dt,tau));after[k]-=amount;after[d]+=amount;transfers[k]=amount
    return after,transfers

def check(rows,s,dt,start,plan):
    r=plan.step(s,start,start+dt);a,m=oracle(rows,s,dt)
    assert r['after_ng']==a and {k:v for k,_,_,v in r['transfers']}==m
    assert sum(a.values())==sum(s.values()) and min(a.values())>=0 and r['residual_ng']==0
    assert r==step(rows[::-1],s,start,start+dt)
    return r

def analytic(n,dt):
    rows=[(str(i),str(i+1),4*NS) for i in range(n)]+[(str(n),None,None)]
    s={str(i):KG if i==0 else 0 for i in range(n+1)};p=RiverPlan(rows);observations=[];peak=0
    for t in range(0,16*NS,dt):
        r=check(rows,s,dt,t,p);s=r['after_ng']
        if (t+dt)%NS==0:
            x=(t+dt)/(4*NS);a=[math.exp(-x)*x**i/math.factorial(i) for i in range(n)];a.append(1-sum(a))
            err=max(abs(s[str(i)]/KG-a[i]) for i in range(n+1));peak=max(peak,err)
            observations.append({'tick_ns':t+dt,'stock_ng':s,'analytic_fraction':a,'normalized_max_error':err})
    return dict(reaches=n,dt_ns=dt,max_normalized_error=peak,observations=observations)

def science():
    analytic_cases=[analytic(n,NS//2**i) for n in (1,2) for i in range(4)]
    for n in (1,2):
        e=[r['max_normalized_error'] for r in analytic_cases if r['reaches']==n]
        assert e[-1]<.025 and all(a/b>1.6 for a,b in zip(e,e[1:])),e
    rows=[('a','j',2*NS),('b','j',4*NS),('j','out',3*NS),('c','lake',2*NS),('out',None,None),('lake',None,None),('isolated',None,None)]
    s={'a':3*KG,'b':2*KG,'j':0,'out':0,'c':KG,'lake':0,'isolated':KG};p=RiverPlan(rows);trajectory=[]
    for i in range(20):
        r=check(rows,s,NS,i*NS,p);trajectory.append(r);s=r['after_ng']
    assert trajectory[0]['after_ng']['out']==0 and s['lake']>0 and s['isolated']==KG
    rng=random.Random(108);seeded=[]
    for i in range(200):
        n=rng.randrange(2,24);rows=[(str(k),str(rng.randrange(k+1,n)),rng.randrange(1,9)*NS) if k<n-1 and rng.randrange(4) else (str(k),None,None) for k in range(n)]
        p=RiverPlan(rows);s={str(k):rng.randrange(KG) for k in range(n)};trace=[]
        for t in range(4):
            r=check(rows,s,NS,t*NS,p);s=r['after_ng'];trace.append(r)
        seeded.append(trace)
    tiny=step([('a','b',4*NS),('b',None,None)],{'a':1,'b':0},0,NS)
    assert tiny['after_ng']=={'a':1,'b':0}
    return {'scope':'fixed linear storage DAG; synthetic residence times, no hydraulic calibration','analytic':analytic_cases,'junction_closed_trajectory':trajectory,'seeded':seeded,'tiny_stock_stall':tiny,'residual_ng':0}

def cost():
    n=256;rows=[(str(k),str((k+n)//2),4*NS) for k in range(n-1)]+[(str(n-1),None,None)]
    s={str(k):KG for k in range(n)}
    def run(cached):
        p=RiverPlan(rows) if cached else None;x=s;out=[]
        for i in range(20):
            r=(p if cached else RiverPlan(rows)).step(x,i*NS,(i+1)*NS);out.append(r);x=r['after_ng']
        return out
    assert run(True)==run(False);pairs=[]
    for i in range(5):
        v={};results={}
        for cached in ([False,True] if i%2==0 else [True,False]):
            k='cached' if cached else 'rebuild';t=time.perf_counter_ns();results[k]=run(cached);v[k]=time.perf_counter_ns()-t
        assert results['cached']==results['rebuild'];pairs.append(v)
    ratio=[v['cached']/v['rebuild'] for v in pairs];return {'scope':'20 full steps, build included; no load/oracle; identical receipts','nodes':n,'links':n-1,'pairs_ns':pairs,'median_paired_ratio':statistics.median(ratio),'faster_pairs':sum(r<1 for r in ratio),'adopted':statistics.median(ratio)<=.9 and sum(r<1 for r in ratio)>=4}
if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))
