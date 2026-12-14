import json
from dataclasses import replace
from fractions import Fraction as F
from src.r02_exner_volume import inspect,geometry,RHO,PHI
from src.r02_bed_exchange import advance
from src.r01_matched_flux import prepare
from src.e018_subcycle import extensive
from src.mixed_bed_candidate import Column,exchange
from tools.experiment_m0r267_e018 import MASKS,init


def controls():
    assert geometry(F(1600),F(2))==(F(32,53),F(21,53),F(1),F(1,2))
    # 1kg erosion, no settling, then 1kg deposition.
    c=Column(1,1,2,0,0,1600,1,0)
    r=exchange({'a':c},F(1))[0]
    q=inspect(r,{'a':F(0)},F(1))['a']
    assert q[2][3]==-F(1,1600) and q[5]==F(21,84800) and q[6]==0
    c=Column(1,1,1,1,0,1600,0,1)
    r=exchange({'a':c},F(1))[0];q=inspect(r,{'a':F(1,10**9)},F(1))['a']
    assert q[2][3]==F(1,1600) and q[6]==F(1,10**9) and q[-1]>0 and q[8]==0
    rejects=0
    for rr,w,s in ((r,{'a':F(-1)},F(1)),(r,{'a':F(1)},F(2)),(r,{},F(1)),({'a':replace(r['a'],deposited=F(2))},{'a':F(1)},F(1))):
        try:inspect(rr,w,s)
        except ValueError:rejects+=1
        else:raise AssertionError('bad accepted')
    return rejects


def snapshots():
    for mask in MASKS:
        m=prepare(2,3,500,mask).mesh
        for kind in ('rest','pulse','strong','thin'):
            u,s=init(m,kind if kind in ('rest','pulse') else 'moving')
            if kind in ('strong','thin'):
                u=tuple((.2+.02*(i%3),.08,.03*(-1)**i) for i in range(len(m.keys)))
                s=tuple(F(w[0])*F(a)*(i%3+1) for i,(w,a) in enumerate(zip(u,m.areas)))
            x=extensive(m,u,s);b=tuple(F(1,10**10) if kind=='thin' else F(a)*2 for a in m.areas)
            for _ in range(2):
                x,b,log,rec,*_=advance(m,x,b,F(1,4000));surface={k:v[0] for k,v in zip(m.keys,x)}
                yield kind,rec,surface


def science():
    checks=0;windows=0;receipts=0;pore_rows=0;release=fill=unmet=0;rise=F(0);fall=F(0);maxp=F(0)
    for kind,rec,surface in snapshots():
        windows+=1;receipts+=len(rec)
        for sat in (F(0),F(1,2),F(1)):
            a=inspect(rec,surface,sat);assert a==inspect(rec,surface,sat,cached=False)
            assert sum(q[3]+q[4] for q in a.values())==sum(q[7]+q[8] for q in a.values());checks+=1
            for q in a.values():
                pore_rows+=1;release+=bool(q[5]);fill+=bool(q[6]);unmet+=bool(q[-1]);rise=max(rise,q[2][3]);fall=min(fall,q[2][3]);maxp=max(maxp,abs(q[2][1]))
    return dict(windows=windows,microsteps=windows*2,source_receipts=receipts,pore_counterfactual_rows=pore_rows,pore_global_checks=checks,release_rows=release,fill_rows=fill,unsaturated_rows=unmet,max_rise_m=float(rise),max_fall_m=float(fall),max_pore_delta_m3=float(maxp),manufactured_controls=3,rejections=controls(),scope='DIAGNOSTIC_ONLY_NO_FEEDBACK',formal='NOT_RUN')

if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
