"""Recreate a coarse world through 32+32+936 events and compare every byte."""
from contextlib import closing
from itertools import zip_longest
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from adaptive_coast import ledger_class
from compact import Compact
from exact_writer import accelerated
from parallel_replay import ro
from produce import batch, evolve
from restart import certify, reopen, QUERY
from resume import environment, need, sha
from worker import Bridge


def run(root,world):
    environment()
    m = Compact(root,1)
    from src.r02_epoch_ledger import token
    w = json.loads((world/'writer1.json').read_text())
    ref = world/'f1.sqlite'
    need(sha(ref)==w['db_sha256'] and w['context']==m.context,'reference')
    points = []
    with TemporaryDirectory() as temp:
        tmp = Path(temp)
        a,b,c = (tmp/n for n in ('first','second','tail'))
        for dest in (a,b,c):
            dest.mkdir()
        ledger = ledger_class()(a/'f1.sqlite',m.initial,m)
        h,proof = token(ledger.genesis()),None
        for k,(src,dst) in enumerate(((a,b),(b,c)),1):
            with closing(ledger), Bridge(root).installed(), accelerated(ledger.model.core):
                h = batch(ledger,h,32)
            cert = tmp/f'cert{k}'
            digest = certify(root,src,1,cert,proof)
            record = json.loads(cert.read_text())
            need((record['replayed'],record['rebound'])==(32,32*(k-1)),'incremental coverage')
            points.append(dict(seq=h[0],replayed=32,rebound=record['rebound']))
            proof = cert,digest
            ledger,restored = reopen(root,src,1,*proof,dst)
            need(restored==h,'restart token')
        evolve(root,1,c,ledger,h,proof[1])
        result = c/'f1.sqlite'
        with closing(ro(ref)) as x, closing(ro(result)) as y:
            for i,(r,s) in enumerate(zip_longest(x.execute(QUERY),y.execute(QUERY)),1):
                need(r==s,'restart event mismatch')
        need(i==1001 and sha(result)==sha(ref)==w['db_sha256'],'restart DB bytes')
        return dict(checkpoints=points,rows_exact=i,db_bytes_equal=True,head=w['head'],
                    scope='coarse original writer vs verified two-stage restart')


if __name__=='__main__':
    root = Path(os.environ['M1_ROOT']).resolve()
    print(json.dumps(run(root,root/'I73')))
