import json
from pathlib import Path
from fractions import Fraction as F
from math import exp,sin,cos
from src.terrain_mesh_candidate import mesh,snapshot,obj
from src import m0_v19 as rt
from src.m0 import digest


def landscape():
    # Synthetic elevation samples only; no claimed hydrology.
    return [[round(1000*(-170+24*(31-c)+800*exp(-((c-8)**2+(r-9)**2)/35)+520*exp(-((c-13)**2+(r-23)**2)/40)-300*exp(-((c-15-3*sin(r/5))**2)/6)+35*sin(r/3)*cos(c/4))) for c in range(32)] for r in range(32)]


def verify_export(m):
    s=obj(m); v=[]; f=[]; owners=[]; owner=None
    for l in s.splitlines():
        if l.startswith('v '): v.append(tuple(map(F,l.split()[1:])))
        if l.startswith('g '): owner=l.split()[1]
        if l.startswith('f '): f.append(tuple(int(k)-1 for k in l.split()[1:])); owners.append(owner)
    err=max(abs(x-F(int(a),int(b))/1000) for p,q in zip(v,m['vertices']) for x,(a,b) in zip(p,q))
    assert len(v)==len(m['vertices']) and f==m['faces'] and owners==m['owners'] and err<=F(1,10**9)
    return s,float(err)


def experiment():
    raw=json.loads(Path('evidence/M0R30-source.json').read_text()); idx=json.loads(Path('evidence/M0R37-timeline.json').read_text())['index']
    states=(raw['base'],raw['raw'][-1]['snapshot']); hashes=(idx[0]['state_hash'],idx[-1]['state_hash'])
    assert states[0]==rt.genesis('natural')
    a,b=[snapshot(s,rt.identity('natural'),h) for s,h in zip(states,hashes)]
    c=mesh(landscape(),250000); c.update(synthetic=True,source_hash=digest(landscape()))
    cases=[]
    for name,m in zip(('initial','final','landscape'),(a,b,c)):
        s,err=verify_export(m); Path(f'evidence/M0R64-{name}.obj').write_text(s)
        cases.append(dict(name=name,vertices=len(m['vertices']),faces=len(m['faces']),edges=m['edge_count'],boundary_edges=m['boundary_edges'],cells=m['rows']*m['cols'],side_mm=m['side_mm'],integral_mm3=m['integral_mm3'],source_min_mm=m['source_min_mm'],source_max_mm=m['source_max_mm'],mesh_min_mm=m['mesh_min_mm'],mesh_max_mm=m['mesh_max_mm'],overshoot_mm=m['overshoot_mm'],export_error_m=err,source_hash=m['source_hash'],version=m.get('version'),tick_ns=m.get('tick_ns')))
    assert all(digest(s)==h for s,h in zip(states,hashes))
    return dict(cases=cases,archived_integral_delta_mm3=str(int(b['integral_mm3'])-int(a['integral_mm3'])),screen='PASS_BOUNDED',read_only=True,new_simulation=False)

if __name__=='__main__': print(json.dumps(experiment(),sort_keys=True,separators=(',',':')))
