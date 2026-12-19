"""Durable checkpoint for a CLOSED partial I73 v1 world.

Only use a digest independently retained by the operator after a successful
certification. A hash taken from the untrusted copy confers no authority.
Never changes a source. Full milestone replay is still compulsory.
"""
import argparse
from contextlib import closing
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import sqlite3
import tempfile
import uuid

from adaptive_coast import ledger_class
from audit_ranges import check_bindings
from compact import Compact, MODEL
from growth_probe import settled
from parallel_replay import aggregate,ro
from produce import TARGET, evolve
from resume import environment, need, sha
from verify import one

FORMAT = 'i73-closed-prefix-v1'
QUERY = 'SELECT seq,hash,body FROM epoch_events ORDER BY seq'


def identity(root,f,m):
    # The remaining base, generated solver, Node kernels and runtime pins are
    # enforced by environment(), Compact() and I62 preflight on every restart.
    here = Path(__file__).resolve().parent
    src = [here/n for n in ('compact.py','verify.py','restart.py','produce.py',
                            'worker.py','worker.cjs','fast_step.py')]
    src += [here.parent/'i72'/n for n in ('spatial_carbon.py','audit_ranges.py',
                                         'exact_writer.py','resume.py')]
    src += [root/'I62/code'/n for n in ('run_common.py','diagnose_cfl.py')]
    return dict(format=FORMAT,factor=f,model=MODEL,context=m.context,origin=list(m.origin),
                source={p.name:sha(p) for p in src},python=platform.python_version(),
                sqlite=sqlite3.sqlite_version,node='22.16.0',machine=platform.machine())


def bind(db,parts,f,head):
    need(db.execute('PRAGMA integrity_check').fetchall()==[('ok',)]
         and not db.execute('PRAGMA foreign_key_check').fetchall(),'integrity')
    need(db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()==[('epoch_events',)],
         'schema')
    check_bindings(parts,iter(db.execute(QUERY)),f,head)
    result = aggregate(parts,head)
    need(result['receipt_audits']==head[0] and result['receipt_inventory_residual_exact']==0,
         'receipt coverage')
    return result


def load_cert(path,digest,identity):
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==digest,'untrusted checkpoint')
    data = json.loads(raw)
    need(data['identity']==identity and data['head'][1]==0 and 0<data['head'][2]<TARGET,
         'checkpoint identity')
    return data


def certify(root,world,f,dest,previous=None):
    """Replay the suffix, re-bind every previous row, refuse gaps or rewrites."""
    environment()
    m = Compact(root,f)
    from src.r02_epoch_ledger import pin,token
    ident = identity(root,f,m)
    path = world/f'f{f}.sqlite'
    settled(path)
    digest = sha(path)
    need(not os.path.lexists(dest),'fresh certificate required')
    with closing(ro(path)) as db:
        old = json.loads(db.execute('SELECT body FROM epoch_events ORDER BY seq DESC LIMIT 1').fetchone()[0])
    head = list(token(old))
    need(head[1]==0 and 0<head[2]<TARGET,'partial advance history required')
    parts = []
    if previous:
        trusted = load_cert(*previous,ident)
        need(trusted['head'][0]<head[0],'no new events')
        parts = trusted['parts']
        need(parts[-1]['closing']==trusted['head'][3] and parts[-1]['hi']==trusted['head'][0],
             'prefix mismatch')
    lo = parts[-1]['hi']+1 if parts else 1
    with tempfile.TemporaryDirectory() as d:
        for start in range(lo,head[0]+1,16):
            one(root,world,Path(d),f,start,min(start+15,head[0]))
            parts.append(json.loads((Path(d)/f'f{f}_{start:06d}.json').read_text()))
    with closing(ro(path)) as db:
        result = bind(db,parts,f,head)
    settled(path)
    need(sha(path)==digest,'input changed')
    record = dict(identity=ident,db_sha256=digest,head=head,state_sha256=pin(old['state']),
                  parts=parts,replayed=head[0]-lo+1,rebound=lo-1,receipt_audits=result['receipt_audits'],
                  run_id=str(uuid.uuid4()),recorded_utc=datetime.now(timezone.utc).isoformat(),
                  previous=previous[1] if previous else None,verifier='I69 worker via I73 factory',
                  scope='partial, externally authenticated, no milestone qualification')
    with dest.open('x') as out:
        json.dump(record,out,sort_keys=True)
        out.flush()
        os.fsync(out.fileno())
    return sha(dest)


def reopen(root,world,f,cert,digest,dest):
    """Return a new ledger with the original prefix only after checking all rows."""
    environment()
    m = Compact(root,f)
    from src.r02_epoch_ledger import pin,token,canonical
    record = load_cert(cert,digest,identity(root,f,m))
    src,path = world/f'f{f}.sqlite',dest/f'f{f}.sqlite'
    settled(src)
    need(sha(src)==record['db_sha256'],'source mismatch')
    need(not any(os.path.lexists(str(path)+ext) for ext in ('','-journal','-wal','-shm'))
         and not os.path.lexists(dest/f'writer{f}.json'),'fresh destination required')
    with src.open('rb') as a,path.open('xb') as b:
        shutil.copyfileobj(a,b)
        b.flush()
        os.fsync(b.fileno())
    settled(src)
    settled(path)
    need(sha(path)==sha(src)==record['db_sha256'],'copy mismatch')
    l = ledger_class()(path,m.initial,m)
    try:
        l.db.execute('BEGIN IMMEDIATE')
        head = record['head']
        bind(l.db,record['parts'],f,head)
        initial = l.db.execute('SELECT body FROM epoch_events WHERE seq=0').fetchone()[0]
        last = json.loads(l.db.execute('SELECT body FROM epoch_events WHERE seq=?',(head[0],)).fetchone()[0])
        need(canonical(l.genesis())==initial and list(token(last))==head
             and pin(last['state'])==record['state_sha256'],'prefix endpoints')
        m.validate(last['state'])
        pins = tuple(h for h, in l.db.execute('SELECT hash FROM epoch_events ORDER BY seq'))
        l.db.commit()
        l._prefix = (pins,last)
        return l,tuple(head)
    except BaseException:
        l.close()
        raise


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('operation',choices=('certify','continue'))
    cli.add_argument('world',type=Path)
    cli.add_argument('factor',type=int,choices=(1,2,4))
    cli.add_argument('output',type=Path)
    cli.add_argument('--trusted',nargs=2,metavar=('RECORD','EXTERNAL_SHA256'))
    a = cli.parse_args()
    root = Path(os.environ['M1_ROOT']).resolve()
    prev = (Path(a.trusted[0]),a.trusted[1]) if a.trusted else None
    if a.operation=='certify':
        print(certify(root,a.world,a.factor,a.output,prev))
    else:
        need(prev and a.output.is_dir(),'authenticated prefix and new folder required')
        ledger,h = reopen(root,a.world,a.factor,*prev,a.output)
        evolve(root,a.factor,a.output,ledger,h,prev[1])
