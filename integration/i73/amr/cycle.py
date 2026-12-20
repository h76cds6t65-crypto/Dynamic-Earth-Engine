"""Fresh dynamic integration exercise. Never open an I73 database for writing."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
from time import monotonic

from coastal_amr import CoastalAMR, DRIVER
from resume import sha, need
from worker import Bridge

NS = 1_000_000
PLAN = {0:[[0,0],[0,1],[1,1]],2:[[0,0],[1,1]],32:[[1,1]]}
DB = 'fan8_f1.sqlite'


def test_plan():
    return [[t,mask] for t,mask in PLAN.items()]


def produce(root,directory):
    start = monotonic()
    directory.mkdir()
    path = directory/DB
    model = CoastalAMR(root,1)
    from src.r02_epoch_ledger import pin,token
    from session_ledger import SessionLedger
    with Bridge(root).installed(), closing(SessionLedger(path,model.initial,model)) as ledger:
        h = token(ledger.genesis())
        t = 0
        while t<1000:
            if t in PLAN:
                # Bind the request to the live body. commit itself replays
                # the prefix under the lock and rejects a stale external head.
                row = ledger.db.execute('select body from epoch_events order by seq desc limit 1').fetchone()
                old = json.loads(row[0])
                need(token(old)==h,'opening head')
                h = ledger.commit(h,'remap',dict(opening=pin(old['state']),mask=PLAN[t]))
                ledger._prefix = None
            stop = min(t+32,min((k for k in PLAN if k>t),default=1000))
            h = ledger.advance_many(h,stop-t,NS)
            need(h[2]==stop*NS,'batch clock')
            t = stop
            print(json.dumps(dict(ms=t,head=h,wall_s=monotonic()-start)),flush=True)
    need(h[:3]==(1003,3,10**9),'full schedule')
    record = dict(driver=DRIVER,plan=test_plan(),factor=1,head=h,db_bytes=path.stat().st_size,
                  db_sha256=sha(path),wall_s=monotonic()-start,status='PENDING_REPLAY')
    with (directory/'writer.json').open('x') as out:
        json.dump(record,out,sort_keys=True,indent=2)


def verify(root,directory,trusted):
    from pathlib import Path
    start = monotonic()
    meta = directory/'writer.json'
    need(sha(meta)==trusted,'untrusted writer')
    w = json.loads(meta.read_bytes())
    path = directory/DB
    need(w['driver']==DRIVER and w['factor']==1 and w['plan']==test_plan()
         and w['head'][:3]==[1003,3,10**9] and path.stat().st_size==w['db_bytes']
         and sha(path)==w['db_sha256'],'archive pin or schedule')
    model = CoastalAMR(root,1)
    from src.r02_epoch_ledger import Ledger
    # Original R02 ledger replays the entire chain, including both microsteps.
    with Bridge(root).installed(), closing(Ledger(path,model.initial,model)) as ledger:
        final = ledger.verify(tuple(w['head']))
        need(final['state']['tick']==10**9 and final['state']['epoch']==3
             and final['state']['mask']==PLAN[32],'terminal state')
        db = ledger.db
        need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and
             db.execute('pragma foreign_key_check').fetchall()==[],'integrity')
        remaps = [(b['tick']//NS,b['request']['mask']) for (raw,) in db.execute(
            'select body from epoch_events order by seq') if (b:=json.loads(raw))['kind']=='remap']
        need(remaps==list(PLAN.items()),'remap schedule')
    need(sha(path)==w['db_sha256'] and sha(meta)==trusted,'changed during verification')
    print(json.dumps(dict(full_replay='PASS',driver=DRIVER,receipts=2000,
                          remaps=3,rows=1004,wall_s=monotonic()-start,
                          final=w['head'],db_sha256=w['db_sha256'],formal='NOT_ADMITTED')))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--verify',metavar='WRITER_SHA256')
    a = parser.parse_args()
    root = Path(os.environ['M1_ROOT']).resolve()
    if a.verify is None:
        produce(root,a.directory)
    else:
        verify(root,a.directory,a.verify)
