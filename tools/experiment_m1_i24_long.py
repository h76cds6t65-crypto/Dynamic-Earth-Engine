"""I24 preregistered exact long-window controls; no threshold or dt changes.
Run separate CI jobs to preserve partial diagnostics on timeout.
"""
from fractions import Fraction as F
from pathlib import Path
import json,tempfile,sys
from time import perf_counter
from statistics import median
from src.r02_epoch_ledger import pin,token,canonical
from src.m1_world_runtime import manifest,open_world,cursor,run
from src.m1_native_fixed_exchange import advance,prepared,inventory
from src.r02_epoch_physics import fraction
from src.r02_joint_checkpoint import wire
from tools.experiment_m1_native_packet_morph import fixture,CFG,DT
from tools.experiment_m1_finite_ocean import cfg

def bits(x):
    if type(x) is list:
        if len(x)==2 and all(type(z) is str and z.lstrip('-').startswith('0x') for z in x):
            return max(abs(int(z,16)).bit_length() for z in x)
        return max(map(bits,x),default=0)
    if type(x) is dict:return max(map(bits,x.values()),default=0)
    return 0

def emit(**x):print(json.dumps(x,sort_keys=True),flush=True)

def science(mode):
    factor=2 if mode=='scale' else 1
    windows=2 if mode=='scale' else 3
    opts=dict(native_interface=CFG,fixed_native_exchange=True,packet_morph=True,packet_amr=True,coast_ratios=wire((F(1,100),)*4))
    if mode!='historic':opts.update(packet_bedload=True,native_forcing=True,regional_open=cfg(w=F(100),area=F(100),patches=['B']))
    plan=manifest(factor,fixture(),DT,windows*DT,**opts)
    with tempfile.TemporaryDirectory() as tmp:
        l=open_world(Path(tmp)/'long.db',plan,reuse_prefix=True);g=l.genesis()
        cur=cursor(plan,token(g));prev=g['state'];count=remaps=0
        emit(mode=mode,phase='genesis',cells=len(prev['stocks']),dt_ns=DT,windows=windows,genesis=token(g))
        # Match old wire + independent re-audit and new typed reuse with exact output.
        pairs=[]
        for k in range(5):
            elapsed={};result={}
            for flag in ((False,True) if k%2==0 else (True,False)):
                t=perf_counter();result[flag]=advance(prev,'advance',dict(opening=pin(prev),dt_ns=DT),reuse_typed=flag);elapsed[flag]=perf_counter()-t
            assert result[False]==result[True];pairs.append((elapsed[False],elapsed[True]))
        emit(mode=mode,phase='matched_first_window',pairs=pairs,old_median_s=median(a for a,b in pairs),new_median_s=median(b for a,b in pairs),wins=sum(b<a for a,b in pairs))
        while True:
            t=perf_counter();r=run(l,plan,cur,None,max_events=1);elapsed=perf_counter()-t
            cur=r['cursor'];body=l.verify(tuple(cur['head']));s=body['state']
            if body['seq'] and s['tick']!=prev['tick']:
                count+=1;receipt=body['receipt'];rain=fraction(receipt['native_forcing']['rain']) if mode!='historic' else F(0)
                for k in ('water_m3','solid_kg','carbon_kg'):
                    assert fraction(receipt['closing'][k])-fraction(receipt['opening'][k])==(rain if k=='water_m3' else F(0))
                emit(mode=mode,phase='accepted_advance',window=count,head=cur['head'],wall_s=elapsed,cells=len(s['stocks']),bits={k:bits(s[k]) for k in ('stocks','static','carbon')},receipt_bytes=len(canonical(receipt)))
            elif body['seq'] and s['epoch']!=prev['epoch']:
                remaps+=1;assert inventory(s)==inventory(prev)
                emit(mode=mode,phase='accepted_remap',head=cur['head'],wall_s=elapsed,cells=len(s['stocks']))
            prev=s
            if r['status']=='COMPLETE':break
        assert count==windows and remaps>0
        head=tuple(cur['head']);t=perf_counter();l.db.execute('BEGIN')
        try:assert l._replay(reuse_bytes=False)==body
        finally:l.db.rollback()
        emit(mode=mode,phase='full_oracle',wall_s=perf_counter()-t,head=list(head))
        # Independent new connection, no cached prefix. Full replay remains mandatory.
        l.close();l=open_world(Path(tmp)/'long.db',plan);assert l.verify(head)==body;l.close()
        emit(mode=mode,phase='complete',advance=count,remaps=remaps,head=list(head))
if __name__=='__main__':science(sys.argv[1])
