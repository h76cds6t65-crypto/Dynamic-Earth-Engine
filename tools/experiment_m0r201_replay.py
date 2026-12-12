"""Check identical native advance prefixes, errors and two actual consumption modes."""
from contextlib import closing
from functools import partial
import json
from pathlib import Path
import sqlite3
import tempfile
from unittest.mock import patch

from src.m0 import Rejected, canonical, digest
from src.streaming_capture_candidate import capture_streaming
from src.streaming_history_candidate import StreamingWorld
from tools.experiment_m0r175_history import copy_db
from tools.experiment_m0r185_capture import build, check, run
from tools.experiment_m0r193_scale import sha, unchanged
from tools.experiment_m0r198_delivery import bundle, payload
from tools.experiment_m0r199_affine import main, paired
from tools.experiment_m0r201_profile import LENGTHS, delivery

ARM = dict(original=capture_streaming, wire=partial(capture_streaming, canonical_wire=True))


def trace(fn, *args):
    calls = []
    original = StreamingWorld._advance
    def record(self, state, seq, terminal, cmd):
        calls.append(seq+1)
        return original(self, state, seq, terminal, cmd)
    with patch.object(StreamingWorld, '_advance', record):
        try:
            return fn(*args), calls, None
        except (Rejected, json.JSONDecodeError) as exc:
            return None, calls, (type(exc).__name__, str(exc))


def equivalent(args, expected, error):
    a, b = [trace(fn, *args) for fn in ARM.values()]
    assert a == b and a[1] == list(range(1, expected+1))
    assert a[0] is None and a[2][0] == error[0] and error[1] in a[2][1]
    return dict(attempted=expected, error=a[2])


def faults(root, a):
    p, c, genesis, final, receipts, _, original = a
    n, head = len(receipts), digest(final)
    mid = (n+1)//2
    tests = []
    for q in (1, mid, n):
        tests += [(f'receipt-{q}', f"UPDATE journal SET receipt='{{}}' WHERE seq={q}",
                   q, 'Rejected', 'journal'),
                  (f'delete-{q}', f'DELETE FROM journal WHERE seq={q}', min(q, n-1),
                   'Rejected', 'head/checkpoint' if q == n else 'stale state'),
                  (f'payload-{q}', f"UPDATE journal SET payload='!' WHERE seq={q}",
                   q-1, 'JSONDecodeError', 'Expecting value')]
    tests += [
        ('first-checkpoint', "UPDATE checkpoint SET pin='bad' WHERE seq=0", 0, 'Rejected', 'checkpoint'),
        ('last-checkpoint', f"UPDATE checkpoint SET pin='bad' WHERE seq={n}", n, 'Rejected', 'checkpoint'),
        ('outbox', f"DELETE FROM outbox WHERE seq={mid}", n, 'Rejected', 'outbox'),
        ('head', "UPDATE head SET pin='bad'", n, 'Rejected', 'head/checkpoint'),
        ('dual', f"UPDATE journal SET receipt='bad' WHERE seq={mid}; DELETE FROM outbox",
         mid, 'Rejected', 'journal'),
        ('noncanonical', "UPDATE journal SET receipt=receipt||' ' WHERE seq=1",
         1, 'Rejected', 'journal')]
    results = {}
    for name, sql, count, cls, msg in tests:
        bad = Path(root)/name
        copy_db(p, bad)
        with closing(sqlite3.connect(bad)) as db, db:
            db.executescript(sql)
        before = bad.read_bytes()
        results[name] = equivalent((bad, c, genesis, head), count, (cls, msg))
        assert bad.read_bytes() == before
    results['expected'] = equivalent((p,c,genesis,'bad'), n, ('Rejected','stale head'))
    results['genesis'] = equivalent((p,c,dict(genesis,contact={}),head), 0, ('Rejected','genesis contact'))
    assert p.read_bytes() == original
    return results


def science():
    rows, bad = [], {}
    with tempfile.TemporaryDirectory() as d:
        for count in LENGTHS:
            root = Path(d)/str(count)
            root.mkdir()
            fixture = build(root, 0, count-1)
            p,c,s,final,receipts,_,before = fixture
            row = check(fixture)
            assert all(canonical(json.loads(r)) == r for r in receipts)
            paths = [trace(fn,p,c,s,digest(final)) for fn in ARM.values()]
            assert paths[0] == paths[1]
            cap, calls, err = paths[0]
            assert calls == list(range(1,count+1)) and err is None
            assert cap.pin == row['capture_pin'] == sha(cap.payload) == digest(json.loads(cap.payload))
            assert canonical(json.loads(cap.payload)) == cap.payload
            assert p.read_bytes() == before
            rows.append(row)
            if count in (17,129):
                bad[str(count)] = faults(root, fixture)
        b = bundle(d)
        out = payload(b, False, 'standard')
        assert delivery(b, ARM['original']) == delivery(b, ARM['wire']) == out
        unchanged(b[0])
    return dict(histories=rows, commits_per_arm=sum(x['commits'] for x in rows),
                stages_per_arm=sum(x['stages'] for x in rows), faults_per_arm=sum(map(len, bad.values())),
                delivery_hashes=list(map(sha, out)), outputs=bad)


def cost():
    with tempfile.TemporaryDirectory() as d:
        fixture = build(d, 0, 128)
        ref = run(fixture, ARM['original'])
        single = paired(lambda mode:run(fixture, ARM[mode]), 'original', 'wire')
        assert fixture[0].read_bytes() == fixture[-1]
        b = bundle(d)
        group = paired(lambda mode:delivery(b, ARM[mode]), 'original', 'wire')
        out = payload(b, False, 'joined')
        unchanged(b[0])
    return dict(capture_129=single, capture_pin=ref.pin, joined_8_domains=group,
                delivery_hashes=list(map(sha, out)))


if __name__ == '__main__':
    main(science, cost)
