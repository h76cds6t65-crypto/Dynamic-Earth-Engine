"""Read-only measurements of native I65 epoch_events. No model import/replay."""
import argparse
from contextlib import closing
import csv
import hashlib
import json
import os
from pathlib import Path
import sqlite3


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def settled(path):
    if not path.is_file() or any(os.path.lexists(str(path)+ext)
                                for ext in ('-wal','-shm','-journal')):
        raise ValueError('closed database required')


def bits(v):
    if isinstance(v, list):
        if len(v)==2 and type(v[0]) is str and v[0].startswith(('0x','-0x')) and type(v[1]) is str:
            n,d = (int(x,16) for x in v)
            if d<=0 or v != [hex(n),hex(d)]:
                raise ValueError('invalid fraction')
            yield n.bit_length(), d.bit_length()
        else:
            for x in v:
                yield from bits(x)
    elif isinstance(v,dict):
        for x in v.values():
            yield from bits(x)


def canonical(v):
    return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def measure(seq, raw):
    body = json.loads(raw)
    state = body['state']
    if body['seq'] != seq or body['tick'] != state['tick']:
        raise ValueError('identity')
    layers = state['layers']
    counts = [len(a)+len(b) for a,b,_ in layers]
    reduced = sum(1 for a,b,_ in layers for group in (a,b)
                  for i,(key,_) in enumerate(group) if i==0 or key!=group[i-1][0])
    widths = list(bits(state))
    return dict(seq=seq, tick_ns=body['tick'], cells=len(layers), strata=sum(counts),
                max_strata=max(counts), runs=reduced, mean_bits=sum(max(p) for p in widths)/len(widths),
                max_bits=max(max(p) for p in widths), max_den_bits=max(b for a,b in widths),
                body_bytes=len(raw.encode()), state_bytes=len(canonical(state)),
                layer_bytes=len(canonical(layers)), receipt_bytes=len(canonical(body['receipt'])))


def slope(rows, k):
    mean = sum(r['seq'] for r in rows)/len(rows)
    den = sum((r['seq']-mean)**2 for r in rows)
    return sum((r['seq']-mean)*r[k] for r in rows)/den if den else None


def probe(path, every):
    if every < 1:
        raise ValueError('sample interval')
    settled(path)
    pin = digest(path)
    rows = []
    with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)) as db:
        db.execute('PRAGMA query_only=ON')
        db.execute('BEGIN')
        count,lo,hi = db.execute('SELECT COUNT(*), MIN(seq), MAX(seq) FROM epoch_events').fetchone()
        if lo!=0 or hi+1!=count:
            raise ValueError('incomplete history')
        for seq,h,raw in db.execute('SELECT seq,hash,body FROM epoch_events '
                                    'WHERE seq%?=0 OR seq=? ORDER BY seq',(every,hi)):
            if hashlib.sha256(raw.encode()).hexdigest()!=h:
                raise ValueError('body hash')
            rows.append(measure(seq, raw))
    settled(path)
    if digest(path) != pin:
        raise ValueError('input changed')
    return rows,dict(every=every, samples=len(rows), first=rows[0], last=rows[-1],
                     slope_per_event={k:slope(rows,k) for k in rows[0] if k!='seq'},
                     db_sha256=pin, unchanged=True, physical_replay=False)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('db',type=Path)
    cli.add_argument('--every',type=int,default=8)
    cli.add_argument('--csv',type=Path)
    args = cli.parse_args()
    rows, summary = probe(args.db, args.every)
    if args.csv:
        with args.csv.open('x',newline='') as out:
            writer = csv.DictWriter(out, fieldnames=rows[0])
            writer.writeheader()
            writer.writerows(rows)
    print(json.dumps(summary,sort_keys=True,indent=2))
