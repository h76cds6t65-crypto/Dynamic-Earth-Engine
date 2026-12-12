import copy,json,random,statistics,time,sys
from src.m0 import digest
from src.natural import NS
from src.aquifer_river_interface import Contact,step
from tools.experiment_m0r162_runoff import B,CLOSED,fixture as rf,forcing as rforce,check as rcheck
from src.staged_runoff_candidate import step as runoff_step
OPEN=Contact(B); CLOSED_RIVER=Contact(CLOSED); SEALED=Contact(B,(False,False))
def fixture(c=OPEN,r=None):
    s,df=rf(r,b=c.runoff)
    if r:s['land']['water'].update(A=r.randrange(10000),B=r.randrange(10000))
    return dict(contact=c.identity,state=s),df

def forcing(c,s,df,q=0,x=0,a=0,b=0):
    f=rforce(c.runoff,s['state'],df,q,x)
    return dict(contact=c.identity,pin=digest(s),runoff=f,end=f['end']+NS,requests=dict(A=a,B=b))

def check(c,s,f):
    saved=copy.deepcopy((s,f));out=step(c,s,f);assert (s,f)==saved
    prior=rcheck(c.runoff,s['state'],f['runoff']);assert out['runoff_receipt']==prior
    expected=copy.deepcopy(prior['state']);a,b=(f['requests'][k] for k in ('A','B'))
    expected['land']['water']['A']-=a;expected['land']['water']['B']-=b;expected['river']['inlet']+=a+b
    expected['land']['version']+=1;expected['land']['tick']=f['end']
    assert out['state']==dict(contact=c.identity,state=expected)
    assert out['contact_receipt']['before_ng']==dict(A=prior['state']['land']['water']['A'],B=prior['state']['land']['water']['B'],inlet=prior['state']['river']['inlet'])
    assert out['contact_receipt']['after_ng']==dict(A=expected['land']['water']['A'],B=expected['land']['water']['B'],inlet=expected['river']['inlet'])
    assert not any(out['residual'].values());assert out['end_pin']==digest(out['state']);assert all(a[1]==b[0] and a[3]==b[2] for a,b in zip(out['stages'],out['stages'][1:]))
    assert out==step(c,s,f,indexed=False)==step(c,s,f,indexed=True);return out

def science():
    rng=random.Random(163);rows=[]
    def add(c,s,f,label):
        a=check(c,s,f);rows.append(dict(label=label,input=copy.deepcopy(s),forcing=copy.deepcopy(f),result=a));return a
    for i in range(200):
        c=CLOSED_RIVER if i%5==0 else OPEN;s,df=fixture(c,rng);f=forcing(c,s,df);mid=runoff_step(c.runoff,s['state'],f['runoff'])['state'];q=mid['river']['inlet'];a,b=(mid['land']['water'][k] for k in ('A','B'))
        if i%4==0: a,b=rng.randrange(a+1),rng.randrange(b+1)
        elif i%4==1: a=-rng.randrange(q+1);b=-rng.randrange(q+a+1)
        elif i%4==2: a=rng.randrange(a+1);b=-rng.randrange(q+1)
        else:a=-rng.randrange(q+1);b=rng.randrange(b+1)
        add(c,s,forcing(c,s,df,a=a,b=b),'seeded')
    s,df=fixture();add(OPEN,s,forcing(OPEN,s,df,a=100,b=200),'drain both')
    s,df=fixture();add(OPEN,s,forcing(OPEN,s,df,q=100,x=50,a=-20,b=-30),'shared donor exact')
    s,df=fixture();add(OPEN,s,forcing(OPEN,s,df,q=100,x=50,a=100,b=-50),'opposite direction')
    s,df=fixture(SEALED);add(SEALED,s,forcing(SEALED,s,df),'sealed contacts')
    s,df=fixture();s['state']['land']['water'].update(A=0,B=0,surface=0);add(OPEN,s,forcing(OPEN,s,df),'dry')
    s,df=fixture();s['state']['land']['column']['config'][8]=[110,200];add(OPEN,s,forcing(OPEN,s,df,q=100,x=50,a=-10),'capacity exact')
    s,df=fixture(CLOSED_RIVER);add(CLOSED_RIVER,s,forcing(CLOSED_RIVER,s,df,q=100,a=50,b=-50),'closed terminal not sealed contact')
    return dict(cases=len(rows),forward=sum(any(q>0 for q in z['forcing']['requests'].values()) for z in rows),reverse=sum(any(q<0 for q in z['forcing']['requests'].values()) for z in rows),mixed=sum(min(z['forcing']['requests'].values())<0<max(z['forcing']['requests'].values()) for z in rows),closed_terminal=sum(z['result']['runoff_receipt']['terminal_receipt'] is None for z in rows),records=rows)

def cost():
    args=[]
    for i in range(20):
        s,df=fixture();args.append((OPEN,s,forcing(OPEN,s,df,q=100,x=50,a=i,b=-i)))
    ref=[step(*a) for a in args];pairs=[]
    for i in range(5):
        p={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(5):assert [step(*a,indexed=mode) for a in args]==ref
            p[str(mode)]=time.perf_counter_ns()-t
        pairs.append(p)
    ratios=[p['True']/p['False'] for p in pairs];m=statistics.median(ratios);n=sum(x<1 for x in ratios)
    return dict(pairs_ns=pairs,calls_per_side=100,median_ratio=m,faster_pairs=n,adopted=m<=.95 and n>=4)
if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':'),allow_nan=False))
