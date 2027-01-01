# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Attribute a fixed-bin L2 minus L1 difference without changing the solver.

Predeclared support: native bin 10, 1 m², 1000 identical 1 ms windows. Recover
the active layer, depth and specific discharge BEFORE transport, including
rain. Require each diagnostic demand to match the exact stored binary64.
Report unmatched marine masks separately. This is an identity, not a
counterfactual experiment or a claim about convergence.
"""
from collections import Counter
from contextlib import closing
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from sea_sources import (NG, MS, LOCAL, LocalBasin, bound, coverage, integer,
                         need, q, ro, support)

BIN = 10
HERE = Path(__file__).resolve().parent


def opening(core, i, area, rainfall):
    v, x, y, _ = map(q, core['stocks'][i])
    a = sum((q(m) for _, m in core['layers'][i][0]), F())
    need(v >= 0 and rainfall == area / 10**8 and a >= 0, 'rain, depth or active mass')
    return list(map(float, ((v + rainfall)/area, x/area, y/area, a)))


def probe(material, rows):
    p = subprocess.run(['node', str(HERE/'sea_opening.cjs')], check=True,
                       input=json.dumps(dict(material=material, rows=rows), allow_nan=False),
                       text=True, capture_output=True, timeout=45)
    return json.loads(p.stdout)


def rows_for(keys, indices, area, state, tr):
    names = {keys[i]:i for i in indices}
    ocean = set(state['wet'])
    local = {i:{} for i in indices}
    for name, i, j, c, d, request, paid in tr['solid']:
        kind, key = name.split(':',1)
        if kind not in ('E','D') or key not in names:
            continue
        need(i == j == names[key] and (c,d) == ((0,1) if kind=='E' else (1,0))
             and kind not in local[i], 'bad source payment')
        local[i][kind] = q(request), integer(paid)
    dry = Counter()
    for name, (k,c), (target,d), value in tr['dry']:
        if k in names:
            need(name=='dry:'+k and (k,c,d)==(target,1,0), 'dry payment')
            dry[names[k]] += integer(value,1)
    for i in indices:
        rain = q(tr['rain'][i])
        if keys[i] in ocean:
            need(not local[i] and not rain, 'unexpected sea demand')
            yield None, F(), 0, 0, dry[i]
        else:
            need(set(local[i]) == {'E','D'}, 'missing local demand')
            request, paid = local[i]['E']
            yield opening(state['core'], i, area, rain), request, paid, local[i]['D'][1], dry[i]


def inspect(base, entry, factor):
    directory = base / ('L'+str(factor)) / 'world'
    pin = entry['writer']['sha256']
    path, w = bound(directory, pin)
    need(w == entry['world'] and w['factor'] == factor and w['steps'] == 1000
         and w['model'] == LOCAL and entry['proof']['full_chain']=='PASS', 'wrong history')
    model = LocalBasin(base/'root', factor)
    from src.r02_epoch_ledger import canonical
    from src.m1_authority_bridge import config
    bins = support(model, factor)
    indices = [i for i,j in enumerate(bins) if j == BIN]
    ncell = factor**2
    need(len(indices)==ncell, 'support')
    area = F(1,ncell)
    rows, prior, state, count = [], None, None, 0
    with closing(ro(path)) as db:
        for seq,digest,raw in db.execute('select seq,hash,body from epoch_events order by seq'):
            event = json.loads(raw)
            after = event['state']
            need(sha256(raw.encode()).hexdigest()==digest and prior==event['prior']
                 and count==seq==event['seq'] and event['epoch']==0 and
                 event['tick']==after['tick']==seq*MS and after['model']==LOCAL, 'chain')
            if seq==0:
                need(canonical(after)==canonical(model.initial), 'origin')
            else:
                need(event['kind']=='advance' and event['request']['dt_ns']==MS, 'window')
                tr = event['receipt']['transport']
                need(not tr['reset'], 'prescribed boundary')
                rows.extend(rows_for(model.keys, indices, area, state, tr))
            prior, state, count = digest, after, count+1
    need(count==1001 and [1000,0,10**9,prior]==w['head'] and
         bound(directory,pin)==(path,w), 'changed or incomplete')
    active = [r[0] for r in rows if r[0] is not None]
    result = probe(config()['material'], active)
    need(len(active)==len(result['responses']), 'response count')
    answer = iter(result['responses'])
    samples, paid, deposited, dry, requested = [], 0, 0, 0, F()
    peak, positive, onset = None, 0, None
    for idx,(r, expected, e, d, back) in enumerate(rows):
        paid += e
        deposited += d
        dry += back
        requested += expected
        if r is None:
            samples.append(None)
            continue
        shear, part, demand = next(answer)
        need(F(demand)==expected and 0<=part<=1, 'native opening demand mismatch')
        samples.append((F(r[3]),F(part),expected,r[:3]))
        if expected:
            positive += 1
            if onset is None:
                onset = idx//ncell
        if peak is None or expected > peak['requested_kg']:
            peak = dict(start_ms=idx//ncell,cell_index=indices[idx%ncell],
                        depth_m=r[0],specific_discharge_m2_s=r[1:3],active_kg=r[3],
                        shear_Pa=shear,requested_kg=demand)
    need(len(rows)==1000*ncell,'time/area')
    return samples, dict(native_cell_windows=len(rows), exact_demand_matches=len(active),
                         threshold_Pa=result['threshold'], peak_native_request=peak,
                         first_positive_start_ms=onset, positive_m2_s=positive/(1000*ncell),
                         nonmarine_m2_s=len(active)/(1000*ncell), requested_kg=float(requested),
                         erosion_ng=paid, deposition_ng=deposited, dry_return_ng=dry,
                         net_ng=paid-deposited-dry)


def split(a,b):
    """One coarse cell versus one of its four equal-area subcells."""
    p = a[2]/4 if a else F()
    r = b[2] if b else F()
    if a is None or b is None:
        return F(), F(), r-p, F()
    x,u = a[:2]
    y,v = b[:2]
    x /= 4
    inventory = (y-x)*(v+u)/2
    fraction = (y+x)*(v-u)/2
    return inventory, fraction, F(), r-p-inventory-fraction


def hydraulic_terms(a,b,depth_a_flow_b,depth_b_flow_a):
    """Symmetric two-order finite difference at equal area, not a simulation."""
    weight = (a[0]/4 + b[0])/2
    u,v = a[1],b[1]
    p,r = F(depth_a_flow_b),F(depth_b_flow_a)
    flow = weight * ((p-u)+(v-r))/2
    depth = weight * ((r-u)+(v-p))/2
    need(depth + flow == weight*(v-u), 'paired fraction closure')
    return depth,flow


def hydraulic_split(a,b):
    from src.m1_authority_bridge import config
    pairs = [(a[i//4],y) for i,y in enumerate(b) if y and a[i//4]]
    mixed = []
    for x,y in pairs:
        h0,qx0,qy0 = x[3]
        h1,qx1,qy1 = y[3]
        mixed.extend([[h0,qx1,qy1,1],[h1,qx0,qy0,1]])
    results = probe(config()['material'],mixed)['responses']
    need(len(results)==len(mixed), 'paired count')
    depth = flow = F()
    for i,(x,y) in enumerate(pairs):
        h,qx = hydraulic_terms(x,y,results[2*i][1],results[2*i+1][1])
        depth += h
        flow += qx
    return depth,flow


def compare(a,b):
    need(len(a)==1000 and len(b)==4000, 'aligned one-second samples')
    parts = [F()]*4
    time = Counter()
    sectors = [F()]*4
    for j, row in enumerate(b):
        left = a[j//4]
        time['both' if row and left else 'L2_only' if row else 'L1_only' if left else 'neither'] += 1
        terms = split(left,row)
        for i,value in enumerate(terms):
            parts[i] += value
        sectors[j//1000] += sum(terms)
    total = sum(t[2] for t in b if t) - sum(t[2] for t in a if t)
    need(sum(parts)==total==sum(sectors), 'attribution closure')
    depth,flow = hydraulic_split(a,b)
    need(depth+flow==parts[1], 'response attribution closure')
    return dict(request_delta_kg=float(total), shared_active_mass_term_kg=float(parts[0]),
                shared_depth_term_kg=float(depth), shared_discharge_term_kg=float(flow),
                shared_shear_response_term_kg=float(parts[1]), unmatched_mask_kg=float(parts[2]),
                binary64_product_residual_kg=float(parts[3]), closure_kg=0,
                quarter_second_deltas_kg=list(map(float,sectors)),
                joint_area_time_m2_s={k:v/4000 for k,v in sorted(time.items())})


def run(base, raw, pin):
    need(sha256(raw).hexdigest()==pin, 'external manifest')
    doc=json.loads(raw)
    coverage(doc)
    a,x=inspect(base,doc['worlds']['L1'],1)
    b,y=inspect(base,doc['worlds']['L2'],2)
    change=compare(a,b)
    for k in ['erosion_ng','deposition_ng','dry_return_ng','net_ng']:
        change[k]=y[k]-x[k]
    return dict(scope='Opening local source over a fixed square metre, L2 minus L1. No solver replay.',
                bin_index=BIN, L1=x, L2=y, change=change, formal='NOT_ADMITTED')


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).read_bytes(),
                         sys.argv[3]),indent=2,sort_keys=True,allow_nan=False))
