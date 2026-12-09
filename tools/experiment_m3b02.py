"""Local reproducible scenario run and warm validated-pack reuse comparison."""
import json,statistics,time,tempfile,hashlib,platform,sqlite3
from pathlib import Path
from src import scenario_pack as sp,m0_v19 as rt
from src.m0 import digest

def trial(pack):
    with sp.Tutorial(pack) as t:
        out=[]
        while (s:=t.current()) is not None:
            if s['kind']=='action':
                assert t.preview()['status']=='READY';r=t.confirm()
            else:r=t.next()
            assert r.get('status') not in ('UNAVAILABLE','PARTIAL','BLOCKED','GOAL_UNMET');out.append({'kind':s['kind'],'status':r.get('status','OBSERVED')})
        s=t.world.verify();return dict(steps=out,tick_ns=s['tick'],version=s['version'],state_hash=digest(s),profile=s['profile'],tokens=(s['trade'] or {}).get('tokens',{}),projects={k:v['status'] for k,v in (s['land'] or {}).get('projects',{}).items()},contracts={k:v['status'] for k,v in (s['trade'] or {}).get('contracts',{}).items()})

def main():
    raw=Path('content/river_valley_tutorial.json').read_bytes();p=sp.load(raw);n=sp.load(Path('content/natural_observation.json').read_bytes())
    with tempfile.TemporaryDirectory() as tmp:
        main=Path(tmp)/'main.db';w=rt.World(main);w.checkpoint();w.close();before=hashlib.sha256(main.read_bytes()).hexdigest();civil=trial(p);natural=trial(n);after=hashlib.sha256(main.read_bytes()).hexdigest();assert before==after
    def inspect(pack):
        d=pack.data();return (d['id'],len(d['steps']),pack.checksum)
    def run(ref):
        start=time.perf_counter_ns();out=[inspect(sp.load(raw) if ref else p) for _ in range(1000)];return (time.perf_counter_ns()-start)/1e6,digest(out)
    run(True);run(False);pairs=[]
    for i in range(5):
        if i%2:a=run(False);b=run(True)
        else:b=run(True);a=run(False)
        assert a[1]==b[1];pairs.append({'reference_ms':b[0],'reuse_ms':a[0],'hash':a[1]})
    ref=statistics.median(x['reference_ms'] for x in pairs);opt=statistics.median(x['reuse_ms'] for x in pairs)
    print(json.dumps(dict(python=platform.python_version(),sqlite=sqlite3.sqlite_version,civil=civil,natural=natural,main_before=before,main_after=after,benchmark=dict(iterations=1000,pairs=pairs,reference_median_ms=ref,reuse_median_ms=opt,reduction_pct=100*(1-opt/ref))),indent=2))
if __name__=='__main__':main()
