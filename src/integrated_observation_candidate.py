"""M178: per-batch geometry reuse for a verified immutable capture; no authority."""
from collections import defaultdict
from src.natural import need
from src.committed_map_candidate import Captured
from src.synthetic_geometry_candidate import verified
from src.committed_raster_candidate import grid,coverage


def grouped_rasters(d,c,identity,head,expected_declaration,expected_capture,requests):
    need(type(c) is Captured and c.pin==expected_capture,'expected capture pin')
    p,q=verified(d,c,identity,head,expected_declaration)
    need(type(requests) is tuple and 1<=len(requests)<=64,'raster batch size')
    snapshots={s['seq']:s for s in q['snapshots']}
    intervals=defaultdict(list)
    for v in q['timeline']:intervals[v['seq']].append(v)
    cache={};out=[]
    for req in requests:
        need(type(req) is tuple and len(req)==4,'raster request')
        seq,rect,cols,rows=req
        need(type(seq) is int and seq>=0,'commit sequence');key=grid(rect,cols,rows)
        s=snapshots.get(seq)
        if s is None:out.append(None);continue
        if key not in cache:cache[key]=coverage(p['geometry'],rect,cols,rows)
        # Fresh mutable output per request; no cross-request geometry alias.
        base=cache[key]
        r=dict(base,rect=base['rect'].copy(),land_overlap_numerators=[row.copy() for row in base['land_overlap_numerators']],footprint_owners=base['footprint_owners'].copy(),anchor_pixels={k:v.copy() if v is not None else None for k,v in base['anchor_pixels'].items()})
        known=set(r['footprint_owners'])|set(r['anchor_pixels'])
        out.append(dict(r,identity=identity,domain=q['domain'],capture_pin=expected_capture,declaration_pin=expected_declaration,head=head,seq=seq,version=s['version'],tick=s['tick'],state_pin=s['pin'],terminal=s['terminal'],stocks=[dict(z,spatial_support='declared' if z['id'] in known else None) for z in s['rows']],interval_evidence=intervals[seq].copy(),whole_stocks=True))
    return out
