import json, math, random, statistics, sys, time
from decimal import Decimal, localcontext
from src.moisture_condensation_candidate import adjust, saturation, NG


def reference(args):
    v,cloud,dry,t,p,c,tick=args
    with localcontext() as ctx:
        ctx.prec=50
        D=Decimal; T,P,C=map(lambda x:D(str(x)),(t,p,c)); scale=D(10)**12
        L=D(2500000);Rv=D('461.5');anchor=D('273.15')
        def residual(q):
            end=T+L*D(q)/(C*scale)
            es=D('611.2')*((L/Rv)*(end-anchor)/(anchor*end)).exp()
            return D(v-q)-D(dry)*D('.622')*es/(P-es)
        lo,hi=0,v
        if residual(0)<=0:return 0
        while hi-lo>1:
            m=(hi+lo)//2
            if residual(m)>0:lo=m
            else:hi=m
        return hi


def fixture(n,seed=112):
    r=random.Random(seed);rows=[]
    for i in range(n):
        dry=r.randint(1,1000)*NG
        rows.append((r.randrange(dry//25+1),r.randrange(1000000),dry,r.uniform(274,299),r.randint(60000,110000),r.uniform(1500,4000)*dry/NG,i))
    return rows


def science():
    cases=[(0,0,NG,280,100000,2000,0),(NG//1000,0,NG,280,100000,2000,1),(NG//50,0,NG,280,100000,2000,2),(NG//25,123,NG,290,80000,2000,3)]
    cases+=fixture(200)
    rows=[];max_q=0;max_t=0;max_e=0
    for args in cases:
        a=adjust(*args);b=adjust(*args,accelerated=True);assert a==b,(args,a,b)
        q=reference(args);dq=abs(q-a['condensed_ng']);max_q=max(max_q,dq);assert dq<=1
        t=args[3]+2.5e6*q/(args[5]*NG);max_t=max(max_t,abs(a['end_k']-t));assert abs(a['end_k']-t)<=1e-8
        e=abs(a['energy_residual_j']);max_e=max(max_e,e);assert e<=max(1e-5,abs(a['latent_release_j'])*1e-12)
        assert a['water_residual_ng']==0
        assert a['vapor_after_ng']<=a['saturation_after_ng']
        if a['condensed_ng']:
            assert a['end_k']>a['start_k']
            assert a['condensed_ng']<=math.ceil(args[0]-saturation(args[3],args[4],args[2]))
            z=a['condensed_ng']-1
            assert args[0]-z>saturation(args[3]+(2.5e6/(args[5]*NG))*z,args[4],args[2])
        rows.append(a)
    assert rows[0]['condensed_ng']==rows[1]['condensed_ng']==0
    assert rows[2]['condensed_ng']>0
    assert all(saturation(t,100000,NG)<saturation(t+1,100000,NG) for t in range(274,319))
    return dict(scope='prescribed liquid-only isobaric equilibrium; no rain or atmospheric transport',cases=rows,max_reference_ng_error=max_q,max_temperature_error_k=max_t,max_energy_residual_j=max_e,condensing_cases=sum(r['condensed_ng']>0 for r in rows))


def cost():
    args=fixture(256,seed=113);pairs=[]
    for i in range(5):
        out={};times={}
        for flag in ([False,True] if i%2==0 else [True,False]):
            name='newton' if flag else 'bisect';start=time.perf_counter_ns();out[name]=[[adjust(*a,accelerated=flag) for a in args] for _ in range(4)];times[name]=time.perf_counter_ns()-start
        assert out['newton']==out['bisect'];pairs.append(times)
    ratios=[p['newton']/p['bisect'] for p in pairs];m=statistics.median(ratios);f=sum(x<1 for x in ratios)
    return dict(scope='256 parcels x4 calls; full adjustment and receipt, no oracle/loading',pairs_ns=pairs,median_paired_ratio=m,faster_pairs=f,adopted=m<=.9 and f>=4)
if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))
