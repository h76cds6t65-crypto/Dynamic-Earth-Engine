"""Isolated comparison against original discontinuous M1e fixture, plus exact ramp."""
import json,time,statistics
from fractions import Fraction as F
from src import coastal_refinement as c, spatial as s, natural as n, shore_geometry as sh
from src.m0 import digest
KG=10**12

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
        bed,sus,rec=c.transport(bed,x['suspended_ng'],before,w,moves,x['sea'],side_mm=side,dt_ns=dt,faces=g[2]);gross+=sum(rec['eroded_ng'].values());e={k:z-500+bed[k]//solid for k,z in base.items()}
        x.update(water_ng=w,suspended_ng=sus,elevation_mm=e);x['sea_in_ng']+=ins;x['sea_out_ng']+=outs;x['sediment_out_ng']+=rec['sediment_out_ng'];coast=s.reconcile(x,0,g)
        n.need(sum(w.values())==initial+rain_total+x['sea_in_ng']-x['sea_out_ng'],'experiment water balance');n.need(sum(bed.values())+sum(sus.values())+x['sediment_out_ng']==initial_solid,'experiment solid balance')
        receipt.append(digest((moves,rec,coast,rounding)))
    return dict(factor=f,divisor=divisor,steps=count,side_mm=side,dt_ns=dt,water_out_kg=(x['sea_out_ng']-out0)/KG,sediment_out_kg=(x['sediment_out_ng']-solid0)/KG,gross_erosion_kg=gross/KG,water_residual_ng=sum(w.values())-initial-rain_total-x['sea_in_ng']+x['sea_out_ng'],solid_residual_ng=sum(bed.values())+sum(sus.values())+x['sediment_out_ng']-initial_solid,seconds=time.perf_counter()-t0,state_hash=digest((x,bed)),receipt_hash=digest(receipt))

def ramp_experiment():
    levels=[0,F(3,4),F(9,4),F(5,4),4,0];runs=[]
    for f in (1,2,4,8):
        rows=sh.tide(levels,cells=4*f);dx=F(1,f)
        for row in rows:
            h=row['level'];a,v=sh.analytical(h);assert (a,v)==(row['wet_area'],row['volume'])
            approx=sum(dx*max(F(0),h-(i+F(1,2))*dx) for i in range(4*f));row['centre_volume_error']=abs(approx-v)
        h=F(7,13);v=sh.analytical(h)[1];approx=sum(dx*max(F(0),h-(i+F(1,2))*dx) for i in range(4*f));runs.append(dict(factor=f,tide=rows,probe_centre_volume_error=abs(approx-v)))
    return runs

def main():
    from tools.experiment_coastal import abrupt as legacy
    old=[legacy(f,True) for f in (1,2,4)];new=[abrupt(f) for f in (1,2,4,8)];keys=('water_out_kg','sediment_out_kg','gross_erosion_kg','water_residual_ng','solid_residual_ng');assert all(all(a[k]==b[k] for k in keys) for a,b in zip(old,new))
    half=abrupt(8,divisor=8);out=[a['sediment_out_kg'] for a in new];diff=[abs(b-a) for a,b in zip(out,out[1:])];rel=[d/b for d,b in zip(diff,out[1:])];pairs=[]
    for i in range(5):
        p={str(cached):abrupt(8,cached=cached,steps=8) for cached in ([False,True] if i%2==0 else [True,False])};assert all(p['False'][k]==p['True'][k] for k in ('state_hash','receipt_hash'));pairs.append(p)
    med={k:statistics.median(p[k]['seconds'] for p in pairs) for k in ('False','True')}
    print(json.dumps(dict(old=old,refinement=new,absolute_differences_kg=diff,relative_differences=rel,original_2_to_4_pass=rel[1]<=.1 and diff[1]<diff[0],exploratory_4_to_8_pass=rel[2]<=.1 and diff[2]<diff[1],half_step=half,half_step_relative_difference=abs(half['sediment_out_kg']-out[-1])/half['sediment_out_kg'],ramp=ramp_experiment(),pairs=pairs,medians=med),default=str,indent=2))
if __name__=='__main__':main()
