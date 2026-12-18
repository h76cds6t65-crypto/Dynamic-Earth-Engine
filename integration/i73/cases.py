"""Pinned read-only transitions. Writes for timing go to a disposable new DB."""
from contextlib import closing
import hashlib
import json
import sqlite3
from pathlib import Path

from resume import environment, model_args, model_for, need, sha
from parallel_replay import ro
from growth_probe import settled

CASES = {1:(16,960), 2:(16,460,1000), 4:(16,270)}
INPUTS = {
    1: ('I68','fe648ac7cbc6803806873e26fb2447002c50d19bda3860e4261aaf70a905e62e'),
    2: ('I72','fafe69cbab27d91008ecafec12b0bda7278190a3e1fa04a369905407ab361504'),
    4: ('I70','460332873851487d4e3bdf3dd0289bd20f49464ebfa2bcf234444c5973f59e88'),
}


def db_for(root,f):
    return root/INPUTS[f][0]/f'f{f}.sqlite'


def verify_inputs(root,factors):
    for f in factors:
        p = db_for(root,f)
        settled(p)
        need(sha(p)==INPUTS[f][1], 'unverified DB')
        settled(p)


def case(root,f,seq):
    environment()
    m = model_for(model_args(root,f))
    from src.r02_epoch_ledger import Ledger, canonical, pin
    path = db_for(root,f)
    settled(path)
    with closing(ro(path)) as src:
        rows = list(src.execute('SELECT seq,hash,body FROM epoch_events '
                                'WHERE seq BETWEEN ? AND ? ORDER BY seq',(seq-1,seq)))
    need(len(rows)==2,'two adjacent input events')
    for i,(n,h,raw) in enumerate(rows):
        need(n==seq-1+i and hashlib.sha256(raw.encode()).hexdigest()==h,'stored row')
    prev, expected = (json.loads(row[2]) for row in rows)
    need(prev['seq']==seq-1 and expected['seq']==seq and expected['prior']==pin(prev)
         and canonical(prev)==rows[0][2] and canonical(expected)==rows[1][2], 'chain')
    ledger = object.__new__(Ledger)
    ledger.initial, ledger.model = m.initial, m
    return ledger,prev,rows[0],rows[1]


def fixture(path):
    db = sqlite3.connect(path,isolation_level=None)
    db.execute('PRAGMA synchronous=FULL')
    db.execute('CREATE TABLE epoch_events(seq INTEGER PRIMARY KEY,hash TEXT NOT NULL,body TEXT NOT NULL)')
    return db


def baseline(ledger, old, _h):
    from src.r02_epoch_ledger import canonical, pin
    from adaptive_coast import choose
    dt,trials = choose(ledger.model,old['state'],10**9)
    nxt = ledger.next(old,'advance',dict(opening=pin(old['state']),dt_ns=dt))
    need(nxt['receipt']['cfl']==trials[-1][1]<=.4,'schedule')
    raw = canonical(nxt)
    return nxt['seq'],hashlib.sha256(raw.encode()).hexdigest(),raw


def insert(db, row):
    db.execute('BEGIN IMMEDIATE')
    try:
        db.execute('INSERT INTO epoch_events VALUES(?,?,?)',row)
        db.commit()
    except BaseException:
        db.rollback()
        raise
