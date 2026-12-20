"""Exercise both topology changes on the same physical mask at f2 and f4.

An interface diagnostic only. Never feed a state or a flux between resolutions.
"""
import json
import os
from pathlib import Path

from coastal_amr import CoastalAMR
from cycle import PLAN, NS
from run_common import need
from worker import Bridge


def footprint(f, ms):
    return [[r,c] for r in range(5*f) for c in range(5*f)
            if [r//f,c//f] in PLAN[ms]]


def check(root, f):
    model = CoastalAMR(root, f)
    from src.r02_epoch_ledger import pin
    s = model.initial
    counts = [len(s['physical']['stocks'])]
    redirects = []
    peak = 0
    subfaces = 0
    with Bridge(root).installed():
        for ms in range(max(PLAN)+1):
            if ms in PLAN:
                mask = footprint(f, ms)
                need(len(mask)==len(PLAN[ms])*f*f, 'physical footprint')
                s, r = model(s, 'remap', dict(opening=pin(s), mask=mask))
                counts.append(len(s['physical']['stocks']))
                need(counts[-1]==25*f*f+7*len(mask), 'fan8 count')
                redirects.append(len(r['feedback']))
            s, r = model(s, 'advance', dict(opening=pin(s),dt_ns=NS))
            entries = r['register']['entries']
            need(len(r['micro'])==2 and len(entries)==len({row[0] for row in entries})>0
                 and s['tick']==(ms+1)*NS, 'time or face coverage')
            peak = max(peak, *(x['cfl'] for x in r['micro']))
            subfaces += len(entries)*2
    need(s['epoch']==3 and peak<=.2, 'final epoch or CFL')
    return dict(factor=f, cells=counts, redirected=redirects, end_ns=s['tick'],
                face_times=subfaces, max_micro_cfl=peak, scope='interface only')


if __name__=='__main__':
    root = Path(os.environ['M1_ROOT']).resolve()
    for f in (2,4):
        print(json.dumps(check(root,f),sort_keys=True), flush=True)
