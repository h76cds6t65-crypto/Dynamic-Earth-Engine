"""Compare unaccelerated and production paths on identical settled I73 rows.

Local event cost only. Includes a SQLite FULL commit in a fresh test DB,
excludes prefix scan, model construction, independent replay or archive IO.
"""
import argparse
from contextlib import closing, nullcontext
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

from adaptive_coast import choose
from bench import io, summarize
from cases import fixture, insert, baseline
from compact import Compact
from exact_writer import accelerated
from fast_step import encode,event_cache
from growth_probe import settled
from parallel_replay import ro
from resume import environment, need, sha
from worker import Bridge

POINTS = {1:(16,960),2:(16,460,1000),4:(16,270,1000)}


def production(l,old,h):
    from src.r02_epoch_ledger import canonical
    m = l.model
    state = m.inner(old['state'])
    with event_cache(m.core,state,canonical(state)):
        dt,trials = choose(m.core,state,10**9)
        return encode(old,h,m,dt,trials,canonical(old['state']))


def pair(root,path,f,seq,mode):
    environment()
    m = Compact(root,f)
    from src.r02_epoch_ledger import Ledger,canonical,pin
    l = object.__new__(Ledger)
    l.initial,l.model = m.initial,m
    settled(path)
    with closing(ro(path)) as db:
        prev,want = db.execute('SELECT seq,hash,body FROM epoch_events WHERE seq IN (?,?) ORDER BY seq',
                               (seq-1,seq)).fetchall()
    old = json.loads(prev[2])
    need(pin(old)==prev[1] and prev[0]==old['seq']==seq-1 and want[0]==seq, 'row id')
    samples = []
    fast = mode=='production'
    bridge = Bridge(root).installed() if fast else nullcontext()
    arithmetic = accelerated(m.core) if fast else nullcontext()
    method = production if fast else baseline
    with TemporaryDirectory() as d, bridge, arithmetic:
        for run in ('cold','warm'):
            with closing(fixture(Path(d)/(run+'.sqlite'))) as dest:
                a = io()
                start = perf_counter()
                row = method(l,old,prev[1])
                insert(dest,row)
                seconds = perf_counter()-start
                rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
                b = io()
                need(row==want and dest.execute('SELECT * FROM epoch_events').fetchall()==[want]
                     and canonical(old)==prev[2], 'row or opening differs')
                samples.append(dict(run=run,s=seconds,rss_KiB=rss,io={k:b[k]-a[k] for k in a}))
    return dict(mode=mode,factor=f,seq=seq,body_bytes=len(want[2].encode()),
                opening_unchanged=True,canonical_row_exact=True,samples=samples)


def pins(folder):
    for f in POINTS:
        p = folder/f'f{f}.sqlite'
        w = json.loads((folder/f'writer{f}.json').read_text())
        settled(p)
        need(sha(p)==w['db_sha256'] and w['head'][2]==10**9,'world pin')
        settled(p)


def run(folder):
    pins(folder)
    samples = []
    for i in range(5):
        for f,seqs in POINTS.items():
            for seq in seqs:
                modes = ['reference','production']
                for mode in (modes if i%2==0 else reversed(modes)):
                    r = json.loads(subprocess.check_output(
                        [sys.executable,__file__,str(folder),'--pair',str(f),str(seq),mode],text=True))
                    samples.append(dict(r,replicate=i+1))
    pins(folder)
    return dict(trials=5, scope='I73 selected single events including full test SQLite commit, no prefix scan',
                method='paired first and second invocations, fresh process per mode, OS cache unchanged',
                results=summarize(samples), samples=samples)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder',type=Path)
    cli.add_argument('--pair',nargs=3)
    args = cli.parse_args()
    folder = args.folder.resolve()
    if args.pair:
        f,seq,mode = args.pair
        need(mode in ('reference','production'),'mode')
        print(json.dumps(pair(Path(os.environ['M1_ROOT']).resolve(),folder/f'f{f}.sqlite',
                              int(f),int(seq),mode)))
    else:
        print(json.dumps(run(folder)))
