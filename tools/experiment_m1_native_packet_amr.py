"""I20 actual scheduler-triggered packet remap, resumed shared hydro, guards."""
from fractions import Fraction as F
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from dataclasses import replace
import multiprocessing as mp
import tempfile,json,os
from statistics import median
from time import perf_counter
from src.r02_epoch_physics import fraction,patches
from src.r02_epoch_ledger import pin,token
from src.m1_world_runtime import manifest,open_world,cursor,run
from src.m1_joint_authority import propose,commit_proposal
from src.m1_native_fixed_exchange import prepared,inventory,advance
from src.m1_native_packet_amr import change,choose
from src.m1_native_packet_morph import row_for,packets
from src.r02_joint_checkpoint import wire
from tools.experiment_m1_native_packet_morph import fixture,CFG,DT,reject

def science():
    counts=dict(refine=0,coarsen_control=0,heterogeneous_reject=0,advance=0,reopens=0,forgeries=0,post_remap_advance=0,guards=0)
    closed=fixture();plan=manifest(1,closed,DT,2*DT,native_interface=CFG,fixed_native_exchange=True,packet_morph=True,packet_amr=True,coast_ratios=wire((F(1,100),)*4))
    counts['guards']+=reject(lambda:manifest(1,closed,DT,DT,packet_amr=True))
    with tempfile.TemporaryDirectory() as tmp:
        s=open_world(Path(tmp)/'s.db',plan);start=cursor(plan,token(s.genesis()));s0=s.genesis()['state']
        # Exact refine/coarsen control on imported homogeneous actual column,
        # no claim of a persisted dynamic coarsen after erosion.
        pair=patches(s0['patches']);k=(0,1) if pair[0].cols>1 else (1,0)
        dest=(replace(pair[0],mask=pair[0].mask|{k}),pair[1])
        n,r=change(s0,dest,F(0));back,r2=change(n,pair,F(0))
        assert inventory(s0)==inventory(n)==inventory(back)
        assert s0['stocks']==back['stocks'] and s0['static']==back['static'] and s0['carbon']==back['carbon']
        counts['coarsen_control']+=1
        ctx,*_=prepared(n);ix=next(i for i,key in enumerate(ctx.mesh.keys) if key.startswith(f'A:r{k[0]}c{k[1]}/t'))
        bad=dict(n,static=list(n['static']));r=bad['static'][ix]
        # Move datum and actual elevation together; preserve exact stocks.
        bad['static'][ix]=row_for(dict(r,datum=wire(fraction(r['datum'])+F(1,100))),packets(r['active']),packets(r['substrate']),fraction(r['pore']),F(ctx.mesh.areas[ix]))
        bad['context']=pin([bad['factor'],bad['patches'],bad['interface'],bad['support'],bad['static'],bad['provenance']])
        counts['heterogeneous_reject']+=reject(lambda:change(bad,pair,F(1)),'heterogeneous packet')
        first=run(s,plan,start,None,max_events=1);head=tuple(first['cursor']['head']);opening=s.verify(head)['state']
        chosen,blocked=choose(opening);assert chosen is not None
        pairs=[]
        for i in range(5):
            elapsed={};res={}
            for flag in ((False,True) if i%2==0 else (True,False)):
                t=perf_counter();res[flag]=choose(opening,reuse_opening=flag);elapsed[flag]=perf_counter()-t
            assert res[False]==res[True]==(chosen,blocked)
            pairs.append((elapsed[False],elapsed[True]))
        assert choose(opening,indexed=False)==(chosen,blocked)
        print(json.dumps(dict(benchmark='same packet policy selection; reuse checked opening mesh',pairs=len(pairs),baseline_median_s=median(a for a,b in pairs),reuse_median_s=median(b for a,b in pairs),faster_pairs=sum(b<a for a,b in pairs)),sort_keys=True))
        result=run(s,plan,first['cursor'],None,max_events=8);body=s.verify(tuple(result['cursor']['head']))
        assert result['status']=='COMPLETE'
        prev=s0
        for raw, in s.db.execute('SELECT body FROM epoch_events WHERE seq>0 ORDER BY seq'):
            e=json.loads(raw);state=e['state'];r=e['receipt']
            if e['kind']=='remap':
                counts['refine']+=r['mode']=='refine'
                assert e['tick']==prev['tick'] and state['epoch']==prev['epoch']+1 and inventory(state)==inventory(prev)
                assert state['support']!=prev['support']
                a,*_=prepared(prev);b,*_=prepared(state)
                old={k:(prev['stocks'][i],prev['static'][i],prev['carbon'][i]) for i,k in enumerate(a.mesh.keys) if k.startswith('native:')}
                new={k:(state['stocks'][i],state['static'][i],state['carbon'][i]) for i,k in enumerate(b.mesh.keys) if k.startswith('native:')}
                assert old==new
            else:
                counts['advance']+=1
                if prev['epoch']:
                    counts['post_remap_advance']+=1
                    assert r['seams'] and any(fraction(l[0]) for _,_,_,_,l,_,_ in r['seams'])
                assert r['opening']['water_m3']==r['closing']['water_m3'] and r['opening']['solid_kg']==r['closing']['solid_kg'] and r['opening']['carbon_kg']==r['closing']['carbon_kg']
            prev=state
        s.close()
        path=Path(tmp)/'p.db';l=open_world(path,plan)
        with ExitStack() as stack:
            workers={k:stack.enter_context(ProcessPoolExecutor(1,mp_context=mp.get_context('spawn'))) for k in ('A','B','native')}
            h=token(l.genesis());q,pids=propose(l,h,DT,workers);assert len(pids)==3 and os.getpid() not in pids
            old=h;h=commit_proposal(l,h,q)
            before=path.read_bytes();counts['forgeries']+=reject(lambda:commit_proposal(l,h,replace(q,head=old)))
            assert path.read_bytes()==before
            l.close();l=open_world(path,plan)
            end=run(l,plan,start,workers,recover=True,max_events=8)
            assert end['cursor']==result['cursor'] and l.verify(tuple(end['cursor']['head']))==body
        l.close();counts['reopens']+=1
    assert counts['advance']==2 and counts['refine']>0 and counts['post_remap_advance']>0,counts
    return dict(counts=counts,head=result['cursor']['head'],scope='actual packet remap and subsequent shared hydraulic/source windows; conservative homogeneous coarsen control')

def finite_ocean_science():
    # Same moving packet fixture, but use the far B exterior (A is the native seam).
    from tools.experiment_m1_finite_ocean import cfg
    from src.m1_finite_ocean import unpack,settle_window
    closed=fixture()
    ocean=cfg(w=F(1),area=F(1,8),patches=['B'])
    options=dict(native_interface=CFG,fixed_native_exchange=True,packet_morph=True,packet_amr=True,coast_ratios=wire((F(1,100),)*4))
    plan=manifest(1,closed,DT,2*DT,regional_open=ocean,**options)
    reject(lambda:manifest(1,closed,DT,DT,regional_open=cfg(patches=['A']),**options),'native seam also exterior')
    with tempfile.TemporaryDirectory() as tmp:
        l=open_world(Path(tmp)/'ocean.db',plan);h=token(l.genesis());start=cursor(plan,h)
        res=run(l,plan,start,None,max_events=8)
        assert res['status']=='COMPLETE'
        prev=l.genesis()['state'];counts=dict(advance=0,remap=0,post_remap=0,water=0,carbon=0)
        for raw, in l.db.execute('SELECT body FROM epoch_events WHERE seq>0 ORDER BY seq'):
            e=json.loads(raw);s=e['state'];r=e['receipt']
            if e['kind']=='remap':
                counts['remap']+=1
                assert inventory(prev)==inventory(s) and prev['regional_open']==s['regional_open']
            else:
                counts['advance']+=1;counts['post_remap']+=bool(prev['epoch'])
                ctx,*_,faces,tags=prepared(prev,with_exterior=True)
                assert set(r['open_faces'])==set(faces) and all(ctx.mesh.faces[i][1] is None for i in faces)
                assert all(ctx.mesh.keys[ctx.mesh.faces[i][0]].startswith('B:') for i in faces)
                assert r['finite_ocean']['opening']==prev['regional_open'] and r['finite_ocean']['closing']==s['regional_open']
                assert r['packet_morph'] and r['seams']
                counts['water']+=bool(fraction(r['open_net'][0]))
                counts['carbon']+=bool(fraction(r['open_net'][4]))
                for k in ('water_m3','solid_kg','carbon_kg'):assert r['opening'][k]==r['closing'][k]
            prev=s
        body=l.verify(tuple(res['cursor']['head']));l.close()
        # Independent worker path from genesis, including recover across remap.
        path=Path(tmp)/'worker-ocean.db';l=open_world(path,plan)
        with ExitStack() as stack:
            workers={k:stack.enter_context(ProcessPoolExecutor(1,mp_context=mp.get_context('spawn'))) for k in ('A','B','native')}
            first=run(l,plan,start,workers,max_events=1)
            l.close();l=open_world(path,plan)
            final=run(l,plan,start,workers,recover=True,max_events=8)
            assert final['cursor']==res['cursor'] and l.verify(tuple(final['cursor']['head']))==body
        l.close()
        # Genuine tiny same-stage pool cannot borrow same-window deposits.
        tiny=cfg(w=F(1,10**12),area=F(1,8*10**12),patches=['B'])
        tinyplan=manifest(1,closed,DT,DT,regional_open=tiny,**options)
        path=Path(tmp)/'tiny-ocean.db';l=open_world(path,tinyplan);h=token(l.genesis());before=path.read_bytes()
        reject(lambda:l.commit(h,'advance',dict(opening=pin(l.genesis()['state']),dt_ns=DT)),'shared reservoir opening donor budget')
        assert path.read_bytes()==before;l.close()
    assert counts['advance']==2 and all(counts[k]>0 for k in ('remap','post_remap','water','carbon')),counts
    return dict(counts=counts,head=res['cursor']['head'],scope='I21 bounded finite ocean, packet morph and actual regional AMR')

if __name__=='__main__':
    import sys
    print(json.dumps(finite_ocean_science() if '--finite-ocean' in sys.argv else science(),sort_keys=True))
