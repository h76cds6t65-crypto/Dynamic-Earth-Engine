"""Bounded historical map/time query workload, not an integrated physical solver."""
from dataclasses import asdict
from hashlib import sha256
from src import map_snapshot_candidate as maps
from src.receipt_timeline_candidate import query, packed, pin

CAMS=((0,0,10,10),(2,3,4,5),(0,0,10,10))

def map_timeline(rows, h, p, *, batched=False):
    rows=tuple(rows)
    before=packed([h,p]); record_before=packed([asdict(r) for r in rows])
    specs=[]; requests=[]
    for stream,s in sorted(h['streams'].items()):
        fs=s['frames']
        for i in (0,len(fs)//2,len(fs)-1):
            frame=fs[i]; z=frame['map']; v=z['version']; t=int(z['tick_ns'])
            domain=('M114',maps.PINS['114'],stream,'native-ns')
            specs.append((stream,frame,v,t))
            requests.extend([(domain,t)]*(1+len(CAMS)))
    answers=iter(query(rows,requests,indexed=True)) if batched else None
    def get(q):
        return next(answers) if batched else query(rows,[q],indexed=True)[0]
    out=[]; k=0
    for stream,f,v,t in specs:
        q=requests[k];k+=1;expected=get(q); prep=maps.prepare(h,p,stream,v,2);views=[]
        for cam in CAMS:
            view=maps.viewport(prep,cam);assert view['binding']['source_hash']==f['map']['source_hash'] and view['frame_pin']==pin(f)
            got=get(requests[k]);k+=1;assert got==expected
            views.append({'svg':maps.svg(view),'records':None if got is None else [asdict(r) for r in got]})
        assert views[0]==views[2] and views[0]!=views[1]
        out.append({'stream':stream,'version':v,'tick':t,'before':None if expected is None else [asdict(r) for r in expected],'views':views})
    assert k==len(requests) and packed([h,p])==before and packed([asdict(r) for r in rows])==record_before
    if batched: assert next(answers,None) is None
    return out
