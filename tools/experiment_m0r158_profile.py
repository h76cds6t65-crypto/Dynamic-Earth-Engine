"""Fixed independent physical workload plus linked read-only historical diagnostics."""
import argparse, gc, hashlib, json, os, platform, random, resource, sqlite3, statistics, subprocess, sys, tempfile, time
from pathlib import Path
from dataclasses import asdict
from src.receipt_timeline_candidate import packed
from src.profile_workload_candidate import map_timeline
from src.natural_durable_candidate import World
from src import map_snapshot_candidate as maps
from tools import (experiment_m0r149_semantic as sem, experiment_m0r150_radthermal as rad,
    experiment_m0r151_moisture_interface as moist, experiment_m0r152_durable as dur,
    experiment_m0r153_soil_aquifer as soil, experiment_m0r155_estuary as est,
    experiment_m0r156_biomass as bio, experiment_m0r157_timeline as timeline)

def workload(batched=False, verify=False):
    times={};out={};rng=random.Random(158);start=time.perf_counter_ns();cpu=time.process_time_ns()
    def phase(k,fn):
        t=time.perf_counter_ns();c=time.process_time_ns();v=fn();times[k]={'wall_ns':time.perf_counter_ns()-t,'cpu_ns':time.process_time_ns()-c};return v
    def prepare():
        return (sem.fixture(32,rng),[rad.fixture(rng) for _ in range(4)], [moist.fixture(rng) for _ in range(4)],
                dur.setup(158),[soil.fixture(rng,i%2==0) for i in range(4)],
                [est.fixture(158+i) for i in range(4)],[bio.fixture(rng) for _ in range(4)])
    s,r,m,d,w,e,b=phase('fixture_setup',prepare)
    def load():
        return timeline.archive_rows(), maps.load('114',Path('evidence/M0R114-evolution.json').read_bytes()), maps.load('125',Path('evidence/M0R125-subsurface.json').read_bytes())
    rows,h,p=phase('archive_load_and_provenance',load)
    assert len(rows)==3218
    out['M149']=phase('semantic_compile',lambda:sem.compile_plan(*s))
    out['M150']=phase('radiation_thermal',lambda:[[dict(start=asdict(a),forcing=asdict(f),end=asdict(n),receipt=v) for a,f,n,v in rad.trajectory(x,True)] for x in r])
    out['M151']=phase('moisture_water',lambda:[moist.step(*x) for x in m])
    out['M153']=phase('soil_aquifer',lambda:[soil.step(*x) for x in w])
    out['M155']=phase('estuary',lambda:[x[3].export(x[4],x[5],dict(x[3].water)[x[3].outlet]//2,2,3) for x in e])
    out['M156']=phase('biomass',lambda:[bio.step(*x) for x in b])
    reg,g,windows=d
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'world.db';world=phase('db_create',lambda:World(path,reg,g))
        try:
            def commit():
                rr=[world.execute(c) for c,_,_ in windows];assert rr==[v for _,v,_ in windows];return rr
            rr=phase('db_commit',commit)
            cp=phase('db_checkpoint',world.checkpoint);assert cp==windows[-1][2].pin
        finally:world.close()
        world=phase('db_reopen',lambda:World(path,reg,g))
        try:
            def retries():
                rr=[world.execute(c) for c,_,_ in windows];assert rr==[v for _,v,_ in windows];return rr
            retry=phase('db_retry',retries)
            def final():
                state=world.verify();assert state==windows[-1][2]
                return {t:list(world.db.execute('SELECT * FROM '+t+' ORDER BY 1')) for t in ('head','journal','outbox','checkpoint')}
            tables=phase('db_verify_extract',final)
        finally:world.close()
        dbbytes=path.stat().st_size
        out['M152']={'receipts':rr,'checkpoint':cp,'retry':retry,'tables':tables}
    out['M154_M157']=phase('map_timeline',lambda:map_timeline(rows,h,p,batched=batched))
    raw=phase('serialize',lambda:packed(out))
    result={'output_sha256':hashlib.sha256(raw).hexdigest(),'output_bytes':len(raw),'db_bytes':dbbytes,'stages':times,'wall_ns':time.perf_counter_ns()-start,'cpu_ns':time.process_time_ns()-cpu,'rss_highwater_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    if verify:
        assert out['M149']==sem.oracle(s[1])
        for a,v in zip(r,out['M150']): assert rad.check(a)[0]==v
        for a,v in zip(m,out['M151']): assert moist.check(*a)==v
        for a,v in zip(w,out['M153']): assert soil.check(*a)==v
        for a,v in zip(e,out['M155']):
            _,prior,_,prep,state,_=a;expected,_=est.reference(prior,a[0],state,prep.outlet,dict(prep.water)[prep.outlet]//2);assert all(v[k]==x for k,x in expected.items())
        for (a,f),v in zip(b,out['M156']):
            state,allocation=bio.oracle(a,f);assert v['state']==state and v['allocation']==allocation and not any(v['residual'].values())
        for x in out['M154_M157']:
            q=(('M114',maps.PINS['114'],x['stream'],'native-ns'),x['tick']);exp=timeline.oracle(rows,[q])[0];exp=[asdict(r) for r in exp] if exp is not None else None;assert x['before']==exp and all(v['records']==exp for v in x['views'])
    return result,raw

def benchmark():
    expected=workload(False,True)[1];assert workload(True,True)[1]==expected
    ref=hashlib.sha256(expected).hexdigest();runs={}
    for mode in ('cold','warm'):
        pairs=[]
        for i in range(5):
            pair={}
            for b in ((False,True) if i%2==0 else (True,False)):
                gc.collect();t=time.perf_counter_ns()
                if mode=='cold':
                    p=subprocess.run([sys.executable,'-m','tools.experiment_m0r158_profile','single',str(int(b))],capture_output=True,check=True,timeout=60)
                    v=json.loads(p.stdout);v['parent_wall_ns']=time.perf_counter_ns()-t
                else:v,_=workload(b)
                assert v['output_sha256']==ref
                pair[str(b)]=v
            pairs.append(pair)
        key='parent_wall_ns' if mode=='cold' else 'wall_ns';ratios=[p['True'][key]/p['False'][key] for p in pairs];runs[mode]={'pairs':pairs,'ratio':statistics.median(ratios),'faster':sum(x<1 for x in ratios)}
    adopt=all(x['ratio']<=.95 and x['faster']>=4 for x in runs.values())
    return {'scope':'independent candidate workload with pinned historical map/time query linkage, not common physics','env':{'python':sys.version,'platform':platform.platform(),'cpu_count':os.cpu_count(),'sqlite':sqlite3.sqlite_version},'ref_sha256':ref,'runs':runs,'adopted':adopt}

if __name__=='__main__':
    if sys.argv[1:2]==['single']: print(json.dumps(workload(bool(int(sys.argv[2])))[0],sort_keys=True))
    elif sys.argv[1:2]==['verify']:
        x,a=workload(False,True);y,b=workload(True,True);assert a==b;print(json.dumps({'baseline':x,'candidate':y},sort_keys=True));Path('evidence/M0R158-output.json').write_bytes(a)
    else: print(json.dumps(benchmark(),sort_keys=True))
