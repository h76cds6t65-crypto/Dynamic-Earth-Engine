"""M176 bounded read-only support raster; no stock interpolation or terrain."""
from src.natural import need
from src.synthetic_geometry_candidate import verified,ints
from src.committed_map_candidate import Captured

SCOPE='LOCAL_DECLARED_SUPPORT_RASTER_NOT_TERRAIN'

def grid(rect,cols,rows):
    x,y,w,h=ints(rect,4)
    need(w>0 and h>0 and type(cols) is int and type(rows) is int and 1<=cols<=64 and 1<=rows<=64,'raster dimensions')
    return x,y,w,h,cols,rows

def coverage(g,rect,cols,rows,*,separable=True):
    x,y,w,h,n,m=grid(rect,cols,rows);a,b,u,v=g['rect']
    # Pixel edges in scaled integer coordinates, overlap area / pixel area.
    def span(o,d,i,k,l,r):
        return max(0,min(o*k+(i+1)*d,r*k)-max(o*k+i*d,l*k))
    if separable:
        xs=[span(x,w,i,n,a,a+u) for i in range(n)]
        ys=[span(y,h,j,m,b,b+v) for j in range(m)]
        numerators=[[p*q for p in xs] for q in ys]
    else:
        numerators=[[span(x,w,i,n,a,a+u)*span(y,h,j,m,b,b+v) for i in range(n)] for j in range(m)]
    anchors={}
    for k,(px,py,pz) in g['points'].items():
        anchors[k]=[(py-y)*m//h,(px-x)*n//w] if x<=px<x+w and y<=py<y+h else None
    return dict(rect=rect,cols=n,rows=m,row_order='south_to_north',registration='half_open_pixel_area',land_overlap_numerators=numerators,pixel_area_denominator=w*h,footprint_owners=['land/surface','land/soil'],anchor_pixels=anchors,scope=SCOPE)

def rasters(d,c,identity,head,expected_declaration,expected_capture,requests,*,separable=True):
    need(type(c) is Captured and c.pin==expected_capture,'expected capture pin')
    p,q=verified(d,c,identity,head,expected_declaration)
    need(type(requests) is tuple and 1<=len(requests)<=64,'raster batch size')
    snapshots={s['seq']:s for s in q['snapshots']};out=[]
    for req in requests:
        need(type(req) is tuple and len(req)==4,'raster request')
        seq,rect,cols,rows=req
        need(type(seq) is int and seq>=0,'commit sequence');grid(rect,cols,rows)
        s=snapshots.get(seq)
        if s is None:out.append(None);continue
        r=coverage(p['geometry'],rect,cols,rows,separable=separable)
        known=set(r['footprint_owners'])|set(r['anchor_pixels'])
        out.append(dict(r,identity=identity,domain=q['domain'],capture_pin=expected_capture,declaration_pin=expected_declaration,head=head,seq=seq,version=s['version'],tick=s['tick'],state_pin=s['pin'],terminal=s['terminal'],stocks=[dict(z,spatial_support='declared' if z['id'] in known else None) for z in s['rows']],interval_evidence=[z for z in q['timeline'] if z['seq']==seq],whole_stocks=True))
    return out
