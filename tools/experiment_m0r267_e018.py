import json,sys,time,statistics,tracemalloc
from fractions import Fraction as F
from src.mixed_exchange_candidate import geometry
from src.e018_subcycle import subcycle,extensive,hydro
MASKS=({(0,1)},{(0,0),(1,1)})

def init(m,kind):
    u=tuple((.2 if kind!='pulse' else .2+.02*(i%3),.012 if kind=='moving' else 0.,0.) for i in range(len(m.keys)))
    s=tuple(F(w[0])*F(a)*(2 if kind!='pulse' else i%4+1) for i,(w,a) in enumerate(zip(u,m.areas)))
    return u,s

def audit(m,log,ratio):
    checks=mixed=nonzero=0;maxcfl=0.;start=log[0][0];prior=hydro(m,start)
    fine=tuple('/t' in k for k in m.keys)
    pending=[]
    for k,(a,b,rec,p,cfl) in enumerate(log):
        assert len(rec)==len(m.faces) and 0<=cfl<=.4;maxcfl=max(maxcfl,cfl)
        assert tuple((i,j) for i,j,v in rec)==tuple(x[:2] for x in m.faces)
        for d in range(4):
            assert sum(x[d] for x in b)-sum(x[d] for x in a)+sum(v[d] for i,j,v in rec if j is None)==0;checks+=1
        for i,j,v in rec:
            if j is not None and fine[i]!=fine[j]:mixed+=1;nonzero+=bool(v[0])
            if j is not None and v[0]:
                donor=i if v[0]>0 else j
                assert v[3]*a[donor][0]==v[0]*a[donor][3];checks+=1
        q=hydro(m,b)
        for i in range(len(a)):
            assert p[i]==(q[i] if fine[i] or (k+1)%ratio==0 else prior[i]);checks+=1
        prior=p;pending.extend(rec)
        if (k+1)%ratio==0:
            for i in range(len(a)):
                for d in range(4):
                    assert b[i][d]-start[i][d]==sum((v[d] if j==i else -v[d] if l==i else F(0)) for l,j,v in pending);checks+=1
            start=b;pending=[]
    assert not pending
    return checks,mixed,nonzero,maxcfl

def science():
    rows=[];checks=mixed=nonzero=steps=0;maxcfl=0.;rejects=0
    for mask in MASKS:
        m=geometry(2,3,500,mask)
        for kind in ('rest','pulse','moving'):
            u,s=init(m,kind);x=extensive(m,u,s)
            ref,rl=subcycle(m,u,s,F(1,8000),64,ratio=1)
            z=audit(m,rl,1);checks+=z[0];mixed+=z[1];nonzero+=z[2];maxcfl=max(maxcfl,z[3]);steps+=len(rl)
            errors=[];rest=0.
            for den in (1000,2000,4000):
                y,log=subcycle(m,u,s,F(1,den),den//125)
                z=audit(m,log,2);checks+=z[0];mixed+=z[1];nonzero+=z[2];maxcfl=max(maxcfl,z[3]);steps+=len(log)
                if kind!='pulse':assert all(a[3]==2*a[0] for a in y)
                if kind=='rest':
                    rest=max(rest,max(abs(v-w) for a,b in zip(hydro(m,y),u) for v,w in zip(a,b)));assert rest<=1e-12
                errors.append([float(sum(abs(a[d]-b[d]) for a,b in zip(y,ref))) for d in (0,3)])
            ok=all(errors[-1][d]<=errors[0][d] for d in (0,1)) if kind!='rest' else True
            rows.append(dict(mask=sorted(mask),kind=kind,errors=errors,rest=rest,convergence_screen=ok))
    m=geometry(2,3,500,MASKS[0]);u,s=init(m,'moving')
    for mesh,stock,dt,n in ((m,s,F(0),2),(m,s,F(1),2),(m,(-F(1),)+s[1:],F(1,1000),2),(geometry(2,3,500,set()),s[:6],F(1,1000),2)):
        try:subcycle(mesh,u[:len(mesh.keys)],stock,dt,n)
        except ValueError:rejects+=1
        else:raise AssertionError('invalid accepted')
    assert nonzero>0
    return dict(cases=rows,steps=steps,exact_or_state_checks=checks,mixed_receipts=mixed,nonzero_mixed_receipts=nonzero,max_cfl=maxcfl,rejections=rejects)

def benchmark():
    m=geometry(2,3,500,MASKS[1]);u,s=init(m,'moving');_,log=subcycle(m,u,s,F(1,4000),32)
    recs=tuple(r for *_,rr,p,cfl in log for r in rr) # corrected below if needed
    def scan():return tuple(tuple(sum((v[d] if j==i else -v[d] if l==i else F(0)) for l,j,v in recs) for d in range(4)) for i in range(len(u)))
    def index():
        out=[[F(0)]*4 for _ in u]
        for i,j,v in recs:
            for d in range(4):
                out[i][d]-=v[d]
                if j is not None:out[j][d]+=v[d]
        return tuple(map(tuple,out))
    pairs=[]
    for k in range(5):
        t={};o={}
        for f in ((scan,index) if k%2==0 else (index,scan)):
            start=time.perf_counter_ns();o[f]=f();t[f]=time.perf_counter_ns()-start
        assert o[scan]==o[index];pairs.append([t[scan],t[index]])
    peaks=[]
    for f in (scan,index):
        tracemalloc.start();f();peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    return dict(receipts=len(recs),pairs_ns=pairs,median_ratio=statistics.median(b/a for a,b in pairs),wins=sum(b<a for a,b in pairs),peaks=peaks)

if __name__=='__main__':print(json.dumps(benchmark() if '--bench' in sys.argv else science(),sort_keys=True))
