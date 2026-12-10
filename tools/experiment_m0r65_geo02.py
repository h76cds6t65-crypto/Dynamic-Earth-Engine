import json,sys
from pathlib import Path
from src.terrain_mesh_candidate import mesh,snapshot
from src.terrain_normals_candidate import limit,normals,normal_obj,frac
from tools.experiment_m0r64_geo01 import landscape,verify_export
from src import m0_v19 as rt
from src.m0 import digest


def trial(name,b,constrained=False):
    bn,bs=normals(b); c,status=limit(b,slope_limit=bs['max_slope'] if constrained else None); cn,cs=normals(c)
    for k in ('faces','owners','cell_area_mm2','cell_integral_mm3','integral_mm3','source_hash'):
        assert b.get(k)==c.get(k),k
    verify_export(c); s=normal_obj(c,cn); lines=s.splitlines()
    vs=[tuple(map(float,l.split()[1:])) for l in lines if l.startswith('vn ')]
    assert len(vs)==len(cn) and max(abs(x-y) for p,q in zip(vs,cn) for x,y in zip(p,q))<=1e-9
    assert [tuple(l.split()[1:]) for l in lines if l.startswith('f ')]==[tuple(f'{i+1}//{i+1}' for i in f) for f in c['faces']]
    Path(f'evidence/M0R65-{name}.obj').write_text(s)
    return dict(name=name,status=status,base_overshoot_mm=float(frac(b['overshoot_mm'])),candidate_overshoot_mm=float(frac(c['overshoot_mm'])),baseline=bs,candidate=cs,slope_gate=cs['max_slope']<=1.1*bs['max_slope'],geometry_exact=True)


def experiment(constrained=False):
    raw=json.loads(Path('evidence/M0R30-source.json').read_text()); idx=json.loads(Path('evidence/M0R37-timeline.json').read_text())['index']
    states=(raw['base'],raw['raw'][-1]['snapshot']); hashes=(idx[0]['state_hash'],idx[-1]['state_hash'])
    meshes=[snapshot(s,rt.identity('natural'),h) for s,h in zip(states,hashes)]
    c=mesh(landscape(),250000); c.update(synthetic=True,source_hash=digest(landscape())); meshes.append(c)
    rows=[trial(n,m,constrained) for n,m in zip(('initial','final','landscape'),meshes)]
    assert all(digest(s)==h for s,h in zip(states,hashes))
    stress=trial('stress',mesh([[0,100],[100,0]],100),constrained)
    ok=all(r['status']=='LIMITED' and r['slope_gate'] for r in rows)
    return dict(cases=rows,stress=stress,screen='PASS_BOUNDED' if ok else 'NOT_ADOPTED',read_only=True)

if __name__=='__main__': print(json.dumps(experiment("--constrained" in sys.argv),sort_keys=True,separators=(',',':')))
