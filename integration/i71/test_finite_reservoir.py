"""Actual original common-core transitions and original independent receipt audit."""
import json,sqlite3,tempfile,time
from pathlib import Path
from types import SimpleNamespace
from fractions import Fraction as F
from copy import deepcopy
from contextlib import closing
from run_uniform import model_for
from run_common import load_audit,sha
ROOT=Path(__file__).resolve().parents[1];r=ROOT/'I62'
def model(f):
    return model_for(SimpleNamespace(overlay=r/'overlay',base=ROOT/'I33/positive',base_archive=ROOT.parent/'files/I33.zip',carbon=r/'carbon',i59=r/'i59',i61=r/'i61',source=r/f'inputs/f{f}.sqlite',factor=f))
m=model(1)
from finite_reservoir import FiniteReservoir,exact,flux
from src.r02_epoch_ledger import Ledger,canonical,pin,token
from src.r02_joint_checkpoint import wire
from src.coast_mixed_support import NG
from layered import mass
audit,_=load_audit(r/'overlay/test_bounded.py')
def check_global(m,a,s):
    x,ls=m.validate(s['core']);w,ss,tag=a.validate(s)
    assert sum(v[0]+l[2] for v,l in zip(x,ls))+w==m.water0+a.water0+exact(s['core']['rain'])
    assert sum(v[3]+mass(l[0]+l[1]) for v,l in zip(x,ls))+ss==m.solid0+a.solid0
    assert sum(map(sum,s['core']['carbon'].values()))+tag==m.carbon0+a.carbon0

def historical(f,m,n):
    path=ROOT/f'I68/f{f}.sqlite';h=sha(path);a=FiniteReservoir(m,F(1));s=a.initial;t=time.perf_counter()
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True)) as db:
        for i in range(1,n+1):
            old=s;s,rec=a(s,'advance',dict(opening=pin(s),dt_ns=1000000))
            b=json.loads(db.execute('select body from epoch_events where seq=?',(i,)).fetchone()[0]);assert canonical(s['core'])==canonical(b['state']) and canonical(rec['core'])==canonical(b['receipt'])
            audit(m,old['core'],s['core'],rec['core']);check_global(m,a,s)
    assert sha(path)==h
    return dict(factor=f,events=n,original_state_receipt_exact=n,original_audits=n,whole_world_water_solid_carbon_exact=n,ocean=s['ocean'],export_ng=str(exact(s['core']['solid_out'])*NG),carbon_export_ng=s['core']['carbon_out'],seconds=time.perf_counter()-t,source_unchanged=True)

def reject(fn,reason):
    try:fn()
    except ValueError as e:assert reason in str(e),str(e)
    else:raise AssertionError('accepted '+reason)

if __name__=='__main__':
    t=time.perf_counter();results=[historical(1,m,40)];print(json.dumps(results[-1]),flush=True)
    m2=model(2);results.append(historical(2,m2,1));print(json.dumps(results[-1]),flush=True)
    m4=model(4);results.append(historical(4,m4,1));print(json.dumps(results[-1]),flush=True)
    old=m2.initial;new,rec=m2(old,'advance',dict(opening=pin(old),dt_ns=1000000));wi,wo,_,_=flux(m2,old,new,rec);assert 0<wi<wo
    a=FiniteReservoir(m2,F(0));b=FiniteReservoir(m2,wi);s=b.initial
    n,rr=b(s,'advance',dict(opening=pin(s),dt_ns=1000000));assert exact(n['ocean']['water_m3'])==wo;check_global(m2,b,n)
    controls=[]
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'deny.sqlite';l=Ledger(p,a.initial,a);h=token(l.genesis());before=sha(p)
        try:
            reject(lambda:l.commit(h,'advance',dict(opening=pin(a.initial),dt_ns=1000000)),'insufficient opening ocean water');controls.append('opening stock overdraw despite net return')
            assert sha(p)==before and l.verify(h)==l.genesis()
        finally:l.close()
        p=Path(d)/'ok.sqlite';l=Ledger(p,b.initial,b);h=token(l.genesis());h=l.commit(h,'advance',dict(opening=pin(s),dt_ns=1000000));assert l.verify(h)['state']==n;l.close();before=sha(p);l=Ledger(p,b.initial,b);assert l.verify(h)['state']==n and sha(p)==before;l.close();controls.append('exact capacity commit/reopen/replay')
    bad=deepcopy(n);bad['ocean']['water_m3']=wire(F(0));reject(lambda:b.validate(bad),'reservoir ledger');controls.append('forged water stock')
    bad=deepcopy(n);bad['ocean']['solid_kg']=wire(F(1));reject(lambda:b.validate(bad),'reservoir ledger');controls.append('forged solid stock')
    bad=deepcopy(n);bad['ocean']['carbon_ng']=1;reject(lambda:b.validate(bad),'reservoir nonnegative/carrier');controls.append('carbon carrier overdraw')
    bad=deepcopy(rec);bad['reset'].pop();reject(lambda:flux(m2,old,new,bad),'reset coverage');controls.append('missing reset')
    bad=deepcopy(rec);bad['reset'].append(bad['reset'][0]);reject(lambda:flux(m2,old,new,bad),'reset identity');controls.append('duplicate reset')
    bad=deepcopy(rec);bad['reset'][0][1][0]=wire(F(100));reject(lambda:flux(m2,old,new,bad),'reset/cumulative ledger');controls.append('forged reset amount')
    reject(lambda:b(s,'advance',dict(opening='bad',dt_ns=1000000)),'reservoir request');controls.append('stale opening')
    result=dict(runs=results,controls=controls,opening_test=dict(required_m3=wire(wi),returned_m3=wire(wo),zero_opening_rejected=True,exact_opening_accepted=True),seconds=time.perf_counter()-t,scope='fresh genesis fixed prescribed head finite clean water supply; sediment/carbon retained in external bookkeeping stock; no ocean mixing, dynamic topology or M1 admission')
    path=ROOT/'I71/result.json';path.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps(result,sort_keys=True),flush=True)
