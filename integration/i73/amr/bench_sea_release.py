# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Time a complete coarsen.request batch, not a physics step. Linux, process-cold."""
from contextlib import closing
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import resource
import subprocess
import sys
from time import perf_counter_ns
from types import SimpleNamespace

import coarsen
from parallel_replay import ro
from run_sea_front import seal, SeaFront, NS, need

BASELINE = 'f0b51b37b69f2c4a54700ba47cf01ce21b6ad4d05bb5b9c52698e081fc563474'
TRUST = 'd9216ecf9ece25c4176055491c0a37887d21918b2df016d66f28565b4bc71b07'
SAMPLES = 6


def batch_worker(root,baseline,variant):
    # Use the unmodified, hash-pinned source from the original runtime.
    if variant=='before':
        src = Path(baseline).read_bytes()
        need(sha256(src).hexdigest()==BASELINE,'unexpected baseline')
        ns = {'__name__':'reference_coarsen'}
        exec(compile(src,'reference_coarsen.py','exec'),ns)
        fn = ns['request']
    else:
        need(variant=='after','unknown variant')
        fn = coarsen.request
    s,expected = json.load(sys.stdin)
    coast = SeaFront(Path(root).resolve(),1,cached=True).coast
    grid = coast.current(s).support(frozenset(s['wet']))
    def current(mask):
        need(mask==grid.mask,'mask')
        return grid
    adapter = SimpleNamespace(factor=1,grid=current)
    wanted = [p for p,_ in expected['retained']]
    def once():
        start = perf_counter_ns()
        actual = fn(adapter,s,wanted)
        elapsed = perf_counter_ns()-start
        need(actual==(None,expected),'request changed')
        return elapsed
    cold = once()
    for _ in range(5):
        once()
    warm = once()
    usage = resource.getrusage(resource.RUSAGE_SELF)
    print(json.dumps(dict(first_ns=cold,warm_ns=warm,peak_rss_KiB=usage.ru_maxrss,
                          inblock=usage.ru_inblock,oublock=usage.ru_oublock)))


def bench(root,directory,baseline):
    path,w = seal(Path(directory).resolve(),TRUST)
    with closing(ro(path)) as db:
        src,dest = db.execute('SELECT body FROM epoch_events WHERE seq IN (919,920) ORDER BY seq')
        e,nxt = json.loads(src[0]),json.loads(dest[0])
    s = e['state']
    d = nxt['receipt']['selection']
    expected = {k:d[k] for k in ('retained','accepted')}
    need(w['windows']==1000 and w['factor']==1 and s['tick']==900*NS and not s['pending']
         and nxt['prior']==sha256(src[0].encode()).hexdigest() and not expected['accepted']
         and len(d['retained'])==15 and all(r=='physical' for _,r in d['retained']),'fixture')
    payload = json.dumps([s,expected]).encode()
    data = {'before':[], 'after':[]}
    for i in range(SAMPLES):
        for name in (list(data)[::(-1 if i%2 else 1)]):
            result = subprocess.run([sys.executable,__file__,'--worker',root,baseline,name],
                                    input=payload,stdout=subprocess.PIPE,check=True,timeout=25)
            data[name].append(json.loads(result.stdout))
    summary = {}
    for name,rows in data.items():
        summary[name] = {}
        for key in ('first_ns','warm_ns'):
            times = sorted(r[key] for r in rows)
            summary[name][key] = {f'p{pct}':times[ceil(pct*SAMPLES/100)-1] for pct in (50,95)}
        for key in ('peak_rss_KiB','inblock','oublock'):
            summary[name]['max_'+key] = max(r[key] for r in rows)
    return dict(scope='A1 900 ms, 15 parents. Complete request with validation, preloaded grid. '
                      'Fresh worker first request, then five warmups and one warm request. '
                      'Alternating order. Nearest-rank. Linux RSS and block I/O per whole worker.',
                trials=SAMPLES,sequence=e['seq'],reference_sha256=BASELINE,
                candidate_sha256=sha256(Path(coarsen.__file__).read_bytes()).hexdigest(),
                python=sys.version.split()[0],same_decisions='PASS',summary=summary,raw=data)


if __name__=='__main__':
    if sys.argv[1]=='--worker':
        batch_worker(*sys.argv[2:])
    else:
        print(json.dumps(bench(*sys.argv[1:]),sort_keys=True,indent=2))
