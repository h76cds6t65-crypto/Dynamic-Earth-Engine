"""Preregistered smooth analytic reference and morphodynamic diagnostic."""
import json,math,time,statistics,subprocess,sys
from src import spatial as s
from src.m0 import digest

def analytical(factor,*,cached=True):
    size=5*factor;side=1000//factor;cells,_,_,_,mass,cap=s.geometry(size,size,side);dt=cap//4
    def depth(c,t):
        dx=5/size;k=math.pi/5
        return 1000+100*math.cos(k*(c+.5)*dx)*math.sin(k*dx/2)/(k*dx/2)*math.exp(-k*k*t/8)
    e=dict.fromkeys(cells,0);w={f'r{r}c{c}':round(depth(c,0)*mass) for r in range(size) for c in range(size)};initial=sum(w.values());hashes=[];start=time.perf_counter()
    for _ in range(2*s.NS//dt):
        w,ins,outs,moves,rounded=s.relax(e,w,(),dt,size,size,side,cached=cached);assert ins==outs==0;hashes.append(digest(moves))
    elapsed=time.perf_counter()-start
    residual=sum(w.values())-initial
    err=math.sqrt(sum((w[f'r{r}c{c}']/mass-depth(c,2))**2 for r in range(size) for c in range(size))/len(cells))
    return dict(factor=factor,cells=len(cells),side_mm=side,dt_ns=dt,steps=2*s.NS//dt,error_mm=err,water_residual_ng=residual,state_hash=digest(w),receipt_hash=digest(hashes),seconds=elapsed)

def morphology(factor):
    x=s.genesis(factor);s.change(x,0,5000);s.change(x,0,0);initial=dict(x['elevation_mm']);dt=x['config']['max_step_ns']//4;t=time.perf_counter()
    for i in range(s.NS//dt):s.fixed_step(x,i*dt,(i+1)*dt)
    s.verify(x,s.NS);return dict(factor=factor,cells=len(initial),steps=s.NS//dt,dt_ns=dt,seconds=time.perf_counter()-t,water_ng=sum(x['water_ng'].values()),sediment_export_ng=x['sediment_out_ng'],mean_abs_bed_mm=sum(abs(x['elevation_mm'][k]-z) for k,z in initial.items())/len(initial),water_residual_ng=sum(x['water_ng'].values())-x['initial_ng']-x['rain_in_ng']-x['sea_in_ng']+x['sea_out_ng'],solid_residual_ng=sum(x['bed_solid_ng'].values())+sum(x['suspended_ng'].values())+x['sediment_out_ng']-x['initial_solid_ng'],state_hash=digest(x))

def main():
    analytic=[analytical(f) for f in (1,2,4)];assert all(a['water_residual_ng']==0 for a in analytic);assert analytic[0]['error_mm']>analytic[1]['error_mm']>analytic[2]['error_mm']
    morph=[morphology(f) for f in (1,2,4)];pairs=[];fresh=[]
    for i in range(5):
        p={str(c):analytical(4,cached=c) for c in ([False,True] if i%2==0 else [True,False])};assert p['False']['state_hash']==p['True']['state_hash'] and p['False']['receipt_hash']==p['True']['receipt_hash'];pairs.append(p)
        p={}
        for c in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter();r=subprocess.run([sys.executable,'-m','tools.experiment_spatial','one',str(int(c))],capture_output=True,text=True,check=True);p[str(c)]=dict(json.loads(r.stdout),wall_s=time.perf_counter()-t)
        assert p['False']['state_hash']==p['True']['state_hash'] and p['False']['receipt_hash']==p['True']['receipt_hash'];fresh.append(p)
    summary={k:{m:statistics.median(p[k][field] for p in arr) for m,arr,field in [('same_process',pairs,'seconds'),('fresh_process_wall',fresh,'wall_s')]} for k in ('True','False')}
    print(json.dumps(dict(analytic=analytic,morphology=morph,same_process=pairs,fresh_process=fresh,medians=summary,spatial_orders=[math.log(analytic[i]['error_mm']/analytic[i+1]['error_mm'],2) for i in (0,1)]),indent=2))
if __name__=='__main__':
    if len(sys.argv)>1:print(json.dumps(analytical(4,cached=bool(int(sys.argv[2])))))
    else:main()
