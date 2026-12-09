"""Analytic manufactured references; original morphology retained as diagnostic only."""
import json,math,time,statistics,subprocess,sys
from copy import deepcopy
from src import coastal_reference as c, spatial as s, morphology_rate as m, rate_sediment as r
from src.m0 import digest
KG=10**12

def strip(f):
    size=5*f;cols=size+2;side=1000//f;g=s.cached_geometry(size,cols,side)
    sea=frozenset(f'r{i}c{j}' for i in range(size) for j in (0,cols-1))
    return size,cols,side,g,sea

def sine(f,*,candidate=True,cached=True,duration=4,divisor=4):
    size,cols,side,g,sea=strip(f);dx=side/1000;dt=g[-1]//divisor;mass=g[-2];e=dict.fromkeys(g[0],0);k=math.pi/5
    def avg(j):return (math.cos(k*(j-1)*dx)-math.cos(k*j*dx))/(k*dx)
    initial={f'r{i}c{j}':round(mass*(1000 if j in (0,cols-1) else 1000+200*avg(j))) for i in range(size) for j in range(cols)}
    w=initial.copy();ins=outs=0;hashes=[];solver=c.relax if candidate else s.relax;t=time.perf_counter()
    for _ in range(duration*s.NS//dt):
        w,a,b,moves,rounded=solver(e,w,sea,dt,size,cols,side,cached=cached);ins+=a;outs+=b;hashes.append(digest(moves))
    elapsed=time.perf_counter()-t
    decay=math.exp(-k*k*duration/8);err=[w[f'r{i}c{j}']/mass-(1000+200*avg(j)*decay) for i in range(size) for j in range(1,cols-1)]
    discrete_decay=math.exp(-2*(1-math.cos(k*dx))*duration/(8*dx*dx))
    discrete_err=[w[f'r{i}c{j}']/mass-(1000+200*avg(j)*discrete_decay) for i in range(size) for j in range(1,cols-1)]
    expected_kg=200*2/k*5*(1-decay) # 1mm = 1kg/m²
    return dict(factor=f,dt_ns=dt,candidate=candidate,seconds=elapsed,rmse_mm=math.sqrt(sum(x*x for x in err)/len(err)),semidiscrete_rmse_mm=math.sqrt(sum(x*x for x in discrete_err)/len(discrete_err)),net_out_kg=(outs-ins)/KG,analytic_out_kg=expected_kg,export_error_kg=abs((outs-ins)/KG-expected_kg),residual_ng=sum(initial.values())+ins-outs-sum(w.values()),state_hash=digest(w),receipt_hash=digest(hashes))

def linear(f):
    size,cols,side,g,sea=strip(f);mass=g[-2];dt=g[-1]//4;e=dict.fromkeys(g[0],0)
    # 2000 mm left face, 1000 mm right face, exact linear cell-centre heads.
    w={f'r{i}c{j}':(2000 if j==0 else 1000 if j==cols-1 else 2000-(2*j-1)*100//f)*mass for i in range(size) for j in range(cols)}
    z,ins,outs,moves,_=c.relax(e,w,sea,dt,size,cols,side)
    return dict(factor=f,state_equal=w==z,water_in_ng=ins,water_out_ng=outs,expected_ng=125*KG*dt//s.NS,residual_ng=sum(w.values())+ins-outs-sum(z.values()))

def triangle_integral(x):
    if x<=3:return 0.
    if x<=4:return (x-3)**2/2
    if x<=5:return 1-(5-x)**2/2
    return 1.

def passive(f):
    size,cols,side,g,sea=strip(f);dx=side/1000;dt=g[-1]//4;w=dict.fromkeys(g[0],1000*g[-2]);q=1000*KG*side*dt//(1000*s.NS)
    def exact(shift):return {f'r{i}c{j}':0 if j in (0,cols-1) else round(KG*dx*(triangle_integral(j*dx-shift)-triangle_integral((j-1)*dx-shift))) for i in range(size) for j in range(cols)}
    initial=exact(0);u=initial.copy();moves=[dict(source=f'r{i}c{j}',destination=f'r{i}c{j+1}',amount_ng=q,mode='sea-in' if j==0 else 'sea-out' if j==size else 'internal') for i in range(size) for j in range(size+1)]
    out=0
    for _ in range(s.NS//dt):u,rec=c.tracer(w,w,u,moves,sea,g[2]);out+=rec['tracer_out_ng']
    ref=exact(1);expected=sum(initial.values())-sum(ref.values())
    return dict(factor=f,dt_ns=dt,tracer_out_ng=out,expected_out_ng=expected,l1_kg=sum(abs(u[k]-ref[k]) for k in u)/KG,export_error_kg=abs(out-expected)/KG,residual_ng=sum(initial.values())-sum(u.values())-out,water_residual_ng=(sum(q for x in moves if x['mode']=='sea-in')-sum(q for x in moves if x['mode']=='sea-out'))*(s.NS//dt),initial_ng=sum(initial.values()))

def abrupt(f,candidate):
    # Experiment-only copy; never publish as schema11 state or switch active runtime.
    x=m.genesis(f);m.change(x,0,5000);m.change(x,0,0);g=m.verify(x,0);cfg=x['config'];dt=g[-1]//4;before_out=x['sea_out_ng'];before_solid=x['sediment_out_ng'];gross=0
    for t in range(0,s.NS,dt):
        land=set(x['water_ng'])-set(x['sea']);rain=10*dt*cfg['area_mm2']//10**6;before={k:v+(rain if k in land else 0) for k,v in x['water_ng'].items()}
        w,ins,outs,moves,_=(c.relax if candidate else s.relax)(x['elevation_mm'],before,x['sea'],dt,cfg['rows'],cfg['cols'],cfg['side_mm'])
        bed,sus,rec=r.transport(x['bed_solid_ng'],x['suspended_ng'],before,w,moves,x['sea'],side_mm=cfg['side_mm'],dt_ns=dt,faces=g[2]);gross+=sum(rec['eroded_ng'].values());x.update(water_ng=w,bed_solid_ng=bed,suspended_ng=sus,solver_tick=t+dt)
        x['elevation_mm']=m.elevations(x,g)
        for key,v in [('rain_in_ng',rain*len(land)),('sea_in_ng',ins),('sea_out_ng',outs),('sediment_out_ng',rec['sediment_out_ng'])]:x[key]+=v
        m.reconcile(x,x['sea_level_mm'],g);m.verify(x,t+dt)
    return dict(factor=f,candidate=candidate,water_out_kg=(x['sea_out_ng']-before_out)/KG,sediment_out_kg=(x['sediment_out_ng']-before_solid)/KG,gross_erosion_kg=gross/KG,water_residual_ng=sum(x['water_ng'].values())-x['initial_ng']-x['rain_in_ng']-x['sea_in_ng']+x['sea_out_ng'],solid_residual_ng=sum(x['bed_solid_ng'].values())+sum(x['suspended_ng'].values())+x['sediment_out_ng']-x['initial_solid_ng'])

def main():
    if len(sys.argv)>1 and sys.argv[1]=='single':print(json.dumps(sine(4,cached=sys.argv[2]=='1',duration=1)));return
    if len(sys.argv)>1 and sys.argv[1]=='benchmark':
        pairs=[]
        for fresh in (False,True):
            for i in range(5):
                row={'fresh':fresh,'repeat':i+1}
                for cached in ([False,True] if i%2==0 else [True,False]):
                    start=time.perf_counter();data=json.loads(subprocess.check_output([sys.executable,'-m','tools.experiment_coastal','single',str(int(cached))])) if fresh else sine(4,cached=cached,duration=1);row[str(cached)]=dict(wall=time.perf_counter()-start,**data)
                assert all(row['True'][k]==row['False'][k] for k in ('state_hash','receipt_hash','residual_ng'));pairs.append(row)
        print(json.dumps(pairs,indent=2));return
    print(json.dumps(dict(smooth={str(cand):[sine(f,candidate=cand) for f in (1,2,4)] for cand in (False,True)},temporal=[sine(2,divisor=d) for d in (4,8,16)],linear=[linear(f) for f in (1,2,4)],tracer=[passive(f) for f in (1,2,4)],abrupt={str(cand):[abrupt(f,cand) for f in (1,2,4)] for cand in (False,True)}),indent=2))
if __name__=='__main__':main()
