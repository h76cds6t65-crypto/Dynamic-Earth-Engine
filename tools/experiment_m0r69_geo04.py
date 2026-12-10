import json
from pathlib import Path
from fractions import Fraction as F
from src import m0_v19 as rt
from src.m0 import digest
from src.terrain_diagnostic import pair
from src.terrain_mesh_candidate import mesh
from src.terrain_water_candidate import groups,render_cell,from_snapshot,obj,storage,fit

def f(v):return F(*map(int,v))
def summarize(cells):
    a=sum((f(v['wet_area_mm2']) for v in cells.values()),F(0));vol=sum((f(v['volume_mm3']) for v in cells.values()),F(0));rs=[f(v['residual_mm3']) for v in cells.values() if v['residual_mm3'] is not None];ts=[f(v['target_mm3']) for v in cells.values() if v['target_mm3'] is not None]
    return {'cells':len(cells),'wet_cells':sum(f(v['wet_area_mm2'])>0 for v in cells.values()),'partial_cells':sum(0<f(v['wet_area_mm2'])<250000 for v in cells.values()),'polygons':sum(len(v['polygons']) for v in cells.values()),'wet_area_m2':float(a/10**6),'volume_m3':float(vol/10**9),'target_m3':float(sum(ts)/10**9),'residual_m3':float(sum(rs)/10**9),'max_relative_residual':float(max((abs(r)/t for r,t in zip(rs,ts) if t),default=0)),'exact_residual_mm3':pair(sum(rs))}

def run():
    raw=json.loads(Path('evidence/M0R30-source.json').read_text()); idx=json.loads(Path('evidence/M0R37-timeline.json').read_text())['index']; civil=rt.genesis('civil')
    cases={}; views={}
    for key,s,h in [('natural_initial',raw['base'],idx[0]['state_hash']),('natural_final',raw['raw'][-1]['snapshot'],idx[-1]['state_hash']),('civil',civil,digest(civil))]:
        v=from_snapshot(s,rt.identity(s['profile']),h);views[key]=v;d=Path('evidence/M0R69-water')/key;d.mkdir(parents=True,exist_ok=True)
        (d/'view.json').write_text(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n')
        for k in ('stock_fit','ocean_level'):(d/(k+'.obj')).write_text(obj(v[k]))
        a,b=summarize(v['stock_fit']),summarize(v['ocean_level']);assert a['max_relative_residual']<=1e-9
        cases[key]={'source_hash':h,'geometry_hash':v['geometry_hash'],'stock_fit':a,'ocean_level':b}
    # Non-affine saddle fixture: increasing stage must increase storage; exact clipping cross-checks every triangle.
    g=groups(mesh([[0,1000],[1000,0]],1000)); ts=[t for x in g.values() for t in x];stages=[F(x) for x in (-2000,-1000,0,500,1000,2000,3000)];vals=[storage(ts,h) for h in stages];assert vals==sorted(vals)
    for h in stages:assert sum(f(render_cell(t,h)['volume_mm3']) for t in g.values())==storage(ts,h)
    # Plan view of the actual clipped stock polygons; no visual interpolation or wet-cell fill.
    lines=['<svg xmlns="http://www.w3.org/2000/svg" width="840" height="500" viewBox="0 0 840 500">','<rect width="840" height="500" fill="#f8fafc"/>','<g font-family="sans-serif" fill="#243447">','<text x="24" y="32" font-size="22" font-weight="bold">GEO04 | stock-fit water polygons</text>','<text x="24" y="54" font-size="13">Synthetic archived snapshots; cell-local levels, no river or flow inference</text>']
    for i,key in enumerate(('natural_initial','natural_final')):
        ox=24+i*410;oy=100;scale=0.07;lines.append(f'<text x="{ox}" y="84" font-size="16">{key}</text>');lines.append(f'<rect x="{ox}" y="{oy}" width="350" height="350" fill="#d8d1bf"/>')
        for k,r in views[key]['stock_fit'].items():
            for p in r['polygons']:
                pts=' '.join(f'{ox+float(f(q[0]))*scale:.6f},{oy-float(f(q[1]))*scale:.6f}' for q in p);lines.append(f'<polygon points="{pts}" fill="#367eab"/>')
        for j in range(11):
            a=ox+j*35;b=oy+j*35;lines.extend([f'<path d="M{a} {oy}v350 M{ox} {b}h350" stroke="#64748b" stroke-opacity=".4" fill="none"/>'])
        lines.append(f'<text x="{ox}" y="472" font-size="12">wet area {cases[key]["stock_fit"]["wet_area_m2"]:.6f} m²; 5 × 5 m domain</text>')
    lines.append('</g></svg>');Path('evidence/M0R69-water-preview.svg').write_text('\n'.join(lines)+'\n')
    return {'screen':'PASS_BOUNDED','cases':cases,'saddle_stages_mm':[pair(h) for h in stages],'saddle_storage_mm3':[pair(v) for v in vals],'source_mutated':False,'new_physics_steps':False,'real_geography':False,'river_connectivity':'NOT_INFERRED','cross_level_seams':'NOT_JOINED'}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,separators=(',',':')))
