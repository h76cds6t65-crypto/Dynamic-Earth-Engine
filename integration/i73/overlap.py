"""Post-run read-only test of all common steps in the previously saved worlds.

Compare hydraulic and material results, then reissue the two passive tracer
transports on each legacy receipt. No evolved state enters either solver.
"""
from contextlib import closing
from copy import deepcopy
from fractions import Fraction as F
import hashlib
from itertools import groupby
import json
import os
from pathlib import Path
import sys
from time import perf_counter

from cases import db_for,verify_inputs
from compact import Compact
from growth_probe import settled
from parallel_replay import ro
from resume import environment, need, sha
from spatial_carbon import fresh
from trace_carbon import transport, NG


def audit(root,world,f):
    environment()
    start = perf_counter()
    verify_inputs(root,[f])
    m,c,origin = fresh(root,f)
    new = Compact(root,f)
    from src.r02_epoch_ledger import canonical
    from src.r02_epoch_physics import fraction
    from src.r02_integer_solid_remap import check
    from layered import mass as bed_mass
    x,ls = m.validate(m.initial)
    masses = {k:(bed_mass(a+b)*NG,row[3]*NG) for k,row,(a,b,_) in zip(m.keys,x,ls,strict=True)}
    native,fixed = (deepcopy(a.initial['carbon']) for a in (m,c))
    oldout = newout = 0
    path = world/f'f{f}.sqlite'
    info = json.loads((world/f'writer{f}.json').read_text())
    settled(path)
    need(sha(path)==info['db_sha256'] and new.origin==origin, 'new pin')
    def load(row,n,prev):
        seq,h,raw = row
        b = json.loads(raw)
        need(seq==b['seq']==n and b['prior']==prev and b['epoch']==0
             and hashlib.sha256(raw.encode()).hexdigest()==h,'chain')
        return b,h
    def profile(group):
        return [(k,sum((fraction(q) for _,q in vs),F(0)))
                for k,vs in groupby(group,lambda row:row[0])]
    def rest(v):
        return {k:w for k,w in v.items() if k not in
                ('layers','carbon','carbon_out','model','context')}
    def physical(r):
        return dict(r,carbon_payments=None,reset=[[k,vs] for k,vs,_ in r['reset']])
    query = 'SELECT seq,hash,body FROM epoch_events ORDER BY seq'
    h1 = h2 = None
    with closing(ro(db_for(root,f))) as a,closing(ro(path)) as b:
        rows = b.execute(query)
        for n,row in enumerate(a.execute(query)):
            old,h1 = load(row,n,h1)
            current,h2 = load(next(rows),n,h2)
            s,t = old['state'],current['state']
            if n==0:
                need(s==m.initial and t==new.initial,'genesis')
                continue
            need(old['tick']==current['tick'] and old['kind']==current['kind']=='advance'
                 and old['request']['dt_ns']==current['request']['dt_ns'],'clock')
            r,p = old['receipt'],current['receipt']
            masses,native,fixed,d1,d2 = transport(m.keys,masses,native,fixed,r)
            oldout += d1
            newout += d2
            check(native,masses)
            check(fixed,masses)
            need(s['carbon']==native and t['carbon']==fixed and s['carbon_out']==oldout
                 and t['carbon_out']==newout and sum(map(sum,native.values()))+oldout==m.carbon0
                 and sum(map(sum,fixed.values()))+newout==c.carbon0,'carbon')
            need(canonical(rest(s))==canonical(rest(t)),'hydraulic or other state')
            for (g,j,z),(u,v,w) in zip(s['layers'],t['layers'],strict=True):
                need(z==w and profile(g)==profile(u) and profile(j)==profile(v),'layer order or mass')
            need(canonical(physical(r))==canonical(physical(p)),'non-tracer receipt')
            if f==1:
                need(canonical(r)==canonical(p),'native tracer receipt')
    settled(path)
    verify_inputs(root,[f])
    need(n=={1:1000,2:1000,4:280}[f] and sha(path)==info['db_sha256'],'coverage or mutation')
    return dict(factor=f,events=n,tick_ns=old['tick'],old_export_ng=oldout,
                spatial_export_ng=newout,ordered_beds_exact=True,noncarbon_receipts_exact=True,
                other_physical_state_exact=True,passive_tracer_stocks_and_export_exact=True,
                seconds=perf_counter()-start,scope='post-run historical overlap only')


if __name__=='__main__':
    print(json.dumps(audit(Path(os.environ['M1_ROOT']).resolve(),Path(sys.argv[1]),int(sys.argv[2]))))
