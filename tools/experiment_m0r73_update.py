import json,copy,time,statistics,sys
from pathlib import Path
from src.m0 import digest
from src.terrain_mesh_candidate import mesh,snapshot
from src.terrain_block_lod_candidate import prepare,select,emit
from src.terrain_update_candidate import DisplayCache,SnapshotDisplay
from src import m0_v19 as rt
def grid():return [[100*r+200*c for c in range(8)] for r in range(8)]
def evidence(m):return dict(source=digest(m),cells={o:dict(dry=True,protected=False,material='synthetic') for o in m['owners']})
def dump(p,obj):Path(p).write_text(json.dumps(obj,sort_keys=True,separators=(',',':'))+'\n')
def run():
    z=grid();c=DisplayCache(z,250000);rows=[];m=c.current();e=evidence(m);p,st=c.block_plan(e)
    for name,rc,delta in [('interior',(3,3),500),('boundary',(0,0),-200),('remote',(7,7),300),('repeat',None,0),('wet',None,0),('material',None,0),('dense',None,0)]:
        if rc:z[rc[0]][rc[1]]+=delta
        if name=='dense':z=[[x+100 for x in row] for row in z]
        m,s=c.advance(z);q=mesh(z,250000);assert m==q;e['source']=digest(m)
        if name=='wet':e['cells']['r0c0']['dry']=False
        if name=='material':e['cells']['r6c6']['material']='other'
        p,t=c.block_plan(e);full=prepare(q,e);assert p==full;outs=[]
        for label,scale,approx in [('near',100,False),('strict',125000,False),('approx',125000,True)]:
            out=emit(m,p,select(p,scale,approximate=approx));assert out==emit(q,full,select(full,scale,approximate=approx));dump(f'evidence/M0R73-{name}-{label}.json',out);outs.append(len(out['faces']))
        rows.append(dict(name=name,**s,**t,faces=outs,mesh_hash=digest(m),exact=True))
    raw=json.loads(Path('evidence/M0R30-source.json').read_text());idx=json.loads(Path('evidence/M0R37-timeline.json').read_text())['index'];a,b=raw['base'],raw['raw'][-1]['snapshot'];h0,h1=idx[0]['state_hash'],idx[-1]['state_hash'];identity=rt.identity('natural');c=SnapshotDisplay(a,identity,h0);c.block_plan();m,s=c.advance(b,h1);assert m==snapshot(b,identity,h1) and digest(a)==h0 and digest(b)==h1;p,t=c.block_plan();assert all(not x['options'] for x in p['blocks']);dump('evidence/M0R73-archived.json',m)
    return dict(screen='PASS_BOUNDED_NOT_ACTIVATED',cases=rows,archived=dict(**s,**t,exact=True),physics_changed=False,formal_performance='NOT_RUN')
def cost():
    base=grid();z=copy.deepcopy(base);z[3][3]+=500;times={k:[] for k in ('local_mesh','local_cache','full_mesh','full_prepare')}
    for _ in range(3):
        c=DisplayCache(base,250000);c.block_plan(evidence(c.current()));t=time.perf_counter_ns();m,_=c.advance(z);times['local_mesh'].append(time.perf_counter_ns()-t);t=time.perf_counter_ns();c.block_plan(evidence(m));times['local_cache'].append(time.perf_counter_ns()-t);t=time.perf_counter_ns();q=mesh(z,250000);times['full_mesh'].append(time.perf_counter_ns()-t);t=time.perf_counter_ns();prepare(q,evidence(q));times['full_prepare'].append(time.perf_counter_ns()-t)
    return dict(scope='3 local warm samples; no formal performance',samples_ns=times,median_ns={k:statistics.median(v) for k,v in times.items()})
if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else run(),sort_keys=True,separators=(',',':')))
