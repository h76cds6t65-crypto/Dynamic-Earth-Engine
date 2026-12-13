"""Independent PROJ comparison of M22 EarthLocal frame pairs. Offline diagnostic only."""
import json, math
from pyproj import Transformer, enums, network, __version__, proj_version_str
from src.frame_mapping import EarthLocal, Stamp, EPOCH
from src.e013_pair import LocalPair

STAMP=Stamp(EPOCH, 123456789)
PAIRS=(
 ((0.,0.,0.),(.1,.1,10.)),
 ((45.,45.,100.),(45.05,45.1,130.)),
 ((22.75,121.1,25.),(22.8,121.15,50.)),
 ((89.9,30.,0.),(89.95,120.,0.)),
 ((-89.9,-60.,-100.),(-89.95,-150.,-50.)),
 ((10.,179.99,20.),(10.,-179.99,25.)),
 ((90.,0.,0.),(90.,90.,0.)),
 ((-90.,-180.,0.),(-90.,-90.,0.)),
)
SAMPLES=((0.,0.,0.),(.01,0.,0.),(0.,.01,0.),(0.,0.,.01),(10.,0.,0.),(0.,10.,0.),(0.,0.,10.),(123.,-456.,789.),(49000.,100.,20.))
TOL=1e-7

def make_pair(pair):
    return LocalPair(*(EarthLocal(STAMP,*a) for a in pair))

def topo(anchor):
    lat,lon,h=anchor
    return Transformer.from_pipeline(f'+proj=topocentric +ellps=WGS84 +lat_0={lat} +lon_0={lon} +h_0={h}')

def norm_error(a,b):
    return max(abs(x-y) for x,y in zip(a,b))

def angle(a,b):
    cross=(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    return math.atan2(math.hypot(*cross),math.fsum(x*y for x,y in zip(a,b)))

def reject(fn):
    try:fn()
    except ValueError:return 1
    raise AssertionError('unexpected acceptance')

def science():
    network.set_network_enabled(False)
    cart=Transformer.from_crs('EPSG:4979','EPSG:4978',always_xy=True)
    results=[];counts={};maxes={}
    def check(key,e,tol=TOL):
        assert math.isfinite(e) and e<=tol,(key,e,tol)
        counts[key]=counts.get(key,0)+1;maxes[key]=max(maxes.get(key,0.),e)
    for anchors in PAIRS:
        pair=make_pair(anchors);a,b=pair.source,pair.target;ra,rb=map(topo,anchors)
        for anchor,frame,ref in zip(anchors,(a,b),(ra,rb)):
            lat,lon,h=anchor
            check('origin',norm_error(frame.origin,cart.transform(lon,lat,h)))
            for i,row in enumerate(frame.basis):
                for j,other in enumerate(frame.basis):check('basis_dot',abs(math.fsum(x*y for x,y in zip(row,other))-float(i==j)),1e-14)
            x,y,z=frame.basis;cross=(x[1]*y[2]-x[2]*y[1],x[2]*y[0]-x[0]*y[2],x[0]*y[1]-x[1]*y[0]);check('handedness',norm_error(cross,z),1e-14)
            for i,row in enumerate(frame.basis):
                v=tuple(10.*float(j==i) for j in range(3));p=ref.transform(*v,direction=enums.TransformDirection.INVERSE);o=ref.transform(0.,0.,0.,direction=enums.TransformDirection.INVERSE)
                check('direction_rad',angle(row,tuple(t-s for s,t in zip(o,p))),1e-7)
        for v in SAMPLES:
            p=a.to_ecef(v,STAMP);rp=ra.transform(*v,direction=enums.TransformDirection.INVERSE);q=pair.convert(v,STAMP);rq=rb.transform(*rp)
            check('ecef',norm_error(p,rp));check('target_enu',norm_error(q,rq));check('source_roundtrip',norm_error(pair.inverse(q,STAMP),v))
            check('reference_roundtrip',norm_error(ra.transform(*rb.transform(*rq,direction=enums.TransformDirection.INVERSE)),v))
            check('source_chord',abs(math.dist(p,a.origin)-math.hypot(*v)))
            check('target_chord',abs(math.dist(p,b.origin)-math.hypot(*q)))
            assert pair.convert(v,STAMP)==make_pair(anchors).convert(v,STAMP)
        results.append({'anchors':anchors,'samples':len(SAMPLES)})
    pair=make_pair(PAIRS[0]);rejects=sum(reject(f) for f in (lambda:pair.convert((0,0,0),STAMP.advance(1)),lambda:pair.convert((float('nan'),0,0),STAMP),lambda:pair.convert((100001,0,0),STAMP),lambda:pair.convert((-99000,0,0),STAMP),lambda:LocalPair(pair.source,EarthLocal(STAMP.advance(1),*PAIRS[0][1])),lambda:EarthLocal(STAMP,91,0,0),lambda:EarthLocal(STAMP,0,181,0)))
    return dict(scope='nominal WGS84, same-host independent numerical PROJ path',pyproj=__version__,proj=proj_version_str,pairs=results,checks=counts,max_errors=maxes,rejections=rejects,total_checks=sum(counts.values()),network_enabled=network.is_network_enabled())

if __name__=='__main__':print(json.dumps(science(),sort_keys=True,indent=2))
