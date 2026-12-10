import json,math
from src.mixed_mesh_candidate import cells
from src.mixed_exchange_candidate import run
from tools.experiment_m0r89_exchange import total
G=9.81; H=.1; C=math.sqrt(G*H); T=.25

def area(p):
    return abs(math.fsum(x*v-y*u for (x,y),(u,v) in zip(p,p[1:]+p[:1])))/2 if len(p)>=3 else 0.
def clip(p,n,b,above):
    out=[]
    for a,z in zip(p,p[1:]+p[:1]):
        da=n[0]*(a[0]-2)+n[1]*(a[1]+2)-b; dz=n[0]*(z[0]-2)+n[1]*(z[1]+2)-b
        if (da>=0 if above else da<=0):out.append(a)
        if (da<0<dz) or (dz<0<da):
            f=da/(da-dz);out.append(tuple(x+f*(y-x) for x,y in zip(a,z)))
    return out
def integral(p,f):
    ans=[]
    for j in range(1,len(p)-1):
        v=[p[0],p[j],p[j+1]]; a=area(v)
        if not a:continue
        bary=[((1/3,1/3,1/3),-27/48),((.6,.2,.2),25/48),((.2,.6,.2),25/48),((.2,.2,.6),25/48)]
        ans.append(a*math.fsum(w*f(tuple(math.fsum(b[k]*v[k][d] for k in range(3)) for d in range(2))) for b,w in bary))
    return math.fsum(ans)
def reference(p,n,t):
    a=area(p)
    if not t:return H*area(clip(p,n,0,False))/a,0.,0.
    wet=clip(p,n,-C*t,False); fan=clip(clip(p,n,-C*t,True),n,2*C*t,False)
    def hv(z):
        s=(n[0]*(z[0]-2)+n[1]*(z[1]+2))/t
        return ((2*C-s)/3)**2/G,2*(C+s)/3
    h=(H*area(wet)+integral(fan,lambda z:hv(z)[0]))/a
    q=integral(fan,lambda z:math.prod(hv(z)))/a
    return h,q*n[0],q*n[1]
def mask(n,kind,normal):
    if kind=='coarse':return set()
    return {(r,c) for r in range(n) for c in range(n) if kind=='full' or abs(normal[0]*((c+.5)*4/n-2)+normal[1]*(2-(r+.5)*4/n))<=.375}
def fixture(n,kind,angle):
    normal=(1.,0.) if angle==0 else (math.sqrt(.5),math.sqrt(.5))
    m=mask(n,kind,normal); p=cells(n,n,4000//n,m)
    polys=tuple(tuple((x/2000,y/2000) for x,y in poly) for _,poly in p.values())
    return normal,m,polys,tuple(reference(poly,normal,0.) for poly in polys)
def case(n,kind,angle,common=False):
    normal,m,polys,ini=fixture(n,kind,angle)
    mesh,end,t,hist,_=run(n,n,4000//n,m,ini,T)
    lo,hi=(1.,3.) if common else (.75,3.25)
    core=[i for i,p in enumerate(polys) if all(lo<=x<=hi and -hi<=y<=-lo for x,y in p)]
    ref={i:reference(polys[i],normal,T) for i in core}; a=math.fsum(mesh.areas[i] for i in core)
    dh=math.fsum(mesh.areas[i]*abs(end[i][0]-ref[i][0]) for i in core)/(a*H)
    dq=math.fsum(mesh.areas[i]*math.hypot(end[i][1]-ref[i][1],end[i][2]-ref[i][2]) for i in core)/(a*H*C)
    wet=math.fsum(mesh.areas[i] for i in core if (end[i][0]>.01*H)!=(ref[i][0]>.01*H))
    before,after=total(mesh,ini),total(mesh,end)
    wall=tuple(math.fsum(-v[k] for *_,tr in hist for i,j,v in tr if j is None) for k in range(3))
    res=tuple(b-a-w for a,b,w in zip(before,after,wall)); cfl=max(x[2] for x in hist)
    assert t==T and cfl<=.4 and max(map(abs,res))<=1e-12 and min(v[0] for v in end)>=0
    assert abs(before[0]-.8)<=1e-12
    return dict(n=n,mode=kind,angle=angle,cells=len(end),core_cells=len(core),core_area_m2=a,steps=len(hist),faces=len(mesh.faces),face_evaluations=len(mesh.faces)*len(hist),depth_l1=dh,discharge_l1=dq,threshold_disagree_m2=wet,residual=res,cfl=cfl,initial_volume=before[0],final_volume=after[0],min_depth=min(v[0] for v in end))
def experiment(common=False):
    cases=[]; series=[]
    for angle in (0,45):
        for kind in ('coarse','full','strip'):
            rows=[case(n,kind,angle,common) for n in (8,16,32)];cases+=rows
            d=[r['depth_l1'] for r in rows];q=[r['discharge_l1'] for r in rows]
            passed=d[0]>d[1]>d[2] and q[0]>q[1]>q[2] and max(d[-1],q[-1])<=.15
            series.append(dict(angle=angle,mode=kind,depth=d,discharge=q,passed=passed))
    return dict(screen='PASS_BOUNDED' if all(s['passed'] for s in series) else 'PARTIAL_FAIL_BOUNDED',cases=cases,series=series)
if __name__=='__main__':
    import sys
    print(json.dumps(experiment('--common' in sys.argv),sort_keys=True,indent=2,allow_nan=False))
