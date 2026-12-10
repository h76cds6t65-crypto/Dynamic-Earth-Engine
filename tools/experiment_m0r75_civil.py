from pathlib import Path
from src import m0_v19 as w,road_land,world_projection
from src.m0 import digest,canonical
from src.civil_geography_candidate import project
from html import escape
import tempfile

C=road_land.CYCLE

def experiment():
    out=[]
    def capture(name,s):
        h=digest(s);p=project(s,w.identity(s['profile']),h);assert digest(s)==h
        q=world_projection.reference(s);assert p['registered_use_area_mm2']==q['registered_use_area_mm2'];assert p['ocean_overlay_area_mm2']==q['ocean_overlay_area_mm2']
        out.append(dict(name=name,projection=p))
    capture('natural',w.genesis('natural'))
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'w.db';world=w.World(p)
        def op(op,actor='coordinator',**a):
            s=world.snapshot();return world.execute(actor,w.command('geo75-'+str(s['version']),s['version'],op,**a),s['generation'])
        capture('genesis',world.snapshot())
        op('build','alice',project_id='A-road',village='A',plot='r3c2',kind='road');capture('one_active',world.snapshot())
        op('build','bob',project_id='B-road',village='B',plot='r3c3',kind='road');capture('two_active',world.snapshot())
        op('step',to=C);capture('complete',world.snapshot())
        op('offer','alice',contract_id='cargo',seller='A',buyer='B',grain_g=1,price=1,expiry=2*C)
        op('accept','bob',contract_id='cargo');op('dispatch','alice',contract_id='cargo');capture('dispatched',world.snapshot())
        op('sea_level',level_mm=5000);capture('flood',world.snapshot());op('step',to=2*C);capture('held',world.snapshot())
        op('sea_level',level_mm=0);capture('recede',world.snapshot());op('step',to=3*C);capture('delivered',world.snapshot())
        final=world.verify();cp=world.checkpoint();world.close();world=w.World(p);assert world.verify()==final and world.checkpoint()==cp;world.close()
    s=w.genesis();s,_=w.apply('alice',w.command('a',0,'build',project_id='cancel',village='A',plot='r3c2',kind='road'),s);s,_=w.apply('alice',w.command('b',1,'cancel_build',project_id='cancel'),s);capture('cancelled',s)
    return out

def summary(out):
    return [dict(name=x['name'],version=p['version'],tick_ns=p['tick_ns'],registered=sum(c['registered_owner'] is not None for c in p['cells'].values()),unknown=sum(c['registered_owner'] is None for c in p['cells'].values()),label_edges=len(p['registered_label_edges']),villages=len(p['villages']),population=sum(v['population'] for v in p['villages'].values()),roads=len(p['road_cells']),links=len(p['road_links']),corridor=p['corridor_available'],ocean_roads=sum(p['cells'][k]['ocean'] for k in p['road_cells']),contract_status=p['contracts'].get('cargo',{}).get('status'),road_area_mm2=p['registered_use_area_mm2']['road'],projection_hash=digest(p)) for x in out for p in [x['projection']]]

def render(out):
    chosen=[x for x in out if x['name'] in ('genesis','two_active','complete','flood','recede','delivered')]
    a=['<svg xmlns="http://www.w3.org/2000/svg" width="810" height="575" viewBox="0 0 810 575">','<rect width="810" height="575" fill="#f8faf9"/>','<g font-family="sans-serif" fill="#243447">','<text x="20" y="26" font-size="18" font-weight="bold">GEO07 | Synthetic civilization registry (5 x 5 m)</text>']
    for i,x in enumerate(chosen):
        p=x['projection'];ox=20+(i%3)*265;oy=55+(i//3)*235;sz=18
        a.append(f'<text x="{ox}" y="{oy-5}" font-size="13">{escape(x["name"])} | v{p["version"]}</text>')
        for k,c in p['cells'].items():
            r,j=map(int,k[1:].split('c'));color={'A':'#d8bd7c','B':'#8bb69e',None:'#d9dedc'}[c['registered_owner']];xx=ox+j*sz;yy=oy+r*sz
            a.append(f'<rect x="{xx}" y="{yy}" width="{sz}" height="{sz}" fill="{color}" stroke="#fff" stroke-width=".6"/>')
            if c['ocean']:a.append(f'<rect x="{xx}" y="{yy}" width="{sz}" height="{sz}" fill="#448cbd" opacity=".55"/>')
            if c['road_built']:a.append(f'<rect x="{xx+4}" y="{yy+4}" width="10" height="10" fill="#3b3c3b"/>')
        for q in p['projects'].values():
            if q['status']=='ACTIVE':
                r,j=map(int,q['cell'][1:].split('c'));a.append(f'<rect x="{ox+j*sz+4}" y="{oy+r*sz+4}" width="10" height="10" fill="none" stroke="#333" stroke-dasharray="2 2"/>')
        for k,v in p['villages'].items():
            r,j=map(int,v['cell'][1:].split('c'));a.append(f'<circle cx="{ox+j*sz+9}" cy="{oy+r*sz+9}" r="6" fill="#fff" stroke="#333"/><text x="{ox+j*sz+9}" y="{oy+r*sz+12}" font-size="9" text-anchor="middle">{k}</text>')
        a.append(f'<text x="{ox}" y="{oy+198}" font-size="11">Built roads: {len(p["road_cells"])} | corridor: {p["corridor_available"]}</text>')
    a.append('<text x="20" y="535" font-size="12">Ochre/green: registered A/B | grey: unknown | blue: ocean | dark: built road</text><text x="20" y="553" font-size="11">Dashed: active project | circles: village anchors | no control or administrative boundaries inferred</text></g></svg>')
    return '\n'.join(a)+'\n'
if __name__=='__main__':
    out=experiment();Path('evidence/M0R75-civil-raw.json').write_text(canonical(out)+'\n');Path('evidence/M0R75-civil-summary.json').write_text(canonical(summary(out))+'\n');Path('evidence/M0R75-civil-preview.svg').write_text(render(out));print(canonical(summary(out)))
