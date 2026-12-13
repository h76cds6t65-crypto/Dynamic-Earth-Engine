"""M224 prescribed time-dependent bed; unchanged M199/M200 operators."""
import json,sys
from math import fsum,hypot
from tools.experiment_m0r199_affine import fixture,prepare,step,audit,signature,paired,field
from tools.experiment_m0r200_trajectory import reach
from tools.experiment_m0r184_slope import core,G,H
T=.002
PAIRS=(((.04,.03),(-.08,.025)),((-.03,.04),(.015,-.07)))

def slope(a,b,t,law):
    x=t/T
    return tuple(v+w*x*x for v,w in zip(a,b)) if law=='quad' else tuple(v*(1-2*x) for v in a)

def mean_slope(a,b,t0,t1,law):
    # Integral of polynomial using endpoints, avoiding cancellation at small dt.
    x,y=t0/T,t1/T
    return tuple(v+w*(x*x+x*y+y*y)/3 for v,w in zip(a,b)) if law=='quad' else tuple(v*(1-x-y) for v in a)

def exact(a,b,t,law):
    x=t/T
    return tuple(-G*H*t*(v+w*x*x/3) for v,w in zip(a,b)) if law=='quad' else tuple(-G*H*t*v*(1-x) for v in a)

def indices(p,mesh):
    ix=tuple(i for i,k in enumerate(mesh.keys) if core(p[k][1]))
    assert fsum(mesh.areas[i] for i in ix)==4.
    return ix

def run(st,p,a,b,law,mode,steps):
    u=((H,0.,0.),)*len(st.mesh.keys); initial=u; logs=[]; ix=indices(p,st.mesh)
    t=0.
    for k in range(steps):
        end=T*(k+1)/steps; dt=end-t
        s=slope(a,b,t if mode=='left' else (t+end)/2,law)
        r=step(st,u,s,dt); assert r[0]==dt
        rec=audit(st.mesh,u,s,r)
        # Independent physical impulse on the uniform analytic reference, not the numerical wall region.
        m=mean_slope(a,b,t,end,law)
        q0,q1=exact(a,b,t,law),exact(a,b,end,law)
        assert max(abs(q1[i]-q0[i]+G*H*dt*m[i]) for i in range(2))<=1e-15
        logs.append(dict(rec, sampled=s, exact_mean=m, receipt_sha=signature(r)))
        u=r[2];t=end
    w=reach(st.mesh,steps,ix);assert w['core_hits']==0
    truth=exact(a,b,T,law)
    h=max(abs(u[i][0]-H) for i in ix)
    q=fsum(st.mesh.areas[i]*hypot(u[i][1]-truth[0],u[i][2]-truth[1]) for i in ix)/4
    closure=[]
    for k in range(3):
        delta=fsum(v[k]*ar for v,ar in zip(u,st.mesh.areas))-fsum(v[k]*ar for v,ar in zip(initial,st.mesh.areas))
        if k: delta-=fsum(r[key][k-1] for r in logs for key in ('bed','wall'))
        closure.append(delta)
    assert h<=1e-12 and max(map(abs,closure))<=1e-12
    return dict(a=a,b=b,law=law,mode=mode,steps=steps,h=h,q=q,truth=truth,wall=w,closure=closure,logs=logs,final=u)

def screen(rows):
    left=[x['q'] for x in rows if x['mode']=='left'];mid=[x['q'] for x in rows if x['mode']=='mid']
    assert len(left)==len(mid)==3
    ref=hypot(*rows[0]['truth'])
    strict=lambda x:x[0]>x[1]>x[2]
    passed=strict(left) and (strict(mid) and mid[-1]<left[-1] and mid[-1]/ref<=.03 if rows[0]['law']=='quad' else max(mid)<=1e-12)
    return dict(law=rows[0]['law'],a=rows[0]['a'],left=left,mid=mid,ref=ref,passed=passed)

def science():
    cases=[];screens=[];controls=[]
    for kind in ('square','mixed'):
        args,p=fixture(32,kind);st=prepare(*args)
        for a,b in PAIRS:
            for law in ('quad','reverse') if kind=='mixed' else ('quad',):
                rows=[run(st,p,a,b,law,m,n) for m in ('left','mid') for n in (1,2,4)]
                cases.extend(dict(r,kind=kind) for r in rows);screens.append(dict(screen(rows),kind=kind))
        if kind=='mixed':
            for s in ((0.,0.),(.04,.03)):
                u=field(p,s,'lake');r=step(st,u,s,T/4); audit(st.mesh,u,s,r)
                drift=max(abs(v-w) for x,y in zip(u,r[2]) for v,w in zip(x,y));assert drift<=1e-12
                controls.append(dict(s=s,drift=drift,receipt=signature(r)))
    return dict(runs=len(cases),steps=sum(r['steps'] for r in cases),controls=controls,screens=screens,
                max_h=max(r['h'] for r in cases),max_ledger=max(abs(v) for r in cases for v in r['closure']),
                max_stage=max(l['closure_error'] for r in cases for l in r['logs']),
                min_h=min(l['min_h'] for r in cases for l in r['logs']),max_cfl=max(l['courant'] for r in cases for l in r['logs']),cases=cases)

def cost():
    args,p=fixture(32,'mixed');st=prepare(*args);ix=indices(p,st.mesh)
    def work(mode):
        out=[]
        for a,b in PAIRS:
            for law in ('quad','reverse'):
                for k in range(4):
                    t0,t1=k*T/4,(k+1)*T/4
                    m=mean_slope(a,b,t0,t1,law) if mode=='once' else None
                    out.append(tuple(tuple(-G*H*(t1-t0)*v*st.mesh.areas[i] for v in (m if m is not None else mean_slope(a,b,t0,t1,law))) for i in ix))
        return tuple(out)
    return paired(work,'repeated','once')

if __name__=='__main__':
    print(json.dumps(cost() if sys.argv[1:]==['cost'] else science(),sort_keys=True,separators=(',',':'),allow_nan=False))
