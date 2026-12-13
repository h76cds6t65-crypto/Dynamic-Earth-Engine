"""Direct integrated admission fixture, trusted-host adapter only; no new authority."""
import copy, json, pathlib, statistics, tempfile, time, tracemalloc, sys
from src import owner_contract as a, m0_v19 as r, coupling as c, core_recovery_audit as audit
from src.m0 import Rejected, canonical, digest
from tools.experiment_m0r02 import C, transfer, submissions

def proposals(i, start, version):
    hyd=transfer('hyd',values=(70000-10*i,30000+10*i))
    civ=transfer('civ','grain',8,after=['hyd'],extra=[c.read('water','B',30010+10*i)],values=(12000-2*i,8000+2*i))
    return submissions(hyd,civ,start=start,end=start+C,version=version)

def repin(entry):
    entry[1]['payload_hash']=digest(entry[1]['proposal'])

def negative_cases(ps):
    for name,field,value,drop in [
      ('missing_version','field_version',None,True),('missing_source','source_version',None,True),('missing_target','target_version',None,True),
      ('wrong_version','field_version',2,False),('wrong_source','source_version',99,False),('wrong_target','target_version',99,False),
      ('wrong_support','support','planet',False),('wrong_interval','interval',[0,1],False),('wrong_schema','schema',18,False),('missing_producer','module',None,True)]:
        p=copy.deepcopy(ps)
        if drop: del p[0][1][field]
        else:p[0][1][field]=value
        yield name,p
    for name,field,value,drop in [('missing_unit','unit',None,True),('wrong_unit','unit','kg',False),('wrong_frame','frame','root',False)]:
        p=copy.deepcopy(ps);f=p[0][1]['proposal']['flow']
        if drop:del f[field]
        else:f[field]=value
        repin(p[0]);yield name,p
    for idx,name,owner in [(0,'civ_competes_water','CIV'),(1,'hyd_competes_grain','HYD')]:
        p=copy.deepcopy(ps);entry=copy.deepcopy(p[idx]);q=entry[1]['proposal'];q['id']='contender';q['owner']=owner;entry=(a.MODULES[owner],entry[1]);entry[1]['module']=entry[0];repin(entry);p.append(entry);yield name,p
    p=copy.deepcopy(ps);p[0]=(a.MODULES['CIV'],p[0][1]);yield 'wrong_caller',p
    p=copy.deepcopy(ps);p[0][1]['proposal']['after']=['missing'];repin(p[0]);yield 'unknown_dependency',p
    p=copy.deepcopy(ps);p[0][1]['proposal']['after']=['civ'];repin(p[0]);yield 'cycle',p
    p=copy.deepcopy(ps);p[1][1]['proposal']['reads'][-1]['value']-=1;repin(p[1]);yield 'late_staged_read',p

def rejected(w, fn):
    before=audit.snapshot(w)
    try:fn()
    except Rejected as e:reason=str(e)
    else:raise AssertionError('unexpected acceptance')
    assert audit.snapshot(w)==before
    return reason

def fixture(root):
    root=pathlib.Path(root); worlds=[]; snapshots=[]
    for order in (False,True):
        path=root/f'world{int(order)}.db';w=r.World(path); results=[]
        try:
            for i,version,generation in ((0,0,1),(1,2,2)):
                start=i*C;end=start+C;key=f'flow{i}';ps=proposals(i,start,version)
                if i:
                    rr=w.execute('admin',r.command('rotate',1,'rotate'),1);assert rr['version']==2
                assert w.snapshot()['version']==version
                for name,bad in negative_cases(ps):
                    if order:bad.reverse()
                    reason=rejected(w,lambda:a.execute(w,key,version,start,end,bad,generation))
                    results.append((i,name,reason));snapshots.append(audit.snapshot(w))
                if order:ps.reverse()
                rec=a.execute(w,key,version,start,end,ps,generation)
                assert rec['version']==version+1 and rec['tick']==end
                before=audit.snapshot(w);assert a.execute(w,key,version,start,end,list(reversed(ps)),generation)==rec;assert audit.snapshot(w)==before
                assert w.verify()['stock']=={'water':{'A':70000-10*(i+1),'B':30000+10*(i+1)},'grain':{'A':12000-2*(i+1),'B':8000+2*(i+1)}}
            w.checkpoint();before=audit.snapshot(w);fp=audit.fingerprints(w)
        finally:w.close()
        w=r.World(path)
        try:assert audit.snapshot(w)==before;assert audit.fingerprints(w)==fp
        finally:w.close()
        worlds.append({'rejections':results,'fingerprints':fp,'stock':before['state']['stock'],'journal_rows':len(before['journal'])})
    assert worlds[0]['fingerprints']==worlds[1]['fingerprints']
    # Original native raw coordinator entry cannot prove caller identity from claimed owner labels.
    w=r.World(root/'direct.db')
    try:
        ps=proposals(0,0,0);cmd=a.compile_step('raw',0,0,C,ps)
        bad=copy.deepcopy(cmd);bad['args']['proposals'][1]['owner']='CIV' # sorted civ then hyd
        reasons={'wrong_native_owner':rejected(w,lambda:w.execute('coordinator',bad,1)),
                 'noncoordinator':rejected(w,lambda:w.execute('alice',cmd,1))}
        receipt=w.execute('coordinator',cmd,1);assert receipt['version']==1
        assert all('field_version' not in q for q in cmd['args']['proposals'])
        direct={'rejections':reasons,'trusted_raw_accepts_without_adapter_metadata':True,'receipt_hash':digest(receipt)}
    finally:w.close()
    return {'worlds':worlds,'rejections':sum(len(x['rejections']) for x in worlds),'direct':direct,'formal':'NOT_RUN','local_scope':'trusted_host_abstract_ledger_only'},snapshots

def benchmark(snapshots):
    # Immutable/quiescent input; include actual unequal next-version snapshot and type-only change.
    base=snapshots[0];wrong=copy.deepcopy(base);wrong['state']['version']=False
    pairs=[base,snapshots[-1],wrong]*12
    def run(opt):
        fixed=canonical(base) if opt else None
        return tuple(canonical(x)==(fixed if opt else canonical(base)) for x in pairs)
    assert run(0)==run(1) and run(1)==(True,False,False)*12
    timings=[]
    for i in range(5):
        row={}
        for opt in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns();out=run(opt);row[str(opt)]=time.perf_counter_ns()-t
            assert out==run(0)
        timings.append(row)
    peaks=[]
    for opt in (False,True):
        tracemalloc.start();run(opt);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    ratios=[x['True']/x['False'] for x in timings];med=statistics.median(ratios);wins=sum(x<1 for x in ratios)
    return dict(pairs_ns=timings,median_ratio=med,wins=wins,peaks=peaks,adopt=med<=.9 and wins>=4 and peaks[1]<=1.1*peaks[0],comparisons=len(pairs))

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:report,snaps=fixture(d)
    print(json.dumps(benchmark(snaps) if '--cost' in sys.argv else report,sort_keys=True,indent=2))
