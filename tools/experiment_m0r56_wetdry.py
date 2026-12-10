import json
from math import hypot
from src.swe_2d_candidate import run


def trial(nx,ny,z,u,dx,dy,t):
    a=[]; r=run(nx,ny,z,u,dx,dy,t,scheme='adaptive_rk2',audit=a)
    return dict(steps=r.steps,min_h=r.min_h,initial_wet=sum(v[0]>0 for v in u),final_wet=sum(v[0]>0 for v in r.states),
        newly_wet=sum(v[0]==0 and w[0]>0 for v,w in zip(u,r.states)),depth_drift=max(abs(v[0]-w[0]) for v,w in zip(u,r.states)),
        max_q=max(hypot(v[1],v[2]) for v in r.states),fallbacks=sum(v[0] for v in a),high=2*nx*ny*len(a)-sum(v[0] for v in a),
        limited_faces=sum(v[1] for v in a),max_stage_speed=max(v[2] for v in a),max_stage_energy=max(v[3] for v in a),residual=r.residual)


def experiment():
    z=tuple(((7*i+3*j)%17)/32 for j in range(6) for i in range(8))
    lake=trial(8,6,z,tuple((max(0.,.25-v),0.,0.) for v in z),.25,.5,2.)
    dry=trial(4,3,(0.,)*12,((0.,0.,0.),)*12,1.,1.,1.)
    slab=trial(32,4,(0.,)*128,tuple((.05 if 12<=i<20 else 0.,0.,0.) for j in range(4) for i in range(32)),.25,.5,.25)
    ledger=lambda r:r['min_h']>=0 and max(map(abs,r['residual']))<=1e-10
    ok=all(ledger(r) for r in (lake,dry,slab)) and lake['newly_wet']==0 and max(lake['depth_drift'],lake['max_q'])<=1e-12 and dry['final_wet']==0 and dry['max_q']==0 and slab['newly_wet']>0 and slab['final_wet']<128 and min(slab['fallbacks'],slab['high'])>0
    return dict(lake=lake,dry=dry,slab=slab,screen='PASS_BOUNDED' if ok else 'FAIL_BOUNDED')

if __name__=='__main__':
    print(json.dumps(experiment(),sort_keys=True,separators=(',',':'),allow_nan=False))
