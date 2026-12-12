"""Full native verification, measured without patches to any timing or solver constants."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from unittest.mock import patch

from src.m0 import digest, Rejected
from src.physical_durable_candidate import World, command
from src.transaction_pins_candidate import PinWorld
from tools.experiment_m0r166_physical_durable import case, dump, make_plan
from tools.experiment_m0r175_history import make_history, copy_db
from tools.experiment_m0r185_capture import CONTROLS
from tools.experiment_m0r199_affine import paired
from tools.experiment_m0r208_integrated import run, sha

ORIGINAL = World._advance
METHODS = {'baseline':ORIGINAL, 'pins':PinWorld._advance}


def joined(n, mode, verify=False):
    # Single-process experiment. Both capture classes inherit this same method.
    with patch.object(World,'_advance',METHODS[mode]):
        return run(n,'joined',verify=verify)[0]


def rejected(fn):
    try:
        fn()
    except Rejected as error:
        return str(error)
    raise AssertionError('accepted invalid input')


def read(cls, path, c, genesis):
    with closing(cls(path,c,genesis)) as w:
        return w.verify(),dump(w)


def faults(root, fixture):
    """Real child exits before/after each transaction, then recover and retry once."""
    c, genesis, df = case(fixture)
    base = root/'base.db'
    with closing(World(base,c,genesis)) as w:
        plan = make_plan(fixture,w,genesis,df)
        receipts = [w.execute(cmd) for cmd,_ in plan]
        expected = dump(w)
    exits = []
    for k, (cmd, _) in enumerate(plan):
        p = root/f'cmd-{k}.json'
        p.write_text(json.dumps(cmd))
        for moment, code in (('before',81),('after',82)):
            path = root/f'exit-{k}-{moment}.db'
            with closing(PinWorld(path,c,genesis)) as w:
                if k:
                    assert w.execute(plan[0][0]) == receipts[0]
            proc = subprocess.run([sys.executable,'-B','-m',__name__ if __name__ != '__main__'
                                   else 'tools.experiment_m0r209_transaction',
                                   'child',str(fixture),str(path),str(p),moment],capture_output=True)
            assert proc.returncode == code, proc.stderr
            with closing(PinWorld(path,c,genesis)) as w:
                assert w._head()[2] == k+int(moment == 'after')
                assert w.execute(cmd) == w.execute(cmd) == receipts[k]
                if not k:
                    assert w.execute(plan[1][0]) == receipts[1]
                assert dump(w) == expected
            assert read(World,path,c,genesis)[1] == expected
            exits.append(dict(command=k+1, moment=moment, exit=code))
    return exits


def long_history(root):
    path = root/'base.db'
    c,s,end,cmds,receipts,rows = make_history(path,3,64)
    before = path.read_bytes()
    problems = []
    for cls in (World,PinWorld):
        with closing(cls(path,c,s)) as w:
            assert w.db.execute('PRAGMA synchronous').fetchone() == (2,)
            assert w.verify() == end and dump(w) == rows
            assert [w.execute(cmds[i]) for i in (0,32,64)] == [receipts[i] for i in (0,32,64)]
            bad = [dict(cmds[0],tick=1+cmds[0]['tick']),dict(cmds[0],identity='foreign'),
                   command(w,end,65,'late','water',{})]
            errors = [rejected(lambda:w.execute(cmd)) for cmd in bad]
            assert dump(w) == rows
        assert path.read_bytes() == before
        problems.append(errors)
    assert problems[0] == problems[1]
    checks = []
    for i,sql in enumerate((*CONTROLS,"UPDATE journal SET pin='bad' WHERE seq=33",
                            "UPDATE journal SET receipt='bad' WHERE seq=65")):
        dst = root/f'damaged{i}'
        copy_db(path,dst)
        with closing(sqlite3.connect(dst)) as db, db:
            db.execute(sql)
        bad = dst.read_bytes()
        messages = [rejected(lambda:read(cls,dst,c,s)) for cls in (World,PinWorld)]
        assert messages[0] == messages[1] and dst.read_bytes() == bad
        checks.append(messages[0])
    return dict(logical=digest(rows), final=digest(end), commits=len(cmds),
                rejected=problems[0]+checks), (path,c,s)


def stale(root):
    c,s,df = case(2)
    errors = []
    for i,cls in enumerate((World,PinWorld)):
        with closing(cls(root/f'empty{i}',c,s)) as w:
            assert w.verify() == s
            cmd = make_plan(2,w,s,df)[0][0]
            err = rejected(lambda:w.execute(dict(cmd,before='0'*64)))
            assert w.verify() == s
            errors.append(err)
    assert errors[0] == errors[1] == 'stale state'
    return errors[0]


def science():
    records = []
    for n in (4,8):
        wire = joined(n,'baseline',True)
        assert joined(n,'pins',True) == wire
        records.append(dict(domains=n, commits=n*2, stages=n*14, views=9,
                            output_sha256=list(map(sha,wire)),output_bytes=list(map(len,wire))))
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        history, _ = long_history(root)
        err = stale(root)
        paths = []
        for i in (0,2):
            p = root/str(i)
            p.mkdir()
            paths.extend(faults(p,i))
    return dict(workflow=records, history=history, stale=err, actual_exits=paths)


def cost():
    results = {}
    for n in (4,8):
        results[str(n)] = paired(lambda mode:joined(n,mode),'baseline','pins')
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)/'history.db'
        c,s,_,_,_,_ = make_history(path,3,64)
        before = path.read_bytes()
        results['open_verify_65'] = paired(
            lambda mode:read(World if mode=='baseline' else PinWorld,path,c,s),'baseline','pins')
        assert path.read_bytes() == before
    return results


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    if sys.argv[1:2] == ['child']:
        _,_,i,path,cmd,moment = sys.argv
        c,s,_ = case(int(i))
        with closing(PinWorld(path,c,s)) as w:
            w.execute(json.loads(Path(cmd).read_text()),crash=moment)
        raise AssertionError('missing forced exit')
    if sys.argv[1:] not in ([],['cost']):
        raise SystemExit('use no arguments or cost')
    print(json.dumps(cost() if sys.argv[1:] else science(),sort_keys=True))
