"""Paired same-work measurements. Point --baseline at a trusted checkout of 80ce9fa."""
import argparse
from contextlib import ExitStack
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from hashlib import sha1
import json
import multiprocessing as mp
import os
from pathlib import Path
import pickle
import platform
from statistics import median
import sys
import tempfile
from time import perf_counter_ns as clock
import tracemalloc

ROOT = Path(__file__).resolve().parents[1]
PARENT = '80ce9fa4e2ffd865decbd6dca3f37e8209ea7348'
PINS = {
    "src/e018_subcycle.py": "99770809517a0805c521532315c0210fcf936b51",
    "src/r02_joint_checkpoint.py": "2bfcd0de2666fdeac178fb1aed2e939be9c1bb10",
    "src/r02_nonflat_feedback.py": "294d122ad18eeb756696b227ad38dc6d6067227a",
    "src/r02_regional_workers.py": "c3a2e5e4bec70f0f8488ad229c4d3eac0770dbb6",
    "src/r02_shared_face.py": "00866d3ba761658a5c6f38915fba1f36d48f14e7",
    "tools/experiment_r02_joint_checkpoint.py": "7943781947bf0f5bb48f84960dc60e017a2174b8"
}
DT = 250000


def check_parent(root):
    for name, pin in PINS.items():
        b = (root/name).read_bytes()
        if sha1(b'blob %d\0' % len(b)+b).hexdigest() != pin:
            raise ValueError('incorrect parent '+name)


def payload(c, log, head):
    """Count serialized task arguments, excluding process framing and results."""
    import src.r02_regional_workers as old
    from src.r02_worker_session import region, opening
    before = after = 0
    for n, (x, _, rs, _, _) in enumerate(log):
        start = n * DT
        for group in old.layout(c):
            owner, cells, _, routes = group
            r = region(c, group)
            ticket, stock = opening(r, head, x, start, start+DT)
            token = (c.identity, c.epoch, start, start+DT)
            original = [(token, owner, r.faces, dict(stock), dict(r.areas), dict(r.bed), F(1,4000)),
                        (token, owner, tuple((i,x[i]) for i in cells), routes, old.route(rs,routes))]
            compact = [(('evaluate', owner, ticket), stock),
                       (('apply', owner, ticket), old.route(rs,r.imports))]
            before += sum(len(pickle.dumps(item, protocol=4)) for item in original)
            after += sum(len(pickle.dumps(item, protocol=4)) for item in compact)
    return [before, after]


def harness(root, mode, conn):
    # Fresh interpreter for each tree so shared imports never cross baselines.
    sys.path.insert(0, str(root))
    from src import r02_joint_checkpoint as joint
    from src.m0 import digest
    from src.r02_regional_workers import advance
    from src.r02_shared_face import advance_partitioned, audit_partitions
    from tools.experiment_r02_joint_checkpoint import scenarios
    if Path(joint.__file__).resolve().parent.parent != root:
        raise RuntimeError('wrong tree')
    *_, c, x = next(row for row in scenarios() if row[1].side == 300 and row[3] == 'moving')
    head = (c.identity, c.epoch, 0, 0, digest(joint.genesis(c,x)))
    with ExitStack() as stack:
        tmp = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        counter = 0
        session = None
        if mode == 'compact':
            from src.r02_worker_session import RegionalSession
            start = clock()
            session = stack.enter_context(RegionalSession(c))
        else:
            start = clock()
            pools = {k:stack.enter_context(ProcessPoolExecutor(1,mp_context=mp.get_context('spawn')))
                     for k in ('A','B')}
            pids = [pool.submit(os.getpid) for pool in pools.values()]
            assert len({p.result(timeout=15) for p in pids}) == 2
        launch = clock()-start

        def regional():
            if session is not None:
                return session.advance(head, x, DT, 4)
            return advance(c, x, DT, 4, workers=pools)[0]

        def serial():
            result = advance_partitioned(c.mesh,x,F(1,4000),4,c.bed,c.plan)
            audit_partitions(c.mesh,result[1],c.plan)
            return result

        def durable():
            nonlocal counter
            counter += 1
            j = joint.Journal(tmp/f'{counter}.sqlite',c,x)
            try:
                token, _ = j.head()
                for _ in range(2):
                    args = dict(workers=session) if session is not None else {}
                    token, _ = j.commit(token, DT, 2, **args)
                return j.verify(), tuple(j.db.execute('SELECT * FROM joint ORDER BY seq'))
            finally:
                j.close()

        methods = dict(serial=serial, regional=regional, durable=durable)
        result = regional()
        assert result == serial()
        def fingerprint(data):
            return digest(joint.wire(data))
        warm = dict(regional=fingerprint(result), serial=fingerprint(result),
                    durable=fingerprint(durable()))
        conn.send((launch, warm, payload(c, result[1], head) if session else None))
        while True:
            request = conn.recv()
            if request is None:
                return
            name, traced = request
            if traced:
                tracemalloc.start()
            t = clock()
            out = methods[name]()
            ns = clock()-t
            if traced:
                peak = tracemalloc.get_traced_memory()[1]
                tracemalloc.stop()
            assert fingerprint(out) == warm[name]
            del out
            conn.send(peak if traced else ns)


def read(conn):
    if not conn.poll(60):
        raise TimeoutError('benchmark subprocess')
    return conn.recv()


def measure(root):
    root = root.resolve()
    check_parent(root)
    ctx = mp.get_context('spawn')
    channels = {}
    jobs = []
    launch = {}
    hashes = {}
    try:
        for mode in ('parent','current','compact'):
            a,b = ctx.Pipe()
            p = ctx.Process(target=harness, args=(root if mode=='parent' else ROOT,mode,b))
            p.start()
            b.close()
            jobs.append(p)
            channels[mode] = a
            launch[mode], hashes[mode], args = read(a)
        if not hashes['parent'] == hashes['current'] == hashes['compact']:
            raise AssertionError('different histories')

        def paired(name, first, second):
            def run(mode, trace):
                channels[mode].send((name,trace))
                return read(channels[mode])
            times = []
            for i in range(7):
                order = (first,second) if i%2 == 0 else (second,first)
                t = {k:run(k,False) for k in order}
                times.append([t[first],t[second]])
            ratio = median(b/a for a,b in times)
            wins = sum(b<a for a,b in times)
            return dict(modes=[first,second],pairs_ns=times,median_ratio=ratio,wins=wins,
                        measured_gain=ratio<=.90 and wins>=5,
                        coordinator_traced_bytes=[run(k,True) for k in (first,second)])

        return dict(parent=PARENT, python=platform.python_version(), platform=sys.platform,
                    setup_ns=launch, history=hashes['parent'], argument_bytes=args,
                    case='axis 0, 300:200 moving, 34 cells, 4 x 250000 ns, full audits',
                    serial=paired('serial','parent','current'),
                    regional=paired('regional','parent','compact'),
                    transport_only_change=paired('regional','current','compact'),
                    serial_commit_replay=paired('durable','parent','current'),
                    regional_vs_serial_commit_replay=paired('durable','current','compact'))
    finally:
        for conn in channels.values():
            try:
                conn.send(None)
            except (BrokenPipeError, OSError):
                pass
            conn.close()
        for job in jobs:
            job.join(15)
            if job.is_alive():
                job.kill()
                job.join()
            job.close()


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline',type=Path,required=True)
    print(json.dumps(measure(parser.parse_args().baseline),indent=2,sort_keys=True))
