"""Initial momentum-rate control using an integer polygon calculation."""
from fractions import Fraction as F
from math import fsum, hypot, dist
import gc
import statistics
import sys
import time
import tracemalloc
from src.m0 import canonical, digest
from src.mixed_mesh_candidate import cells
from src.mixed_hydrostatic_candidate import geometry, rates, advance
from tools.experiment_m0r184_slope import mask, core, H, G
from tools.experiment_m0r128_mixed_terrain import ledger

D = 1200000   # coordinates in sixths of 1/2000 m, slopes in hundredths
DEPTH = D//5


def stencil(n, kind, slope):
    p = cells(n,n,4000//n,mask(n,kind))
    z, edges, owner = {}, {}, {}
    def level(x, y):
        return x*slope[0]+y*slope[1]
    for key, (_, poly) in p.items():
        numerator = 6*sum(level(x,y) for x,y in poly)
        assert numerator % len(poly) == 0
        z[key] = numerator // len(poly)
        edges[key] = tuple(zip(poly, poly[1:]+poly[:1]))
        for a,b in edges[key]:
            owner[a,b] = key
    data = []
    for key, (_, poly) in p.items():
        if not core(poly):
            continue
        area2 = sum(x*v-y*u for (x,y),(u,v) in edges[key])
        row = []
        for (x,y),(u,v) in edges[key]:
            neighbor = owner[(u,v),(x,y)]  # raises if a core edge is a wall
            jump = z[neighbor]-z[key]
            midpoint = 3*level(x+u,y+v)-z[key]
            assert abs(jump) < DEPTH
            row.append((v-y,x-u,jump,midpoint))
        data.append((key,area2,tuple(row)))
    return data


def predict(data, *, integer=True, reuse=False):
    result, cache = [], {}
    for key,a,edges in data:
        if reuse and (a,edges) in cache:
            result.append((key,cache[a,edges]))
            continue
        values = []
        for axis in (0,1):
            if integer:
                full = sum(e[axis]*e[2]*(2*DEPTH-abs(e[2])) for e in edges)
                linear = sum(e[axis]*e[2]*2*DEPTH for e in edges)
                mid = sum(e[axis]*e[3]*4*DEPTH for e in edges)
                values.append(tuple(F(-981*1000*x, 100*a*D*D) for x in (full,linear,mid)))
            else:
                area, h, g = F(a,8000000), F(1,5), F(981,100)
                full = linear = mid = F(0)
                for e in edges:
                    normal, d, m = F(e[axis],2000), F(e[2],D), F(e[3],D)
                    full -= g*normal*d*(2*h-abs(d))/(4*area)
                    linear -= g*h*normal*d/(2*area)
                    mid -= g*h*normal*m/area
                values.append((full,linear,mid))
        value = tuple(zip(*values))
        if reuse:
            cache[a,edges] = value
        result.append((key,value))
    return result


def probe(n, kind, slope):
    data = stencil(n,kind,slope)
    predicted = predict(data, integer=False)
    assert predicted == predict(data) == predict(data,reuse=True)
    p = cells(n,n,4000//n,mask(n,kind))
    mesh = geometry(n,n,4000//n,mask(n,kind))
    z = tuple(fsum(slope[0]/100*x+slope[1]/100*y for x,y in p[k][1])/
              (2000*len(p[k][1])) for k in mesh.keys)
    u = ((H,0.,0.),)*len(p)
    exact = tuple(F(-981*s,50000) for s in slope)
    index = {k:i for i,k in enumerate(mesh.keys)}
    assert fsum(mesh.areas[index[k]] for k,_ in predicted) == 4.
    rate, faces = rates(mesh,u,z,G)
    steps = []
    for dt in (1/1024,1/2048):
        end,tr,wall,bed = advance(mesh,u,dt,rate,faces)
        balances = ledger(mesh,u,end,[(0.,dt,dt*rate,u,end,tr,wall,bed)])
        assert balances['min_h'] > 0
        rows = []
        for k,(full,linear,mid) in predicted:
            i = index[k]
            observed = tuple(x/dt for x in end[i][1:])
            err = dist(observed, full)
            assert mid == exact and err <= 2e-12
            rows.append((k,mesh.areas[i],observed,tuple(map(float,full)),
                         tuple(map(float,linear)),err))
        def rel(j):
            return fsum(r[1]*dist(r[j],exact) for r in rows)/(4*hypot(*exact))
        steps.append(dict(dt=dt,ledger=balances,native_relative=rel(2),linear_relative=rel(4),
                          max_prediction_error=max(r[-1] for r in rows),rows=rows))
    assert steps[0]['rows'] == steps[1]['rows']
    return dict(n=n,kind=kind,slope_hundredths=slope,exact=list(map(float,exact)),steps=steps)


def science():
    out = [probe(n,k,s) for s in ((4,0),(4,3)) for k in ('square','full','mixed') for n in (8,16,32)]
    sequences = []
    for i in range(0,len(out),3):
        seq = out[i:i+3]
        sequences.append(dict(kind=seq[0]['kind'],slope=seq[0]['slope_hundredths'],
                              native=[s['steps'][0]['native_relative'] for s in seq],
                              linear=[s['steps'][0]['linear_relative'] for s in seq]))
    steps = [r for c in out for r in c['steps']]
    return dict(cases=len(out),steps=len(steps),core_checks=sum(len(r['rows']) for r in steps),
                max_prediction_error=max(r['max_prediction_error'] for r in steps),
                max_residual=max(abs(x) for r in steps for x in r['ledger']['residual']),
                max_cfl=max(r['ledger']['max_cfl'] for r in steps),
                min_h=min(r['ledger']['min_h'] for r in steps),sequences=sequences,outputs=out)


def cost(reuse=True):
    data = stencil(16,'mixed',(4,3))
    ref = predict(data,integer=False)
    assert predict(data) == ref
    pairs, peak = [], {}
    for i in range(5):
        p = {}
        for mode in ((False,True) if i%2 == 0 else (True,False)):
            t = time.perf_counter_ns()
            out = predict(data,integer=mode,reuse=mode and reuse)
            p[str(mode)] = time.perf_counter_ns()-t
            assert out == ref
        pairs.append(p)
    for mode in (False,True):
        gc.collect()
        tracemalloc.start()
        out = predict(data,integer=mode,reuse=mode and reuse)
        peak[str(mode)] = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        assert out == ref
    r = [p['True']/p['False'] for p in pairs]
    med, wins = statistics.median(r), sum(x<1 for x in r)
    return dict(median_ratio=med, faster_pairs=wins, pairs_ns=pairs, peak_bytes=peak,
                cells=len(data),adopted=med<=.95 and wins>=4 and peak['True']<=1.05*peak['False'])


if __name__ == '__main__':
    print(canonical(cost('uncached' not in sys.argv) if 'cost' in sys.argv else science()))
