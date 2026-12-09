import json, math, statistics, time, platform
from src.boundary_split_reference import boundary_step, sediment_split
from src.flux_refinement_reference import entrainment_exact,entrainment_discrete
from src.abrupt_boundary_reference import Reference
from src.natural import NS

def run(f,d=4,*,quadratic=True):
    side=1000//f; mass=side**2*10**6; dt=NS*side**2//10**6//d
    w=(1000*mass,)+(2000*mass,)*(5*f); initial=sum(w); out=0
    for _ in range(NS//dt):
        w,q=boundary_step(w,f,dt,quadratic=quadratic);out+=q
        if q<0 or sum(w)+out!=initial:raise ArithmeticError('water ledger')
    ref=Reference(1); target=ref.export_kg_per_m(); export=out/10**12/(side/1000)
    return dict(factor=f,divisor=d,export_kg_per_m=export,relative_error=abs(export-target)/target,rmse_mm=math.sqrt(sum((v/mass-a)**2 for v,a in zip(w[1:],ref.averages(5*f)))/(5*f)),residual_ng=sum(w)+out-initial,state=w)

def main():
    rows=[run(f) for f in (1,2,4,8)]; linear=[run(f,quadratic=False) for f in (1,2,4,8)]; temporal=[run(4,d) for d in (4,8,16,32)]
    exact=entrainment_exact(1); sed=[]
    for d in (4,8,16,32):
        def metrics(r):return dict(**r,export_relative=abs(r['export_kg']-exact[1])/exact[1],suspension_relative=abs(r['suspension_kg']-exact[0])/exact[0])
        sed.append(dict(divisor=d,split=metrics(sediment_split(d)),legacy=metrics(entrainment_discrete(d))))
    pairs=[]
    for i in range(5):
        timing={}; result={}
        for cached in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns();result[cached]=[sediment_split(32,cached=cached) for _ in range(20)]; timing[str(cached)]=(time.perf_counter_ns()-t)/1e6/20
        assert result[False]==result[True];pairs.append(timing)
    print(json.dumps(dict(platform=platform.platform(),python=platform.python_version(),space=rows,linear=linear,temporal=temporal,exact=exact,sediment=sed,benchmark=dict(pairs=pairs,median_ms={k:statistics.median(p[k] for p in pairs) for k in pairs[0]})),indent=2))
if __name__=='__main__':main()
