import math,json,random
from scipy.integrate import dblquad
from src import cube_topology_candidate as cube
from src import e004_cube_area as area
from src.ellipsoid_area_candidate import area as rect
A=6378137.; F=1/298.257223563; B=A*(1-F); E=math.sqrt(F*(2-F)); TOL=1e-10
TOTAL=2*math.pi*A*A*(1+(1-E*E)*math.atanh(E)/E)
LEVELS=(1,2,4,8,16,32)
def rel(x,y):return abs(x-y)/y

def independent(n,c):
    f,i,j=c; w,U,V=cube.FRAMES[f]; D=(1/A**2,1/A**2,1/B**2)
    def integrand(v,u):
        q=[w[k]+u*U[k]+v*V[k] for k in range(3)]
        s=math.sqrt(sum(d*x*x for d,x in zip(D,q)))
        def derivative(t):
            r=sum(d*x*y for d,x,y in zip(D,q,t))
            return [y/s-x*r/s**3 for x,y in zip(q,t)]
        p,t=derivative(U),derivative(V)
        return math.sqrt(sum((p[(k+1)%3]*t[(k+2)%3]-p[(k+2)%3]*t[(k+1)%3])**2 for k in range(3)))
    val,err=dblquad(integrand,-1+2*i/n,-1+2*(i+1)/n,lambda _: -1+2*j/n,lambda _: -1+2*(j+1)/n,epsabs=1e-2,epsrel=1e-12)
    return val,err

def sphere_exact(n,c):
    _,i,j=c
    def g(u,v):return math.atan2(u*v,math.sqrt(1+u*u+v*v))
    l,r=-1+2*i/n,-1+2*(i+1)/n; s,t=-1+2*j/n,-1+2*(j+1)/n
    return A*A*(g(r,t)-g(l,t)-g(r,s)+g(l,s))

def science():
    rng=random.Random(259004); grids=[]; refs=[]; vals={}; count=0
    for n in LEVELS:
        cs=list(cube.cells(n)); v=area.batch(n,cached=True); assert all(math.isfinite(x) and x>0 for x in v)
        vals[n]=dict(zip(cs,v)); sphere=area.batch(n,sphere=True,cached=True)
        g=rel(math.fsum(v),TOTAL); gs=rel(math.fsum(sphere),4*math.pi*A*A)
        es=max(rel(x,sphere_exact(n,c)) for c,x in zip(cs,sphere)); assert max(g,gs,es)<=TOL,(n,g,gs,es)
        for c in rng.sample(cs,4):
            ref,unc=independent(n,c); e=rel(vals[n][c],ref); assert e<=TOL and unc/ref<=TOL,(n,c,e,unc/ref); refs.append([n,c,vals[n][c],ref,unc,e])
        if n<=8: assert cube.direct(n)==cube.oracle(n)
        grids.append(dict(n=n,cells=len(cs),area_m2=math.fsum(v),global_rel=g,sphere_global_rel=gs,sphere_cell_max_rel=es,min_m2=min(v),max_m2=max(v)));count+=len(cs)
    splits=[]
    for n in LEVELS[:-1]:
        errs=[rel(math.fsum(vals[2*n][f,2*i+a,2*j+b] for a in (0,1) for b in (0,1)),x) for (f,i,j),x in vals[n].items()];assert max(errs)<=TOL; splits.append([n,len(errs),max(errs)])
    wrong_equal=max(rel(TOTAL/len(vals[32]),x) for x in vals[32].values()); wrong_sphere=rel(4*math.pi*A*A,TOTAL); assert min(wrong_equal,wrong_sphere)>TOL
    geodetic=rect(-90000000,90000000,-180000000,360000000); assert rel(geodetic,TOTAL)<=TOL
    return dict(reference_total_m2=TOTAL,geodetic_total_m2=geodetic,grids=grids,cells=count,reference_rows=refs,max_reference_rel=max(r[-1] for r in refs),splits=splits,wrong_equal_max_rel=wrong_equal,wrong_sphere_rel=wrong_sphere,topology_cells=sum(6*n*n for n in LEVELS if n<=8))
if __name__=='__main__':print(json.dumps(science(),sort_keys=True,allow_nan=False))
