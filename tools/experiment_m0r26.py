import json, math, statistics, time, platform
from src.boundary_split_reference import boundary_step
from src.abrupt_boundary_reference import Reference
from src.variable_sediment_reference import split,exact,NG
from src.natural import NS

def spatial(f, smooth, quadratic):
    side=1000//f; mass=side**2*10**6; dt=NS//256; dx=side/1000
    k=math.pi/10; decay=math.exp(-.125*k*k)
    u=[1000*(math.cos(k*i*dx)-math.cos(k*(i+1)*dx))/(k*dx) for i in range(5*f)] if smooth else [1000.]*(5*f)
    w=(1000*mass,)+tuple(round((1000+x)*mass) for x in u); initial=sum(w); out=0
    for _ in range(256):
        w,q=boundary_step(w,f,dt,quadratic=quadratic);out+=q
        if q<0 or sum(w)+out!=initial:raise ArithmeticError('water ledger')
    ref=Reference(1)
    target=1000/k*(1-decay) if smooth else ref.export_kg_per_m()
    avg=[1000+x*decay for x in u] if smooth else ref.averages(5*f)
    export=out/NG/dx
    return dict(factor=f,dt_ns=dt,export_kg_per_m=export,reference=target,signed_relative=(export-target)/target,relative_error=abs(export-target)/target,rmse_mm=math.sqrt(sum((v/mass-a)**2 for v,a in zip(w[1:],avg))/(5*f)),residual_ng=sum(w)+out-initial)

def screen(rows):
    return dict(monotone_export=all(a['relative_error']>b['relative_error'] for a,b in zip(rows,rows[1:])),monotone_rmse=all(a['rmse_mm']>b['rmse_mm'] for a,b in zip(rows,rows[1:])),finest_within_10pct=rows[-1]['relative_error']<=.1)

def main():
    cases={}
    for smooth in (False,True):
        for quadratic in (False,True):
            rows=[spatial(f,smooth,quadratic) for f in (1,2,4,8)]
            cases[f'{"smooth" if smooth else "abrupt"}_{"quadratic" if quadratic else "linear"}']=dict(rows=rows,screen=screen(rows))
    ref=exact(); sed=[]
    for d in (4,8,16,32):
        row={'divisor':d}
        for sym in (False,True):
            stages=split(d,symmetric=sym); final=[x/NG for x in stages[-1]]
            row['symmetric' if sym else 'first_order']=dict(stages_ng=stages,final_kg=final,relative_errors=[abs(x-y)/y for x,y in zip(final,ref[-1])],residual_ng=sum(stages[-1])-11*NG)
        sed.append(row)
    pairs=[]
    for i in range(5):
        timing={}; result={}
        for cached in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns();result[cached]=[split(32,cached=cached) for _ in range(100)];timing[str(cached)]=(time.perf_counter_ns()-t)/1e6/100
        assert result[False]==result[True];pairs.append(timing)
    print(json.dumps(dict(python=platform.python_version(),platform=platform.platform(),space=cases,exact_kg=ref,sediment=sed,benchmark=dict(pairs=pairs,median_ms={k:statistics.median(p[k] for p in pairs) for k in pairs[0]})),indent=2))
if __name__=='__main__':main()
