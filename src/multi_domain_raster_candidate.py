"""M186: pinned common-frame support pixels, not terrain or stock distribution."""
from src.natural import need
from src.multi_domain_geometry_candidate import prepare, observe
from src.committed_raster_candidate import grid, coverage

SCOPE='DECLARED_MULTI_DOMAIN_SUPPORT_NOT_TERRAIN_OR_CONTACT'

def clipped_edges(box,rect):
    a,b,u,v=box;x,y,w,h=rect
    out=[]
    for side,k,lo,hi,lower,upper,horizontal in (
        ('south',b,a,a+u,x,x+w,True),('north',b+v,a,a+u,x,x+w,True),
        ('west',a,b,b+v,y,y+h,False),('east',a+u,b,b+v,y,y+h,False)):
        low,high=max(lo,lower),min(hi,upper)
        if low<high and (y<=k<=y+h if horizontal else x<=k<=x+w):
            out.append(dict(side=side,segment_nm=[[low,k],[high,k]] if horizontal else [[k,low],[k,high]]))
    return out

def rasters(layout,pin,sources,requests,*,separable=True):
    need(type(requests) is tuple and 1<=len(requests)<=64,'raster batch count')
    p=prepare(layout,pin,sources);out=[]
    for req in requests:
        need(type(req) is tuple and len(req)==5,'raster request')
        tick,seq,rect,n,m=req
        _,_,w,h,n,m=grid(rect,n,m)
        v=observe(p,tick,seq,rect);den=w*h
        unknown=[[den]*n for _ in range(m)];layers=[]
        for member,decl,_,_ in p[1]:
            g=decl['geometry'];c=coverage(g,rect,n,m,separable=separable)
            for j,row in enumerate(c['land_overlap_numerators']):
                for i,k in enumerate(row):
                    unknown[j][i]-=k;need(unknown[j][i]>=0,'overlapping pixel support')
            layers.append(dict(domain_identity=member['identity'],land_overlap_numerators=c['land_overlap_numerators'],anchor_pixels=c['anchor_pixels'],boundary_segments=clipped_edges(g['rect'],rect)))
        out.append(dict(v,raster_scope=SCOPE,cols=n,rows=m,row_order='south_to_north',registration='half_open_pixel_area',pixel_area_denominator=den,unknown_numerators=unknown,layers=layers,whole_stocks=True))
    return out
