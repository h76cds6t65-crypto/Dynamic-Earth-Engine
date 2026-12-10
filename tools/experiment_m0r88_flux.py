import json, math, random
from src.mixed_flux_candidate import Frame,rotated,shared
from src.mixed_mesh_candidate import cells,edge_index
from src.swe_2d_candidate import axis_face
from tools.experiment_m0r87_mixed import cases

G=9.81

def oracle(l,r,n):
    # Direct global tensor contraction, independent of normal/tangent implementation.
    def one(u):
        h,x,y=u; q=x*n[0]+y*n[1]; p=.5*G*h*h
        return (q,(q*x/h if h else 0.)+p*n[0],(q*y/h if h else 0.)+p*n[1]),(abs(q/h) if h else 0.)+math.sqrt(G*h)
    a,s=one(l); b,t=one(r); v=max(s,t)
    return tuple(.5*(x+y-v*(j-i)) for x,y,i,j in zip(a,b,l,r))

def close(a,b):
    for x,y in zip(a,b):
        assert math.isfinite(x) and math.isfinite(y) and abs(x-y)<=2e-12+2e-12*max(abs(x),abs(y)),(a,b)
    return max(abs(x-y) for x,y in zip(a,b))

def states():
    rng=random.Random(8802)
    out=[(0.,0.,0.),(.5,0.,0.),(.5,.4,-.2),(1e-8,2e-8,-1e-8),(2.,-1.,.7)]
    for _ in range(15):
        h=10**rng.uniform(-6,1); out.append((h,h*rng.uniform(-2,2),h*rng.uniform(-2,2)))
    return out

def rotate_state(u,c,s): return (u[0],c*u[1]-s*u[2],s*u[1]+c*u[2])

def experiment():
    ss=states(); errors=dict(oracle=0.,reversal=0.,axis=0.,rotation=0.,equal=0.,closure=0.); count=axis_count=rot_count=0
    for k in range(24):
        angle=k*math.pi/12; n=(math.cos(angle),math.sin(angle)); f=Frame.from_normal(*n); n=(f.nx,f.ny)
        for l in ss:
            for r in ss:
                x=rotated(l,r,f); count+=1
                errors['oracle']=max(errors['oracle'],close(x,oracle(l,r,n)))
                errors['reversal']=max(errors['reversal'],close(x,tuple(-v for v in rotated(r,l,Frame.from_normal(-n[0],-n[1])))))
                c,s=math.cos(.37),math.sin(.37); nr=Frame.from_normal(c*n[0]-s*n[1],s*n[0]+c*n[1])
                errors['rotation']=max(errors['rotation'],close(rotate_state(x,c,s),rotated(rotate_state(l,c,s),rotate_state(r,c,s),nr))); rot_count+=1
                if l==r: errors['equal']=max(errors['equal'],close(x,oracle(l,l,n)))
                if k in (0,6):
                    ax=0 if k==0 else 1; af=Frame.from_normal(1-ax,ax)
                    a,b=axis_face(l,r,0.,0.,G,ax); errors['axis']=max(errors['axis'],close(rotated(l,r,af),a),close(a,b)); axis_count+=1
    edge_count=interior=cell_count=0; uniform=(.3,.12,-.08)
    for name,rows,cols,side,mask in cases():
        p=cells(rows,cols,side,mask); es=edge_index(p); accum={i:[[],[],[]] for i in p}
        for _,owners in es.items():
            i,a,b=owners[0]; frame=Frame.from_edge(a,b); length=math.hypot(b[0]-a[0],b[1]-a[1])/2000
            f,rev=shared(uniform,uniform,frame); edge_count+=1
            for k in range(3): accum[i][k].append(f[k]*length)
            if len(owners)==2:
                j,c,d=owners[1]; interior+=1
                assert all(x+y==0 for x,y in zip(f,rev))
                close(rev,rotated(uniform,uniform,Frame.from_edge(c,d)))
                for k in range(3): accum[j][k].append(rev[k]*length)
        for v in accum.values():
            res=tuple(math.fsum(a) for a in v); assert max(map(abs,res))<=2e-12; errors['closure']=max(errors['closure'],max(map(abs,res))); cell_count+=1
    p=cells(10,10,500,{(r,c) for r in range(10) for c in range(10) if abs(c-(r//2+2))<=1}); es=edge_index(p)
    edges=[(v[0][1],v[0][2]) for v in es.values()]; frames=[Frame.from_edge(*e) for e in edges]
    direct=[]; cached=[]
    for k in range(20):
        l,r=ss[k],ss[(k+1)%len(ss)]
        direct.extend(rotated(l,r,Frame.from_edge(*e)) for e in edges)
        cached.extend(rotated(l,r,f) for f in frames)
    assert direct==cached
    return dict(screen='PASS_BOUNDED_FLAT_FLUX',pairs=count,axis_pairs=axis_count,rotation_pairs=rot_count,states=len(ss),angles=24,mesh_cases=21,mesh_edges=edge_count,interior_edges=interior,closure_cells=cell_count,max_errors=errors,cache=dict(flux_calls=len(direct),direct_normalizations=len(direct),cached_normalizations=len(frames),exact=True))

if __name__=='__main__': print(json.dumps(experiment(),sort_keys=True,indent=2,allow_nan=False))
