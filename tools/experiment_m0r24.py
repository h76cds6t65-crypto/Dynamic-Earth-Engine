import math,json,statistics,time,platform
from src.flux_refinement_reference import flux_step,entrainment_exact,entrainment_discrete
from src.abrupt_boundary_reference import Reference
from tools.experiment_m0r23 import strip
from src import natural as n

def run(f,d=4,*,cached=True):
    side=1000//f;mass=side**2*10**6;dt=n.NS*side**2//10**6//d;w=(1000*mass,)+(2000*mass,)*(5*f);initial=sum(w);out=0
    for _ in range(n.NS//dt):
        w,q=flux_step(w,f,dt,cached=cached);out+=q
        if q<0 or sum(w)+out!=initial or any(a>b for a,b in zip(w,w[1:])):raise ArithmeticError('strip balance/order')
    ref=Reference(1);target=ref.export_kg_per_m();export=out/10**12/(side/1000);computed=[v/mass for v in w[1:]]
    return dict(factor=f,divisor=d,steps=n.NS//dt,export_kg_per_m=export,relative_error=abs(export-target)/target,rmse_mm=math.sqrt(sum((a-b)**2 for a,b in zip(computed,ref.averages(5*f)))/(5*f)),residual_ng=sum(w)+out-initial,state=w)

def main():
    space=[run(f) for f in (1,2,4,8)];temporal=[run(4,d) for d in (4,8,16,32)];legacy=[strip(f) for f in (1,2,4,8)];exact=entrainment_exact(1);sed=[]
    for d in (4,8,16,32):
        r=entrainment_discrete(d);sed.append(dict(divisor=d,**r,suspension_relative=abs(r['suspension_kg']-exact[0])/exact[0],export_relative=abs(r['export_kg']-exact[1])/exact[1]))
    pairs=[]
    for i in range(5):
        times={};results={}
        for cached in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns();results[cached]=run(4,cached=cached);times[str(cached)]=(time.perf_counter_ns()-t)/1e6
        assert results[True]==results[False];pairs.append(times)
    print(json.dumps(dict(platform=platform.platform(),python=platform.python_version(),space=space,legacy=legacy,temporal=temporal,temporal_export_differences=[abs(r['export_kg_per_m']-temporal[-1]['export_kg_per_m']) for r in temporal[:-1]],entrainment_exact=exact,entrainment=sed,benchmark=dict(pairs=pairs,median_ms={k:statistics.median(p[k] for p in pairs) for k in pairs[0]})),indent=2))
if __name__=='__main__':main()
