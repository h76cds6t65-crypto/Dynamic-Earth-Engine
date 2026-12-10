"""Deterministic offline experiment; no physics steps."""
import json
from pathlib import Path
from fractions import Fraction as F
from src.terrain_body_candidate import reconstruct,archived_ocean
from src.terrain_mesh_candidate import mesh
from src.terrain_water_candidate import obj
from src.m0 import digest
from src import m0_v19 as rt

def f(x):return F(*map(int,x))
def brief(v):
    return {**{k:v[k] for k in ('wet_triangle_components','approved_wet_links','equal_level_seams','topology_ok','volume_ok','unresolved_contacts')},'level_mm':float(f(v['level_mm'])),'volume_m3':float(f(v['volume_mm3'])/10**9),'target_m3':float(f(v['target_mm3'])/10**9),'residual_m3':float(f(v['residual_mm3'])/10**9),'max_owner_abs_residual_m3':float(f(v['max_owner_abs_residual_mm3'])/10**9),'owner_l1_m3':float(f(v['owner_l1_mm3'])/10**9),'relative_residual':float(abs(f(v['residual_mm3']))/f(v['target_mm3'])) if f(v['target_mm3']) else 0}
def run():
    raw=json.loads(Path('evidence/M0R30-source.json').read_text());idx=json.loads(Path('evidence/M0R37-timeline.json').read_text())['index'];out={};allviews={}
    for name,s,h in [('natural_initial',raw['base'],idx[0]['state_hash']),('natural_final',raw['raw'][-1]['snapshot'],idx[-1]['state_hash'])]:
        o=archived_ocean(s,rt.identity('natural'),h);assert digest(s)==h;allviews[name]=o
    for name,m,s,fixed in [('ramp',mesh([[500,1500],[500,1500]],1000),[10**9,125000000],1500),('sill',mesh([[0,0],[0,0]],1000,corner_heights=[F(2000)]*9),[10**8,10**8],2000)]:
        h=digest({'case':name});m['source_hash']=h;stocks=dict.fromkeys(m['owners'],0);stocks.update(r0c0=s[0],r0c1=s[1]);b=dict(id='lake',members=['r0c0','r0c1'],links=[['r0c0','r0c1']],evidence='manufactured fixture',source_hash=h,fixed_level_mm=fixed);allviews[name]=reconstruct(m,stocks,[b],h)
    for name,o in allviews.items():
        d=Path('evidence/M0R70-body')/name;d.mkdir(parents=True,exist_ok=True);(d/'view.json').write_text(json.dumps(o,sort_keys=True,separators=(',',':'))+'\n');rows={}
        for bid,b in o['bodies'].items():
            for mode in ('stock_fit','fixed_stage'):(d/(bid+'-'+mode+'.obj')).write_text(obj(b[mode]['cells']))
            rows[bid]={'members':len(b['members']),'links':len(b['links']),'stock_screen':b['stock_screen'],'fixed_screen':b['fixed_screen'],'stock_fit':brief(b['stock_fit']),'fixed_stage':brief(b['fixed_stage'])}
        out[name]={'source_hash':o['source_hash'],'geometry_hash':o['geometry_hash'],'unassigned':len(o['unassigned']),'bodies':rows}
    assert out['ramp']['bodies']['lake']['stock_screen']=='PASS_BOUNDED';assert out['sill']['bodies']['lake']['stock_screen']=='REJECT_TOPOLOGY'
    return {'screen':'PASS_BOUNDED_DIAGNOSTIC','cases':out,'source_mutated':False,'new_physics_steps':False,'runtime':'NOT_ACTIVATED','real_geography':False,'unassigned_inland':'NOT_JOINED'}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,separators=(',',':')))
