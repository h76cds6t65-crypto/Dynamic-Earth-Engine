"""Overlap reconstruction with an independent, read-only physical replay process."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import time
from unittest.mock import patch

import m1_coast_rebuild as base
from m1_coast_budget import isolated, POLICY
from m1_coast_research_resume_v6 import blob, inspect, need
from m1_coast_transport import Transport
from src import m1_coast_durable as d
from src.m0 import digest

DATA = base.ROOT/'validation/m1_coast_rebuild_original.json'
END_VERSION = 102


def prior():
    base.pins()
    raw = DATA.read_bytes()
    need(blob(raw) == 'f2e76c427055a2a8e9bd5020063534df0740ee67', 'previous evidence pin')
    return json.loads(raw)['records']


def produce(root):
    prior()
    root.mkdir(parents=True, exist_ok=False)
    original = base.record
    tally = dict(affected_steps=0, groups=0, ng=0, max_group_ng=0, max_raw_over_ng=0.,
                 counts={}, first=None, last_ns=None)
    def record(stats, receipt):
        original(stats, receipt)
        if receipt['version'] == 3:
            (root/'ready').touch()
        for action in receipt['effects']:
            adj = action['receipt'].get('donor_rounding')
            if adj is None:
                continue
            need(action['start'] >= 550_000_000 and adj['policy'] == POLICY, 'earlier change')
            tally['affected_steps'] += 1
            for group in adj['changes']:
                if tally['first'] is None:
                    tally['first'] = dict(start_ns=action['start'], end_ns=action['end'], **group)
                    base.emit('M1_FIRST', tally['first'])
                k = group['account']
                tally['counts'][k] = tally['counts'].get(k, 0)+1
                tally['groups'] += 1
                tally['ng'] += group['excess_ng']
                tally['max_group_ng'] = max(tally['max_group_ng'], group['excess_ng'])
                tally['max_raw_over_ng'] = max(tally['max_raw_over_ng'], group['raw_minus_stock_ng'])
                tally['last_ns'] = action['end']
    try:
        with isolated(), patch.object(base, 'record', record):
            base.run(4, root)
        need(tally['first'] is not None and tally['first']['end_ns'] <= 560_000_000,
             'original rejection not found')
        base.emit('M1_ROUNDING', tally)
        (root/'edits.json').write_text(json.dumps(tally))
    except BaseException:
        (root/'failed').touch()
        raise


class Committed:
    """Feed only committed immutable commands into the pinned World.replay method."""
    def __init__(self, db, root):
        self.db, self.root = db, root

    def execute(self, sql):
        if sql == 'SELECT version,actor,key,payload,receipt,chain FROM journal21 ORDER BY version':
            return self.follow()
        return self.db.execute(sql)

    def follow(self):
        for v in range(1, END_VERSION+1):
            deadline = time.monotonic()+180
            while True:
                rows = self.db.execute('SELECT version,actor,key,payload,receipt,chain '
                                       'FROM journal21 WHERE version=?', (v,)).fetchall()
                if rows:
                    break
                need(not (self.root/'failed').exists() and time.monotonic() < deadline,
                     'producer stopped')
                time.sleep(.1)
            if v == 57:
                old = next(x for x in prior() if x['factor'] == 4)
                need(rows[0][5] == old['chain'] and
                     json.loads(rows[0][4])['state_hash'] == old['state_hash'], 'prefix')
            yield rows[0]


class Replay:
    row = d.World.row
    replay = d.World.replay

    def __init__(self, db, root):
        self.db = Committed(db, root)
        self.factor = 4
        self.identity = d.identity(4)


def replay(root):
    prior()
    start = time.monotonic()
    while not (root/'ready').exists():
        need(not (root/'failed').exists() and time.monotonic()-start < 180, 'no database')
        time.sleep(.1)
    path = root/'f4.sqlite'
    db = sqlite3.connect(path.resolve().as_uri()+'?mode=ro', timeout=30)
    try:
        with Transport() as worker, isolated():
            s, chain = Replay(db, root).replay()
        final, link, steps = inspect(db, 4)
        need(s == final and link == chain and s['version'] == END_VERSION and
             s['tick'] == base.T, 'final journal or ledger')
        check = dict(factor=4, steps=steps, chain=chain, state_hash=digest(s),
                     calls=worker.calls, version=s['version'], replay_exact=True,
                     seconds=time.monotonic()-start)
        base.emit('M1_REPLAY', check)
        (root/'replay4.json').write_text(json.dumps(check))
    finally:
        db.close()


def report(root):
    runs = prior()
    row = json.loads((root/'run4.json').read_text())
    check = json.loads((root/'replay4.json').read_text())
    edits = json.loads((root/'edits.json').read_text())
    need(edits['ng'] > 0 and check['state_hash'] == row['state_hash'], 'rounding scope')
    with (root/'f4.sqlite').open('rb') as src:
        need(hashlib.file_digest(src, 'sha256').hexdigest() == row['db_sha256'], 'sealed db')
    exports = []
    for f in (1,2,4):
        event = row if f == 4 else next(x for x in runs if x['factor'] == f and 'anchor' in x)
        proof = check if f == 4 else next(x for x in runs if x['factor'] == f and 'replay_exact' in x)
        need(event['anchor_match'] and event['common_match'] and event['tick'] == base.T
             and event['water_residual_ng'] == event['solid_residual_ng'] == 0
             and proof['replay_exact'] and proof['chain'] == event['chain']
             and event['version'] == proof['version'] == END_VERSION
             and event['stats']['steps'] == proof['steps'] and event['calls'] == proof['calls'],
             'incomplete or unrelated evidence')
        exports.append(event['solid_out_ng'])
    base.emit('M1_BUDGET_GATE', dict(policy=POLICY, formal='NOT_RUN', **base.criterion(exports)))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['produce','replay','report'])
    p.add_argument('root', type=Path)
    args = p.parse_args()
    dict(produce=produce, replay=replay, report=report)[args.mode](args.root)
