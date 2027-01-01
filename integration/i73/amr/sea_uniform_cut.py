# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Compare three LocalBasin resolutions without borrowing an adaptive endpoint."""
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import sys

from basin_accounts import scan
from run_basin import LOCAL, bound, need
from sea_sections import inspect, differences
from restore_sea import coverage


def compare_uniform(runs):
    keys = ('L1','L2','L4')
    need(set(runs) == set(keys), 'three independent uniform worlds')
    for key in keys:
        summary, first, last = runs[key]
        need(summary['factor'] == int(key[1]) and len(first) == len(last) == 25
             and summary['cut_closure'] == 'PASS', 'support or open account')
    net = [F(runs[key][0]['initial_cut_net']['solid_ng']) for key in keys]
    gaps = [abs(a-b) for a,b in zip(net,net[1:])]
    return dict(scope='Internal fixed 3 m2 cut. Closed exterior. Not I60 export or AMR.',
                summaries={k:runs[k][0] for k in keys},
                common_bins_L1={a+'_'+b:dict(initial=differences(runs[a][1],runs[b][1]),
                                                final=differences(runs[a][2],runs[b][2]))
                                for a,b in zip(keys,keys[1:])},
                absolute_net_differences_ng=list(map(str,gaps)),
                gap_over_abs_fine_percent=float(100*gaps[1]/abs(net[2])) if net[2] else None,
                strictly_smaller_difference=gaps[1]<gaps[0],
                original_gate='NOT_RUN', independent_solver='NOT_RUN',formal='NOT_ADMITTED')


def check(base,manifest,pin,fine,trust,evidence):
    raw = manifest.read_bytes()
    need(sha256(raw).hexdigest()==pin,'external manifest')
    doc = json.loads(raw)
    need('L4' in coverage(doc),'requires the original recovery set')
    runs = {}
    for key in ('L1','L2'):
        d,entry = base/key,doc['worlds'][key]
        report = (d/'proof/inventory.json').read_bytes()
        need(sha256(report).hexdigest()==entry['inventory_sha256']
             and entry['proof']['full_chain']=='PASS','coarser proof')
        runs[key] = inspect(base/'root',d/'world',entry['writer']['sha256'],json.loads(report))
    # Operator supplies a separately retained L4 seal after range_sea.py passes.
    # Check the exact recovery point as well as both one-second endpoints.
    path,w = bound(fine,trust)
    old = doc['worlds']['L4']['world']
    need(w['model']==old['model']==LOCAL and w['factor']==old['factor']==4 and
         w['context']==old['context'] and w['steps']==1000, 'fine history')
    from contextlib import closing
    from parallel_replay import ro
    with closing(ro(path)) as db:
        n,epoch,t,h = old['head']
        row = db.execute('SELECT hash,body FROM epoch_events WHERE seq=?',(n,)).fetchone()
        need(row and row[0]==h==sha256(row[1].encode()).hexdigest()
             and json.loads(row[1])['tick']==t and epoch==0, 'ancestor')
    report = scan(base/'root',fine,trust)
    runs['L4'] = inspect(base/'root',fine,trust,report)
    result = compare_uniform(runs)
    with evidence.open('x') as dest:
        json.dump(report,dest,indent=2,sort_keys=True)
    return result


if __name__ == '__main__':
    _,base,manifest,pin,fine,trust,out = sys.argv
    print(json.dumps(check(Path(base).resolve(),Path(manifest),pin,Path(fine).resolve(),
                           trust,Path(out)),sort_keys=True,indent=2))
