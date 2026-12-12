"""Historical display replay, independent enumeration, paired repeated-view timing."""
import json, sys, time, statistics, random
from hashlib import sha256
from fractions import Fraction
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET
from src import map_snapshot_candidate as m

FILES = {'114':'114-evolution','125':'125-subsurface','135':'135-support','141':'141-coverage','154A':'154-snapshot'}
def inputs():
    return {k:m.load(k,Path('evidence/M0R'+v+'.json').read_bytes()) for k,v in FILES.items()}

def check_view(view, frame, camera):
    # Independent direct enumeration: cell membership, area and integer stock, not aggregate().
    g = frame['map']['grid']; f = view['factor']; y,x,h,w = camera
    cells = frame['cells']; expected = []
    for i in range(0,g['rows'],f):
        for j in range(0,g['cols'],f):
            rs = range(i,min(i+f,g['rows'])); cs = range(j,min(j+f,g['cols']))
            coords = [(a,b) for a in rs for b in cs]
            if not any(y<=a<y+h and x<=b<x+w for a,b in coords): continue
            ks = [f'r{a}c{b}' for a,b in coords]; expected.append((i,j,ks))
    assert len(expected)==len(view['blocks'])
    for (i,j,ks),b in zip(expected,view['blocks'],strict=True):
        assert b['origin_rc']==[i,j] and b['cells']==ks and b['area_mm2']==len(ks)*g['area_mm2']
        for field in ('water_ng','bed_solid_ng','suspended_ng'):
            assert b['surface'][field]==sum(int(cells[k]['natural'][field]) for k in ks)
        assert Fraction(*b['surface']['elevation_mm']) == Fraction(sum(cells[k]['natural']['elevation_mm'] for k in ks), len(ks))
        assert b['surface']['ocean_area_mm2'] == sum(cells[k]['natural']['ocean'] for k in ks)*g['area_mm2']
        for v in b['subsurface'].values():
            assert v['total'] is None and v['known_subtotal'] is None and v['band_mm'] is None
            assert v['known_area_mm2']==0 and v['unknown_area_mm2']==b['area_mm2']
    assert view['value_support']=='WHOLE_BLOCK_NOT_CLIPPED_STOCK'
    return len(expected)

def science():
    data=inputs(); hist,proj=data['114'],data['125']; before=m.encode(data); out=[]; rng=random.Random(154)
    for stream,history in sorted(hist['streams'].items()):
        for frame in history['frames']:
            version=frame['map']['version']; g=frame['map']['grid']; assert (g['rows'],g['cols'])==(10,10)
            cams=[(0,0,10,10),(2,3,4,5),(6,0,4,4),(rng.randrange(10),rng.randrange(10),1,1)]
            for f in (1,2,5):
                p=m.prepare(hist,proj,stream,version,f); rows=[]
                for c in cams:
                    v=m.viewport(p,c); n=check_view(v,frame,c); svg=m.svg(v); node=ET.fromstring(svg)
                    ns={'s':'http://www.w3.org/2000/svg'}; inner=node.find('s:svg',ns)
                    assert inner.attrib['viewBox']==f'{c[1]} {c[0]} {c[3]} {c[2]}' and len(inner.findall('s:rect',ns))==n
                    rows.append({'camera':c,'blocks':n,'svg_sha256':sha256(svg.encode()).hexdigest()})
                assert m.viewport(p,cams[0])==m.viewport(m.prepare(hist,proj,stream,version,f),cams[0])
                out.append({'stream':stream,'version':version,'factor':f,'frame_pin':m.digest(frame),'source_state_pin':frame['map']['source_hash'],'views':rows})
    assert m.encode(data)==before
    return {'scope':'pinned 2D local display only','frames':26,'projections':len(out),'camera_views':sum(len(r['views']) for r in out),'visible_blocks':sum(v['blocks'] for r in out for v in r['views']),'sources':m.detached(data['135'],data['141'],data['154A']),'rows':out}

def cost():
    d=inputs(); h,p=d['114'],d['125']; cams=[(0,0,10,10),(2,3,4,5),(6,0,4,4),(1,1,2,3)]*2
    def run(prepared):
        view=m.prepare(h,p,'natural',14,2) if prepared else None
        return [m.svg(m.viewport(view if prepared else m.prepare(h,p,'natural',14,2),c)) for c in cams]
    expected=run(False); assert run(True)==expected; pairs=[]
    for i in range(5):
        row={}
        for b in ((False,True) if i%2==0 else (True,False)):
            t=time.perf_counter_ns(); v=run(b); row[str(b)]=time.perf_counter_ns()-t; assert v==expected
        pairs.append(row)
    ratios=[r['True']/r['False'] for r in pairs]; med=statistics.median(ratios); faster=sum(x<1 for x in ratios)
    return {'pairs_ns':pairs,'median_ratio':med,'faster_pairs':faster,'adopted':med<=.9 and faster>=4,'scope':'eight repeated requests including preparation, SVG strings; excludes artifact load/raster'}

def raster():
    import cairosvg
    from PIL import Image
    d=inputs(); h,p=d['114'],d['125']; before=m.encode(d); rows=[]
    for stream,history in sorted(h['streams'].items()):
        for frame in history['frames']:
            version=frame['map']['version']
            for f,c in ((1,(0,0,10,10)),(2,(2,3,4,5))):
                a=m.prepare(h,p,stream,version,f); v=m.viewport(a,c); text=m.svg(v)
                raw=cairosvg.svg2png(bytestring=text.encode()); im=Image.open(BytesIO(raw)).convert('RGB')
                assert im.size==(400,440); y,x,ht,wd=c; scale=min(400/wd,380/ht)
                ox=(400-wd*scale)/2; oy=30+(380-ht*scale)/2; checks=0
                for r in v['blocks']:
                    by,bx=r['origin_rc']; bh,bw=r['shape_rc']
                    cx=(max(x,bx)+min(x+wd,bx+bw))/2; cy=(max(y,by)+min(y+ht,by+bh))/2
                    total=sum(int(frame['cells'][k]['natural']['water_ng']) for k in r['cells'])
                    expected=(215,229,201) if not total else (120,169,209) if total < len(r['cells'])*10**14 else (36,91,137)
                    assert im.getpixel((int(ox+(cx-x)*scale),int(oy+(cy-y)*scale)))==expected
                    checks+=1
                assert m.viewport(a,c)==v
                rows.append({'stream':stream,'version':version,'factor':f,'camera':c,'pixel_checks':checks,'pixel_sha256':sha256(im.tobytes()).hexdigest()})
    assert m.encode(d)==before
    return {'scope':'static SVG rasterized; representative block interior pixels','renders':len(rows),'pixel_checks':sum(r['pixel_checks'] for r in rows),'rows':rows}

if __name__=='__main__':
    print(json.dumps(cost() if sys.argv[1:]==['cost'] else raster() if sys.argv[1:]==['raster'] else science(),sort_keys=True,separators=(',',':')))
