"""Reproduce old diagnostic, test dimensioned manufactured forcing, measure exact cache A/B."""
import json,math,statistics,subprocess,sys,time
from src import morphology_rate as m,spatial as s,rate_sediment as r
from src.m0 import digest
from tools.experiment_spatial import morphology as legacy
KG=10**12

def uniform(f):
    size=5*f;side=1000//f;dt=s.NS*side**2//10**6//4
    g=s.geometry(size,size+2,side);cells=g[0];sea={f'r{i}c{j}' for i in range(size) for j in (0,size+1)}
    # Q=1 kg/(m s), 25 m² of land, open clean-water supply and sink.
    q=KG*side*dt//(1000*s.NS);w=dict.fromkeys(cells,1000*g[-2]);bed=dict.fromkeys(cells,500*g[-2]*8//5);sus=dict.fromkeys(cells,0)
    moves=[]
    for i in range(size):
        for j in range(size+1):moves.append(dict(source=f'r{i}c{j}',destination=f'r{i}c{j+1}',amount_ng=q,mode='sea-in' if j==0 else 'sea-out' if j==size else 'internal'))
    b,u,receipt=r.transport(bed,sus,w,w,moves,sea,side_mm=side,dt_ns=dt,faces=g[2]);eroded=sum(receipt['eroded_ng'].values());expected=25*KG*dt//(10*s.NS)
    return dict(factor=f,dt_ns=dt,eroded_ng=eroded,expected_ng=expected,rate_kg_s=eroded/KG/(dt/s.NS),residual_ng=sum(bed.values())-sum(b.values())-sum(u.values())-receipt['sediment_out_ng'])

def settling(f):
    side=1000//f;size=5*f;g=s.geometry(size,size,side);dt=g[-1]//4;w=dict.fromkeys(g[0],100*g[-2]);bed=dict.fromkeys(w,0);sus=dict.fromkeys(w,KG//(f*f));initial=sum(sus.values())
    for _ in range(s.NS//dt):bed,sus,_=r.transport(bed,sus,w,w,[],(),side_mm=side,dt_ns=dt,faces=g[2])
    analytic=initial*math.exp(-.1);return dict(factor=f,dt_ns=dt,suspended_ng=sum(sus.values()),analytical_ng=analytic,error_kg=abs(sum(sus.values())-analytic)/KG,residual_ng=initial-sum(bed.values())-sum(sus.values()))

def morphology(f,*,cached=True,steps=None):
    x=m.genesis(f);m.change(x,0,5000);m.change(x,0,0);initial=dict(x['elevation_mm']);dt=x['config']['max_step_ns']//4;count=s.NS//dt if steps is None else steps;receipts=[];t=time.perf_counter()
    for i in range(count):receipts.append(digest(m.fixed_step(x,i*dt,(i+1)*dt,cached=cached)))
    elapsed=time.perf_counter()-t;m.verify(x,count*dt)
    return dict(factor=f,cells=len(initial),steps=count,dt_ns=dt,seconds=elapsed,water_ng=sum(x['water_ng'].values()),sediment_export_ng=x['sediment_out_ng'],mean_abs_bed_mm=sum(abs(x['elevation_mm'][k]-z) for k,z in initial.items())/len(initial),water_residual_ng=sum(x['water_ng'].values())-x['initial_ng']-x['rain_in_ng']-x['sea_in_ng']+x['sea_out_ng'],solid_residual_ng=sum(x['bed_solid_ng'].values())+sum(x['suspended_ng'].values())+x['sediment_out_ng']-x['initial_solid_ng'],state_hash=digest(x),receipt_hash=digest(receipts))

def bench(c):return morphology(4,cached=c,steps=8)

def main():
    uni=[uniform(f) for f in (1,2,4)];settle=[settling(f) for f in (1,2,4)];old=[legacy(f) for f in (1,2,4)];new=[morphology(f) for f in (1,2,4)]
    assert all(x['eroded_ng']==x['expected_ng'] and x['residual_ng']==0 for x in uni)
    assert all(x['residual_ng']==0 for x in settle) and settle[0]['error_kg']>settle[1]['error_kg']>settle[2]['error_kg']
    assert all(x['water_residual_ng']==x['solid_residual_ng']==0 for x in old+new)
    masses=[x['sediment_export_ng'] for x in new];diff=abs(masses[2]-masses[1]);passes=diff<abs(masses[1]-masses[0]) and diff/masses[2]<=.10
    pairs=[];fresh=[]
    for i in range(5):
        order=[False,True] if i%2==0 else [True,False];p={str(c):bench(c) for c in order};pairs.append(p)
        p={}
        for c in order:
            t=time.perf_counter();out=subprocess.run([sys.executable,'-m','tools.experiment_rate','one',str(int(c))],capture_output=True,text=True,check=True);p[str(c)]=dict(json.loads(out.stdout),wall_s=time.perf_counter()-t)
        fresh.append(p)
    for p in pairs+fresh:assert all(p['True'][k]==p['False'][k] for k in ('state_hash','receipt_hash'))
    medians={k:{m:statistics.median(p[k][field] for p in arr) for m,arr,field in [('same_process',pairs,'seconds'),('fresh_process_wall',fresh,'wall_s')]} for k in ('True','False')}
    print(json.dumps(dict(uniform=uni,settling=settle,legacy=old,candidate=new,diagnostic_convergence_pass=passes,finest_pair_relative_difference=diff/masses[2],same_process=pairs,fresh_process=fresh,medians=medians),indent=2))
if __name__=='__main__':
    if len(sys.argv)>1:print(json.dumps(bench(bool(int(sys.argv[2])))))
    else:main()
