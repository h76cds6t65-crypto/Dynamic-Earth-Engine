"""Same I60 numerical gate for three independently evolved I73 histories."""
from contextlib import closing
from fractions import Fraction as F
import hashlib
import json
import os
from pathlib import Path
import runpy
import sys

from compact import Compact, MODEL
from coast_screen import I71, NG, protocol, compare, inventory
from growth_probe import settled
from parallel_replay import model_args, ro
from resume import environment, need, sha


def measure(root,world,f):
    environment()
    m = Compact(root,f)
    from src.r02_epoch_ledger import Ledger, canonical
    with closing(ro(model_args(root,f).source)) as src:
        start = protocol([json.loads(b) for b, in src.execute('SELECT body FROM epoch_events ORDER BY seq')])
    need(len(m.keys)==25*f*f and set(m.area)=={F(1,f*f)} and m.level==0
         and m.origin[:3]==(2,0,0) and m.carbon0==752000000000000,'time-zero footprint')
    p = world/f'f{f}.sqlite'
    w = json.loads((world/f'writer{f}.json').read_text())
    settled(p)
    need(w['db_sha256']==sha(p) and w['context']==m.context and w['factor']==f
         and w['model']==MODEL and w['status']=='WRITTEN_PENDING_REPLAY', 'writer pin')
    source = root/'I71/finite_reservoir.py'
    need(sha(source)==I71,'I71 pin')
    external = runpy.run_path(str(source))
    flux, exact = external['flux'], external['exact']
    l = object.__new__(Ledger)
    l.model,l.initial = m,m.initial
    prev,old = None,None
    wi = wo = export = minimum = F(0)
    tag = n = tick = 0
    with closing(ro(p)) as src:
        for seq,h,raw in src.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq'):
            b = json.loads(raw)
            need(seq==n==b['seq'] and b['epoch']==0 and b['prior']==prev
                 and hashlib.sha256(raw.encode()).hexdigest()==h, 'receipt chain')
            if old is None:
                need(raw==canonical(l.genesis()),'wrong genesis')
            else:
                need(b['kind']=='advance' and 0<b['request']['dt_ns']<=10**6,'clock request')
                add,sub,sed,carb = flux(m,old,b['state'],b['receipt'])
                minimum = max(minimum,wi-wo+add)
                wi,wo,export,tag = wi+add,wo+sub,export+sed,tag+carb
                tick += b['request']['dt_ns']
            old,prev,n = b['state'],h,n+1
            need(tick==b['tick']==old['tick'], 'clock')
    head = [n-1,0,tick,prev]
    wend,send,cend = inventory(m,old)
    rain = exact(old['rain'])
    need((wend-rain-wi+wo,send+export,cend+tag)==inventory(m,m.initial)
         and head==w['head'] and tick==10**9 and w['db_sha256']==sha(p), 'balance or terminal pin')
    settled(p)
    return dict(factor=f,cells=len(m.keys),area_m2='25',native_start_ns=0,protocol=start,
                head=head,db_sha256=w['db_sha256'],tick_ns=tick,reset_audits=n-1,
                export_ng=str(export*NG),carbon_export_ng=tag,water_in_m3=str(wi),
                water_out_m3=str(wo),rain_m3=str(rain),water_residual_m3=0,
                solid_residual_kg=0,carbon_residual_ng=0,minimum_opening_ocean_m3=str(minimum),
                scope='prescribed head, I71 read-only minimum water diagnostic')


def check_summary(f,m,x,row):
    need(x['factor']==f and x['model']==MODEL and x['context']==m.context
         and x['origin']==list(m.origin),'foreign replay')
    need(all(type(row[k]) is int and row[k]==0 for k in
             ('water_residual_m3','solid_residual_kg','carbon_residual_ng')), 'residual')
    need(x['head'][1]==0 and x['head'][2]==10**9
         and all(type(v) is int and v>0 and 0<int(dt)<=10**6
                 for dt,v in x['dt_counts'].items())
         and sum(int(dt)*v for dt,v in x['dt_counts'].items())==10**9,'time coverage')


def evaluate(root,measured,replays):
    rows = {f:json.loads((measured/f'budget{f}.json').read_text()) for f in (1,2,4)}
    evidence = {f:json.loads((replays/f'result{f}.json').read_text()) for f in rows}
    for f,x in evidence.items():
        check_summary(f,Compact(root,f),x,rows[f])
    r = compare(root,rows,evidence)
    r.update(scope='I73 spatial-carbon uniform candidate, exact I60 one-second screen only',
             model=MODEL,admission='NOT_ADMITTED')
    return r


if __name__=='__main__':
    root = Path(os.environ['M1_ROOT']).resolve()
    action = sys.argv[1]
    if action=='measure':
        r = measure(root,Path(sys.argv[2]),int(sys.argv[3]))
    elif action=='compare':
        r = evaluate(root,Path(sys.argv[2]),Path(sys.argv[3]))
    else:
        raise ValueError('operation')
    print(json.dumps(r,sort_keys=True,indent=2))
