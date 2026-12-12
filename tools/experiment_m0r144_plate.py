import json,random,statistics,time,sys,math
from src.plate_rotation_candidate import step
from src.deep_frame_reference import Stamp,EPOCH
from src.globe_land_candidate import RADIUS_M


def stamp(n): return Stamp(EPOCH,n)
def vector(rng):
    p=[rng.uniform(-1,1) for _ in range(3)];n=math.hypot(*p)
    return tuple(x/n for x in p)


def fixture(rng,n=12):
    return ('synthetic-body-fixed',True,vector(rng),rng.uniform(-1,1),stamp(0),stamp(10**9),tuple(vector(rng) for _ in range(n)))


def reference(p,a,t):
    # Quaternion sandwich, independent of Rodrigues coefficient computation.
    q=(math.cos(t/2),*(math.sin(t/2)*x for x in a))
    def mul(x,y):
        w,i,j,k=x;v,b,c,d=y
        return (w*v-i*b-j*c-k*d,w*b+i*v+j*d-k*c,w*c-i*d+j*v+k*b,w*d+i*c-j*b+k*v)
    return mul(mul(q,(0,*p)),(q[0],*(-x for x in q[1:])))[1:]


def science():
    rng=random.Random(144);args=[fixture(rng) for _ in range(200)]
    args += [('synthetic-body-fixed',True,(0,0,1),r,stamp(0),stamp(10**9),((1,0,0),(-1,0,0),(0,0,1),(0,0,-1))) for r in (0,.1,-.1)]
    rows=[];err=norm=dot=inv=vel=0
    for a in args:
        got=step(*a,shared=False);assert got==step(*a,shared=True)
        axis,rate=a[2:4];ps=a[-1]
        for p,(q,v) in zip(ps,got['rows']):
            ref=reference(p,axis,rate);err=max(err,math.dist(q,ref));norm=max(norm,abs(math.hypot(*q)-1));inv=max(inv,math.dist(reference(q,axis,-rate),p))
            # Quaternion time derivative by exact quarter-turn of perpendicular component.
            t=reference(q,axis,math.pi/2);d=sum(x*y for x,y in zip(axis,q));expected=tuple(rate*(x-d*y) for x,y in zip(t,axis));vel=max(vel,math.dist(tuple(x/RADIUS_M for x in v),expected))
        for p,b in zip(ps,ps[1:]):
            i=ps.index(p);j=ps.index(b);q=got['rows'][i][0];r=got['rows'][j][0];dot=max(dot,abs(sum(x*y for x,y in zip(p,b))-sum(x*y for x,y in zip(q,r))))
        rows.append(dict(axis=axis,rate=rate,points=ps,result=got))
    assert max(err,norm,dot,inv,vel)<=2e-12
    return dict(cases=len(rows),markers=sum(len(a[-1]) for a in args),max_error=err,max_norm=norm,max_dot=dot,max_inverse=inv,max_velocity=vel,rows=rows)


def cost():
    rng=random.Random(145);a=fixture(rng,512);ref=step(*a,shared=False);pairs=[]
    for i in range(5):
        p={}
        for shared in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(100): assert step(*a,shared=shared)==ref
            p[str(shared)]=time.perf_counter_ns()-t
        pairs.append(p)
    ratios=[p['True']/p['False'] for p in pairs];return dict(pairs_ns=pairs,median_ratio=statistics.median(ratios),faster=sum(r<1 for r in ratios),calls=100,markers_per_call=512,adopt=statistics.median(ratios)<=.95 and sum(r<1 for r in ratios)>=4)

if __name__=='__main__':print(json.dumps(cost() if 'cost' in sys.argv else science(),sort_keys=True,separators=(',',':')))
