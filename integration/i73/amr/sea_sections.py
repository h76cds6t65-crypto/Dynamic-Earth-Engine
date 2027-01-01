# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Read-only common-support comparisons after replay. No model or gate changes."""
from collections import deque
from contextlib import closing
from fractions import Fraction as F
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

from basin_accounts import q,NG
from parallel_replay import ro
from run_basin import LocalBasin,bound,need
from run_sea_front import SeaFront,seal

FIELDS = ('water_m3','surface_m3','solid_kg','suspended_kg','carbon_ng','marine_m2')
ORIGINAL = (0,1,5)
# Independent specific bulk volumes in m³/kg, material order of I62.
BULK = (F(1,1600),F(1,1590),F(1,1325))


def slices(columns,edges,seeds):
    """Flood all positive-thickness horizontal slices in parallel as integer bits."""
    heights = {h:i for i,h in enumerate(sorted({h for pair in columns for h in pair}))}
    masks = []
    for z,top in columns:
        need(z<=top,'negative column')
        masks.append((1<<heights[top])-(1<<heights[z]))
    links = [[] for _ in columns]
    for i,j in edges:
        links[i].append(j)
        links[j].append(i)
    wet = [0]*len(masks)
    todo = deque(seeds)
    for i in seeds:
        wet[i] = masks[i]
    while todo:
        i = todo.popleft()
        for j in links[i]:
            add = wet[i]&masks[j]&~wet[j]
            if add:
                wet[j] |= add
                todo.append(j)
    return {i for i,v in enumerate(wet) if v}


def bins(f,s,compact):
    u = s['physical'] if 'physical' in s else s['core']
    c = compact.core
    mapping = c.surface.mapping['parents']
    groups = [[F(0)]*len(FIELDS) for _ in range(25)]
    areas = [F(0)]*25
    columns = []
    wet = set(s['wet'])
    known = set()
    for i,(k,a,d,raw,(active,sub,pore)) in enumerate(zip(
            c.keys,c.area,c.datum,u['stocks'],u['layers'],strict=True)):
        parent,area = mapping[k]
        r,col = divmod(parent,5*f)
        j = r//f*5+col//f
        need(a==area and 0<=j<25,'cell support')
        areas[j] += a
        v,ss = q(raw[0]),q(raw[3])
        bed = bulk = F(0)
        for material,amount in active+sub:
            need(type(material) is int and 0<=material<len(BULK),'material')
            kg = q(amount)
            bed += kg
            bulk += kg*BULK[material]
        z = d+bulk/a
        columns.append((z,z+v/a))
        values = (v+q(pore),v,bed+ss,ss,sum(u['carbon'][k]),a if k in wet else 0)
        for field,value in enumerate(values):
            groups[j][field] += value
        if j in ORIGINAL:
            known.add(i)
    need(areas==[1]*25,'common 25-bin footprint')
    boundaries = {i for i,j,*_ in c.surface.mesh.faces if j is None}
    links = [(i,j) for i,j,*_ in c.surface.mesh.faces if j is not None]
    actual = slices(columns,links,known&boundaries)
    need({c.keys[i] for i in actual}==wet,'independent slice flood')
    stage = sum(columns[i][1]*c.area[i] for i in actual)/sum(c.area[i] for i in actual)
    need(stage==q(s['head_m']),'exact mean level')
    return groups


def inspect(root,d,trust,audit,*,front=False):
    """Use an already authenticated inventory report, never an unbound new gate."""
    bind = seal if front else bound
    path,w = bind(d,trust)
    f = w['factor']
    key = 'controller' if front else 'model'
    m = (SeaFront if front else LocalBasin)(root,f,cached=False)
    need(w[key]==audit[key]==(m.controller if front else m.model) and
         audit['factor']==f and w['head'][2]==10**9 and
         audit.get('windows' if front else 'steps')==1000 and
         not any(audit['exact_residuals'].values()),'one-second resolved run only')
    from src.r02_epoch_ledger import canonical
    with closing(ro(path)) as db:
        def extract(i):
            h,raw = db.execute('select hash,body from epoch_events where seq=?',(i,)).fetchone()
            b = json.loads(raw)
            need(sha256(raw.encode()).hexdigest()==h and b['seq']==i and
                 ([i,b['epoch'],b['tick'],h]==w['head'] if i else
                  canonical(b['state'])==canonical(m.initial)),'endpoint')
            s = b['state']
            model = m.coast.current(s).compact if front else m.compact
            return bins(f,s,model)
        first,last = extract(0),extract(w['head'][0])
    need([i for i,row in enumerate(first) if row[-1]]==list(ORIGINAL) and
         sum(r[-1] for r in first)==3 and bind(d,trust)==(path,w),'original cut')
    gross = audit['initial_cut']['gross']
    net = [F(gross['in_'+k])-F(gross['out_'+k]) for k in
           ('water_m3','suspended_ng','carbon_ng')]
    stored = [sum(last[i][j]-first[i][j] for i in ORIGINAL)*scale
              for j,scale in ((0,1),(2,NG),(4,1))]
    unmatched = [a-b for a,b in zip(stored,net,strict=True)]
    names = ('water_m3','solid_ng','carbon_ng')
    result = dict(factor=f,marine_m2=str(sum(row[-1] for row in last)),
                  initial_cut_net=dict(zip(names,map(str,net),strict=True)),
                  storage_minus_net=dict(zip(names,map(str,unmatched),strict=True)),
                  cut_closure='FAIL' if any(unmatched) else 'PASS',
                  wet_and_stage_at_both_endpoints='PASS')
    return result,first,last


def differences(a,b):
    return {field:str(sum(abs(x[j]-y[j]) for x,y in zip(a,b,strict=True)))
            for j,field in enumerate(FIELDS)}


def compare(runs):
    need(set(runs)=={'L1','L2','L4','A1'} and
         all(v[0]['factor']==int(k[1]) for k,v in runs.items()),'comparison set')
    pairs = [('L1','L2'),('L2','L4'),('L1','A1')]
    rows = {a+'_'+b:dict(initial=differences(runs[a][1],runs[b][1]),
                         final=differences(runs[a][2],runs[b][2])) for a,b in pairs}
    a,b,c = [F(runs[k][0]['initial_cut_net']['solid_ng']) for k in ('L1','L2','L4')]
    return dict(scope='One-second diagnostics at equal physical support. The fixed 3 m2 cut is internal. '
                      'Closed exterior. Neither I60 reset export nor a new acceptance gate.',
                summaries={k:v[0] for k,v in runs.items()},common_bins_L1=rows,
                absolute_net_differences_ng=[str(abs(a-b)),str(abs(b-c))],
                gap_over_abs_fine_percent=float(100*abs(b-c)/abs(c)) if c else None,
                strictly_smaller_difference=abs(b-c)<abs(a-b),original_gate='NOT_RUN',
                independent_solver='NOT_RUN',formal='NOT_ADMITTED')


def compare_pair(runs):
    """Retain only the common one-second support. Never extrapolate missing endpoints."""
    need(set(runs)=={'L1','L2'} and all(v[0]['factor']==int(k[1]) for k,v in runs.items()),
         'pair only')
    a,b = runs['L1'],runs['L2']
    gap = abs(F(a[0]['initial_cut_net']['solid_ng'])-F(b[0]['initial_cut_net']['solid_ng']))
    return dict(scope='Internal 3 m2 cut at one second on two uniform grids only.',
                summaries={k:v[0] for k,v in runs.items()},
                common_bins_L1=dict(initial=differences(a[1],b[1]),final=differences(a[2],b[2])),
                absolute_net_difference_ng=str(gap),three_resolution='NOT_RUN',
                original_gate='NOT_RUN',independent_solver='NOT_RUN',formal='NOT_ADMITTED')


def check_set(base,manifest,trust):
    raw = manifest.read_bytes()
    need(sha256(raw).hexdigest()==trust,'manifest')
    data = json.loads(raw)
    from restore_sea import coverage
    partial = coverage(data)
    runs = {}
    for k in (('L1','L2') if partial else ('L1','L2','L4','A1')):
        entry = data['worlds'][k]
        d = base/k
        audit = (d/'proof/inventory.json').read_bytes()
        need(sha256(audit).hexdigest()==entry['inventory_sha256'],'inventory pin')
        runs[k] = inspect(base/'root',d/'world',entry['writer']['sha256'],json.loads(audit),
                          front=k=='A1')
    return compare_pair(runs) if partial else compare(runs)


if __name__=='__main__':
    print(json.dumps(check_set(Path(sys.argv[1]).resolve(),Path(sys.argv[2]),sys.argv[3]),
                     sort_keys=True,indent=2))
