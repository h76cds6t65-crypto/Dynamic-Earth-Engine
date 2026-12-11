import json,random,time,statistics,sys
from src.catchment_exchange import exchange,rain_mass_ng
from src import natural

def oracle(s,e,start,end):
    # Independent receipt arithmetic; not a different hydrology law.
    x=dict(s)
    for _,a,b,m in e:x[a]-=m;x[b]+=m
    assert all(v>=0 for v in x.values())
    return dict(sorted(x.items()))

def science():
    # 1 m² and 2 m², 1 mm rain in each step; explicitly finite atmospheric store.
    s={'cloud':60*10**12,'surface_a':0,'surface_b':0,'reach':0,'sea':0};initial=sum(s.values());out=[]
    for t in range(20):
        e=[('rain_a','cloud','surface_a',rain_mass_ng(10**6,1000)),('rain_b','cloud','surface_b',rain_mass_ng(2*10**6,1000)),('run_a','surface_a','reach',natural.runoff(s['surface_a'],10**9)[0]),('run_b','surface_b','reach',natural.runoff(s['surface_b'],10**9)[0]),('export','reach','sea',natural.runoff(s['reach'],10**9)[0])]
        r=exchange(s,e,t*10**9,(t+1)*10**9);assert r==exchange(s,e,t*10**9,(t+1)*10**9,indexed=False);assert r['after_ng']==oracle(s,e,0,1);assert sum(r['after_ng'].values())==initial
        out.append(r);s=r['after_ng']
    rng=random.Random(107);cases=[]
    for i in range(200):
        s={str(k):rng.randrange(1000) for k in range(8)};rem=dict(s);e=[]
        for j in range(24):
            a,b=rng.sample(list(s),2);m=rng.randrange(rem[a]+1);rem[a]-=m;e.append((str(j),a,b,m))
        r=exchange(s,e,i,i+1);assert r==exchange(s,e[::-1],i,i+1,indexed=False);assert r['after_ng']==oracle(s,e,i,i+1);cases.append(r)
    return {'scope':'prescribed catchment exchanges; existing natural.runoff only synthetic uncalibrated linear coefficient','trajectory':out,'seeded':cases,'total_initial_ng':initial,'total_final_ng':sum(out[-1]['after_ng'].values()),'residual_ng':0}

def cost():
    s={str(k):1000 for k in range(256)};e=[(f'{k}:{j}',str(k),str((k+j+1)%256),100) for k in range(256) for j in range(2)]
    assert exchange(s,e,0,1)==exchange(s,e,0,1,indexed=False);pairs=[]
    for i in range(5):
        v={}
        for idx in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(5):r=exchange(s,e,0,1,indexed=idx)
            v['indexed' if idx else 'reference']=time.perf_counter_ns()-t
        pairs.append(v)
    ratios=[v['indexed']/v['reference'] for v in pairs];return {'scope':'5 calls per arm; full exchange validation and receipts; no loading or physical dynamics','pairs_ns':pairs,'median_paired_ratio':statistics.median(ratios),'faster_pairs':sum(x<1 for x in ratios),'adopted':statistics.median(ratios)<=.9 and sum(x<1 for x in ratios)>=4,'stores':256,'links':512}
if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))
