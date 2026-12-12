"""Rotating interior on a fixed affine bed. Cross-checked cubic cell averages."""
from fractions import Fraction as F
from math import fsum, hypot

from src.mixed_affine_candidate import prepare
from tools.experiment_m0r184_slope import core, G, H, T
from tools.experiment_m0r199_affine import fixture, KINDS, SLOPES, signature, paired, main
from tools.experiment_m0r200_trajectory import evolve, reach

# Exact integer coordinates and velocities on the predeclared rational fixtures.
L = 150_000_000
V = 16*L
D = 2*981*V*V
H0 = D//5
DEN = (D,D*V,D*V)


def frame(slope, t):
    if slope not in SLOPES or t not in (0,T) or (G,H,T)!=(9.81,.2,.02):
        raise ValueError('fixed reference only')
    dt = F(str(t))
    accel = [-F(981,100)*F(str(s)) for s in slope]
    values = [(x+a*dt**2/2)*L for x,a in zip((2,-2),accel)] + [a*dt*V for a in accel]
    assert all(x.denominator==1 for x in values)
    return tuple(map(int,values))


def moments(x, y, vx, vy):
    """60 times each triangle mean, scaled by DEN. x, y are offsets from C."""
    sx,sy = sum(x),sum(y)
    r2 = [a*a+b*b for a,b in zip(x,y)]
    sr = sum(r2)
    m = sx*sx+sy*sy+sr

    def momentum(u):
        # 60 E[(x²+y²)u] by the cubic barycentric moments.
        xu = sum(a*w for a,w in zip(x,u))
        yu = sum(b*w for b,w in zip(y,u))
        ru = sum(r*w for r,w in zip(r2,u))
        return 20*H0*sum(u)+100*(m*sum(u)+2*(sx*xu+sy*yu+ru))
    return (60*H0+500*m, momentum([vx-b for b in y]),momentum([vy+a for a in x]))


def quadrature(x, y, vx, vy):
    """Independent exact four-node rule with centroid weight -27/48."""
    accum = [0,0,0]
    for weight,w in ((-27,(5,5,5)),(25,(9,3,3)),(25,(3,9,3)),(25,(3,3,9))):
        a = sum(i*j for i,j in zip(x,w))
        b = sum(i*j for i,j in zip(y,w))
        h = 225*H0+100*(a*a+b*b)
        accum[0] += weight*h*15
        accum[1] += weight*h*(15*vx-b)
        accum[2] += weight*h*(15*vy+a)
    den = 48*15**3
    assert all((60*q)%den==0 for q in accum)
    return tuple(60*q//den for q in accum)


def exact(poly, motion):
    """Return 120 × mean × DEN. Grid quadrilaterals must have equal halves."""
    cx,cy,vx,vy = motion
    if len(poly)==4:
        if any(poly[0][k]+poly[2][k] != poly[1][k]+poly[3][k] for k in (0,1)):
            raise ValueError('parallelogram required')
        triangles=(poly[:3],(poly[0],poly[2],poly[3]))
    elif len(poly)==3:
        triangles=(poly,)
    else:
        raise ValueError('geometry')
    acc = [0,0,0]
    for tri in triangles:
        x = [a*(L//2000)-cx for a,b in tri]
        y = [b*(L//2000)-cy for a,b in tri]
        row = moments(x,y,vx,vy)
        assert row == quadrature(x,y,vx,vy)
        for i,q in enumerate(row):
            acc[i] += q
    return tuple((2//len(triangles))*q for q in acc)


def reference(p, slope, t):
    f = frame(slope,t)
    return tuple(tuple(a/(120*b) for a,b in zip(exact(poly,f),DEN))
                 for owner,poly in p.values())


def case(n,kind,slope):
    args,p = fixture(n,kind)
    st = prepare(*args)
    mesh = st.mesh
    assert tuple(p)==tuple(mesh.keys)
    start = reference(p,slope,0)
    truth = reference(p,slope,T)
    end,log = evolve(st,start,slope,T)
    ix = [i for i,k in enumerate(mesh.keys) if core(p[k][1])]
    area = fsum(mesh.areas[i] for i in ix)
    assert area == 4.
    wall = reach(mesh,len(log['steps']),ix)
    def average(fn):
        return fsum(mesh.areas[i]*fn(i) for i in ix)/area
    def distance(u,v):
        return hypot(u[1]-v[1],u[2]-v[2])
    q = average(lambda i:distance(end[i],truth[i]))
    scale = average(lambda i:hypot(*truth[i][1:]))
    change = average(lambda i:distance(truth[i],start[i]))
    parents = {}
    for i in ix:
        parents.setdefault(p[mesh.keys[i]][0],[]).append(i)
    parent = fsum(hypot(*(fsum(mesh.areas[i]*(end[i][j]-truth[i][j]) for i in ids)
                          for j in (1,2))) for ids in parents.values())/area
    return dict(log,n=n,kind=kind,slope=slope,area=area,native=len(ix),cells=len(p),
                h=average(lambda i:abs(end[i][0]-truth[i][0])),q=q,parent_q=parent,
                mean_q=scale,mean_increment=change,relative_q=q/scale,
                relative_increment=q/change,wall=wall,initial=signature(start),truth=signature(truth))


def screen(group):
    assert [r['n'] for r in group]==[8,16,32]
    a,b,c = [r['q'] for r in group]
    no_wall = not any(r['wall']['core_hits'] for r in group)
    passed = no_wall and a>b>c>1e-12 and group[-1]['relative_q']<=.25
    return dict(slope=group[0]['slope'],kind=group[0]['kind'],passed=passed,
                q=[a,b,c],h=[r['h'] for r in group],no_wall=no_wall,
                relative_q=group[-1]['relative_q'],relative_increment=group[-1]['relative_increment'])


def science():
    groups = [[case(n,k,s) for n in (8,16,32)] for s in SLOPES for k in KINDS]
    rows = [r for g in groups for r in g]
    screens = list(map(screen,groups))
    steps = [step for r in rows for step in r['steps']]
    return dict(screens=screens,passed=sum(r['passed'] for r in screens),
                cases=len(rows),steps=len(steps),cells_checked_twice=2*sum(r['cells'] for r in rows),
                max_closure=max(max(z['closure_error'] for z in steps),
                                max(abs(x) for r in rows for x in r['residual'])),
                max_courant=max(z['courant'] for z in steps),min_h=min(z['min_h'] for z in steps),
                wall_hits=sum(r['wall']['core_hits'] for r in rows),outputs=rows)


def fields(p, reuse=False):
    common = reference(p,SLOPES[0],0) if reuse else None
    return tuple((common if reuse else reference(p,s,0),reference(p,s,T)) for s in SLOPES)


def cost():
    _,p = fixture(32,'mixed')
    return dict(paired(lambda mode:fields(p,mode=='reuse'),'full','reuse'),cells=len(p),slopes=SLOPES)


if __name__=='__main__':
    main(science,cost)
