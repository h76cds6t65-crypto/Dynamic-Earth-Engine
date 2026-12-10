import json,sys,time,tracemalloc
from pathlib import Path
from src.terrain_patch_candidate import patch
from src.terrain_refine_candidate import sharp
from src.terrain_normals_candidate import normals,frac,limit,normal_obj
from tools.experiment_m0r66_refine import fixture,rms,landscape,mesh,snapshot,rt,digest


def trial(a,b,full=False,export=False,balanced=False):
    base=fixture(a,b); eligible=('r1c1','r1c2','r2c1','r2c2'); protected=() if full else ('r2c2',)
    control,sel,_=patch(base,eligible,protected); cand,s2,meta=patch(base,eligible,protected,fit="balanced" if balanced else True); assert sel==s2
    constrained,status=limit(base,slope_limit=normals(base)[1]['max_slope']); metrics={}
    for name,m in [('geo01',base),('geo02',constrained),('control',control),('candidate',cand)]:
        _,n=normals(m); _,angles=sharp(m); metrics[name]=dict(n,selected_angle=max(angles[k] for k in sel),rms_mm=rms(m,sel,a,b),overshoot_mm=float(frac(m['overshoot_mm'])),faces=len(m['faces']),vertices=len(m['vertices']))
        if export and name in ('control','candidate'): Path(f'evidence/M0R67-{a}-{int(full)}-{name}{'-balance' if balanced else ''}.obj').write_text(normal_obj(m,normals(m)[0]))
    u,v=metrics['control'],metrics['candidate']; assert abs(u['rms_mm']-metrics['geo01']['rms_mm'])<1e-9 and abs(u['selected_angle']-metrics['geo01']['selected_angle'])<1e-6
    gates=dict(solver=meta['solver']=='OPTIMAL',angle=v['selected_angle']<=.9*u['selected_angle'],rms=v['rms_mm']<u['rms_mm'],slope=v['max_slope']<=1.1*u['max_slope'],overshoot=v['overshoot_mm']<=u['overshoot_mm'],global_angle=v['max_angle_deg']<=u['max_angle_deg']+1e-6)
    ok=all(gates.values()); applied=cand if ok else base
    return dict(coeff=[a,b],full=full,selected=sel,protected=protected,meta=meta,metrics=metrics,gates=gates,screen='PASS_BOUNDED' if ok else 'ROLLBACK',applied_faces=len(applied['faces']),geo02_status=status)


def run(balanced=False):
    rows=[trial(a,b,full,True,balanced) for full in (False,True) for a,b in [(-240,-120),(360,120)]]
    raw=json.loads(Path('evidence/M0R30-source.json').read_text()); idx=json.loads(Path('evidence/M0R37-timeline.json').read_text())['index']; states=(raw['base'],raw['raw'][-1]['snapshot']); hashes=(idx[0]['state_hash'],idx[-1]['state_hash'])
    unknown=[]
    for name,m in zip(('initial','final','landscape'),[snapshot(s,rt.identity('natural'),h) for s,h in zip(states,hashes)]+[mesh(landscape(),250000)]):
        hits,_=sharp(m); out,sel,_=patch(m,fit=True); assert out is m and not sel; unknown.append(dict(name=name,detected=len(hits),changed=0))
    assert all(digest(s)==h for s,h in zip(states,hashes))
    return dict(cases=rows,unknown=unknown,screen='PASS_BOUNDED' if all(r['screen']=='PASS_BOUNDED' for r in rows) else 'PARTIAL_OR_FAIL')


def cost():
    base=fixture(-240,-120); eligible=('r1c1','r1c2','r2c1'); rows={}
    for name,els,fit in [('detect',(),False),('control',eligible,False),('patch',eligible,True),('balanced',eligible,'balanced')]:
        samples=[]
        for _ in range(3):
            tracemalloc.start(); t=time.perf_counter_ns(); patch(base,els,fit=fit); dt=time.perf_counter_ns()-t; _,peak=tracemalloc.get_traced_memory();tracemalloc.stop(); samples.append(dict(ns=dt,peak_bytes=peak))
        rows[name]=samples
    return rows

if __name__=='__main__': print(json.dumps(cost() if '--cost' in sys.argv else run('--balanced' in sys.argv),sort_keys=True,separators=(',',':')))
