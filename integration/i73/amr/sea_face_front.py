# SPDX-License-Identifier: LicenseRef-MITNC-1.1
# Rights-Reserved: TDM reserved under EU 2019/790 Art. 4(3), subject to LICENSE
"""Verify each real remap and the immediately following advance of a pinned A1 prefix."""
from contextlib import closing
from hashlib import sha256
import json
from math import fsum
from pathlib import Path
import sys

from parallel_replay import ro
from run_sea_front import SeaFront, seal, NS
from sea_energy import PIN, coverage, need
from sea_face_cycle import Trace, totals
from worker import Bridge


def run(base,manifest):
    raw = manifest.read_bytes()
    need(sha256(raw).hexdigest()==PIN,'source')
    doc = json.loads(raw)
    coverage(doc)
    rec = doc['worlds']['A1']
    folder = base/'A1'/'world'
    trust = rec['writer']['sha256']
    path,meta = seal(folder,trust)
    need(meta==rec['world'] and meta['windows']==816,'A1 prefix')
    root = base/'root'
    model = SeaFront(root,1,cached=True)
    from src.r02_epoch_ledger import canonical,pin
    trace = Trace()
    previous = old = None
    events = []
    with Bridge(root).installed(),closing(ro(path)) as db:
        need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and
             not db.execute('pragma foreign_key_check').fetchall(),'database')
        for idx,(n,h,body) in enumerate(db.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq')):
            need(idx==n and sha256(body.encode()).hexdigest()==h,'original hash')
            e = json.loads(body)
            s = e['state']
            need(e['seq']==n and e['prior']==previous and e['epoch']==s['epoch'] and
                 e['tick']==s['tick']==s['physical']['tick']==(n-s['epoch'])*NS and
                 s['controller']==model.controller and s['pending'] is (e['kind']=='remap'),'event')
            if not n:
                need(canonical(s)==canonical(model.initial),'origin')
            else:
                need(e['request']['opening']==pin(old),'request')
                if e['kind']=='remap' or old['pending']:
                    # Rerun the actual controller on the stored opening, not a prescribed mask.
                    state,receipt = model(old,e['kind'],e['request'])
                    need(canonical(state)==canonical(s) and canonical(receipt)==canonical(e['receipt']),
                         'controller replay')
                    trace(model.coast,old,e)
                    need(canonical(e)==body and pin(old)==e['request']['opening'],'observer mutation')
                    events.append(n)
            previous,old = h,s
    need([n,s['epoch'],s['tick'],h]==meta['head'] and seal(folder,trust)==(path,meta),'sealed endpoint')
    need(events==[index for event in trace.remaps for index in (event['seq'],event['seq']+1)]
         and len(trace.remaps)==meta['head'][1] and not s['pending'],'pair coverage')
    second = totals(trace.parts[1])
    need(len(trace.excess)==second['face_counts']['above_tol'],'probe coverage')
    return dict(scope='Original A1 through 816 ms. Physics only at remaps and next advances.',
                chain_rows=n+1,head=meta['head'],replayed_events=events,remaps=trace.remaps,
                register_entries=trace.entries,windows=len(trace.corrections),
                second_coarse_J={k:fsum(r[k] for r in trace.corrections) for k in trace.corrections[0]},
                first=totals(trace.parts[0]),second=second,second_excess=trace.diagnostic(),
                full_replay_this_run=False,formal='NOT_ADMITTED',full_energy='NOT_RUN')


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(),Path(sys.argv[2])),indent=2,sort_keys=True))
