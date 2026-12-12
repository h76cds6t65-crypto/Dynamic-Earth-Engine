import json,statistics,time,sys
from math import fsum
from src.mixed_mesh_candidate import cells,edge_index
from src.mixed_exchange_candidate import run as flat_run
from src.mixed_hydrostatic_candidate import run,rates
G=9.81

def fixture(rows,cols,mask,kind):
    p=cells(rows,cols,500,mask);z=[];u=[]
    for k,(_,poly) in p.items():
        x=fsum(x for x,y in poly)/len(poly);y=fsum(y for x,y in poly)/len(poly)
        if kind=='original':b=0. if x<1000 else .1
        elif kind=='stair':b=.03*(int(x//1000)%3)+.02*(int(-y//1000)%2)
        elif kind=='island':b=.27 if (int(x//1000)+int(-y//1000))%3==0 else .06
        elif kind=='wet':b=.11+.07*(x/(cols*1000))+.01*(y/(rows*1000))
        elif kind=='flat':b=0.
        else:raise ValueError(kind)
        h=max(.2-b,0.);z.append(b);u.append((h,0.,0.))
    return tuple(u),tuple(z),p

def ledger(mesh,initial,final,hist):
    m=lambda u,k:fsum(v[k]*a for v,a in zip(u,mesh.areas))
    wall=tuple(fsum(x[6][k] for x in hist) for k in (0,1));bed=tuple(fsum(x[7][k] for x in hist) for k in (0,1))
    residual=(m(final,0)-m(initial,0),*(m(final,k+1)-m(initial,k+1)-wall[k]-bed[k] for k in (0,1)))
    assert max(map(abs,residual))<=1e-12
    assert all(v[0]>=0 for x in hist for v in x[4]);assert max(x[2] for x in hist)<=.350000000000001
    return dict(residual=residual,wall=wall,bed=bed,max_cfl=max(x[2] for x in hist),steps=len(hist),min_h=min(v[0] for x in hist for v in x[4]))

def rest(rows,cols,mask,kind,duration):
    u,z,p=fixture(rows,cols,mask,kind);mesh,end,t,hist=run(rows,cols,500,mask,u,z,duration);assert t==duration
    err=max(abs(a[0]-b[0]) for a,b in zip(u,end));q=max(abs(v) for a in end for v in a[1:]);assert err<=1e-12 and q<=1e-12
    # Analytic per-face pressure vector using original integer directed edge, not solver rotation.
    ix={k:i for i,k in enumerate(p)};_,f=rates(mesh,u,z,G);maxerr=0.
    for owners,row in zip(edge_index(p).values(),f,strict=True):
        k,a,b=owners[0];i,j,L,l,r=row;assert ix[k]==i
        normal=((b[1]-a[1])/2000,(a[0]-b[0])/2000)
        for v,cell in ((l,i),(r,j if j is not None else i)):
            expected=(0.,*(.5*G*u[cell][0]**2*n for n in normal));got=tuple(L*x for x in v)
            maxerr=max(maxerr,*(abs(x-y) for x,y in zip(expected,got)));assert maxerr<=1e-12
    return dict(kind=kind,rows=rows,cols=cols,refined=len(mask),duration=duration,h_drift=err,q_drift=q,pressure_error=maxerr,ledger=ledger(mesh,u,end,hist),initial=u,bed=z,final=end,history=hist)

def dynamic(rows,cols,mask,kind):
    u,z,_=fixture(rows,cols,mask,kind);u=tuple((h+.04*(i%4==0),0.,0.) for i,(h,_,_) in enumerate(u));mesh,end,t,hist=run(rows,cols,500,mask,u,z,.1);assert t==.1
    assert any(a[0]!=0 for step in hist for _,j,a,b in step[5] if j is not None)
    if kind=='flat':
        m,e,t0,h0,_=flat_run(rows,cols,500,mask,u,.1);assert (mesh,end,t)==(m,e,t0);assert tuple(x[:5] for x in hist)==tuple(x[:5] for x in h0);assert tuple(tuple((i,j,a) for i,j,a,b in x[5]) for x in hist)==tuple(x[5] for x in h0)
    return dict(kind=kind,refined=len(mask),ledger=ledger(mesh,u,end,hist),initial=u,bed=z,final=end,history=hist)

def science():
    masks=[set(),{(i,j) for i in range(4) for j in range(5)}, {(i,j) for i in range(4) for j in range(5) if (i+j)%2==0}]
    r=[rest(2,2,m,'original',.1) for m in (set(),{(0,0),(1,1)})]
    r.extend(rest(4,5,m,k,.1) for m in masks for k in ('stair','island','wet'))
    r.append(rest(4,5,{(i,2) for i in range(4)},'island',.1));assert len(r)==12
    d=[dynamic(4,5,m,k) for m in (set(),masks[2]) for k in ('flat','stair')]
    controls=[rest(2,2,m,'original',.01) for m in (set(),{(0,0),(1,1)})]
    return dict(rest=r,dynamic=d,original_duration=controls,scope='fixed bed only, no moving bed, no W14 admission')

def cost():
    mask={(i,j) for i in range(8) for j in range(8) if (i+j)%2==0};u,z,_=fixture(8,8,mask,'stair');u=tuple((h+.03*(i%5==0),0.,0.) for i,(h,_,_) in enumerate(u));args=8,8,500,mask,u,z,.2
    ref=run(*args,cached=False);assert ref==run(*args,cached=True);pairs=[]
    for i in range(5):
        row={}
        for c in ((False,True) if i%2==0 else (True,False)):
            t=time.perf_counter_ns();out=[run(*args,cached=c) for _ in range(3)];row[str(c)]=time.perf_counter_ns()-t;assert all(v==ref for v in out)
        pairs.append(row)
    ratio=[p['True']/p['False'] for p in pairs];med=statistics.median(ratio);faster=sum(x<1 for x in ratio)
    return dict(pairs_ns=pairs,median_ratio=med,faster_pairs=faster,screen=med<=.9 and faster>=4,steps=len(ref[3]),cells=len(ref[0].keys),runs_per_arm=3)
if __name__=='__main__':print(json.dumps(cost() if sys.argv[1:]==['cost'] else science(),sort_keys=True,separators=(',',':'),allow_nan=False))
