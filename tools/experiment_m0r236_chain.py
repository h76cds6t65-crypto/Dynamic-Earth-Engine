import argparse, gc, json, hashlib, statistics, tempfile, time, tracemalloc
from pathlib import Path
from zipfile import ZipFile
from tools.audit_m0r236_chain import verify


def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'))

def oracle(directory,pins):
    rows={}
    with tempfile.TemporaryDirectory() as t:
        for pin in pins:
            with ZipFile(Path(directory)/pin['name']) as z:
                for line in z.read('SHA256SUMS.txt').decode().splitlines():
                    h,n=line.split('  ',1)
                    assert n not in rows
                    p=Path(z.extract(n,t)); actual=hashlib.sha256(p.read_bytes()).hexdigest()
                    assert h==actual; rows[n]=actual
    return rows

def run(directory,pins,cost=False):
    ref=verify(directory,pins); assert ref==verify(directory,pins,streaming=True)
    assert ref['entries']['guidance/Dynamic_Earth_Engine_v0.11.zip']=='2eedcb7ca4e48de954fa592df266d73ccd0ec7c59ae139e58d973345d44bef99'
    if not cost:
        assert ref['entries']==oracle(directory,pins)
        return dict(entries=len(ref['entries']),stages=ref['stages'],supplement_checks=ref['supplement_checks'],merged_manifest_sha256=ref['merged_manifest_sha256'],map_sha256=hashlib.sha256(canonical(ref['entries']).encode()).hexdigest(),oracle_match=True)
    pairs=[]
    for i in range(5):
        row={}
        for stream in ([False,True] if i%2==0 else [True,False]):
            gc.collect(); start=time.perf_counter_ns(); out=verify(directory,pins,streaming=stream); elapsed=time.perf_counter_ns()-start
            assert out==ref; row['stream' if stream else 'read']=elapsed
        pairs.append(row)
    peaks={}
    for stream in (False,True):
        gc.collect(); tracemalloc.start(); out=verify(directory,pins,streaming=stream); peaks['stream' if stream else 'read']=tracemalloc.get_traced_memory()[1]; tracemalloc.stop(); assert out==ref
    ratios=[p['stream']/p['read'] for p in pairs]; median=statistics.median(ratios); wins=sum(r<1 for r in ratios)
    return dict(pairs_ns=pairs,median_ratio=median,wins=wins,peak_bytes=peaks,screen=median<=.95 and wins>=4 and peaks['stream']<=1.05*peaks['read'])

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory');p.add_argument('pins');p.add_argument('--cost',action='store_true');a=p.parse_args();print(canonical(run(a.directory,json.loads(Path(a.pins).read_text()),a.cost)))
