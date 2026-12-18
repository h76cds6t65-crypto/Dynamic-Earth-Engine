"""Registered cold/warm event measurements with exact same-row v1 comparisons."""
import argparse
from contextlib import closing, nullcontext
import json
import os
from pathlib import Path
import platform
import resource
import sqlite3
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

from cases import CASES, case, verify_inputs, fixture, insert, baseline
from exact_writer import accelerated
from fast_step import cached, fast
from worker import Bridge
from resume import need

METHODS = dict(i72=baseline, cache=cached, worker=cached, fast=fast)


def io():
    return {k:int(n) for k,n in (s.split(':') for s in Path('/proc/self/io').read_text().splitlines())
            if k in ('rchar','wchar','read_bytes','write_bytes')}


def pair(root,f,seq,mode):
    l,old,prev,want = case(root,f,seq)
    from src.r02_epoch_ledger import canonical
    bridge = Bridge(root).installed() if mode in ('worker','fast') else nullcontext()
    samples = []
    with TemporaryDirectory() as d, bridge, accelerated(l.model):
        for run in ('cold','warm'):
            with closing(fixture(Path(d)/(run+'.sqlite'))) as db:
                a = io()
                start = perf_counter()
                row = METHODS[mode](l,old,prev[1])
                insert(db,row)
                seconds = perf_counter()-start
                rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
                b = io()
                need(row==want and db.execute('SELECT * FROM epoch_events').fetchall()==[want]
                     and canonical(old)==prev[2], 'v1 bytes or opening differ')
                samples.append(dict(run=run, s=seconds, rss_KiB=rss,
                                    io={k:b[k]-a[k] for k in a}))
    return dict(mode=mode, factor=f, seq=seq, body_bytes=len(want[2].encode()),
                event_sha256=want[1], opening_unchanged=True, canonical_row_exact=True, samples=samples)


def summarize(data):
    rows = []
    for f,seq,mode in sorted({(x['factor'],x['seq'],x['mode']) for x in data}):
        pts = [x for x in data if (x['factor'],x['seq'],x['mode'])==(f,seq,mode)]
        for i,run in enumerate(('cold','warm')):
            v = sorted(x['samples'][i]['s'] for x in pts)
            rows.append(dict(factor=f,seq=seq,mode=mode,run=run,n=len(v),p50_s=median(v),
                             p95_s=v[(95*len(v)+99)//100-1],body_bytes=pts[0]['body_bytes'],
                             max_rss_KiB=max(x['samples'][i]['rss_KiB'] for x in pts)))
    return rows


def run(root, trials, log):
    verify_inputs(root,CASES)
    samples = []
    for i in range(trials):
        for f,seqs in CASES.items():
            for seq in seqs:
                modes = list(METHODS)
                shift = (i+seq)%len(modes)
                for mode in modes[shift:]+modes[:shift]:
                    command = [sys.executable,__file__,'--pair',str(f),str(seq),mode]
                    result = json.loads(subprocess.check_output(command,text=True))
                    result['replicate'] = i+1
                    samples.append(result)
                    if log:
                        print(json.dumps(result),file=log,flush=True)
    verify_inputs(root,CASES)
    return dict(schema=1, trials=trials, profile='CPython 3.13.5 / Node 22.16.0 / SQLite 3.46.1',
                machine=platform.machine(), platform=platform.system(),logical_cpus=os.cpu_count(),
                method='independent process per pair, first and second invocation, no OS cache flush',
                scope='choose, advance, canonical v1 event and FULL commit to fresh test DB. No prefix scan or model initialization.',
                rss='Python process peak KiB including setup, excludes Node',
                io='Python /proc/self/io deltas including pipes. OS cache dependent.',
                limits='small sample p95 is unstable. No network or GPU benchmark.',
                results=summarize(samples), samples=samples)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--pair',nargs=3)
    cli.add_argument('--trials',type=int,default=5)
    cli.add_argument('--log',type=Path)
    a = cli.parse_args()
    root = Path(os.environ['M1_ROOT']).resolve()
    if a.pair:
        f,seq,mode = a.pair
        print(json.dumps(pair(root,int(f),int(seq),mode)))
    else:
        need(a.trials>=5,'at least five pairs')
        with a.log.open('x') if a.log else nullcontext() as log:
            print(json.dumps(run(root,a.trials,log)))
