"""Fixed-step verification of existing SWE stages, not a new solver."""
import json
from math import sin,pi,fsum
from src.swe_2d_candidate import step
from src.swe_stage_retry import retry_pair

L,T,G=4.,.25,9.81


def reference(n,t):
    a=pi/n
    return tuple((1.,.4,.2*sin(a)/a*sin(2*pi*((i+.5)/n-.4*t/L))) for i in range(n))*2


def error(a,b,scale):
    return fsum(abs(x[2]-y[2]) for x,y in zip(a,b))/scale


def trial(n,count):
    dx=L/n; dy=.5; dt=T/count; u=initial=reference(n,0.); bed=(0.,)*(2*n)
    log=[]; impulses=[]; low=1.; cap=0
    def stage(s,d,a,cs):
        return step(n,2,bed,s,dx,dy,d,G,muscl=True,strict=True,terrain=True,adaptive=True,audit=a,courant_log=cs)
    for _ in range(count):
        u,b,d,a,m=retry_pair(u,dt,stage,log)
        if d!=dt: raise ArithmeticError('fixed dt rejected')
        impulses.append(b); low=min(low,m); cap+=sum(v[1] for v in a)
    res=tuple((fsum(v[k] for v in u)-fsum(v[k] for v in initial))*dx*dy-(fsum(v[k-1] for v in impulses) if k else 0.) for k in range(3))
    scale=fsum(abs(v[2]) for v in initial)
    return dict(n=n,steps=count,dt=dt,analytic_l1=error(u,reference(n,T),scale),min_h=low,max_c=max(max(v[2]) for v in log),retries=sum(v[0]=='reject' for v in log),limited_faces=cap,residual=res,depth_qx_drift=max(abs(a[k]-b[k]) for a,b in zip(u,initial) for k in (0,1)),energy_change=.5*dx*dy*(fsum(v[2]**2 for v in u)-fsum(v[2]**2 for v in initial)),states=u)


def experiment():
    fine=trial(16,256); scale=fsum(abs(v[2]) for v in reference(16,0.))
    temporal=[trial(16,c) for c in (16,32,64)]
    for r in temporal: r['self_l1']=error(r['states'],fine['states'],scale)
    spatial=[trial(n,128) for n in (16,32,64)]
    tr=[a['self_l1']/b['self_l1'] for a,b in zip(temporal,temporal[1:])]
    sr=[a['analytic_l1']/b['analytic_l1'] for a,b in zip(spatial,spatial[1:])]
    valid=all(r['min_h']>0 and r['max_c']<=.5 and not r['retries'] and max(map(abs,r['residual']))<=1e-10 and r['depth_qx_drift']<=1e-12 for r in [fine]+temporal+spatial)
    tpass=all(r>=2 for r in tr) and temporal[-1]['self_l1']<=.01
    spass=all(r>1 for r in sr) and spatial[-1]['analytic_l1']<=.02
    return dict(temporal=temporal,temporal_reference=fine,temporal_ratios=tr,spatial=spatial,spatial_ratios=sr,temporal_pass=tpass,spatial_pass=spass,ledger_pass=valid,screen='PASS_BOUNDED' if valid and tpass and spass else 'FAIL_BOUNDED')

if __name__=='__main__': print(json.dumps(experiment(),sort_keys=True,separators=(',',':'),allow_nan=False))
