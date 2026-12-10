import json,sys,time,statistics
from pathlib import Path
from src.m0 import digest
from src import m0_v19 as rt
from src.terrain_mesh_candidate import mesh,snapshot,obj
from src.terrain_lod_candidate import plan,select,emit,verify
from tools.experiment_m0r64_geo01 import landscape


def fixtures():
    raw=json.loads(Path('evidence/M0R30-source.json').read_text()); idx=json.loads(Path('evidence/M0R37-timeline.json').read_text())['index']; states=(raw['base'],raw['raw'][-1]['snapshot']); hashes=(idx[0]['state_hash'],idx[-1]['state_hash'])
    a,b=[snapshot(s,rt.identity('natural'),h) for s,h in zip(states,hashes)]
    assert all(digest(s)==h for s,h in zip(states,hashes))
    return [('affine',mesh([[100*r+200*c for c in range(32)] for r in range(32)],250000)),('plateau_ridge',mesh([[max(0,100000-25000*abs(c-15)) for c in range(32)] for r in range(32)],250000)),('landscape',mesh(landscape(),250000)),('initial',a),('final',b)]


def run():
    cases=[]
    for name,m in fixtures():
        h=digest(m);p=plan(m);side=m['side_mm'];nr,nc=m['rows'],m['cols'];center=(nc*side//2,-nr*side//2,0); far=(center[0],center[1],100*side);enter=4*side;exit=3*side;protected=['r0c0']; previous=None;views=[]
        for label,camera,ent,ex in [('all_fine',center,1000*side,999*side),('mixed',center,enter,exit),('far',far,enter,exit),('return',center,enter,exit),('fine_again',center,1000*side,999*side)]:
            # reset prior for forced fine views; mixed -> far -> return maintains hysteresis
            s=select(p,camera,ent,ex,previous=previous,protected=protected);l=emit(m,p,s);a=verify(m,l);l.update(edge_count=a['edges'],boundary_edges=a['boundary_edges']);assert digest(m)==h
            out=obj(l);Path(f'evidence/M0R71-{name}-{label}.obj').write_text(out)
            views.append(dict(label=label,coarse=len(s['coarse']),**a,obj_bytes=len(out.encode()),camera_mm=camera,coarse_owners=s['coarse']));previous=s
        assert views[0]['faces']==views[-1]['faces']==len(m['faces'])
        cases.append(dict(name=name,owners=nr*nc,source_hash=h,eligible=sum(q is not None for _,_,_,q in p['entries']),views=views))
    return dict(screen='PASS_BOUNDED_LOSSLESS_NOT_ACTIVATED',cases=cases,physics_mutation=False,formal_performance='NOT_RUN')


def cost():
    rows=[]
    for name,m in fixtures()[:3]:
        p=plan(m);side=m['side_mm'];camera=(0,0,100*side);s=select(p,camera,4*side,3*side);fine=select(p,camera,1000*side,999*side)
        def measure(fn):
            t=time.perf_counter_ns();fn();return time.perf_counter_ns()-t
        plan(m);emit(m,p,s);emit(m,p,fine);obj(m);obj(emit(m,p,s))
        samples={k:[] for k in ['plan','select','emit_fine','emit_lod','obj_fine','obj_lod']}
        for i in range(5):
            samples['plan'].append(measure(lambda:plan(m)));samples['select'].append(measure(lambda:select(p,camera,4*side,3*side)))
            for mode,st in ([('fine',fine),('lod',s)] if i%2==0 else [('lod',s),('fine',fine)]):
                samples['emit_'+mode].append(measure(lambda:emit(m,p,st)));l=emit(m,p,st);samples['obj_'+mode].append(measure(lambda:obj(l)))
        rows.append(dict(name=name,samples_ns=samples,median_ns={k:statistics.median(v) for k,v in samples.items()}))
    return dict(scope='single-process warm local CPU diagnostic, 5 samples, no GPU/FPS or formal speed claim',cases=rows)

if __name__=='__main__':print(json.dumps(cost() if '--cost' in sys.argv else run(),sort_keys=True,separators=(',',':')))
