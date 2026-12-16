"""Integrated packet morph source on real I18 mesh, reference T06/M216/R02-25."""
from fractions import Fraction as F
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
import multiprocessing as mp
import tempfile,json,os
from time import perf_counter
from statistics import median
from dataclasses import replace
from src.r02_epoch_morph import support,state_for
from src.r02_amr_policy import initial as amr_initial
from src.r02_carbon_carriers import initial as carbon_initial
from src.r02_joint_checkpoint import wire
from src.r02_epoch_physics import fraction
from src.r02_epoch_ledger import token,pin
from src.m1_world_runtime import manifest,open_world,cursor,run
from src.m1_joint_authority import propose,commit_proposal
from src.m1_native_fixed_exchange import prepared,advance
from src.m1_native_packet_morph import layers,geom,mass
from tools.experiment_m1_native_interface import pair_for,CFG
from tools.experiment_r02_amr_policy import config
from tools.experiment_r02_carbon_carriers import tags
from tools.experiment_r02_epoch_morph import DT,reject

def fixture():
    pair=pair_for(0);_,m=support(pair);areas=tuple(map(F,m.areas))
    b=tuple(2*a for a in areas);d=tuple(-v/(1600*a) for v,a in zip(b,areas));p=tuple(F(0) for a in areas)
    x=tuple((6*a,6*a*F(2,5),F(0),12*a) for a in areas)
    phys=state_for(pair,0,0,x,b,p,d)
    return carbon_initial(amr_initial(phys,config(pair,m,max_cells=len(m.keys)+7,low=F(0),high=F(1,100),protected=('A:r0c0','B:r0c0'))),tags(x,b,p),mode='amr')

def science():
    counts=dict(advances=0,erosion=0,deposition=0,native_deposition=0,fill=0,release=0,local_carbon=0,feedback=0,forgeries=0,reopens=0,guards=0)
    a=((0,F(2)),(1,F(1)));b=((2,F(4)),)
    an,bn=layers(a,b,F(5,2),F(1,2),F(3))
    assert an==((1,F(1)),(2,F(2))) and bn==((2,F(2)),)
    counts['guards']+=reject(lambda:layers(a,b,F(4),F(0),F(3)))
    closed=fixture();plan=manifest(1,closed,DT,2*DT,native_interface=CFG,fixed_native_exchange=True,packet_morph=True,coast_ratios=wire((F(1,100),)*4))
    counts['guards']+=reject(lambda:manifest(1,closed,DT,DT,packet_morph=True))
    with tempfile.TemporaryDirectory() as tmp:
        serial=open_world(Path(tmp)/'s.db',plan);start=cursor(plan,token(serial.genesis()));s0=serial.genesis()['state']
        req=dict(opening=pin(s0),dt_ns=DT)
        r0=advance(s0,'advance',req,reuse_prepared=False,reuse_geometry=False)
        assert r0==advance(s0,'advance',req)
        pairs=[]
        for k in range(7):
            elapsed={};results={}
            for flag in ((False,True) if k%2==0 else (True,False)):
                t0=perf_counter();results[flag]=advance(s0,'advance',req,reuse_geometry=flag);elapsed[flag]=perf_counter()-t0
            assert results[False]==results[True]
            pairs.append((elapsed[False],elapsed[True]))
        print(json.dumps(dict(benchmark='same packet window, reuse unchanged closing geometry after pore payment only',pairs=len(pairs),baseline_median_s=median(a for a,b in pairs),reuse_median_s=median(b for a,b in pairs),faster_pairs=sum(b<a for a,b in pairs)),sort_keys=True))
        result=run(serial,plan,start,None,max_events=4);body=serial.verify(tuple(result['cursor']['head']))
        assert result['status']=='COMPLETE' and body['state']['static']!=s0['static']
        prev=s0
        for raw, in serial.db.execute('SELECT body FROM epoch_events WHERE seq>0 ORDER BY seq'):
            e=json.loads(raw);r=e['receipt'];local=r['packet_morph'];counts['advances']+=1
            for k,er,dep,dry,z0,z1,c0,c1 in local['packets']:
                counts['erosion']+=fraction(er)>0;counts['deposition']+=fraction(dep)>0
                counts['native_deposition']+=k.startswith('native:') and fraction(dep)>0
                counts['feedback']+=z0!=z1
            for release,fill,*_ in local['pore']:
                counts['release']+=fraction(release)>0;counts['fill']+=fraction(fill)>0
            for k,*row in local['carbon']:counts['local_carbon']+=any(map(fraction,row))
            for k in ('water_m3','solid_kg','carbon_kg'):assert r['opening'][k]==r['closing'][k]
            # Independently repeat the actual hydraulic stage with changed bed
            # versus stale genesis bed at the SAME opening stocks. Not an
            # arbitrary perturbation: use the genuine previous closing state.
            if counts['advances']==2:
                from src.e018_subcycle import subcycle_bed
                ctx,x,*_=prepared(prev);oldctx,*_=prepared(s0)
                actual=subcycle_bed(ctx.mesh,x,F(DT,2*10**9),2,ctx.bed,ratio=1)
                stale=subcycle_bed(ctx.mesh,x,F(DT,2*10**9),2,oldctx.bed,ratio=1)
                assert wire(actual[1])==r['physical'] and actual!=stale
            prev=e['state']
        serial.close()
        path=Path(tmp)/'p.db';parallel=open_world(path,plan)
        with ExitStack() as stack:
            workers={k:stack.enter_context(ProcessPoolExecutor(1,mp_context=mp.get_context('spawn'))) for k in ('A','B','native')}
            h=token(parallel.genesis());q,pids=propose(parallel,h,DT,workers);assert len(pids)==3 and os.getpid() not in pids
            before=path.read_bytes();counts['forgeries']+=reject(lambda:commit_proposal(parallel,h,replace(q,receipt='{}')))
            assert path.read_bytes()==before
            h=commit_proposal(parallel,h,q);parallel.close();parallel=open_world(path,plan)
            end=run(parallel,plan,start,workers,recover=True,max_events=4)
            assert end['cursor']==result['cursor'] and parallel.verify(tuple(end['cursor']['head']))==body
        parallel.close();counts['reopens']+=1
    assert counts['advances']==2 and all(counts[k]>0 for k in ('erosion','deposition','native_deposition','fill','local_carbon','feedback')),counts
    return dict(counts=counts,head=result['cursor']['head'],scope='packet-aware T06 source, M216 pore, R02-25 local carbon and actual next hydraulic feedback; fixed mask')
if __name__=='__main__':print(json.dumps(science(),sort_keys=True))
