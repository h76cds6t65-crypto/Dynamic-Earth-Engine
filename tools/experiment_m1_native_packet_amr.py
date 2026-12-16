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


def bedload_science():
    from src.m1_native_bedload import pay,demands,capacity,W,TC
    from tools.experiment_m1_finite_ocean import cfg
    from time import perf_counter
    # Two competing faces and erosion exhaust one opening donor. Incoming
    # stock cannot pay another face during this same source window.
    active=(F(1),F(0),F(0))
    faces=((0,0,1,F(2)),(1,0,2,F(2)),(2,1,2,F(1)))
    control=pay(active,(F(2),F(0),F(0)),faces)
    assert control==pay(active,(F(2),F(0),F(0)),faces[::-1],indexed=False)
    assert control[0][0]==F(1,3) and control[1]==(F(2,3),F(0),F(0))
    assert control[3][-1][-1]==0 and control[-1]==2
    assert capacity(0)==0 and W>0 and TC>0
    # Compare directly to the pinned JS material implementation, not a
    # second Python transcription. Native kernel timing remains distinct.
    import subprocess,math
    js="""const {configurableFactory}=require('./tools/m0r268_material_registry.js');const c={schema:1,mode:'physical',fluid:{density:1000,nu:1e-6},settling:'FC-v1',bedload:'WP-v1',materials:[{id:'quartz-0p8mm',diameter:.0008,density:2650,c1:18,c2:1,erosionShields:.045,bedload:true}]};const x=configurableFactory(c).ctx;console.log(JSON.stringify([x.get(0).w,x.get(0).tc,...[0,.5,1,2,10].map(t=>x.capacity(0,t))]));"""
    ref=json.loads(subprocess.check_output(['node','-e',js],text=True))
    assert all(math.isclose(a,b,rel_tol=1e-14,abs_tol=1e-15) for a,b in zip(ref,[W,TC,*map(capacity,(0,.5,1,2,10))],strict=True))
    reject(lambda:pay(active,(F(2),F(0),F(0)),faces+(faces[0],)))
    closed=fixture()
    # Increase the fixture velocity within existing physical bounds so WP
    # exceeds its threshold; keep this separate from original M1 genesis.
    from src.r02_epoch_morph import unpack,state_for
    from src.r02_amr_policy import initial as ai
    from src.r02_carbon_carriers import initial as ci,decode
    from tools.experiment_r02_amr_policy import config
    base=closed['base'];pair,m,x,b,p,d=unpack(base['physical'])
    x=tuple((v[0],v[0]*F(3,2),v[2],v[3]) for v in x)
    closed=ci(ai(state_for(pair,0,0,x,b,p,d),base['policy']),decode(closed['carbon']),mode='amr')
    options=dict(native_interface=CFG,fixed_native_exchange=True,packet_morph=True,packet_amr=True,packet_bedload=True,coast_ratios=wire((F(1,100),)*4))
    plan=manifest(1,closed,DT,2*DT,regional_open=cfg(w=F(1),area=F(1,8),patches=['B']),**options)
    reject(lambda:manifest(1,closed,DT,DT,packet_bedload=True))
    def bits(obj):
        # Only measure actual fraction wire numerators/denominators, not
        # serialized JSON length. Exact stored numbers remain unchanged.
        if isinstance(obj,list):
            if len(obj)==2 and all(type(z) is str and z.lstrip('-').startswith('0x') for z in obj):
                return max(abs(int(z,16)).bit_length() for z in obj)
            return max((bits(z) for z in obj),default=0)
        if isinstance(obj,dict):return max((bits(z) for z in obj.values()),default=0)
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        l=open_world(Path(tmp)/'bed.db',plan);g=l.genesis();start=cursor(plan,token(g))
        ctx,x,b,p,c=prepared(g['state']);active=tuple(sum(fraction(v) for _,v in z['active']) for z in g['state']['static'])
        pairs=[]
        for i in range(5):
            elapsed={};values={}
            for flag in ((False,True) if i%2==0 else (True,False)):
                t=perf_counter();values[flag]=demands(ctx.mesh,x,active,F(DT,10**9),indexed=flag);elapsed[flag]=perf_counter()-t
            assert values[False]==values[True];pairs.append((elapsed[False],elapsed[True]))
        print(json.dumps(dict(benchmark='FC/WP demand scan versus indexed payment, identical',pairs=pairs,baseline_median_s=median(a for a,b in pairs),indexed_median_s=median(b for a,b in pairs)),sort_keys=True),flush=True)
        first=run(l,plan,start,None,max_events=1);t=perf_counter();one=l.verify(tuple(first['cursor']['head']));replay1=perf_counter()-t
        result=run(l,plan,first['cursor'],None,max_events=8);t=perf_counter();body=l.verify(tuple(result['cursor']['head']));replay2=perf_counter()-t
        assert result['status']=='COMPLETE'
        counts=dict(advance=0,remap=0,bed_faces=0,bed_carbon=0,erosion=0,post_remap=0,native_seam_bed_faces=0)
        prev=g['state']
        for raw, in l.db.execute('SELECT body FROM epoch_events WHERE seq>0 ORDER BY seq'):
            e=json.loads(raw);s=e['state'];r=e['receipt']
            if e['kind']=='remap':
                counts['remap']+=1;assert inventory(prev)==inventory(s)
            else:
                counts['advance']+=1;counts['post_remap']+=bool(prev['epoch'])
                z=r['packet_morph']['bedload'];counts['bed_faces']+=sum(fraction(v)>0 for _,_,_,v in z['faces'])
                counts['bed_carbon']+=sum(fraction(v)>0 for _,_,_,v in z['carbon'])
                mesh=prepared(prev)[0].mesh
                counts['native_seam_bed_faces']+=sum(fraction(v)>0 and mesh.keys[i].startswith('native:')!=mesh.keys[j].startswith('native:') for _,i,j,v in z['faces'])
                counts['erosion']+=sum(fraction(v)>0 for v in z['erosion'])
                assert all(fraction(e)+fraction(o)<=fraction(a) for e,o,a in zip(z['erosion'],z['outgoing'],z['opening_active']))
                assert sum(map(fraction,z['outgoing']))==sum(map(fraction,z['incoming']))
                assert r['finite_ocean'] and r['seams']
                for k in ('water_m3','solid_kg','carbon_kg'):assert r['opening'][k]==r['closing'][k]
            prev=s
        assert bits(one['state'])>0 and bits(body['state'])>0
        print(json.dumps(dict(profile='actual ledger full replay, not speed comparison',first_s=replay1,second_s=replay2,first_bits=bits(one['state']),second_bits=bits(body['state'])),sort_keys=True),flush=True)
        l.close()
        path=Path(tmp)/'worker.db';l=open_world(path,plan)
        with ExitStack() as stack:
            workers={k:stack.enter_context(ProcessPoolExecutor(1,mp_context=mp.get_context('spawn'))) for k in ('A','B','native')}
            first=run(l,plan,start,workers,max_events=1);l.close();l=open_world(path,plan)
            final=run(l,plan,start,workers,recover=True,max_events=8)
            assert final['cursor']==result['cursor'] and l.verify(tuple(final['cursor']['head']))==body
        l.close()
    assert counts['advance']==2 and all(counts[k]>0 for k in ('remap','bed_faces','bed_carbon','erosion','post_remap')),counts
    return dict(counts=counts,head=result['cursor']['head'],scope='bounded scalar FC/WP joint active payment with packet AMR and finite ocean')


def forcing_science():
    from src.m1_native_forcing import mask,rain,reset
    from src.m1_finite_ocean import unpack
    from tools.experiment_m1_finite_ocean import cfg
    from src.m1_native_fixed_exchange import advance
    closed=fixture()
    options=dict(native_interface=CFG,fixed_native_exchange=True,packet_morph=True,packet_amr=True,packet_bedload=True,native_forcing=True,coast_ratios=wire((F(1,100),)*4))
    ocean=cfg(w=F(100),area=F(100),patches=['B'])
    plan=manifest(1,closed,DT,2*DT,regional_open=ocean,**options)
    reject(lambda:manifest(1,closed,DT,DT,native_forcing=True))
    with tempfile.TemporaryDirectory() as tmp:
        l=open_world(Path(tmp)/'forcing.db',plan);g=l.genesis();start=cursor(plan,token(g))
        opening=g['state'];ctx,x,*_=prepared(opening)
        sea=mask(ctx.mesh,opening['static'],1,F(1))
        assert sea and all(ctx.mesh.keys[i].startswith('native:') for i in sea)
        assert any(k.startswith('native:') and i not in sea for i,k in enumerate(ctx.mesh.keys))
        # Stage timings are observational only and must not change receipts.
        req=dict(opening=pin(opening),dt_ns=DT);prof={}
        a=advance(opening,'advance',req,profile=prof)
        assert a==advance(opening,'advance',req)
        print(json.dumps(dict(profile=prof,scope='one actual forcing window, not benchmark'),sort_keys=True),flush=True)
        res=run(l,plan,start,None,max_events=8);assert res['status']=='COMPLETE'
        body=l.verify(tuple(res['cursor']['head']))
        counts=dict(advance=0,remap=0,rain=0,reset=0,water_import=0,water_export=0,solid_export=0,post_remap=0)
        prev=opening
        for raw, in l.db.execute('SELECT body FROM epoch_events WHERE seq>0 ORDER BY seq'):
            e=json.loads(raw);s=e['state'];r=e['receipt']
            if e['kind']=='remap':
                counts['remap']+=1;assert s['native_forcing']==prev['native_forcing'] and inventory(prev)==inventory(s)
            else:
                counts['advance']+=1;counts['post_remap']+=bool(prev['epoch'])
                z=r['native_forcing'];q=fraction(z['rain']);rr=z['reset']
                counts['rain']+=q>0;counts['reset']+=bool(rr['rows'])
                for key in ('water_import','water_export','solid_export'):counts[key]+=fraction(rr[key])>0
                assert q==sum(fraction(v) for _,v in z['rain_rows'])
                assert fraction(s['native_forcing']['rain'])==fraction(prev['native_forcing']['rain'])+q
                assert all(k not in z['opening_sea'] for k,_ in z['rain_rows'])
                assert rr['closing']==s['regional_open']
                assert fraction(r['closing']['water_m3'])-fraction(r['opening']['water_m3'])==q
                for k in ('solid_kg','carbon_kg'):assert r['opening'][k]==r['closing'][k]
                m=prepared(prev)[0].mesh
                se=set(z['opening_sea'])
                assert all(m.keys[i] not in se and m.keys[j] not in se for _,i,j,_ in r['packet_morph']['bedload']['faces'])
                for k in rr['sea']:
                    i=m.keys.index(k)
                    assert s['stocks'][i][1:]==wire((F(0),)*3)
                    assert s['static'][i]['pore']==s['static'][i]['capacity']
            prev=s
        l.close()
        path=Path(tmp)/'worker.db';l=open_world(path,plan)
        with ExitStack() as stack:
            workers={k:stack.enter_context(ProcessPoolExecutor(1,mp_context=mp.get_context('spawn'))) for k in ('A','B','native')}
            first=run(l,plan,start,workers,max_events=1);l.close();l=open_world(path,plan)
            final=run(l,plan,start,workers,recover=True,max_events=8)
            assert final['cursor']==res['cursor'] and l.verify(tuple(final['cursor']['head']))==body
        l.close()
        # Pool stage kept identical but reset demand alone exceeds opening stock.
        tiny=cfg(w=F(1,100),area=F(1,100),patches=['B'])
        tinyplan=manifest(1,closed,DT,DT,regional_open=tiny,**options)
        path=Path(tmp)/'tiny.db';l=open_world(path,tinyplan);g=l.genesis();before=path.read_bytes()
        reject(lambda:l.commit(token(g),'advance',dict(opening=pin(g['state']),dt_ns=DT)),'shared reservoir opening reset budget')
        assert path.read_bytes()==before;l.close()
    assert counts['advance']==2 and all(counts[k]>0 for k in ('rain','reset','water_import','remap','post_remap')),counts
    return dict(counts=counts,head=res['cursor']['head'],scope='bounded native rain and connected finite-pool reset on packet AMR')


def prefix_science():
    from tools.experiment_m1_finite_ocean import cfg
    from src.r02_epoch_ledger import canonical
    from hashlib import sha256
    from time import perf_counter
    closed=fixture()
    options=dict(native_interface=CFG,fixed_native_exchange=True,packet_morph=True,packet_amr=True,packet_bedload=True,native_forcing=True,coast_ratios=wire((F(1,100),)*4))
    plan=manifest(1,closed,DT,2*DT,regional_open=cfg(w=F(100),area=F(100),patches=['B']),**options)
    with tempfile.TemporaryDirectory() as tmp:
        full=open_world(Path(tmp)/'full.db',plan);g=full.genesis();start=cursor(plan,token(g))
        result=run(full,plan,start,None,max_events=8);head=tuple(result['cursor']['head']);body=full.verify(head)
        cached=open_world(Path(tmp)/'cached.db',plan,reuse_prefix=True)
        # Real suffix commits and scheduler verification; no pre-seeded cache.
        a=run(cached,plan,start,None,max_events=1)
        b=run(cached,plan,a['cursor'],None,max_events=8)
        assert b==dict(result,events=b['events']) and cached.verify(head)==body
        assert list(full.db.execute('SELECT * FROM epoch_events ORDER BY seq'))==list(cached.db.execute('SELECT * FROM epoch_events ORDER BY seq'))
        pairs=[]
        for i in range(5):
            elapsed={};values={}
            for flag in ((False,True) if i%2==0 else (True,False)):
                t=perf_counter();values[flag]=(cached if flag else full).verify(head);elapsed[flag]=perf_counter()-t
            assert values[False]==values[True]==body;pairs.append((elapsed[False],elapsed[True]))
        # Full physical oracle remains available even on opt-in ledger.
        cached.db.execute('BEGIN')
        try:assert cached._replay(reuse_bytes=False)==body
        finally:cached.db.rollback()
        # Change earlier body and recompute its row hash: prefix must reject.
        seq,h,raw=cached.db.execute('SELECT * FROM epoch_events WHERE seq=1').fetchone()
        forged=json.loads(raw);forged['receipt']['mode']='forged'
        text=canonical(forged);hh=sha256(text.encode()).hexdigest()
        cached.db.execute('BEGIN IMMEDIATE')
        try:
            cached.db.execute('UPDATE epoch_events SET hash=?,body=? WHERE seq=?',(hh,text,seq))
            reject(lambda:cached._replay(),'trusted replay prefix changed')
        finally:cached.db.rollback()
        cached.db.execute('BEGIN IMMEDIATE')
        try:
            cached.db.execute('DELETE FROM epoch_events WHERE seq=?',(head[0],))
            reject(lambda:cached._replay(),'trusted replay prefix truncated')
        finally:cached.db.rollback()
        assert cached.verify(head)==body
        cached.close();cached=open_world(Path(tmp)/'cached.db',plan,reuse_prefix=True)
        assert cached._prefix==() and cached.verify(head)==body
        full.close();cached.close()
    return dict(pairs=pairs,full_median_s=median(a for a,b in pairs),prefix_median_s=median(b for a,b in pairs),faster=sum(b<a for a,b in pairs),head=list(head),scope='same verified history repeated verify; in-process prefix rehash, full suffix and fresh reopen')

if __name__=='__main__':
    import sys
    print(json.dumps(prefix_science() if '--prefix' in sys.argv else forcing_science() if '--forcing' in sys.argv else bedload_science() if '--bedload' in sys.argv else finite_ocean_science() if '--finite-ocean' in sys.argv else science(),sort_keys=True))
