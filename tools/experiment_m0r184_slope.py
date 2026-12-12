"""M184 independent local constant-slope analytic diagnostic; no solver changes."""
import json, sys, time, statistics
from math import fsum, hypot
from src.mixed_mesh_candidate import cells
from src.mixed_hydrostatic_candidate import run
from tools.experiment_m0r128_mixed_terrain import ledger
G,H,T=9.81,.2,.02

def mask(n,kind):
    return {(i,j) for i in range(n) for j in range(n) if kind=='full' or (kind=='mixed' and (i+j)%2==0)}

def core(poly):
    return all(2000<=x<=6000 and -6000<=y<=-2000 for x,y in poly)

def metrics(p,mesh,end,q,*,indexed=True):
    def selected():
        if indexed:return tuple(i for i,k in enumerate(mesh.keys) if core(p[k][1]))
        return tuple(i for i,k in enumerate(mesh.keys) if core(next(v[1] for key,v in p.items() if key==k)))
    ix=selected(); a=fsum(mesh.areas[i] for i in ix);assert a==4.
    h=fsum(mesh.areas[i]*abs(end[i][0]-H) for i in ix)/a
    qe=fsum(mesh.areas[i]*hypot(end[i][1]-q[0],end[i][2]-q[1]) for i in ix)/a
    groups={}
    for i in ix: groups.setdefault(p[mesh.keys[i]][0],[]).append(i)
    pe=fsum(hypot(*(fsum(mesh.areas[i]*(end[i][k+1]-q[k]) for i in ids) for k in (0,1))) for ids in groups.values())/a
    return dict(core_count=len(ix),area=a,h_error=h,q_error=qe,parent_q_error=pe,relative_q_error=qe/hypot(*q)),ix

def fixture(n,kind,slope):
    r=mask(n,kind);p=cells(n,n,4000//n,r);z=tuple(fsum(slope[0]*x+slope[1]*y for x,y in poly)/(2000*len(poly)) for _,poly in p.values());u=((H,0.,0.),)*len(p)
    mesh,end,t,hist=run(n,n,4000//n,r,u,z,T);assert t==T
    q=tuple(-G*H*s*T for s in slope);return p,mesh,end,q,u,z,hist

def case(n,kind,slope):
    p,m,e,q,u,z,hist=fixture(n,kind,slope);result,ix=metrics(p,m,e,q);assert (result,ix)==metrics(p,m,e,q,indexed=False)
    wall={i for i,j,_,_ in m.faces if j is None};affected=set(wall)
    for _ in range(len(hist)-1):
        affected|={j for i,j,_,_ in m.faces if j is not None and i in affected}|{i for i,j,_,_ in m.faces if j is not None and j in affected}
    assert not set(ix)&affected,('boundary stencil',n,kind,len(hist))
    return dict(n=n,kind=kind,slope=slope,analytic_q=q,metrics=result,ledger=ledger(m,u,e,hist),wall_affected=len(affected),bed=z,final=e,history=hist)

def science():
    cases=[case(n,k,s) for s in ((.04,0.),(.04,.03)) for k in ('square','full','mixed') for n in (8,16,32)]
    screens=[]
    for i in range(0,len(cases),3):
        seq=cases[i:i+3];err=[v['metrics']['q_error'] for v in seq];rel=seq[-1]['metrics']['relative_q_error'];screens.append(dict(kind=seq[0]['kind'],slope=seq[0]['slope'],q_errors=err,finest_relative=rel,passed=err[0]>err[1]>err[2] and rel<=.25))
    return dict(cases=cases,screens=screens,scope='local fully wet fixed slope; no original gate promotion')

def cost():
    p,m,e,q,*_=fixture(32,'mixed',(.04,.03));ref=metrics(p,m,e,q,indexed=False);assert ref==metrics(p,m,e,q)
    pairs=[]
    for i in range(5):
        row={}
        for v in ((False,True) if i%2==0 else (True,False)):
            t=time.perf_counter_ns();out=[metrics(p,m,e,q,indexed=v) for _ in range(3)];row[str(v)]=time.perf_counter_ns()-t;assert all(x==ref for x in out)
        pairs.append(row)
    ratios=[r['True']/r['False'] for r in pairs];med=statistics.median(ratios);faster=sum(x<1 for x in ratios)
    return dict(pairs_ns=pairs,median_ratio=med,faster_pairs=faster,calls_per_arm=3,adopted=med<=.9 and faster>=4,scope='diagnostic key lookup, not solver')
if __name__=='__main__':print(json.dumps(cost() if sys.argv[1:]==['cost'] else science(),sort_keys=True,separators=(',',':'),allow_nan=False))
