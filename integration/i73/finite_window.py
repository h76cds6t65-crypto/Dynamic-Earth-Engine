"""Evolve a new I71 finite inventory around I73, compare *after* each step."""
import argparse
from contextlib import closing
from fractions import Fraction as F
from itertools import count
import json
import os
from pathlib import Path
import sys
from time import monotonic

from adaptive_coast import choose
from coast_screen import I71, inventory
from compact import Compact
from exact_writer import accelerated
from fast_step import event_cache
from growth_probe import settled
from parallel_replay import ro
from resume import environment, need, sha
from worker import Bridge


def load(root, f):
    environment()
    model = Compact(root, f)
    source = root/'I71/finite_reservoir.py'
    need(sha(source)==I71, 'I71 source')
    sys.path.insert(0, str(source.parent))
    import finite_reservoir as reservoir
    need(Path(reservoir.__file__).resolve()==source, 'reservoir module')
    return model, reservoir


def run(root, world, f, trace):
    model, api = load(root,f)
    from src.r02_epoch_ledger import canonical, pin
    sea = api.FiniteReservoir(model,F(200))
    current = sea.initial
    initial = inventory(model,current['core'])
    src = world/f'f{f}.sqlite'
    info = json.loads((world/f'writer{f}.json').read_text())
    settled(src)
    need(sha(src)==info['db_sha256'] and info['context']==model.context
         and info['factor']==f and info['head'][2]==10**9,'closed reference')
    denied = 'NOT_APPLICABLE'
    if f==2:
        empty = api.FiniteReservoir(model,F(0))
        before = pin(empty.initial)
        try:
            empty(empty.initial,'advance',dict(opening=before,dt_ns=10**6))
        except ValueError as e:
            need('insufficient opening ocean water' in str(e) and pin(empty.initial)==before,
                 'unexpected rejection')
            denied = 'PASS'
        else:
            raise ValueError('insufficient opening supply was accepted')
    start = monotonic()
    low = sea.water0
    peak = 0
    with closing(ro(src)) as db, trace.open('x') as dst, Bridge(root).installed(), accelerated(model.core):
        rows = iter(db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq'))
        k, prior, raw = next(rows)
        genesis = json.loads(raw)
        need(k==0 and pin(genesis)==prior and genesis['state']==current['core'],'initial identity')
        for n in count(1):
            need(monotonic()-start<2100,'time budget')
            opening = pin(current)
            inner = model.inner(current['core'])
            with event_cache(model.core,inner,canonical(inner)):
                dt,trials = choose(model.core,inner,10**9)
                new,receipt = sea(current,'advance',dict(opening=opening,dt_ns=dt))
            need(pin(current)==opening and receipt['core']['cfl']==trials[-1][1]<=.4,
                 'mutated input or unsafe schedule')
            sea_in = api.exact(receipt['ocean']['water_in_m3'])
            peak = max(peak,sea_in)
            low = min(low,api.exact(current['ocean']['water_m3'])-sea_in)
            need(low>=0,'reservoir overdraft')
            # Construct the whole comparable v1 event without reading its answer.
            expected = dict(seq=n,tick=new['tick'],epoch=0,kind='advance',prior=prior,
                            state=new['core'],receipt=receipt['core'],
                            request=dict(opening=pin(current['core']),dt_ns=dt))
            k,h,raw = next(rows)
            need(n==k and h==pin(expected) and canonical(expected)==raw,'core mismatch')
            current,prior = new,h
            dst.write(json.dumps([n,h,pin(new),pin(receipt)])+'\n')
            if n%64==0:
                dst.flush()
                print(f, n, round(monotonic()-start,2),flush=True)
            if new['tick']==10**9:
                break
        need(next(rows,None) is None and [n,0,current['tick'],prior]==info['head'],'coverage')
    settled(src)
    need(sha(src)==info['db_sha256'],'changed source')
    end = inventory(model,current['core'])
    w,solid,tag = sea.validate(current)
    rain = api.exact(current['core']['rain'])
    need((end[0]+w-rain-sea.water0,end[1]+solid,end[2]+tag)==initial,'system budget')
    return dict(factor=f,steps=n,tick_ns=current['tick'],start_water_m3='200',ocean_end=current['ocean'],
                min_after_withdrawal_m3=str(low),peak_withdrawal_m3=str(peak),
                closing_state=pin(current),trace_sha256=sha(trace),zero_supply_control=denied,
                residuals=dict(water_m3=0,solid_kg=0,carbon_ng=0),all_core_events_exact=True,
                scope='live finite ocean inventory, prescribed level, separate test, no free head or mixing',
                elapsed_s=monotonic()-start)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('world',type=Path)
    p.add_argument('factor',type=int,choices=(1,2,4))
    p.add_argument('out',type=Path)
    a = p.parse_args()
    r = run(Path(os.environ['M1_ROOT']).resolve(),a.world,a.factor,a.out/f'trace{a.factor}.jsonl')
    with (a.out/f'sea{a.factor}.json').open('x') as dst:
        json.dump(r,dst,indent=2,sort_keys=True)
