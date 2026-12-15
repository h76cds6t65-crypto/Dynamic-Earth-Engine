"""Actual fixed-bed cross-interface payment on native genesis and regional mesh."""
from fractions import Fraction as F
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
import multiprocessing as mp
import tempfile,json,os
from dataclasses import replace
from src.r02_epoch_morph import support,state_for
from src.r02_amr_policy import initial as amr_initial
from src.r02_carbon_carriers import initial as carbon_initial
from src.r02_joint_checkpoint import wire
from src.r02_epoch_physics import fraction
from src.r02_epoch_ledger import token
from src.m1_world_runtime import manifest,open_world,cursor,run
from src.m1_joint_authority import propose,commit_proposal
from src.m1_native_fixed_exchange import prepared,advance
from src.r02_epoch_ledger import pin
from statistics import median
from time import perf_counter
from tools.experiment_m1_native_interface import pair_for,CFG
from tools.experiment_r02_amr_policy import config
from tools.experiment_r02_carbon_carriers import tags
from tools.experiment_r02_epoch_morph import DT,reject

def fixture(stage):
    pair=pair_for(0);_,m=support(pair);areas=tuple(map(F,m.areas))
    b=tuple(2*a for a in areas);d=tuple(-v/(1600*a) for v,a in zip(b,areas));p=tuple(F(0) for a in areas)
    x=tuple((stage*a,F(0),F(0),stage*a*2) for a in areas)
    phys=state_for(pair,0,0,x,b,p,d)
    return carbon_initial(amr_initial(phys,config(pair,m,max_cells=len(m.keys)+7,low=F(0),high=F(1,100),protected=('A:r0c0','B:r0c0'))),tags(x,b,p),mode='amr')

def science():
    counts=dict(cases=0,advances=0,native_to_amr=0,amr_to_native=0,sediment=0,carbon=0,forgeries=0,reopens=0,guards=0)
    heads=[];measurements=[]
    with tempfile.TemporaryDirectory() as tmp:
        for i,stage in enumerate((F(9,2),F(6))):
            closed=fixture(stage);plan=manifest(1,closed,DT,2*DT,native_interface=CFG,fixed_native_exchange=True,coast_ratios=wire((F(1,100),)*4))
            serial=open_world(Path(tmp)/f's{i}.db',plan);start=cursor(plan,token(serial.genesis()));s0=serial.genesis()['state']
            assert 'coast' not in s0 and 'closed' not in s0
            if i==0:
                req=dict(opening=pin(s0),dt_ns=DT)
                for k in range(5):
                    elapsed={};results={}
                    for flag in ((False,True) if k%2==0 else (True,False)):
                        t0=perf_counter();results[flag]=advance(s0,'advance',req,reuse_prepared=flag);elapsed[flag]=perf_counter()-t0
                    assert results[False]==results[True]
                    measurements.append((elapsed[False],elapsed[True]))
            result=run(serial,plan,start,None,max_events=4);body=serial.verify(tuple(result['cursor']['head']))
            assert result['status']=='COMPLETE' and body['state']['static']==s0['static']
            for raw, in serial.db.execute('SELECT body FROM epoch_events WHERE seq>0 ORDER BY seq'):
                e=json.loads(raw);r=e['receipt'];counts['advances']+=1
                for _,edge,u,v,l,z,t in r['seams']:
                    assert l[0]==z[0] and l[3]==z[3]
                    q=fraction(l[0])*(1 if u.startswith('native:') else -1)
                    counts['native_to_amr']+=q>0;counts['amr_to_native']+=q<0
                    counts['sediment']+=bool(fraction(l[3]));counts['carbon']+=any(map(fraction,t))
                for k in ('water_m3','solid_kg','carbon_kg'):assert r['opening'][k]==r['closing'][k]
            serial.close()
            path=Path(tmp)/f'p{i}.db';parallel=open_world(path,plan)
            with ExitStack() as stack:
                workers={k:stack.enter_context(ProcessPoolExecutor(1,mp_context=mp.get_context('spawn'))) for k in ('A','B','native')}
                h=token(parallel.genesis());q,pids=propose(parallel,h,DT,workers);assert len(pids)==3 and os.getpid() not in pids
                before=path.read_bytes();counts['forgeries']+=reject(lambda:commit_proposal(parallel,h,replace(q,receipt='{}')))
                assert path.read_bytes()==before
                h=commit_proposal(parallel,h,q);parallel.close();parallel=open_world(path,plan)
                end=run(parallel,plan,start,workers,recover=True,max_events=4)
                assert end['cursor']==result['cursor'] and parallel.verify(tuple(end['cursor']['head']))==body
            parallel.close();counts['reopens']+=1;counts['cases']+=1;heads.append(result['cursor']['head'][-1])
        counts['guards']+=reject(lambda:manifest(1,closed,DT,DT,fixed_native_exchange=True))
        counts['guards']+=reject(lambda:manifest(1,closed,DT,DT,native_interface=CFG,fixed_native_exchange=True,regional_ratio=2))
    assert counts['advances']==4 and all(counts[k]>0 for k in ('native_to_amr','amr_to_native','sediment','carbon')),counts
    print(json.dumps(dict(benchmark='same trusted fixed-window output, redundant geometry and inventory preparation only',pairs=len(measurements),baseline_median_s=median(a for a,b in measurements),reuse_median_s=median(b for a,b in measurements),faster_pairs=sum(b<a for a,b in measurements)),sort_keys=True))
    return dict(counts=counts,heads=heads,scope='fixed bed real shared native-grid AMR flux; three spawn owners and serial exact replay')
if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
