"""Independent SI conversion and analytic mixing of two finite layers."""
from fractions import Fraction as F
import gc
import random
import statistics
import sys
import time
import tracemalloc
from src.m0 import canonical, digest
from src.ocean_basis_candidate import specific, PASSIVE
from src.ocean_dissolved_candidate import step, FIELDS as TRACE
from src.ocean_layers_candidate import step as carrier, FIELDS as BULK
from src.estuary_interface_candidate import BASIS, FIELDS

OCEAN = ('upper', 'lower')
UNITS = {'water_ng': 'kg_water_per_kg', 'salt_ng': 'kg_bulk_salt_per_kg',
         'heat_nj': 'J_ideal_per_kg', 'dic_pmol_c': 'mol_DIC_C_per_kg',
         'alkalinity_peq': 'eq_alkalinity_per_kg', 'o2_pmol': 'mol_O2_per_kg',
         'nitrate_pmol': 'mol_NO3_per_kg', 'phosphate_pmol': 'mol_PO4_per_kg'}


def fixtures():
    gen = random.Random(192)
    explicit = [(1000,1000,0,0,0,0), (900,1000,100,100,500,100),
                (1000,1000,700,0,1000,-100), (50,90,20,2,1,0)]
    for i in range(68):
        if i < 4:
            a, b, river, pulse, swap, heat = explicit[i]
        else:
            a, b, river = (gen.randint(50, 10**6) for _ in range(3))
            pulse = gen.randrange(river+1)
            swap = gen.randrange(min(a+pulse, b)+1)
            heat = gen.randint(-99, 99)
        initial = {}
        for j, (name, m) in enumerate(zip(('upper','lower','river'), (a,b,river))):
            salt = (1 if i == 3 else gen.randrange(m//4+1)) if j < 2 else 0
            trace = {k:gen.randrange(m+1) for k in TRACE}
            initial[name] = dict(water_ng=m-salt, salt_ng=salt, heat_nj=2*m, **trace)
        yield initial, 1000, pulse, swap, heat


def mass(row):
    return row['water_ng']+row['salt_ng']


def check_view(rows, view):
    for name, row in rows.items():
        den = F(mass(row), 10**12)
        ratios = view['layers'][name]
        if not den:
            assert ratios is None
            continue
        assert set(ratios) == set(UNITS.values())
        for k, u in UNITS.items():
            si = F(row[k], 10**9 if k == 'heat_nj' else 10**12)
            assert F(*ratios[u])*den == si


def native(rows, air, i, pulse, swap, heat):
    bulk = {n:{k:r[k] for k in BULK} for n,r in rows.items()}
    traces = {n:{k:r[k] for k in TRACE} for n,r in rows.items()}
    args = bulk, air, swap, pulse, heat
    r = step(*args, traces, i, i+1)
    assert r['carrier'] == carrier(*args, i, i+1, integer=False)
    assert all(x['residual'] == 0 for x in r['carrier']['ledgers'].values())
    assert not any(r['residual'].values())
    updated = {n:dict(r['carrier']['stocks'][n], **r['after'][n]) for n in rows}
    next_air = r['carrier']['air_nj']
    assert next_air == air-heat
    for k in FIELDS:
        assert sum(updated[n][k]-rows[n][k] for n in rows) == (heat if k == 'heat_nj' else 0)
        if not i:
            q = F(pulse, mass(rows['river'])) if pulse else 0
            exact = rows['river'][k]*q
            moved = rows['river'][k]-updated['river'][k]
            assert 0 <= exact-moved < 1 and updated['lower'][k] == rows['lower'][k]
            assert updated['upper'][k]-rows['upper'][k] == moved+(heat if k=='heat_nj' else 0)
        else:
            u, l = (rows[n] for n in OCEAN)
            assert updated['river'] == rows['river']
            def moved(row):
                if k == 'water_ng':
                    return swap-int(F(swap*row['salt_ng'], mass(row)))
                return int(F(swap*row[k], mass(row)))
            assert updated['upper'][k] == u[k]-moved(u)+moved(l)
    return updated, next_air, digest(r)


def science():
    out, maxima = [], dict.fromkeys(FIELDS, F(0))
    negative = dry = stationary = 0
    for inputs in fixtures():
        rows, air, pulse, swap, heat = inputs
        frames = []
        for k in range(13):
            prev = rows
            rows, air, pin = native(rows, air, k, 0 if k else pulse, swap if k else 0, 0 if k else heat)
            view = specific(rows, BASIS, PASSIVE)
            check_view(rows, view)
            assert view == specific(rows, BASIS, PASSIVE, reduced=True)
            if not k:
                init = rows
                a, b = (mass(rows[n]) for n in OCEAN)
                factor = 1-F(swap,a)-F(swap,b)
                negative += factor < 0
                dry += mass(rows['river']) == 0
            assert (a,b) == tuple(mass(rows[n]) for n in OCEAN)
            assert -1 <= factor <= 1
            errors = {}
            for f in FIELDS:
                u, l = (init[n][f] for n in OCEAN)
                mean = F(u+l,a+b)
                delta = (F(u,a)-F(l,b))*factor**k
                target = (a*(mean+F(b,a+b)*delta), b*(mean-F(a,a+b)*delta))
                err = [rows[n][f]-ref for n,ref in zip(OCEAN,target)]
                assert err[0]+err[1] == 0 and max(map(abs, err)) <= k
                maxima[f] = max(maxima[f], abs(err[0]))
                errors[f] = str(err[0])
            stationary += int(k > 0 and swap > 0 and prev['upper']['salt_ng'] == rows['upper']['salt_ng']
                              and rows['upper']['salt_ng']*b != rows['lower']['salt_ng']*a)
            frames.append(dict(rows=rows, air_nj=air, native_pin=pin, upper_errors=errors, si=view))
        out.append(dict(initial=inputs, factor=str(factor), frames=frames))
    return dict(cases=len(out), native_steps=13*len(out), negative_factors=negative,
                dry_rivers=dry, unequal_salt_stationary_steps=stationary,
                max_abs_native_errors={k:str(v) for k,v in maxima.items()},
                zero_total_residuals=list(FIELDS), outputs=out)


def cost():
    data = [frame['rows'] for case in science()['outputs'] for frame in case['frames']]
    def run(mode):
        return [specific(r, BASIS, PASSIVE, reduced=mode) for r in data]
    ref = run(False)
    assert canonical(run(True)) == canonical(ref)
    pairs, peak = [], {}
    for i in range(5):
        p = {}
        for mode in ((False,True) if i%2 == 0 else (True,False)):
            gc.collect()
            start = time.perf_counter_ns()
            for _ in range(3):
                run(mode)
            p[str(mode)] = time.perf_counter_ns()-start
        pairs.append(p)
    for mode in (False,True):
        gc.collect()
        tracemalloc.start()
        v = run(mode)
        peak[str(mode)] = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        assert v == ref
    ratios = [p['True']/p['False'] for p in pairs]
    med, wins = statistics.median(ratios), sum(r < 1 for r in ratios)
    return dict(median_ratio=med, faster_pairs=wins, pairs_ns=pairs, calls_per_side=3,
                frames_per_call=len(data), peak_bytes=peak, output_sha256=digest(ref),
                adopted=med <= .95 and wins >= 4 and peak['True'] <= 1.05*peak['False'])


if __name__ == '__main__':
    print(canonical(cost() if 'cost' in sys.argv else science()))
