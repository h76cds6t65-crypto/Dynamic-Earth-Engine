"""Lossless archive copy of a trusted R02 journal; never prunes the live source."""
from hashlib import sha256
import json
from pathlib import Path
import zlib
from src.m0 import canonical
from src.m0_v2 import connect, tx
from src.r02_joint_checkpoint import evolve, unstock

MAX_BYTES=8*1024*1024
MAX_ROWS=4


def encode(rows,level=6):
    raw=canonical(rows).encode('utf-8')
    if not 1<=len(rows)<=MAX_ROWS or len(raw)>MAX_BYTES:raise ValueError('segment bound')
    return len(raw),sha256(raw).hexdigest(),zlib.compress(raw,level)


def decode(record):
    lo,hi,n,pin,blob=record
    if not (0<=lo<=hi<lo+MAX_ROWS and 0<n<=MAX_BYTES and len(blob)<=MAX_BYTES+65536):raise ValueError('segment bound')
    d=zlib.decompressobj()
    try:raw=d.decompress(blob,n+1)
    except zlib.error as e:raise ValueError('segment compression') from e
    if len(raw)!=n or not d.eof or d.unconsumed_tail or d.unused_data or sha256(raw).hexdigest()!=pin:raise ValueError('segment integrity')
    rows=json.loads(raw)
    if canonical(rows).encode('utf-8')!=raw or len(rows)!=hi-lo+1 or any(type(r) is not list or len(r)!=3 or type(r[0]) is not int or r[0]!=lo+i for i,r in enumerate(rows)):raise ValueError('segment sequence')
    return tuple(tuple(r) for r in rows)


def replay(journal,rows,expected):
    prior=None;pin=None;count=0
    for row in rows:
        p,b=journal._read(row)
        want=journal.initial if prior is None else evolve(journal.c,prior,pin,b['dt_ns'],b['steps'])
        if row[0]!=count or b!=want:raise ValueError('archive physical replay')
        prior,pin=b,p;count+=1
    if prior is None:raise ValueError('empty archive')
    token=(journal.c.identity,journal.c.epoch,prior['seq'],prior['end'],pin)
    if token!=expected:raise ValueError('archive expected head')
    return count,token,unstock(prior['state'])


def records(db):
    for row in db.execute('SELECT lo,hi,n,pin,blob FROM segments ORDER BY lo'):
        yield from decode(row)


def export(journal,path,expected,*,level=6):
    # Exclusive file creation; existing source/archive cannot be overwritten.
    with Path(path).open('xb'):pass
    db=connect(path)
    try:
        journal.db.execute('BEGIN')
        try:
            with tx(db):
                db.execute('CREATE TABLE segments(lo INTEGER PRIMARY KEY,hi INTEGER NOT NULL,n INTEGER NOT NULL,pin TEXT NOT NULL,blob BLOB NOT NULL)')
                db.execute('CREATE TABLE manifest(head TEXT NOT NULL)')
                batch=[]
                def flush():
                    if batch:
                        db.execute('INSERT INTO segments VALUES(?,?,?,?,?)',(batch[0][0],batch[-1][0],*encode(batch,level)))
                        batch.clear()
                for row in journal.db.execute('SELECT seq,pin,body FROM joint ORDER BY seq'):
                    if batch and (len(batch)==MAX_ROWS or len(canonical(batch+[row]).encode('utf-8'))>MAX_BYTES):flush()
                    batch.append(row)
                flush()
                result=replay(journal,records(db),expected)
                db.execute('INSERT INTO manifest VALUES(?)',(canonical(expected),))
            return result
        finally:journal.db.rollback()
    finally:db.close()


def verify(journal,db,expected):
    db.execute('BEGIN')
    try:
        if db.execute('SELECT head FROM manifest').fetchall()!=[(canonical(expected),)]:raise ValueError('archive manifest')
        return replay(journal,records(db),expected)
    finally:db.rollback()


def lookup(db,seq):
    row=db.execute('SELECT lo,hi,n,pin,blob FROM segments WHERE lo<=? ORDER BY lo DESC LIMIT 1',(seq,)).fetchone()
    if row is None or not row[0]<=seq<=row[1]:raise ValueError('sequence unavailable')
    return decode(row)[seq-row[0]]
