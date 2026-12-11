import json,hashlib,gzip,random,time,statistics,tempfile,sys
from pathlib import Path
from copy import deepcopy
from src.m0 import digest,canonical
from src import m0_v19 as w,road_land,world_projection,micro_world_map as maps,civil_geography_candidate as civ
from src.evolution_view_candidate import frame,pack,seek
from tools.experiment_m0r105_observation import run as run105
PINS={'M0R30-source':'62eba41e3472ff398ba85a327c039f04c5c7034fd9b34f0614d1e6f7c35682c0','M0R105-observation':'3fbec4784e2c388c60befd90d495b3abfe28f0d4e7fbd69288bb9b99dac4282a','M0R106-peak':'75239329badfe142c721eaa2f6aec0d841656e71f705b9d68313d477f3aa4e9e','M0R75-civil-raw':'faf67f1a85594d672dfc491a7433abbf777b95857f50700967c5a46e441798ec'}
def load(name):
    raw=Path('evidence',name+'.json').read_bytes();assert hashlib.sha256(raw).hexdigest()==PINS[name];return json.loads(raw)
def independent(f,s):
    n=s['natural']; ref=world_projection.reference(s); c=f['civil']; assert c['registered_use_area_mm2']==ref['registered_use_area_mm2'] and c['ocean_overlay_area_mm2']==ref['ocean_overlay_area_mm2']
    for q in ref['cells']:
        k=q['id']; a,b=(f['cells'][k][v] for v in ('natural','registry'))
        assert (a['elevation_mm'],a['ocean'],a['use'],int(a['water_ng']),int(a['bed_solid_ng']),int(a['suspended_ng']))==(q['elevation_mm'],q['ocean'],q['use'],q['water_ng'],n['bed_solid_ng'][k],n['suspended_ng'][k]);assert (b['registered_owner'],b['registered_use'],b['ocean'])==(q['owner'],q['use'],q['ocean'])
    if s['civil'] is None: assert not c['villages'] and not c['road_cells']
    else: assert {k:(v['plot'],v['population']) for k,v in s['civil']['villages'].items()}=={k:(v['cell'],v['population']) for k,v in c['villages'].items()}
    assert digest(s)==f['map']['source_hash']
def natural():
    s=load('M0R30-source'); o=load('M0R105-observation'); peak=load('M0R106-peak'); assert json.loads(json.dumps(run105()))==o
    b=s['base']; i=w.identity('natural'); frames=[]; states=[b]+[r['snapshot'] for r in s['raw']]
    for j,st in enumerate(states):
        t=o['transitions'][j-1] if j else None
        if j: assert digest(s['raw'][j-1]['receipt'])==t['receipt_sha256'] and s['raw'][j-1]['receipt']['state_hash']==digest(st) and t['start_ns']==states[j-1]['tick']
        f=frame(st,i,digest(st),b,o['snapshots'][j],t);independent(f,st);frames.append(f)
    return frames,peak['full']
def civil():
    old={x['name']:x['projection'] for x in load('M0R75-civil-raw')}; frames=[]; C=road_land.CYCLE
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'w.db';world=w.World(p);b=world.snapshot();i=w.identity('civil')
        def capture(name):
            s=world.snapshot(); f=frame(s,i,digest(s),b);independent(f,s)
            if name in old: assert civ.project(s,i,digest(s))==old[name]
            f['civil']['event_name']=name;frames.append(f)
        def op(name,operation,actor='coordinator',**args):
            s=world.snapshot();r=world.execute(actor,w.command('geo75-'+str(s['version']),s['version'],operation,**args),s['generation']);assert r['state_hash']==digest(world.snapshot());capture(name);frames[-1]['civil']['receipt_sha256']=digest(r)
        capture('genesis');op('one_active','build','alice',project_id='A-road',village='A',plot='r3c2',kind='road');op('two_active','build','bob',project_id='B-road',village='B',plot='r3c3',kind='road');op('complete','step',to=C)
        op('offered','offer','alice',contract_id='cargo',seller='A',buyer='B',grain_g=1,price=1,expiry=2*C);op('accepted','accept','bob',contract_id='cargo');op('dispatched','dispatch','alice',contract_id='cargo');op('flood','sea_level',level_mm=5000);op('held','step',to=2*C);op('recede','sea_level',level_mm=0);op('delivered','step',to=3*C)
        final=world.verify();world.close();world=w.World(p);assert world.verify()==final;world.close()
    return frames

def wire(x):return (canonical(x)+'\n').encode()
def run():
    a,peak=natural();b=civil();result={};rng=random.Random(114)
    for name,fs in [('natural',a),('civil',b)]:
        h=[digest(f) for f in fs];full=pack(fs);delta=pack(fs,delta=True);order=list(range(len(fs)))+[rng.randrange(len(fs)) for _ in range(100)]
        for j in order:assert seek(full,j,h)==seek(delta,j,h)==fs[j]
        fw,dw=wire(full),wire(delta);sizes=[len(fw),len(dw),len(gzip.compress(fw,mtime=0)),len(gzip.compress(dw,mtime=0))]
        result[name]=dict(frames=fs,hashes=h,delta=delta,full_bytes=sizes[0],delta_bytes=sizes[1],full_gzip_bytes=sizes[2],delta_gzip_bytes=sizes[3],seek_checks=len(order),delta_cells=[len(r['cells']) for r in delta],same_tick=sum(f['map']['tick_ns']==g['map']['tick_ns'] for f,g in zip(fs,fs[1:])),storage_candidate=sizes[1]<sizes[0] and sizes[3]<sizes[2])
    return dict(pins=PINS,scope='separate synthetic privileged read-only streams, no physical runtime or inferred hazard damage',natural_peak=peak,streams=result)
def cost(result):
    out={}
    for name,s in result['streams'].items():
        fs,h=s['frames'],s['hashes'];rows=[]
        for i in range(5):
            row={}
            for mode in ([False,True] if i%2==0 else [True,False]):
                t=time.perf_counter_ns();p=pack(fs,delta=mode);data=wire(p);rec=json.loads(data);build=time.perf_counter_ns()-t;t=time.perf_counter_ns()
                for _ in range(4):
                    for j,f in enumerate(fs):assert seek(rec,j,h)==f
                row[str(mode)]={'build_ns':build,'seek_ns':time.perf_counter_ns()-t}
            rows.append(row)
        out[name]=dict(pairs=rows,build_ratio=statistics.median(r['True']['build_ns']/r['False']['build_ns'] for r in rows),seek_ratio=statistics.median(r['True']['seek_ns']/r['False']['seek_ns'] for r in rows))
    return out
if __name__=='__main__':
    r=run();print(json.dumps(cost(r) if '--cost' in sys.argv else r,sort_keys=True,separators=(',',':'),allow_nan=False))
