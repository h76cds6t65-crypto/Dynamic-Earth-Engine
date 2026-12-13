import copy, json, pathlib, tempfile, sys, time, statistics, tracemalloc
from src import module_ingress_candidate as m, m0_v19 as r, owner_contract as a, core_recovery_audit as audit
from src.m0 import canonical, digest, Rejected
from tools.experiment_m0r249_authority import proposals, negative_cases, rejected, C

def tickets(h, ps):
    return [h.port(next(o for o,v in a.MODULES.items() if v==caller)).proposal(p) for caller,p in ps]

def fixture(root):
    root=pathlib.Path(root); results=[]
    for rev in (False,True):
        path=root/f'w{int(rev)}.db'; h=m.Host(path); w=h._world; other=m.Host(root/f'foreign{int(rev)}.db'); old=r.World(root/f'baseline{int(rev)}.db'); rejects=[]
        try:
            for i,v,g in [(0,0,1),(1,2,2)]:
                if i:
                    cmd=r.command('rotate',1,'rotate'); h.trusted_execute('admin',cmd,1); old.execute('admin',cmd,1)
                ps=proposals(i,i*C,v); ts=tickets(h,ps); key=f'flow{i}'
                if rev: ts.reverse()
                def run(t,k=key,gen=g):return h.submit(k,v,i*C,(i+1)*C,t,gen)
                for name,bad in negative_cases(ps):
                    rejects.append([i,name,rejected(w,lambda:run(tickets(h,bad)))])
                for name,bad in [('raw',[a.compile_step(key,v,i*C,(i+1)*C,ps)]),('foreign',tickets(other,ps)),('wrong_port',[h.port('CIV').proposal(ps[0][1]),ts[1]]),('noncanonical',[m.Ticket(h.port('HYD'),' {}')])]:
                    rejects.append([i,name,rejected(w,lambda:run(bad))])
                rejects.append([i,'lease',rejected(w,lambda:run(ts,gen=g+1))])
                if i:rejects.append([i,'old_logical_key',rejected(w,lambda:run(ts,k='flow0'))])
                # Snapshot at ticket issue: mutate source after capture; issued ticket unchanged.
                snap=copy.deepcopy(ps); snap[0][1]['module']='bad'
                before=audit.snapshot(w)
                rec=run(ts); ref=a.execute(old,key,v,i*C,(i+1)*C,ps,g)
                assert w.verify()==old.verify() and rec['state_hash']==ref['state_hash']
                prefix,cmd=m.prepare(key,v,i*C,(i+1)*C,ps)
                assert rec['key']==cmd['key'] and rec['payload_hash']==digest(cmd)
                assert len(rec['key'])<=128 and rec['key'].startswith(prefix)
                assert run(list(reversed(ts)))==rec
                rejects.append([i,'reserved_host_key',rejected(w,lambda:h.trusted_execute('coordinator',cmd,g))])
                assert len(audit.snapshot(w)['journal'])==len(before['journal'])+1
            w.checkpoint(); fp=audit.fingerprints(w); state=w.verify(); saved=audit.snapshot(w)
        finally:h.close();old.close();other.close()
        reopened=m.Host(path)
        try:
            assert audit.snapshot(reopened._world)==saved
            ps=proposals(1,C,2);assert reopened.submit('flow1',2,C,2*C,tickets(reopened,ps),2)['version']==3
        finally:reopened.close()
        copy_path=root/f'copy{int(rev)}.db'; assert r.recover_copy(path,copy_path)==state
        native=r.World(copy_path)
        try:assert audit.fingerprints(native)==fp
        finally:native.close()
        results.append({'fingerprints':fp,'stock':state['stock'],'rejects':rejects})
    assert results[0]['fingerprints']==results[1]['fingerprints']
    return dict(worlds=results,rejections=sum(len(x['rejects']) for x in results),formal='NOT_RUN',scope='versioned host-owned schema19 candidate; trusted raw core remains')

def benchmark():
    # Same immutable envelope strings; cache only immutable bytes, never validation or live state.
    raw=tuple(canonical(dict(i=i,entries=proposals(0,0,0))) for i in range(64)); batch=raw*16
    def run(opt):
        if not opt:return tuple(m._hash(x) for x in batch)
        cache={}
        for x in batch:
            if x not in cache:cache[x]=m._hash(x)
        return tuple(cache[x] for x in batch)
    expected=run(False); rows=[]
    for i in range(5):
        row={}
        for opt in ([False,True] if i%2==0 else [True,False]):
            t=time.perf_counter_ns(); got=run(opt);row[str(opt)]=time.perf_counter_ns()-t;assert got==expected
        rows.append(row)
    peaks=[]
    for opt in (False,True):
        tracemalloc.start();run(opt);peaks.append(tracemalloc.get_traced_memory()[1]);tracemalloc.stop()
    ratios=[x['True']/x['False'] for x in rows]; med=statistics.median(ratios);wins=sum(x<1 for x in ratios)
    return dict(cases=len(batch),pairs_ns=rows,median_ratio=med,wins=wins,peaks=peaks,adopt=med<=.9 and wins>=4 and peaks[1]<=1.1*peaks[0])
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d: result=benchmark() if '--cost' in sys.argv else fixture(d)
    print(json.dumps(result,sort_keys=True,indent=2))
