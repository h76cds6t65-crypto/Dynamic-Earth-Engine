import json,random,statistics,sys,time,math
from decimal import Decimal as D, localcontext
from src.deep_frame_reference import Stamp,EPOCH
from src.gravity_candidate import field


def fixture(r,n=3,m=8):
    sources=[dict(id=str(i),offset_m=[r.uniform(1e8,1e12),r.uniform(-1e12,1e12),r.uniform(-1e12,1e12)],gm_m3_s2=r.uniform(1e10,1e20),radius_m=1e5) for i in range(n)]
    return ('synthetic-inertial',Stamp(EPOCH,0),sources,[[r.uniform(-1e5,1e5) for _ in range(3)] for _ in range(m)])


def reference(s,offsets):
    with localcontext() as c:
        c.prec=70; r=list(map(D,s['offset_m'])); mu=D(s['gm_m3_s2']); d=sum(x*x for x in r).sqrt()
        def grav(v):
            q=[x-D(y) for x,y in zip(r,v)]; n=sum(x*x for x in q).sqrt();return [mu*x/n**3 for x in q]
        a=grav([0]*3);t=[[mu/d**3*(3*r[i]*r[j]/d**2-int(i==j)) for j in range(3)] for i in range(3)]
        return list(map(float,a)),[[float(x) for x in row] for row in t],[[float(x-y) for x,y in zip(grav(v),a)] for v in offsets]


def error(a,b):
    return math.hypot(*(x-y for x,y in zip(a,b)))/(math.hypot(*b) or 1)


def science():
    rng=random.Random(133);cases=[fixture(rng) for _ in range(200)];cases.append(('synthetic-inertial',Stamp(EPOCH,0),[dict(id='axial',offset_m=[1e12,0,0],gm_m3_s2=1e20,radius_m=1e6)],[[0,0,0],[1e-6,0,0],[0,1e-6,0],[1e10,0,0]]));out=[];maxima=[0.0]*3
    for a in cases:
        x=field(*a,cached=False);assert x==field(*a,cached=True)
        for s,row in zip(sorted(a[2],key=lambda s:s['id']),x['sources']):
            g,t,d=reference(s,a[3]);flat=lambda q:[v for r in q for v in r]
            errs=[error(row['anchor_m_s2'],g),error(flat(row['tensor_s2_inv']),flat(t)),max(error(v,w) for v,w in zip(row['delta_m_s2'],d))]
            maxima=[max(v,w) for v,w in zip(maxima,errs)];assert max(errs)<=1e-12,errs
            assert abs(sum(row['tensor_s2_inv'][i][i] for i in range(3)))<=1e-12*max(abs(v) for v in flat(t))
        out.append(x)
    tiny=out[-1]['delta_m_s2'][1][0];naive=1e20/(1e12-1e-6)**2-1e20/1e24
    assert tiny>0 and naive==0 and out[-1]['delta_m_s2'][0]==[0,0,0]
    return dict(cases=out,max_relative_error=maxima,tiny_axial_m_s2=tiny,naive_axial_m_s2=naive)


def cost():
    a=fixture(random.Random(133),8,128);assert field(*a,cached=False)==field(*a,cached=True);rows=[]
    for i in range(5):
        row={}
        for mode in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns()
            for _ in range(30):field(*a,cached=mode)
            row[str(mode)]=time.perf_counter_ns()-t
        rows.append(row)
    ratios=[r['True']/r['False'] for r in rows];med=statistics.median(ratios);wins=sum(x<1 for x in ratios)
    return dict(rows=rows,median_ratio=med,faster_pairs=wins,adopt=med<=.9 and wins>=4)

if __name__=='__main__':print(json.dumps(cost() if sys.argv[1:]==['cost'] else science(),sort_keys=True,separators=(',',':')))
