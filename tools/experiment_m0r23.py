"""M1 historical replay and independent abrupt head diffusion reference."""
import json, math, platform, statistics, time
from pathlib import Path
from src import coastal_refinement as c, natural as n
from src.abrupt_boundary_reference import Reference
from tools.experiment_coastal_refinement import abrupt
from src.m0 import digest


def baseline(factors=(1,2,4,8)):
    prior=json.loads(Path('evidence/M1e-alpha5-experiment-run01.json').read_text())['refinement']
    old={r['factor']:r for r in prior}; rows=[]
    for f in factors:
        row=abrupt(f)
        a={k:v for k,v in row.items() if k!='seconds'}
        b={k:v for k,v in old[f].items() if k!='seconds'}
        if a!=b: raise AssertionError((f,a,b))
        rows.append(dict(row,archived_exact=True))
    return rows


def strip(f, divisor=4):
    if type(f) is not int or f not in (1,2,4,8) or type(divisor) is not int or divisor not in (4,8,16):
        raise ValueError('unsupported resolution')
    cells=5*f; side=1000//f; dx=side/1000; g=c.cached_geometry(1,cells+1,side); mass=g[-2];dt=g[-1]//divisor
    e=dict.fromkeys(g[0],0);sea={'r0c0'};w={k:mass*(1000 if k in sea else 2000) for k in e};initial=sum(w.values());ins=outs=0
    if n.NS%dt: raise AssertionError('nonintegral duration')
    for _ in range(n.NS//dt):
        w,a,b,_,_=c.relax(e,w,sea,dt,1,cells+1,side)
        ins+=a;outs+=b
        if ins or sum(w.values())!=initial+ins-outs or min(w.values())<0: raise AssertionError('water ledger')
    ref=Reference(1);exact=ref.averages(cells);computed=tuple(w[f'r0c{i+1}']/mass for i in range(cells));export=outs/10**12/dx;target=ref.export_kg_per_m()
    return dict(factor=f,divisor=divisor,steps=n.NS//dt,dt_ns=dt,rmse_mm=math.sqrt(sum((a-b)**2 for a,b in zip(computed,exact))/cells),export_kg_per_m=export,analytic_kg_per_m=target,export_abs_error=abs(export-target),export_relative=abs(export-target)/target,water_residual_ng=sum(w.values())-initial-ins+outs,computed_mm=computed,analytic_mm=exact,state_hash=digest(w))


def main():
    base=baseline(); vals=[r['sediment_out_kg'] for r in base];diff=[abs(a-b) for a,b in zip(vals,vals[1:])];rel=[d/b for d,b in zip(diff,vals[1:])]
    runs=[strip(f) for f in (1,2,4,8)];time_probe=[strip(4,d) for d in (8,16)]
    ref=Reference(1);fine=Reference(1,256);series_delta=max(abs(a-b) for a,b in zip(ref.averages(40),fine.averages(40)));series_export_delta=abs(ref.export_kg_per_m()-fine.export_kg_per_m())
    pairs=[]
    for i in range(5):
        pair={};results={}
        for indexed in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns();results[indexed]=ref.averages(40,indexed=indexed);pair[str(indexed)]=(time.perf_counter_ns()-t)/1e6
        assert results[False]==results[True];pairs.append(pair)
    print(json.dumps(dict(platform=platform.platform(),python=platform.python_version(),baseline=base,absolute_differences_kg=diff,relative_differences=rel,original_gate_pass=rel[1]<=.1 and diff[1]<diff[0],strip=runs,time_probe=time_probe,series_delta_mm=series_delta,series_export_delta_kg_per_m=series_export_delta,reference_screen=series_delta<=1e-9 and series_export_delta<=1e-9 and all(a['rmse_mm']>b['rmse_mm'] and a['export_abs_error']>b['export_abs_error'] for a,b in zip(runs,runs[1:])) and runs[-1]['export_relative']<=.1,benchmark=dict(pairs=pairs,medians_ms={k:statistics.median(p[k] for p in pairs) for k in ('False','True')})),indent=2))
if __name__=='__main__':main()
