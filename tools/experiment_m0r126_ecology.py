import json,random,statistics,time,sys
from fractions import Fraction
from src.ecology_resource_candidate import step

Q={'carbon_ng':45,'nitrogen_ng':3,'other_dry_ng':52,'water_ng':200}
def fixture(r,n=None):
    n=n or r.randrange(2,9);s={};req={}
    for i in range(n):
        k=f'h{i}';s[k]={x:r.randrange(0,401)*v+r.randrange(v) for x,v in Q.items()}
        s[k].update(live_packets=r.randrange(101),detritus_packets=r.randrange(101))
        req[k]=dict(growth_packets=r.randrange(151),capacity_packets=r.randrange(151),death_packets=r.randrange(s[k]['live_packets']+1),release_packets=r.randrange(s[k]['detritus_packets']+1))
    available={k:s[k]['live_packets']-req[k]['death_packets'] for k in s};m=[];ids=list(s)
    for i in range(n*3):
        a,b=r.sample(ids,2);v=r.randrange(available[a]+1);available[a]-=v;m.append((str(i),a,b,v))
    return s,req,m,'M126-synthetic',0,0,10**9

def oracle(args,out):
    s,req,m,world,version,start,end=args
    assert (out['world'],out['source_version'],out['target_version'],out['start_ns'],out['end_ns'])==(world,version,version+1,start,end)
    assert out['before']==s and out['requests']==req and out['migrations']==sorted(map(list,m))
    a={k:dict(v) for k,v in s.items()}
    for k,v in s.items():
        q=req[k];limits={f:int(Fraction(v[f],w)) for f,w in Q.items()};g=int(min(Fraction(q['growth_packets']),Fraction(max(0,q['capacity_packets']-v['live_packets'])),*(Fraction(v[f],w) for f,w in Q.items()))) if v['live_packets'] else 0
        d=q['death_packets'];release=q['release_packets'];a[k]['live_packets']+=g-d;a[k]['detritus_packets']+=d-release
        for f,w in Q.items():a[k][f]+=w*release-w*g
        incoming=sum(x[3] for x in m if x[2]==k);outgoing=sum(x[3] for x in m if x[1]==k)
        assert d+outgoing<=v['live_packets'] and release<=v['detritus_packets']
        assert out['local'][k]==dict(growth_packets=g,unused_growth_request_packets=q['growth_packets']-g,resource_caps_packets=limits,capacity_room_packets=max(0,q['capacity_packets']-v['live_packets']),death_packets=d,release_packets=release,migration_in_packets=incoming,migration_out_packets=outgoing)
    for _,x,y,v in m:a[x]['live_packets']-=v;a[y]['live_packets']+=v
    assert a==out['after']
    for z,key in ((s,'totals_before_ng'),(a,'totals_after_ng')):
        total={f:sum(v[f] for v in z.values())+w*(sum(v['live_packets'] for v in z.values())+sum(v['detritus_packets'] for v in z.values())) for f,w in Q.items()};total['dry_ng']=sum(total[f] for f in ('carbon_ng','nitrogen_ng','other_dry_ng'));assert total==out[key]
    assert out['totals_before_ng']==out['totals_after_ng'] and not any(out['residual_ng'].values())

def explicit():
    def stock(l,d,c,n,o,w):return dict(live_packets=l,detritus_packets=d,carbon_ng=c,nitrogen_ng=n,other_dry_ng=o,water_ng=w)
    def q(g=10,cap=100,d=0,r=0):return dict(growth_packets=g,capacity_packets=cap,death_packets=d,release_packets=r)
    s={'a':stock(2,1,450,3,520,2000),'b':stock(0,0,450,30,520,2000),'c':stock(3,0,450,30,520,200)};out=[]
    schedules=[({'a':q(d=1,r=1),'b':q(),'c':q()},[('ab','a','b',1)]),({'a':q(),'b':q(),'c':q()},[]),({'a':q(0),'b':q(0,d=1),'c':q(0)},[]),({'a':q(0),'b':q(0,r=1),'c':q(0)},[])]
    for i,(req,m) in enumerate(schedules):
        args=s,req,m,'M126-explicit',i,i,i+1;rec=step(*args);oracle(args,rec);out.append(rec);s=rec['after']
    assert [out[0]['local'][k]['growth_packets'] for k in ('a','b','c')]==[1,0,1]
    assert out[0]['after']['a']['nitrogen_ng']==3 and out[0]['after']['b']['live_packets']==1
    assert out[1]['local']['a']['growth_packets']==1 and out[1]['local']['b']['growth_packets']==10 and out[1]['local']['c']['growth_packets']==0
    assert out[3]['after']['b']['detritus_packets']==0
    return out

def science():
    r=random.Random(126);cases=[]
    for _ in range(200):
        a=fixture(r);v=step(*a);oracle(a,v);assert v==step(*a,indexed=False);cases.append(v)
    return dict(cases=cases,explicit=explicit(),scope='artificial fixed packet resource constraint; no biological kinetics or W17 admission')
def cost():
    r=random.Random(126);data=[fixture(r,16) for _ in range(100)];ref=[step(*x,indexed=False) for x in data];assert ref==[step(*x) for x in data];pairs=[]
    for i in range(5):
        row={}
        for v in ((False,True) if i%2==0 else (True,False)):
            t=time.perf_counter_ns();out=[step(*x,indexed=v) for x in data];row[str(v)]=time.perf_counter_ns()-t;assert out==ref
        pairs.append(row)
    ratios=[p['True']/p['False'] for p in pairs];med=statistics.median(ratios);faster=sum(x<1 for x in ratios)
    return dict(pairs_ns=pairs,median_ratio=med,faster_pairs=faster,screen=med<=.9 and faster>=4)
if __name__=='__main__':print(json.dumps(cost() if sys.argv[1:]==['cost'] else science(),sort_keys=True,separators=(',',':')))
