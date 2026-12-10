"""Independent full projection reference and camera A/B on isolated existing schema19 worlds."""
import json,tempfile
from pathlib import Path
from src import m0_v19 as rt,core_recovery_audit as audit
from src.m0 import digest,Rejected,canonical
from src.micro_world_map import project
from src.terrain_mesh_candidate import snapshot
from src.terrain_normals_candidate import normals
from src.terrain_material_candidate import from_snapshot as material
from src.terrain_water_candidate import from_snapshot as water
from src.terrain_body_candidate import archived_ocean
from src.terrain_block_lod_candidate import prepare,select,emit
from src.terrain_bundle_candidate import Builder,Publisher,validate


def reference(s,i,h):
    m=snapshot(s,i,h);vn,_=normals(m);ma=material(s,i,h);wa=water(s,i,h);bo=archived_ocean(s,i,h)
    bare={k:v for k,v in m.items() if k not in ('source_hash','version','tick_ns','synthetic')};p=prepare(bare,dict(source=digest(bare),cells={}))
    return dict(mesh=m,normals=[list(v) for v in vn],material={k:ma[k] for k in ('cells','cover_total_mm2','wet_status_area_mm2')},water={k:wa[k] for k in ('stock_fit','ocean_level')},bodies={k:bo[k] for k in ('bodies','unassigned')},lod={n:emit(bare,p,select(p,x)) for n,x in [('near',1),('far',125000)]})

def check(b,s,i,h):
    validate(b);r=reference(s,i,h)
    assert all(canonical(b['layers'][k]['content'])==canonical(v) for k,v in r.items()),'full reference mismatch'
    assert digest(s)==h


def archived():
    raw=json.loads(Path('evidence/M0R30-source.json').read_text());idx=json.loads(Path('evidence/M0R37-timeline.json').read_text())['index'];i=rt.identity('natural');a,b=raw['base'],raw['raw'][-1]['snapshot'];h0,h1=idx[0]['state_hash'],idx[-1]['state_hash'];c=Builder(a,i,h0);p=Publisher();rows=[];parent=None
    for name,s,h in [('v0',a,h0),('v14',b,h1),('repeat',b,h1)]:
        x,t=c.build(s,h);check(x,s,i,h);parent=p.publish(x,parent);assert p.read()[0]==parent;rows.append(dict(name=name,version=s['version'],tick=s['tick'],stats=t,bundle_hash=parent,layer_hashes={k:v['content_hash'] for k,v in x['layers'].items()}))
    return rows

OPS=[('sea_level',{'level_mm':2500}),('step',{'to':250000000}),('sea_level',{'level_mm':0}),('step',{'to':500000000})]
def run(root,mode):
    w=rt.World(Path(root)/'world.db',profile='natural');i=w.identity;s=w.verify();h=digest(s);builder=None if mode=='none' else Builder(s,i,h);p=Publisher();parent=None;views=[];rows=[];observations=[];last=None
    try:
        for j in range(len(OPS)+1):
            h=digest(s);v=project(s,i,h);assert v['ledger']['water_residual_ng']==v['ledger']['solid_residual_ng']=='0'
            if builder is not None:
                x,t=builder.build(s,h);check(x,s,i,h);parent=p.publish(x,parent);last=parent
                modes=['near'] if mode=='fixed' else {0:['far'],1:['far','near','far'],2:[],3:[],4:['near','far','near']}[j]
                for camera in modes:
                    out=p.view(camera);assert out['binding']['source_hash']==h and out['binding']['version']==s['version'] and out['bundle_hash']==parent
                    views.append(dict(version=s['version'],mode=camera,bundle_hash=parent,mesh_hash=digest(out['mesh'])))
                rows.append(dict(version=s['version'],stats=t,bundle_hash=parent))
            observations.append(dict(version=s['version'],tick=s['tick'],hash=h,water=v['ledger']['water_residual_ng'],solid=v['ledger']['solid_residual_ng']))
            if j==len(OPS):break
            op,args=OPS[j];cmd=rt.command(f'm0r74-{j}',s['version'],op,profile='natural',**args);r=w.execute('coordinator',cmd,s['generation']);s=w.snapshot();assert digest(s)==r['state_hash'];observations[-1]['next_receipt']=r
        cp=w.checkpoint();finger=audit.fingerprints(w);w.close();w=rt.World(Path(root)/'world.db',profile='natural');assert audit.fingerprints(w)==finger
        if builder is not None:assert p.read()[0]==last and p.view('near')['binding']['source_hash']==digest(w.snapshot())
        return dict(authority=dict(observations=observations,checkpoint=cp,fingerprints=finger),display=rows,camera_views=views)
    finally:w.close()


def experiment():
    arch=archived();runs={}
    for mode in ('none','fixed','moving'):
        with tempfile.TemporaryDirectory() as d:runs[mode]=run(d,mode)
    assert runs['none']['authority']==runs['fixed']['authority']==runs['moving']['authority']
    assert runs['fixed']['display']==runs['moving']['display']
    return dict(screen='PASS_BOUNDED_NOT_ACTIVATED',archive=arch,authority_exact=True,display_exact=True,runs=runs,scope='schema19 synthetic diagnostic A/B; no global scheduler, no new physics model, no camera authorization, no runtime activation',formal_performance='NOT_RUN')
if __name__=='__main__':
    x=experiment();Path('evidence/M0R74-bundle-raw.json').write_text(canonical(x)+'\n')
    summary=dict(screen=x['screen'],archive=x['archive'],authority_exact=x['authority_exact'],display_exact=x['display_exact'],authority_versions=[q['version'] for q in x['runs']['none']['authority']['observations']],final_tick_ns=x['runs']['none']['authority']['observations'][-1]['tick'],authority_fingerprints=x['runs']['none']['authority']['fingerprints'],camera_view_counts={k:len(v['camera_views']) for k,v in x['runs'].items()},live_display=x['runs']['fixed']['display'],formal_performance=x['formal_performance'],scope=x['scope'])
    Path('evidence/M0R74-bundle-summary.json').write_text(canonical(summary)+'\n');print(canonical(summary))
