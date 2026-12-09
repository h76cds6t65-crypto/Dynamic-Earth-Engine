"""Independent nonlinear diffusion reference and original-bed rounding sensitivity."""
import json,time,statistics
from src import wetdry_reference as wd, coastal_refinement as c, spatial as s, natural as n
from src.m0 import digest
KG=10**12
def abrupt_bed(f,*,nearest=False):
    divisor=4;cached=True;steps=None;max_bed_error=0;changed_cells=0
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
        bed,sus,rec=c.transport(bed,x['suspended_ng'],before,w,moves,x['sea'],side_mm=side,dt_ns=dt,faces=g[2]);gross+=sum(rec['eroded_ng'].values());e={k:z-500+(bed[k]+(solid//2 if nearest else 0))//solid for k,z in base.items()};max_bed_error=max(max_bed_error,max(abs((e[k]-z+500)*solid-bed[k]) for k,z in base.items()));changed_cells+=sum((bed[k]+solid//2)//solid!=bed[k]//solid for k in base)
        x.update(water_ng=w,suspended_ng=sus,elevation_mm=e);x['sea_in_ng']+=ins;x['sea_out_ng']+=outs;x['sediment_out_ng']+=rec['sediment_out_ng'];coast=s.reconcile(x,0,g)
        n.need(sum(w.values())==initial+rain_total+x['sea_in_ng']-x['sea_out_ng'],'experiment water balance');n.need(sum(bed.values())+sum(sus.values())+x['sediment_out_ng']==initial_solid,'experiment solid balance')
        receipt.append(digest((moves,rec,coast,rounding)))
    return dict(nearest=nearest,max_bed_error_mm=max_bed_error/solid,rounding_sensitive_cell_steps=changed_cells,factor=f,divisor=divisor,steps=count,side_mm=side,dt_ns=dt,water_out_kg=(x['sea_out_ng']-out0)/KG,sediment_out_kg=(x['sediment_out_ng']-solid0)/KG,gross_erosion_kg=gross/KG,water_residual_ng=sum(w.values())-initial-rain_total-x['sea_in_ng']+x['sea_out_ng'],solid_residual_ng=sum(bed.values())+sum(sus.values())+x['sediment_out_ng']-initial_solid,seconds=time.perf_counter()-t0,state_hash=digest((x,bed)),receipt_hash=digest(receipt))


def main():
    runs=[wd.run(n) for n in (16,32,64,128)]; half=wd.run(64,8)
    errors=[r['l1_m3'] for r in runs]; passed=all(a>b for a,b in zip(errors,errors[1:])) and runs[-1]['front_error_m']<=2*runs[-1]['dx_m']
    pairs=[]
    for i in range(5):
        p={}
        for reuse in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter();r=wd.run(64,reuse=reuse);p[str(reuse)]=dict(seconds=time.perf_counter()-t,hash=digest(r))
        assert p['False']['hash']==p['True']['hash'];pairs.append(p)
    med={k:statistics.median(p[k]['seconds'] for p in pairs) for k in ('False','True')}
    bed=[abrupt_bed(f,nearest=b) for f in (2,4,8) for b in (False,True)]
    print(json.dumps(dict(runs=runs,half_step=half,reference_gate=passed,bed=bed,pairs=pairs,medians=med),indent=2))
if __name__=='__main__':main()
