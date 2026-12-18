"""A/B exact replay of stored transitions. No new ledger events."""
import json
from statistics import median
from contextlib import closing
from pathlib import Path
from time import perf_counter
from resume import environment, model_for, model_args, PINS, sha, need
from parallel_replay import ro, choose
from exact_aggregate import exact_aggregate
from exact_writer import accelerated


def compare(root, f, db, seq, digest, pairs):
    environment()
    need(sha(db)==digest, 'input DB')
    m=model_for(model_args(root, f))
    from src.r02_epoch_ledger import canonical, pin
    with closing(ro(db)) as d:
        before, expected = [json.loads(row[0]) for row in d.execute(
            'SELECT body FROM epoch_events WHERE seq BETWEEN ? AND ? ORDER BY seq',(seq-1,seq))]
    need(expected['prior']==pin(before),'chain')
    samples=[]
    for i in range(pairs):
        pair={}
        for method in ((accelerated,exact_aggregate) if i%2 else (exact_aggregate,accelerated)):
            t=perf_counter()
            with method(m):
                dt, trials=choose(m,before['state'],10**9)
                state,receipt=m(before['state'],'advance',dict(opening=pin(before['state']),dt_ns=dt))
            pair[method.__name__]=perf_counter()-t
            need(dt==expected['request']['dt_ns'] and receipt['cfl']==trials[-1][1]
                 and canonical(state)==canonical(expected['state'])
                 and canonical(receipt)==canonical(expected['receipt']), 'original transition mismatch')
        samples.append(pair)
    need(sha(db)==digest,'changed database')
    ratios=[p['accelerated']/p['exact_aggregate'] for p in samples]
    return dict(factor=f,event=seq,pairs=samples,paired_median_ratio=median(ratios),
                wins=sum(r<1 for r in ratios),event_hash=pin(expected),scope='choose and model only')


if __name__ == '__main__':
    import sys
    root=Path(sys.argv[1]).resolve()
    for f in (4,2):
        print(json.dumps(compare(root,f,root/f'I70/f{f}.sqlite',PINS[f][2],PINS[f][0],int(sys.argv[2]))),flush=True)
