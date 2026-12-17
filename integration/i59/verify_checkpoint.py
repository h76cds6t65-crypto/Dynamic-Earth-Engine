"""Read-only verification of restored I59 candidate DBs using original I58 model."""
import hashlib, json, sqlite3, sys
from pathlib import Path
from batch_ledger import Ledger, pin
from test_bounded import audit, snapshot, BoundedSurface

HEADS={1:'7ad738ed2594e5c2bd545954905e2d35832b9f500fdd87fc56f5b338b84cdc5b',2:'a894cceb8600d664c4d062a7c96aab57417fe52f7238755d59b558256350737b'}
DBS={1:(11554816,'98963b4a52f6eaab8f1c708053d2e51fdbe5b233c060b14ffccab48c5ce56f1c'),2:(26419200,'a95163e6996cde192751d47e3144d0ea4ea8085d96f23c6ff3eff51a1f72271c')}


def verify(root, *, replay=True):
    for f in (1,2):
        path=root/f'f{f}_test.sqlite';size,want=DBS[f]
        assert path.stat().st_size==size and hashlib.sha256(path.read_bytes()).hexdigest()==want
        _,source=snapshot(f);m=BoundedSurface(source,frozenset({(1,1),(2,2)}))
        # Use immutable read-only connection; reuse original replay implementation without constructor writes.
        l=Ledger.__new__(Ledger);l.initial=m.initial;l.model=m
        l.db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
        try:
            assert l.db.execute('pragma integrity_check').fetchone()==('ok',) and not l.db.execute('pragma foreign_key_check').fetchall()
            assert l.db.execute('select count(*) from epoch_events').fetchone()==(101,)
            h=(100,0,100000000,HEADS[f]);row=l.db.execute('select hash,body from epoch_events where seq=100').fetchone();assert row[0]==HEADS[f] and pin(json.loads(row[1]))==HEADS[f]
            if replay:
                final=l.verify(h);old=m.initial
                for raw, in l.db.execute('select body from epoch_events where seq>0 order by seq'):
                    b=json.loads(raw);audit(m,old,b['state'],b['receipt']);old=b['state']
                assert old==final['state']
        finally:l.close()
        assert hashlib.sha256(path.read_bytes()).hexdigest()==want
        print('RESTORED',f,size,want,h,'FULL_REPLAY' if replay else 'BYTES_SCHEMA_HEAD_ONLY',flush=True)

if __name__=='__main__':
    if len(sys.argv) not in (2,3) or (len(sys.argv)==3 and sys.argv[2]!='--bytes-only'):raise SystemExit('usage: verify_checkpoint.py I46_CANDIDATE RESTORED_DB_DIR [--bytes-only]')
    verify(Path(sys.argv[1]),replay=len(sys.argv)==2)
