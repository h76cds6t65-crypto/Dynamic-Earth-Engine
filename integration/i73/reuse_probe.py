"""Read-only bounds on the possible benefit of skipping unchanged cells.

Unchanged local state is necessary but not sufficient for skipping work:
neighbours, face requests, feedback, rainfall and forcing still participate.
"""
from collections import Counter
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sys

from compact import Compact
from growth_probe import canonical, settled
from parallel_replay import ro
from resume import environment, need, sha


def scan(root,world,f):
    m = Compact(root,f)
    info = json.loads((world/f'writer{f}.json').read_text())
    path = world/f'f{f}.sqlite'
    settled(path)
    need(info['context']==m.context and sha(path)==info['db_sha256'],'reference pin')
    previous = prior = None
    changes = Counter()
    intervals = {}
    with closing(ro(path)) as db:
        for n,(seq,h,raw) in enumerate(db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq')):
            body = json.loads(raw)
            need(n==seq==body['seq'] and prior==body['prior']
                 and hashlib.sha256(raw.encode()).hexdigest()==h,'event')
            prior = h
            s = body['state']
            cells = list(zip(s['stocks'],s['layers'],[s['carbon'][k] for k in m.keys],strict=True))
            if previous is not None:
                changed = sum(x!=y for x,y in zip(cells,previous,strict=True))
                changes[changed] += 1
                if n in (16,270,460,960,1000):
                    r = body['receipt']
                    intervals[n] = dict(changed=changed,body_bytes=len(raw.encode()),
                                        receipt_bytes=len(canonical(r)),
                                        fields={k:len(canonical(v)) for k,v in r.items()})
            previous = cells
    settled(path)
    need(n==info['head'][0] and h==info['head'][3] and sha(path)==info['db_sha256'],'coverage')
    touched = sum(k*v for k,v in changes.items())
    return dict(factor=f,cells=len(m.keys),events=n,histogram=dict(changes),
                observed_changed=touched,total=n*len(m.keys),selected=intervals)


if __name__=='__main__':
    environment()
    print(json.dumps([scan(Path(os.environ['M1_ROOT']).resolve(),Path(sys.argv[1]),f) for f in (1,2,4)],
                     sort_keys=True))
