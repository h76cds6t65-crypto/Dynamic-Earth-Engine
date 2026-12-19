"""Link two complete replay results, a closed DB and the inventory audit.

The external manifest authenticates these records. No automatic trust,
no bypass of the milestone replay, no production admission.
"""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import sqlite3
import subprocess
import uuid

from checkpoint import inspect
from compact import Compact, MODEL
from growth_probe import settled
from parallel_replay import ro
from resume import environment, need, sha
from screen import check_summary


def match(meta,parallel,serial,budget):
    for other in (parallel,serial):
        need(all(meta[k]==other[k] for k in ('factor','model','context','head','db_bytes','db_sha256')),
             'replay identity')
        need(other['receipt_audits']==meta['head'][0] and other['receipt_inventory_residual_exact']==0
             and other['tick_ns']==meta['head'][2]==10**9 and 0<=other['max_cfl']<=.4
             and sum(other['dt_counts'].values())==other['receipt_audits']
             and sum(int(k)*v for k,v in other['dt_counts'].items())==10**9,'replay coverage')
    need(all(serial[k]==parallel[k] for k in ('windows','dt_counts','max_cfl','carbon_export_ng',
                                              'export_ng')), 'serial and parallel disagree')
    need(all(serial[k]==budget[k] for k in ('factor','db_sha256','head','tick_ns','carbon_export_ng',
                                           'export_ng')) and budget['reset_audits']==meta['head'][0],
         'balance evidence')


def seal(root,world,ranges,reports,f):
    environment()
    m = Compact(root,f)
    from src.r02_epoch_ledger import canonical, pin
    files = dict(writer=world/f'writer{f}.json',parallel=ranges/f'result{f}.json',
                 serial=reports/f'serial{f}.json',budget=reports/f'budget{f}.json')
    pins = {k:sha(p) for k,p in files.items()}
    w,r,s,b = [json.loads(p.read_text()) for p in files.values()]
    need(w['factor']==f and w['model']==MODEL and w['context']==m.context
         and w['origin']==r['origin']==list(m.origin),'origin or model')
    check_summary(f,m,r,b)
    match(w,r,s,b)
    path = world/f'f{f}.sqlite'
    inspect(path,w)
    with closing(ro(path)) as db:
        first = db.execute('SELECT hash,body FROM epoch_events WHERE seq=0').fetchone()
        last = db.execute('SELECT body FROM epoch_events WHERE seq=?',(w['head'][0],)).fetchone()
        genesis,closing_body = json.loads(first[1]),json.loads(last[0])
        need(pin(genesis)==first[0] and canonical(genesis['state'])==canonical(m.initial)
             and pin(closing_body)==w['head'][3],'genesis or closure')
        m.validate(closing_body['state'])
    settled(path)
    need(sha(path)==w['db_sha256'] and all(pins[k]==sha(p) for k,p in files.items()),'changed inputs')
    return dict(format='i73-evidence-v1',run_id=str(uuid.uuid4()),
                recorded_utc=datetime.now(timezone.utc).isoformat(),model=MODEL,factor=f,
                context=m.context,origin=m.origin,genesis_sha256=first[0],db_bytes=w['db_bytes'],
                db_sha256=w['db_sha256'],head=w['head'],closing_state_sha256=pin(closing_body['state']),
                proof_sha256=pins,receipt_audits=r['receipt_audits'],
                environment=dict(python=platform.python_version(),sqlite=sqlite3.sqlite_version,
                                 node=subprocess.check_output(['node','-v'],text=True).strip(),
                                 arch=platform.machine(),platform=platform.system(),PYTHONHASHSEED='0'),
                verifier='I65 serial verify plus I69 original-worker complete ranges and I71 reset audit',
                scope='same host, same model, external authentication required',admission='NOT_ADMITTED')


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('world','ranges','reports'):
        p.add_argument(name,type=Path)
    p.add_argument('factor',type=int,choices=(1,2,4))
    a = p.parse_args()
    print(json.dumps(seal(Path(os.environ['M1_ROOT']).resolve(),a.world,a.ranges,a.reports,a.factor),
                     indent=2,sort_keys=True))
