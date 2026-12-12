import gc, math, random, statistics, sys, time, tracemalloc
from src.m0 import canonical, digest
from src.curved_membership_candidate import lookup
from src.rotated_support_candidate import image
from tools.experiment_m0r191_rotation import cases, case, Z, Y
from tools.experiment_m0r144_plate import reference, vector


def point(lat,lon,axis,angle):
    a,b=math.radians(lat/1000),math.radians(lon/1000)
    p=(0.,0.,math.copysign(1.,lat)) if abs(lat)==90000 else (math.cos(a)*math.cos(b),math.cos(a)*math.sin(b),math.sin(a))
    q=reference(p,axis,angle)
    norm=math.hypot(*q)
    return tuple(x/norm for x in q)


def oracle(rect,lat,lon):
    # Enumerate original angular intersections independently, using exact
    # integer millidegrees; no inverse rotation or candidate view.
    s,n,w,width=rect
    expected=[];i=0
    for r in range(max(0,(s+90000)//2000),min(90,(n+89999)//2000+1)):
        a,b=max(s,r*2000-90000),min(n,r*2000-88000)
        if a>=b: continue
        for c in range(180):
            cell=r*180+c;x=c*2000-180000
            for shift in (0,360000):
                u,v=max(x,w-shift),min(x+2000,w+width-shift)
                if u>=v: continue
                if a<=lat<=b:
                    if abs(lat)==90000:
                        expected.append((i,cell,'polar_band'))
                    else:
                        offset=(lon-u)%360000
                        if offset<=v-u:
                            expected.append((i,cell,'edge_band' if lat in (a,b) or offset in (0,v-u) else 'interior'))
                i+=1
    return tuple(expected)


def queries(args):
    s,n,w,width=args[1]; coords=set()
    v=image(*args,shared=True)
    for _,(a,b,u,e),_ in v['fragments']:
        for lat in (a,(a+b)//2,b):
            for lon in (u,(u+e)//2,e): coords.add((lat,lon))
    for lat in (s-1,s,n,n+1,(s+n)//2):
        for lon in (w-1,w,w+width,w+width+1):
            if -90000<=lat<=90000:coords.add((lat,lon))
    return sorted(coords)


def science():
    args_list=list(cases())+[case((-90000,-88000,179000,3000),Y,math.pi/4,900),case((88000,90000,-180000,360000),Z,.3,901)]
    rows=[];counts={'empty':0,'multi':0,'polar':0,'edge':0,'interior':0,'queries':0}
    for args in args_list:
        coords=queries(args); points=tuple(point(a,b,args[5],args[6]*2) for a,b in coords)
        got=lookup(args,points);assert got==lookup(args,points,indexed=True)
        for (a,b),hit in zip(coords,got):
            expected=oracle(args[1],a,b)
            assert hit==expected,(args[1],a,b,hit,expected)
            counts['queries']+=1;counts['empty']+=not hit;counts['multi']+=len(hit)>1
            for name,label in [('polar','polar_band'),('edge','edge_band'),('interior','interior')]:counts[name]+=any(x[2]==label for x in hit)
        rows.append({'rectangle':args[1],'axis':args[5],'rate':args[6],'coordinates':coords,'hits':got})
    return dict(cases=len(rows),counts=counts,rows=rows)


def cost():
    args=case((-20000,20000,160000,40000),(.6,0.,.8),.47)
    rng=random.Random(206);points=tuple(point(rng.randint(-25000,25000),rng.randint(155000,205000),args[5],args[6]*2) for _ in range(800))
    ref=lookup(args,points);pairs=[];peaks={}
    for i in range(5):
        row={}
        for mode in ((False,True) if i%2==0 else (True,False)):
            gc.collect(); t=time.perf_counter_ns(); got=lookup(args,points,indexed=mode);row[str(mode)]=time.perf_counter_ns()-t;assert got==ref
        pairs.append(row)
    for mode in (False,True):
        gc.collect();tracemalloc.start();got=lookup(args,points,indexed=mode);peaks[str(mode)]=tracemalloc.get_traced_memory()[1];tracemalloc.stop();assert got==ref
    ratios=[r['True']/r['False'] for r in pairs];median=statistics.median(ratios);wins=sum(r<1 for r in ratios)
    return dict(pairs_ns=pairs,peak_bytes=peaks,median_ratio=median,wins=wins,queries=800,fragments=400,adopt=median<=.95 and wins>=4 and peaks['True']<=1.05*peaks['False'],output_sha256=digest(ref))

if __name__=='__main__':print(canonical(cost() if 'cost' in sys.argv else science()))
