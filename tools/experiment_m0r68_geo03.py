import json
from pathlib import Path
from dataclasses import asdict
from src import m0_v19 as rt
from src.m0 import digest
from src.land_cover_candidate import Cell,World
from src.terrain_material_candidate import from_snapshot,from_relief,export
from tools.experiment_m0r64_geo01 import landscape

def run():
    raw=json.loads(Path('evidence/M0R30-source.json').read_text()); idx=json.loads(Path('evidence/M0R37-timeline.json').read_text())['index']
    civil=rt.genesis('civil'); states=[raw['base'],raw['raw'][-1]['snapshot'],civil]; hashes=[idx[0]['state_hash'],idx[-1]['state_hash'],digest(civil)]
    views={k:from_snapshot(s,rt.identity(s['profile']),h) for k,s,h in zip(('natural_initial','natural_final','civil'),states,hashes)}
    frames=json.loads(Path('evidence/M0R39-land.json').read_text())['frames']; z=[[2000*r+1000*c for c in range(4)] for r in range(4)]
    for k,f in [('cover_initial',frames[0]),('cover_final',frames[-1])]:
        q=dict(f['state']);q['cells']=tuple(Cell(**c) for c in q['cells']);w=World(**q)
        views[k]=from_relief(z,100000,digest(z),world=w,world_hash=digest(asdict(w)))
    z=landscape();views['landscape_unknown']=from_relief(z,250000,digest(z))
    cases={}
    for k,v in views.items():
        o,m=export(v);d=Path('evidence/M0R68-materials')/k;d.mkdir(parents=True,exist_ok=True);(d/'terrain.obj').write_text(o);(d/'terrain.mtl').write_text(m);(d/'view.json').write_text(json.dumps(v,sort_keys=True,separators=(',',':'))+'\n')
        assert len([l for l in o.splitlines() if l.startswith('f ')])==len(v['geometry']['faces'])
        cases[k]={'cells':len(v['cells']),'faces':len(v['geometry']['faces']),'materials':m.count('newmtl '),'cover_total_mm2':v['cover_total_mm2'],'wet_status_area_mm2':v['wet_status_area_mm2'],'geometry_hash':v['geometry_hash'],'integral_mm3':v['geometry']['integral_mm3'],'source':v['source']}
    a,b=views['cover_initial'],views['cover_final'];assert a['geometry']==b['geometry']; changed=[k for k in a['cells'] if a['cells'][k]!=b['cells'][k]]
    return {'screen':'PASS_BOUNDED','cases':cases,'cover_changed_cells':changed,'cover_geometry_unchanged':True,'read_only':True,'new_simulation':False,'real_geography':False}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,separators=(',',':')))
