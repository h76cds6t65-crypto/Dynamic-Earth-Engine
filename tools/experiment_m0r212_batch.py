"""Matched actual-domain histories and real subprocess interruption."""
import json, sqlite3, subprocess, sys, tempfile, time, statistics, tracemalloc
from contextlib import closing
from pathlib import Path
from src.m0 import canonical, digest, Rejected
from src.physical_durable_candidate import World, command
from src.multi_commit_candidate import BatchWorld
from tools.experiment_m0r166_physical_durable import case, dump
from tools.experiment_m0r175_history import make_history, copy_db
from tools.experiment_m0r185_capture import CONTROLS

LENGTHS = (1, 8, 16, 32)
MODES = ('serial', 'group', 'defer')


def fixture(root, i, n):
    return make_history(root / 'oracle.db', i, n)


def run(path, f, mode):
    c, s, final, cmds, receipts, _ = f
    cls = World if mode == 'serial' else BatchWorld
    with closing(cls(path, c, s)) as w:
        assert w.db.execute('PRAGMA synchronous').fetchone() == (2,)
        w.checkpoint()
        if mode == 'serial':
            got = [w.execute(cmd) for cmd in cmds]
        else:
            got = w.execute_group(cmds, defer_head=mode == 'defer')
        assert got == receipts
        w.checkpoint()
        assert w.verify() == final
        rows = dump(w)
    before = path.read_bytes()
    with closing(World(path, c, s)) as w:
        assert w.verify() == final and dump(w) == rows
    assert path.read_bytes() == before
    return rows


def reject(call):
    try:
        call()
    except Rejected as e:
        return str(e)
    raise AssertionError('accepted invalid input')


def science():
    records, faults, rejects = [], [], []
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for i, n in enumerate(LENGTHS):
            p = root / str(i); p.mkdir()
            f = fixture(p, i, n)
            c, s, final, cmds, receipts, _ = f
            paths = {m: p / (m + '.db') for m in MODES}
            rows = [run(paths[m], f, m) for m in MODES]
            assert rows[0] == rows[1] == rows[2]
            for mode in MODES[1:]:
                path = paths[mode]; old = path.read_bytes()
                with closing(BatchWorld(path, c, s)) as w:
                    assert w.execute_group(cmds + cmds[:1], defer_head=mode == 'defer') == receipts + receipts[:1]
                    for bad in (dict(cmds[0], tick=999), dict(cmds[0], identity='foreign'), command(w, final, n+1, 'late', 'water', {})):
                        rejects.append(reject(lambda: w.execute_group([cmds[0], bad], defer_head=mode == 'defer')))
                    assert dump(w) == rows[0]
                assert path.read_bytes() == old
                empty = p / (mode + '-empty.db')
                with closing(BatchWorld(empty, c, s)) as w:
                    w.checkpoint(); before = empty.read_bytes(); initial = dump(w)
                    rejects.append(reject(lambda: w.execute_group([cmds[0], dict(cmds[1], before='0'*64)], defer_head=mode == 'defer')))
                    assert dump(w) == initial and w.verify() == s
                assert empty.read_bytes() == before
                for moment, code in (('middle',83), ('before',81), ('after',82)):
                    dest = p / (mode + moment + '.db'); cf = p / 'cmds.json'; cf.write_text(canonical(cmds))
                    with closing(BatchWorld(dest,c,s)) as w: w.checkpoint()
                    child = subprocess.run([sys.executable,'-B','-m','tools.experiment_m0r212_batch','child',str(i),str(dest),str(cf),mode,moment],capture_output=True)
                    assert child.returncode == code, child.stderr
                    with closing(BatchWorld(dest,c,s)) as w:
                        assert w.verify() == (final if moment == 'after' else s)
                        assert w._head()[2] == (len(cmds) if moment == 'after' else 0)
                        assert w.execute_group(cmds,defer_head=mode == 'defer') == receipts
                        w.checkpoint(); assert w.verify() == final and dump(w) == rows[0]
                    faults.append(dict(case=i,mode=mode,moment=moment,exit=code))
            for k, sql in enumerate(CONTROLS):
                bad = p / ('bad' + str(k)); copy_db(paths['serial'],bad)
                with closing(sqlite3.connect(bad)) as db, db: db.execute(sql)
                old = bad.read_bytes()
                messages = [reject(lambda: cls(bad,c,s)) for cls in (World,BatchWorld)]
                assert messages[0] == messages[1] and bad.read_bytes() == old
                rejects.extend(messages)
            records.append(dict(case=i, commits=len(cmds), stages=6*n+8, logical_pin=digest(rows[0]), final_pin=digest(final), receipts=[digest(r) for r in receipts]))
    return dict(records=records, actual_exits=faults, rejection_messages=rejects)


def cost():
    results=[]
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        for i,n in enumerate(LENGTHS):
            p=root/str(i);p.mkdir();f=fixture(p,i,n)
            pairs=[];peaks={}; expected=None
            for j in range(5):
                times={}
                for m in (MODES if j%2==0 else MODES[::-1]):
                    path=p/f'{j}-{m}.db'; t=time.perf_counter_ns(); rows=run(path,f,m);times[m]=time.perf_counter_ns()-t
                    if expected is None:expected=rows
                    assert rows==expected
                pairs.append(times)
            for m in MODES:
                tracemalloc.start()
                try:
                    assert run(p/f'peak-{m}.db',f,m)==expected
                    peaks[m]=tracemalloc.get_traced_memory()[1]
                finally:tracemalloc.stop()
            ratios=[x['defer']/x['group'] for x in pairs]
            results.append(dict(commits=n+1,pairs_ns=pairs,python_peaks=peaks,group_serial_median=statistics.median(x['group']/x['serial'] for x in pairs),defer_group_median=statistics.median(ratios),defer_wins=sum(x<1 for x in ratios),defer_peak_ratio=peaks['defer']/peaks['group']))
    return results


if __name__=='__main__':
    if not __debug__:raise SystemExit('assertions required')
    if sys.argv[1:2]==['child']:
        _,_,i,path,cf,mode,moment=sys.argv;c,s,_=case(int(i))
        with closing(BatchWorld(path,c,s)) as w:w.execute_group(json.loads(Path(cf).read_text()),defer_head=mode=='defer',crash=moment)
        raise AssertionError('missing process exit')
    print(canonical(cost() if sys.argv[1:]==['cost'] else science()))
