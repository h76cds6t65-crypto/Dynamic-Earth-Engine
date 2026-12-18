"""Measure the I65 native one-second window on three independently evolved histories.

Use only settled DBs. The I71 budget is a read-only counterfactual. This
does not change the prescribed-head histories or establish M1 admission.
"""
from contextlib import closing
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import runpy

from parallel_replay import model_args, ro
from resume import clean, environment, model_for, need, sha

FROZEN_COARSE = 'fe648ac7cbc6803806873e26fb2447002c50d19bda3860e4261aaf70a905e62e'
I60 = '20014e9d8c8d2e2c3706b81a8f634f989402cc22b249c96eb0080427c8dc46c2'
I71 = '5a30e7aa0a64c134f260e337f35251e86a1c46e69a70f6f4c0bf6662e4d725cb'
TARGET = 10**9
NG = 10**12


def protocol(events):
    need([b['kind'] for b in events] == ['genesis', 'sea_level', 'sea_level']
         and all(type(b['tick']) is int and b['tick'] == 0 for b in events)
         and [b['request']['level_mm'] for b in events[1:]] == [5000, 0],
         'native I60 start')
    return 'native-sea-5000-0'


def inventory(model, state):
    from layered import mass
    x, layers = model.validate(state)
    return (sum(v[0]+p for v, (_, _, p) in zip(x, layers, strict=True)),
            sum(v[3]+mass(a+b) for v, (a, b, _) in zip(x, layers, strict=True)),
            sum(map(sum, state['carbon'].values())))


def measure(root, f, db, record):
    environment()
    need(f in (1, 2, 4) and record['factor'] == f and clean(db)
         and sha(db) == record['db_sha256'] and db.stat().st_size == record['db_bytes']
         and (f != 1 or record['db_sha256'] == FROZEN_COARSE), 'database pin')
    a = model_args(root, f)
    m = model_for(a)  # pins the source, ancestry, support and generated module
    from src.r02_epoch_ledger import Ledger, canonical
    need(m.level == 0 and len(m.keys) == 25*f*f and set(m.area) == {F(1, f*f)},
         'native area and final level')
    with closing(ro(a.source)) as source:
        start = protocol([json.loads(v[0]) for v in source.execute(
            'SELECT body FROM epoch_events ORDER BY seq')])
    code = root/'I71/finite_reservoir.py'
    need(sha(code) == I71, 'I71 budget pin')
    ledger = runpy.run_path(str(code))
    flux, exact = ledger['flux'], ledger['exact']
    l = object.__new__(Ledger)
    l.initial, l.model = m.initial, m
    genesis = canonical(l.genesis())
    initial = inventory(m, m.initial)
    tag = simultaneous = tick = 0
    sea_in = sea_out = minimum = sediment = F(0)
    prior = old = None
    with closing(ro(db)) as src:
        for seq, h, raw in src.execute('SELECT seq,hash,body FROM epoch_events ORDER BY seq'):
            b = json.loads(raw)
            need(b['prior'] == prior and b['seq'] == seq and b['epoch'] == 0
                 and h == hashlib.sha256(raw.encode()).hexdigest(), 'event chain')
            if old is None:
                need(seq == 0 and raw == genesis, 'genesis')
            else:
                dt = b['request']['dt_ns']
                need(b['kind'] == 'advance' and type(dt) is int and 0 < dt <= 10**6,
                     'native time step')
                tick += dt
                wi, wo, ss, c = flux(m, old, b['state'], b['receipt'])
                # Pay every donor before crediting any return from the same event.
                minimum = max(minimum, sea_in - sea_out + wi)
                simultaneous += int(wi > 0 and wo > 0)
                sea_in += wi
                sea_out += wo
                sediment += ss
                tag += c
            old, prior = b['state'], h
            need(tick == old['tick'] == b['tick'], 'state clock')
    need(old is not None and tick == TARGET == record['tick_ns']
         and [seq, 0, tick, prior] == record['head'], 'terminal event')
    closing_inv = inventory(m, old)
    residuals = (closing_inv[0]-initial[0]-exact(old['rain'])-sea_in+sea_out,
                 closing_inv[1]-initial[1]+sediment, closing_inv[2]-initial[2]+tag)
    need(residuals == (0, 0, 0) and sediment*NG == F(record['export_ng'])
         and tag == record['carbon_export_ng'] and clean(db)
         and sha(db) == record['db_sha256'], 'terminal balance or DB changed')
    return dict(factor=f, cells=len(m.keys), area_m2=str(sum(m.area)),
                sea_cells=sum(m.sea), native_start_ns=0, protocol=start, tick_ns=tick,
                db_sha256=record['db_sha256'], head=record['head'], reset_audits=seq,
                initial_water_m3=str(initial[0]), initial_solid_kg=str(initial[1]),
                initial_carbon_ng=initial[2], export_ng=str(sediment*NG), carbon_export_ng=tag,
                rain_m3=str(exact(old['rain'])), water_from_ocean_m3=str(sea_in),
                water_to_ocean_m3=str(sea_out), minimum_opening_ocean_m3=str(minimum),
                steps_with_in_and_out=simultaneous, residual_water_m3=0, residual_solid_kg=0,
                residual_carbon_ng=0, inventory_scope='I71 read-only budget, prescribed head')


def compare(root, rows, replays):
    need(set(rows) == set(replays) == {1, 2, 4}, 'missing resolution')
    for f, r in rows.items():
        proof = replays[f]
        need(r['factor'] == f and r['cells'] == 25*f*f and F(r['area_m2']) == 25
             and r['tick_ns'] == TARGET and r['reset_audits'] == r['head'][0]
             and proof['receipt_audits'] == r['reset_audits']
             and proof['receipt_inventory_residual_exact'] == 0
             and 0 <= proof['max_cfl'] <= .4 and sum(proof['dt_counts'].values()) == r['reset_audits']
             and all(r[k] == proof[k] for k in
                     ('head', 'db_sha256', 'tick_ns', 'export_ng', 'carbon_export_ng')),
             'unmatched replay or support')
    code = root/'I60/export_screen.py'
    need(sha(code) == I60, 'I60 gate pin')
    inputs = {f: dict(r, export_ng=F(r['export_ng'])) for f, r in rows.items()}
    result = runpy.run_path(str(code))['screen'](inputs)
    a, b, c = (inputs[f]['export_ng'] for f in (1, 2, 4))
    result.update(coarse_middle_ng=str(abs(a-b)), middle_fine_ng=str(abs(b-c)),
                  percent=float(100*abs(b-c)/c) if c else None,
                  exports_ng=[str(x) for x in (a, b, c)],
                  scope='I65 uniform candidate, original extent and time, numerical screen only',
                  m1_admitted=False)
    return result


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    sub = parser.add_subparsers(dest='operation', required=True)
    one = sub.add_parser('measure')
    one.add_argument('factor', type=int, choices=(1, 2, 4))
    one.add_argument('db', type=Path)
    one.add_argument('record', type=Path)
    each = sub.add_parser('compare')
    each.add_argument('measurements', type=Path, nargs=3)
    each.add_argument('replays', type=Path, nargs=3)
    args = parser.parse_args()
    root = args.root.resolve()
    if args.operation == 'measure':
        report = measure(root, args.factor, args.db, json.loads(args.record.read_text()))
    else:
        def read(paths):
            return {f: json.loads(p.read_text()) for f, p in zip((1, 2, 4), paths, strict=True)}
        report = compare(root, read(args.measurements), read(args.replays))
    print(json.dumps(report, indent=2, sort_keys=True))
