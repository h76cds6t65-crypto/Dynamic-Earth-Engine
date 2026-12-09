"""Isolated comparison against original discontinuous M1e fixture, plus exact ramp."""
import json,time,statistics
from fractions import Fraction as F
from src import coastal_refinement as c, spatial as s, natural as n, shore_geometry as sh
from src.m0 import digest
KG=10**12

from src import coupled_split_candidate as candidate

def abrupt(f,*,divisor=4,cached=True,steps=None):
    n.need(type(f) is int and f in (1,2,4,8) and divisor in (4,8),'experiment resolution')
    size=5*f;side=1000//f;g=c.cached_geometry(size,size,side);mass=g[-2];dt=g[-1]//divisor
    base={f'r{i}c{j}':n.ELEVATIONS[i//f][j//f] for i in range(size) for j in range(size)}
    sea=s.ocean_mask(base,0,g);w=s.initial_water(dict(factor=f,elevation=base,rows=size,cols=size),g,sea)
    solid=mass*8//5;bed=dict.fromkeys(base,500*solid);e=base.copy();sus=dict.fromkeys(base,0)
    initial=sum(w.values());initial_solid=sum(bed.values());x=dict(water_ng=w,suspended_ng=sus,sea=sea,sea_in_ng=0,sea_out_ng=0,sediment_out_ng=0,elevation_mm=e)
    s.reconcile(x,5000,g);s.reconcile(x,0,g)
    out0=x['sea_out_ng'];solid0=x['sediment_out_ng'];rain_total=gross=0;receipt=[];t0=time.perf_counter()
    count=s.NS//dt if steps is None else steps
    n.need(type(count) is int and 0<count<=s.NS//dt,'step count')
    for i in range(count):
        land=set(w)-set(x['sea']);rain=10*dt*side**2//10**6;before={k:v+(rain if k in land else 0) for k,v in x['water_ng'].items()};rain_total+=rain*len(land)
        w,ins,outs,moves,rounding=c.relax(e,before,x['sea'],dt,size,size,side,cached=cached)
        bed,sus,rec=candidate.transport(bed,x['suspended_ng'],before,w,moves,x['sea'],side_mm=side,dt_ns=dt,faces=g[2],cached=cached);gross+=sum(rec['eroded_ng'].values());e={k:z-500+bed[k]//solid for k,z in base.items()}
        x.update(water_ng=w,suspended_ng=sus,elevation_mm=e);x['sea_in_ng']+=ins;x['sea_out_ng']+=outs;x['sediment_out_ng']+=rec['sediment_out_ng'];coast=s.reconcile(x,0,g)
        n.need(sum(w.values())==initial+rain_total+x['sea_in_ng']-x['sea_out_ng'],'experiment water balance');n.need(sum(bed.values())+sum(sus.values())+x['sediment_out_ng']==initial_solid,'experiment solid balance')
        receipt.append(digest((moves,rec,coast,rounding)))
    return dict(factor=f,divisor=divisor,steps=count,side_mm=side,dt_ns=dt,water_out_kg=(x['sea_out_ng']-out0)/KG,sediment_out_kg=(x['sediment_out_ng']-solid0)/KG,gross_erosion_kg=gross/KG,water_residual_ng=sum(w.values())-initial-rain_total-x['sea_in_ng']+x['sea_out_ng'],solid_residual_ng=sum(bed.values())+sum(sus.values())+x['sediment_out_ng']-initial_solid,seconds=time.perf_counter()-t0,state_hash=digest((x,bed)),receipt_hash=digest(receipt))


def main():
    from tools.experiment_m0r23 import baseline
    base=baseline((1,2,4)); rows=[abrupt(f) for f in (1,2,4,8)]; half=abrupt(4,divisor=8)
    out=[r['sediment_out_kg'] for r in rows]; diffs=[abs(a-b) for a,b in zip(out,out[1:])]; rel=[d/b for d,b in zip(diffs,out[1:])]
    pairs=[]
    for i in range(5):
        p={str(cache):abrupt(4,cached=cache,steps=8) for cache in ([False,True] if i%2==0 else [True,False])}
        assert all(p['False'][k]==p['True'][k] for k in ('state_hash','receipt_hash')); pairs.append(p)
    print(json.dumps(dict(baseline=base,candidate=rows,half_step=half,absolute_differences_kg=diffs,relative_differences=rel,original_screen=rel[1]<=.1 and diffs[1]<diffs[0],fine_screen=rel[2]<=.1 and diffs[2]<diffs[1],pairs=pairs,medians_s={k:statistics.median(p[k]['seconds'] for p in pairs) for k in ('False','True')}),indent=2))
if __name__=='__main__':main()
