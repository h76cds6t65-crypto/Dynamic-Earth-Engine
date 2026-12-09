"""Isolated comparison against original discontinuous M1e fixture, plus exact ramp."""
import json,time,statistics
from fractions import Fraction as F
from src import coastal_refinement as c, spatial as s, natural as n, shore_geometry as sh
from src.m0 import digest
from src import shore_reconstruction as sr
KG=10**12

def coupled(f,*,linear=False,distance=False,reference=False,divisor=4,steps=None):
    n.need(type(f) is int and f in (1,2,4,8) and divisor in (4,8),'experiment resolution')
    size=5*f;side=1000//f;g=c.cached_geometry(size,size,side);mass=g[-2];dt=g[-1]//divisor
    base=sr.reconstruct(n.ELEVATIONS,f,linear=linear)
    sea=s.ocean_mask(base,0,g);w=s.initial_water(dict(factor=f,elevation=base,rows=size,cols=size),g,sea)
    solid=mass*8//5;bed=dict.fromkeys(base,500*solid);e=base.copy();sus=dict.fromkeys(base,0)
    initial=sum(w.values());initial_solid=sum(bed.values());x=dict(water_ng=w,suspended_ng=sus,sea=sea,sea_in_ng=0,sea_out_ng=0,sediment_out_ng=0,elevation_mm=e)
    s.reconcile(x,5000,g);s.reconcile(x,0,g)
    post_tide=sum(x['water_ng'].values());out0=x['sea_out_ng'];solid0=x['sediment_out_ng'];rain_total=gross=0;receipt=[];t0=time.perf_counter()
    count=s.NS//dt if steps is None else steps
    n.need(type(count) is int and 0<count<=s.NS//dt,'step count')
    for i in range(count):
        land=set(w)-set(x['sea']);rain=10*dt*side**2//10**6;before={k:v+(rain if k in land else 0) for k,v in x['water_ng'].items()};rain_total+=rain*len(land)
        w,ins,outs,moves,rounding=(sr.relax(e,before,x['sea'],dt,size,size,side,reference=reference) if distance else c.relax(e,before,x['sea'],dt,size,size,side))
        bed,sus,rec=c.transport(bed,x['suspended_ng'],before,w,moves,x['sea'],side_mm=side,dt_ns=dt,faces=g[2]);gross+=sum(rec['eroded_ng'].values());e={k:z-500+bed[k]//solid for k,z in base.items()}
        x.update(water_ng=w,suspended_ng=sus,elevation_mm=e);x['sea_in_ng']+=ins;x['sea_out_ng']+=outs;x['sediment_out_ng']+=rec['sediment_out_ng'];coast=s.reconcile(x,0,g)
        n.need(sum(w.values())==initial+rain_total+x['sea_in_ng']-x['sea_out_ng'],'experiment water balance');n.need(sum(bed.values())+sum(sus.values())+x['sediment_out_ng']==initial_solid,'experiment solid balance')
        receipt.append(digest((moves,rec,coast,rounding)))
    return dict(factor=f,linear=linear,distance=distance,initial_water_ng=initial,initial_solid_ng=initial_solid,post_tide_water_ng=post_tide,sea_cells=len(x['sea']),divisor=divisor,steps=count,side_mm=side,dt_ns=dt,water_out_kg=(x['sea_out_ng']-out0)/KG,sediment_out_kg=(x['sediment_out_ng']-solid0)/KG,gross_erosion_kg=gross/KG,water_residual_ng=sum(w.values())-initial-rain_total-x['sea_in_ng']+x['sea_out_ng'],solid_residual_ng=sum(bed.values())+sum(sus.values())+x['sediment_out_ng']-initial_solid,seconds=time.perf_counter()-t0,state_hash=digest((x,bed)),receipt_hash=digest(receipt))


def main():
    from tools.experiment_coastal_refinement import abrupt
    runs=[coupled(f,linear=l,distance=d) for f in (2,4,8) for l in (False,True) for d in (False,True)]
    legacy=[abrupt(f) for f in (2,4,8)]
    keys=('state_hash','receipt_hash','water_out_kg','sediment_out_kg')
    assert all(all(a[k]==b[k] for k in keys) for a,b in zip(legacy,runs[::4]))
    comparisons=[]
    for l in (False,True):
        for d in (False,True):
            out=[r['sediment_out_kg'] for r in runs if r['linear']==l and r['distance']==d];diff=[abs(b-a) for a,b in zip(out,out[1:])];rel=[v/b for v,b in zip(diff,out[1:])];comparisons.append(dict(linear=l,distance=d,exports=out,absolute_differences=diff,relative_differences=rel,screen=rel[0]<=.1 and rel[1]<=.1 and diff[1]<diff[0]))
    pairs=[]
    for i in range(5):
        p={str(ref):coupled(2,linear=True,distance=True,reference=ref,steps=8) for ref in ([False,True] if i%2==0 else [True,False])};assert all(p['False'][k]==p['True'][k] for k in keys);pairs.append(p)
    print(json.dumps(dict(runs=runs,legacy=legacy,comparisons=comparisons,pairs=pairs,medians={k:statistics.median(p[k]['seconds'] for p in pairs) for k in ('False','True')}),indent=2))
if __name__=='__main__':main()
