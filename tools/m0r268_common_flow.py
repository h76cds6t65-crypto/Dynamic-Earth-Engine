"""Independent integer finite-volume linear transport fixture, not an engine core."""
import json, math, statistics, time, tracemalloc
M=2**40
NS=(32,64,128,256)
T=3/8

def initial(n,profile,t=0):
    scale=M/n
    def avg(i):
        a=i/n-t; b=(i+1)/n-t
        if profile=='constant': return .5
        if profile=='sine': return .5+.25*n*(math.cos(2*math.pi*a)-math.cos(2*math.pi*b))/(2*math.pi)
        if profile=='pulse': return .125+.75*n*sum(max(0,min(b,k+.5)-max(a,k+.25)) for k in (-1,0,1))
        raise ValueError(profile)
    return [round(scale*avg(i)) for i in range(n)]

def minmod(a,b):
    return min(a,b) if a>0 and b>0 else max(a,b) if a<0 and b<0 else 0

def step(m,method,fused):
    n=len(m)
    if method=='donor': f=[v//4 for v in m]
    elif method=='limited':
        if fused: f=[(8*v+3*minmod(v-m[i-1],m[(i+1)%n]-v))//32 for i,v in enumerate(m)]
        else:
            s=[minmod(v-m[i-1],m[(i+1)%n]-v) for i,v in enumerate(m)]
            f=[(8*v+3*d)//32 for v,d in zip(m,s)]
    else: raise ValueError(method)
    assert all(0<=q<=v for q,v in zip(f,m))
    return [v+f[i-1]-f[i] for i,v in enumerate(m)]

def run(n,profile,method,fused=True):
    a=initial(n,profile); m=a[:]; mass=sum(a); steps=3*n//2
    lo,hi=min(a),max(a); violation=0
    for _ in range(steps):
        m=step(m,method,fused)
        assert sum(m)==mass and min(m)>=0
        violation=max(violation,lo-min(m),max(m)-hi)
        assert violation<=1
        if profile=='constant': assert m==a
    ref=initial(n,profile,T)
    return {'n':n,'profile':profile,'method':method,'steps':steps,'mass':mass,'residual':sum(m)-mass,'bound_violation_units':violation,'l1':sum(abs(x-y) for x,y in zip(m,ref))/mass,'final':m}

def science():
    rows=[]
    for profile in ('constant','sine','pulse'):
        for method in ('donor','limited'):
            for n in NS:
                a=run(n,profile,method); b=run(n,profile,method,False); assert a==b
                rows.append(a)
    for profile in ('sine','pulse'):
        errors={method:[r['l1'] for r in rows if r['profile']==profile and r['method']==method] for method in ('donor','limited')}
        assert all(all(a>b for a,b in zip(e,e[1:])) for e in errors.values())
        assert errors['limited'][-1]<errors['donor'][-1]
    return {'scope':'fully wet periodic constant water; analytic translation; no M1 promotion','runs':rows}

def cost():
    def work(fused): return run(256,'sine','limited',fused)
    assert work(False)==work(True)
    pairs=[]
    for k in range(5):
        t={}; out={}
        for flag in ((False,True) if k%2==0 else (True,False)):
            start=time.perf_counter_ns(); out[flag]=work(flag); t[flag]=time.perf_counter_ns()-start
        assert out[False]==out[True]; pairs.append([t[False],t[True]])
    peaks=[]
    for flag in (False,True):
        tracemalloc.start(); work(flag); peaks.append(tracemalloc.get_traced_memory()[1]); tracemalloc.stop()
    ratio=statistics.median(b/a for a,b in pairs)
    return {'pairs_ns':pairs,'median_ratio':ratio,'wins':sum(b<a for a,b in pairs),'peaks_bytes':peaks,'candidate_diagnostic_only':ratio<=.95 and peaks[1]<=peaks[0]}

if __name__=='__main__':
    import sys
    print(json.dumps(cost() if '--cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))
