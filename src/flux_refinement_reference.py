"""Bounded offline flat wet diffusion flux candidate; not authoritative HYD."""
from functools import lru_cache
from src import natural as n
from src import coastal_refinement as c

@lru_cache(maxsize=8)
def _plan(f):
    return tuple((i,i+1,2 if i==0 else 1) for i in range(5*f))

def flux_step(w, f, dt, *, cached=True):
    if type(f) is not int or f not in (1,2,4,8): raise ValueError('resolution')
    side=1000//f; mass=side**2*10**6; cap=n.NS*side**2//10**6
    if type(dt) is not int or not 0<dt<=cap//4: raise ValueError('step cap')
    if len(w)!=5*f+1 or any(type(v) is not int or not 1000*mass<=v<=2000*mass for v in w) or w[0]!=1000*mass: raise ValueError('flat wet bounded strip only')
    plan=(_plan if cached else _plan.__wrapped__)(f)
    def proposals(a):
        return tuple((1 if a[i]>=a[j] else -1)*(abs(a[i]-a[j])*dt*k//(8*cap)) for i,j,k in plan)
    def apply(q):
        a=list(w)
        for (i,j,_),v in zip(plan,q):
            if i: a[i]-=v
            a[j]+=v
        if not all(1000*mass<=v<=2000*mass for v in a) or sum(a)-sum(w)!=q[0]: raise ArithmeticError('bounded ledger')
        return tuple(a)
    q1=proposals(w);stage=apply(q1);q2=proposals(stage)
    q=tuple((1 if a+b>=0 else -1)*(abs(a+b)//2) for a,b in zip(q1,q2))
    return apply(q), -q[0]


def entrainment_exact(t):
    from math import expm1
    if type(t) not in (int,float) or not 0<t<=1: raise ValueError('bounded time')
    rate=.11; erosion=10.; s=-erosion/rate*expm1(-rate*t)
    integ=(erosion*t-s)/rate
    return s,.1*integ,.01*integ


def entrainment_discrete(divisor):
    if type(divisor) is not int or divisor not in (4,8,16,32): raise ValueError('divisor')
    keys=('left','cell','right');sea={'left','right'};faces=(('cell','left'),('cell','right'))
    w=dict.fromkeys(keys,1000*10**12);bed={'left':0,'cell':1000*10**12,'right':0};s=dict.fromkeys(keys,0);initial=sum(bed.values());out=dep=er=0
    dt=n.NS//divisor;q=100*10**12//divisor
    moves=[dict(source='left',destination='cell',amount_ng=q,mode='sea-in'),dict(source='cell',destination='right',amount_ng=q,mode='sea-out')]
    for _ in range(divisor):
        bed,s,r=c.transport(bed,s,w,w,moves,sea,side_mm=1000,dt_ns=dt,faces=faces)
        out+=r['sediment_out_ng'];dep+=sum(r['deposited_ng'].values());er+=sum(r['eroded_ng'].values())
        if sum(bed.values())+sum(s.values())+out!=initial: raise ArithmeticError('solid balance')
    return dict(suspension_kg=s['cell']/10**12,export_kg=out/10**12,deposited_kg=dep/10**12,eroded_kg=er/10**12,residual_ng=sum(bed.values())+sum(s.values())+out-initial)
