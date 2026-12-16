"""Preregistered same-genesis bounded stock projection, original flux unchanged."""
from fractions import Fraction as F
from pathlib import Path
from time import perf_counter
import json,sys,tempfile
from src.r02_epoch_ledger import pin,token,canonical
from src.m1_world_runtime import manifest,open_world,cursor,run
from src.m1_native_fixed_exchange import prepared,inventory,advance
from src.r02_epoch_physics import fraction
from src.r02_joint_checkpoint import wire
from src.m1_bounded_precision import LIMIT,FIELDS,Q
from tools.experiment_m1_i24_long import bits,emit
from tools.experiment_m1_native_packet_morph import fixture,CFG,DT,reject
from tools.experiment_m1_finite_ocean import cfg

# Absolute local SI comparison threshold registered before execution; not M1 10%.
ERROR=F(1,10**7)
def opts():
    return dict(native_interface=CFG,fixed_native_exchange=True,packet_morph=True,packet_amr=True,packet_bedload=True,native_forcing=True,regional_open=cfg(w=F(100),area=F(100),patches=['B']),coast_ratios=wire((F(1,100),)*4))
def exercise(path,windows,bounded):
    plan=manifest(1,fixture(),DT,windows*DT,bounded_precision=bounded,**opts())
    l=open_world(path,plan,reuse_prefix=True);g=l.genesis();cur=cursor(plan,token(g));opening=g['state'];prev=opening
    emit(phase='genesis',bounded=bounded,head=cur['head'],physical=pin({k:v for k,v in opening.items() if k!='bounded_precision'}))
    count=remaps=0;receipt_max=0;start=perf_counter();last=None
    while True:
        r=run(l,plan,cur,None,max_events=1);cur=r['cursor'];last=l.verify(tuple(cur['head']));s=last['state']
        if s['tick']!=prev['tick']:
            count+=1;receipt=last['receipt'];rain=fraction(receipt['native_forcing']['rain'])
            if bounded:
                pr=receipt['precision_projection'];before=inventory(prev);after=inventory(s)
                for k in FIELDS:assert fraction(after['accounted'][k])-fraction(before['accounted'][k])==(rain if k=='water_m3' else F(0))
                assert pr['reserve_close']==s['bounded_precision']['reserve']
                assert max(bits(s[k]) for k in ('stocks','static','carbon','regional_open'))<=128
            else:
                for k in FIELDS:assert fraction(receipt['closing'][k])-fraction(receipt['opening'][k])==(rain if k=='water_m3' else F(0))
            receipt_max=max(receipt_max,len(canonical(receipt)))
            if count<=3 or count%5==0 or count==windows:emit(phase='advance',bounded=bounded,window=count,head=cur['head'],bits={k:bits(s[k]) for k in ('stocks','static','carbon','regional_open')},receipt_bytes=len(canonical(receipt)),wall_s=perf_counter()-start)
        elif s['epoch']!=prev['epoch']:
            remaps+=1;assert inventory(s)==inventory(prev)
        prev=s
        if r['status']=='COMPLETE':break
    assert count==windows and remaps>0
    wall=perf_counter()-start;head=tuple(cur['head'])
    if bounded:
        assert s['bounded_precision']['windows']==windows
        reserve=tuple(map(fraction,s['bounded_precision']['reserve']))
        assert all(0<=v<=LIMIT for v in reserve)
        # Actual fresh full replay, no in-process prefix. Exact stored body.
        l.close();t=perf_counter();l=open_world(path,plan);assert l.verify(head)==last
        emit(phase='fresh_full_oracle',wall_s=perf_counter()-t,head=list(head))
    l.close()
    emit(phase='complete',bounded=bounded,windows=count,remaps=remaps,head=list(head),wall_s=wall,receipt_max=receipt_max,db_bytes=path.stat().st_size,reserve=[float(fraction(v)) for v in s.get('bounded_precision',{}).get('reserve',[])])
    return opening,s,wall,receipt_max

def compare(path):
    ga,a,ta,ra=exercise(path/'exact.db',3,False);gc,c,tc,rc=exercise(path/'bounded.db',3,True)
    assert ga=={k:v for k,v in gc.items() if k!='bounded_precision'}
    ma,x,b,p,t=prepared(a);mc,y,bn,pn,tn=prepared(c)
    assert ma.mesh.keys==mc.mesh.keys and a['support']==c['support'] and a['epoch']==c['epoch']
    errors={}
    for name,one,two in [('stocks',x,y),('carbon',t,tn),('bed',[(z,) for z in b],[(z,) for z in bn]),('pore',[(z,) for z in p],[(z,) for z in pn]),('height',[(z,) for z in ma.bed],[(z,) for z in mc.bed])]:
        err=max(abs(v-w) for r,s in zip(one,two,strict=True) for v,w in zip(r,s,strict=True));errors[name]=float(err);assert err<=ERROR,(name,float(err))
    for k in ('water','sediment','dissolved','suspended'):
        err=abs(fraction(a['regional_open']['pool'][k])-fraction(c['regional_open']['pool'][k]));errors['pool_'+k]=float(err);assert err<=ERROR
    emit(phase='matched_compare',errors=errors,threshold=float(ERROR),exact_wall_s=ta,bounded_wall_s=tc,exact_receipt_max=ra,bounded_receipt_max=rc)

def main():
    reject(lambda:manifest(1,fixture(),DT,DT,bounded_precision=True))
    with tempfile.TemporaryDirectory() as t:
        path=Path(t)
        if sys.argv[1]=='compare':compare(path)
        else:exercise(path/'long.db',20,True)
if __name__=='__main__':main()
