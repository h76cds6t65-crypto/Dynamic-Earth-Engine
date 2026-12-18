"""Offline one-way I46 carbon transport on settled I65 payment receipts.

Re-run the same integer transport law with two opening concentration fields.
The native one must reproduce all recorded carbon transfers, reservoirs and
exports. A changed field is a passive-tracer experiment, never a replacement
state, replay of changed hydrodynamics or an admissible database checkpoint.
"""
import hashlib
import json
from contextlib import closing
from fractions import Fraction as F
from pathlib import Path
from time import perf_counter

from parallel_replay import ro
from resume import clean, environment, need, sha
from spatial_carbon import fresh

NG = 10**12


def transport(keys, mass, native, fixed, receipt):
    from src.r02_epoch_physics import fraction
    from src.r02_integer_solid_epoch import stage
    moves = []
    for name,i,j,c,d,_,amount in receipt['solid']:
        paid = fraction(amount)*NG
        need(paid >= 0 and paid.denominator == 1, 'settled integer ng')
        if paid:
            moves.append((name,(keys[i],c),(keys[j],d),paid))
    dry = [(name,tuple(a),tuple(b),fraction(v)) for name,a,b,v in receipt['dry']]
    payments = []
    for rows in (moves, dry):
        if not rows:
            continue
        end, native, paid = stage(mass,native,rows)
        other, fixed, _ = stage(mass,fixed,rows)
        need(end == other, 'tracer changed mass')
        mass = end
        payments.extend(paid)
    need(payments == receipt['carbon_payments'], 'native transfer mismatch')
    a = b = 0
    for k,vals,tag in receipt['reset']:
        need(native[k][1] == tag and mass[k][1] == fraction(vals[2])*NG, 'native sea carrier')
        a += tag
        b += fixed[k][1]
        mass[k] = (mass[k][0],F(0))
        native[k][1] = fixed[k][1] = 0
    return mass,native,fixed,a,b


def run(root, f, db, record):
    from copy import deepcopy
    environment()
    need(clean(db) and sha(db) == record['db_sha256'] and record['factor'] == f, 'settled factor')
    m, c, initial_head = fresh(root, f)
    from src.r02_epoch_ledger import Ledger, canonical, pin
    from layered import mass as bed_mass
    from src.r02_integer_solid_remap import check
    def carriers(s):
        x, ls = m.validate(s)
        return {k:(bed_mass(a+b)*NG,row[3]*NG) for k,row,(a,b,_) in zip(m.keys,x,ls,strict=True)}
    mass = carriers(m.initial)
    native, fixed = (deepcopy(a.initial['carbon']) for a in (m,c))
    original = aligned = 0
    tick = 0
    prior = None
    count = 0
    ledger = object.__new__(Ledger)
    ledger.initial, ledger.model = m.initial, m
    start = perf_counter()
    with closing(ro(db)) as src:
        for n,h,raw in src.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq'):
            b = json.loads(raw)
            need(n == count == b['seq'] and b['prior'] == prior and b['epoch'] == 0
                 and hashlib.sha256(raw.encode()).hexdigest() == h, 'payment history')
            prior = h
            count += 1
            if n == 0:
                need(raw == canonical(ledger.genesis()), 'foreign initial state')
                continue
            need(b['kind'] == 'advance' and b['request']['dt_ns'] > 0, 'advance history')
            tick += b['request']['dt_ns']
            mass,native,fixed,d1,d2 = transport(m.keys,mass,native,fixed,b['receipt'])
            original += d1
            aligned += d2
            s = b['state']
            check(native,mass)
            check(fixed,mass)
            need(s['carbon'] == native and s['carbon_out'] == original and tick == b['tick']
                 and sum(map(sum,native.values())) + original == m.carbon0
                 and sum(map(sum,fixed.values())) + aligned == c.carbon0,
                 'carbon inventory or original state mismatch')
    need(count > 1 and tick == 10**9 and record['head'] == [count-1,0,tick,prior]
         and original == record['carbon_export_ng'] and mass == carriers(s)
         and clean(db) and sha(db) == record['db_sha256'], 'terminal tracer audit')
    return dict(factor=f, seconds=perf_counter()-start, receipt_audits=count-1, tick_ns=tick,
                source_sha256=record['db_sha256'], native_initial_ng=m.carbon0,
                spatial_initial_ng=c.carbon0, native_export_ng=original, spatial_export_ng=aligned,
                spatial_source_head=initial_head, final_spatial_tags_pin=pin(fixed),
                carbon_residual_ng=0, scope='offline passive tracer, same-resolution I65 receipts only')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('factor', type=int, choices=(1,2,4))
    parser.add_argument('db', type=Path)
    parser.add_argument('record', type=Path)
    a = parser.parse_args()
    print(json.dumps(run(a.root.resolve(),a.factor,a.db,json.loads(a.record.read_text())),
                     sort_keys=True, indent=2))
