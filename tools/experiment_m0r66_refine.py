import json,sys,time,tracemalloc,statistics
from pathlib import Path
from math import sqrt,fsum
from fractions import Fraction as F
from src.terrain_mesh_candidate import mesh,snapshot
from src.terrain_normals_candidate import frac,limit,normals,normal_obj
from src.terrain_refine_candidate import vertices,sharp,refine
from tools.experiment_m0r64_geo01 import landscape
from src import m0_v19 as rt
from src.m0 import digest


def fixture(a,b):
    z=[[int(a*((c-1.5)**2+1/12)+b*((r-1.5)**2+1/12)) for c in range(4)] for r in range(4)]
    # coefficients multiples of 12, exact integer means
    return mesh(z,1000)


def rms(m,selected,a,b):
    v=vertices(m); errors=[]
    for o in selected:
        faces=[f for f,k in zip(m['faces'],m['owners']) if k==o]; r,c=map(int,o[1:].split('c'))
        for i in range(9):
            for j in range(9):
                x=F(1000*c)+F(1000*(2*i+1),18); y=-F(1000*r)-F(1000*(2*j+1),18)
                truth=a*(x/1000-2)**2+b*(-y/1000-2)**2
                for f in faces:
                    p,q,t=(v[k] for k in f); d=(q[0]-p[0])*(t[1]-p[1])-(q[1]-p[1])*(t[0]-p[0])
                    u=((x-p[0])*(t[1]-p[1])-(y-p[1])*(t[0]-p[0]))/d; w=((q[0]-p[0])*(y-p[1])-(q[1]-p[1])*(x-p[0]))/d
                    if min(u,w,1-u-w)>=0:
                        errors.append(float(p[2]+u*(q[2]-p[2])+w*(t[2]-p[2])-truth)**2); break
                else: raise AssertionError('sample gap')
    return sqrt(fsum(errors)/len(errors)) if errors else None


def trial(a,b,fit=False):
    base=fixture(a,b); _,bs=normals(base); constrained,status=limit(base,slope_limit=bs['max_slope']); eligible=('r1c1','r1c2','r2c1','r2c2'); protected=('r2c2',)
    # GEO01 input deliberately retained; GEO02 is a separate comparator.
    ctrl,sel=refine(base,eligible,protected); cand,sel2=refine(base,eligible,protected,smooth=not fit,fit=fit); assert sel==sel2
    metrics={}
    for name,m in [('geo01',base),('geo02',constrained),('control',ctrl),('candidate',cand)]:
        _,s=normals(m); _,angles=sharp(m)
        metrics[name]=dict(s,selected_angle=max(angles[k] for k in sel) if sel else 0.,rms_mm=rms(m,sel,a,b),overshoot_mm=float(frac(m['overshoot_mm'])),faces=len(m['faces']),vertices=len(m['vertices']))
    u,v=metrics['control'],metrics['candidate']; old=metrics['geo01']
    assert abs(old['rms_mm']-u['rms_mm'])<=1e-9 and abs(old['selected_angle']-u['selected_angle'])<=1e-6
    ok=bool(sel) and v['selected_angle']<=.9*u['selected_angle'] and v['rms_mm']<u['rms_mm'] and v['max_slope']<=1.1*u['max_slope'] and v['overshoot_mm']<=u['overshoot_mm']
    if fit: ok=ok and v['max_angle_deg']<=u['max_angle_deg']+1e-6
    for name,m in [('base',base),('control',ctrl),('candidate',cand)]:
        Path(f'evidence/M0R66-{a}-{name}{"-fit" if fit else ""}.obj').write_text(normal_obj(m,normals(m)[0]))
    applied=cand if ok else base
    assert (applied is base)==(not ok)
    return dict(coeff=[a,b],selected=sel,protected=protected,metrics=metrics,geo02_status=status,screen='PASS_BOUNDED' if ok else 'ROLLBACK',applied_faces=len(applied['faces']),source_unchanged=True)


def experiment(fit=False):
    rows=[trial(-240,-120,fit),trial(360,120,fit)]
    raw=json.loads(Path('evidence/M0R30-source.json').read_text()); idx=json.loads(Path('evidence/M0R37-timeline.json').read_text())['index']; states=(raw['base'],raw['raw'][-1]['snapshot']); hashes=(idx[0]['state_hash'],idx[-1]['state_hash'])
    unknown=[]
    for name,m in zip(('initial','final','landscape'),[snapshot(s,rt.identity('natural'),h) for s,h in zip(states,hashes)]+[mesh(landscape(),250000)]):
        hits,_=sharp(m); out,sel=refine(m,smooth=True); assert out is m and not sel; unknown.append(dict(name=name,detected=len(hits),changed=0))
    assert all(digest(s)==h for s,h in zip(states,hashes))
    return dict(cases=rows,unknown=unknown,screen='PASS_BOUNDED' if all(r['screen']=='PASS_BOUNDED' for r in rows) else 'PARTIAL_OR_FAIL')


def cost():
    b=fixture(-240,-120); rows={}
    for name,eligible,smooth in [('detect_only',(),False),('subdivision',('r1c1','r1c2','r2c1'),False),('reconstruction',('r1c1','r1c2','r2c1'),True),('fit',('r1c1','r1c2','r2c1'),False)]:
        samples=[]
        for _ in range(3):
            tracemalloc.start(); t=time.perf_counter_ns(); out,sel=refine(b,eligible,smooth=smooth,fit=name=='fit'); dt=time.perf_counter_ns()-t; _,peak=tracemalloc.get_traced_memory();tracemalloc.stop(); samples.append(dict(ns=dt,peak_bytes=peak))
        rows[name]=samples
    return rows

if __name__=='__main__': print(json.dumps(cost() if '--cost' in sys.argv else experiment('--fit' in sys.argv),sort_keys=True,separators=(',',':')))
