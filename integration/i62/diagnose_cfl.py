"""Read-only diagnostic of an I62 rejected batch; never append or promote a history."""
import argparse,json,sqlite3,math
from pathlib import Path
from fractions import Fraction as F
from contextlib import closing
from run_common import preflight,source,mask,load_audit,sha,need,DT


def rate_for(m,s,dt_ns):
    from bounded import geometry
    from src.e018_subcycle import hydro
    from src.mixed_hydrostatic_candidate import rates
    x,ls=m.validate(s);dt=F(dt_ns,10**9)
    rain=[F(0) if sea else ar*dt/100000 for ar,sea in zip(m.area,m.sea)]
    z=tuple(float(geometry(a,b,d,ar)[0]) for (a,b,p),d,ar in zip(ls,m.datum,m.area))
    x=tuple((r[0]+w,*r[1:]) for r,w in zip(x,rain));rate,_=rates(m.surface.mesh,hydro(m.surface.mesh,x),z,9.81)
    return rate, float(dt)*rate


def run(a):
    preflight(a)
    from bounded import BoundedSurface,pin
    from src.r02_epoch_ledger import token
    before=sha(a.output);m=BoundedSurface(source(a.source,a.factor),mask(a.factor));audit,_=load_audit(a.overlay/'test_bounded.py')
    with closing(sqlite3.connect(a.output.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)) as db:
        h,raw=db.execute('SELECT hash,body FROM epoch_events ORDER BY seq DESC LIMIT 1').fetchone();b=json.loads(raw);need(token(b)==tuple(json.loads(a.head)) and pin(b)==h,'external head pin');s=b['state']
    passed=[];rejected=None
    for _ in range(a.count):
        rate,cfl=rate_for(m,s,DT)
        try:
            n,r=m(s,'advance',dict(opening=pin(s),dt_ns=DT));audit(m,s,n,r)
            passed.append(dict(tick_ns=n['tick'],state_pin=pin(n),cfl=cfl));s=n
        except (ValueError,ArithmeticError) as e:
            rejected=dict(opening_tick_ns=s['tick'],target_tick_ns=s['tick']+DT,error=str(e),rate_per_s=rate,cfl=cfl,opening_pin=pin(s));break
    need(rejected is not None and rejected['error']=='CFL','no matching CFL rejection')
    # A half-step is a diagnostic of the stability condition, not a new persisted trajectory.
    rate,cfl=rate_for(m,s,DT//2)
    try:
        n,r=m(s,'advance',dict(opening=pin(s),dt_ns=DT//2));audit(m,s,n,r);half=dict(status='PASS',tick_ns=n['tick'],state_pin=pin(n),cfl=cfl)
    except (ValueError,ArithmeticError) as e:half=dict(status='REJECTED',error=str(e),cfl=cfl)
    need(sha(a.output)==before,'diagnostic mutated DB')
    print(json.dumps(dict(factor=a.factor,db_sha256=before,committed_head=b['tick'],ephemeral_success=passed,rejected=rejected,half_step=half,scope='read-only diagnostic; no committed events, no long-time or formal gate claim'),sort_keys=True,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('overlay','base','base_archive','carbon','i59','i61','source','output'):p.add_argument(k,type=Path)
    p.add_argument('factor',type=int,choices=(1,2,4));p.add_argument('head');p.add_argument('--count',type=int,default=16);run(p.parse_args())
