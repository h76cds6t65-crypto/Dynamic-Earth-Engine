import hashlib, json, pathlib, random, statistics, sys, time, tracemalloc
from dataclasses import asdict
from src.evidence_index_candidate import Record, EvidenceIndex, scan, recovery_state

COMMITS = ('a5b31cf3f5996eb984320cef12173a847447d3be','e0b7708f200b47221e9f9f6ce9c667a91b8ef1b9','8dee2f016d12bfba25ea714d942a00531eb96af0','68614dbbbcd44ed6c89616cab654adbff35a18d6','5e573556aa9c6aaf1ded7c16e3f68e14d2fc3db3','94c80044341cc22b344842e59e1298ca1b3a7c56','87651fccd4355aed3d7863323949d226c8fbeb55','3ac52c60e0643c4c7a3c743b8593c6905222e8ce','a3f66383f7ee63290715cf1f429b39333214e584')

def role(path):
    if 'failure' in path.lower() or 'startup' in path.lower() or 'import-error' in path.lower(): return 'failure'
    if path.startswith('tests/'): return 'test'
    if path.startswith(('src/','tools/')): return 'source'
    if path.endswith('.log'): return 'log'
    if path.startswith('evidence/') and path.endswith('.json') and not any(x in path for x in ('cost','summary')): return 'raw'
    return 'metadata'

def records(root=pathlib.Path('.')):
    rows = []
    for n, commit in enumerate(COMMITS, 129):
        matches = list((root/'evidence').glob(f'M0R{n}-*-summary.json'))
        if len(matches)!=1: raise ValueError('missing/duplicate summary')
        summary = json.loads(matches[0].read_text())
        if not summary['version'].startswith(f'M0R{n}-'): raise ValueError('wrong version')
        if n>129 and summary['parent'] != COMMITS[n-130]: raise ValueError('wrong parent')
        for path, digest in sorted(summary['evidence_sha256'].items()):
            row = Record(summary['version'],commit,path,digest,summary['status'],role(path))
            if hashlib.sha256((root/path).read_bytes()).hexdigest()!=digest: raise ValueError('evidence mismatch: '+path)
            rows.append(row)
    return tuple(rows)

def main(cost=False):
    rows = records(); index = EvidenceIndex(rows); rng = random.Random(138)
    keys = [r.key for r in rows]+[(r.version+'-wrong',r.commit,r.path) for r in rows]+[(r.version,'0'*40,r.path) for r in rows]+[(r.version,r.commit,'missing') for r in rows]
    rng.shuffle(keys)
    expected = [scan(rows,k) for k in keys]
    assert expected == [index.lookup(k) for k in keys]
    if cost:
        samples=[]
        for i in range(5):
            pair={}
            for indexed in ([False,True] if i%2==0 else [True,False]):
                t=time.perf_counter_ns()
                for _ in range(30):
                    result=[index.lookup(k) for k in keys] if indexed else [scan(rows,k) for k in keys]
                    assert result == expected
                pair[str(indexed)]=time.perf_counter_ns()-t
            samples.append(pair)
        cold=[]
        for i in range(5):
            pair={}
            for indexed in ([False,True] if i%2==0 else [True,False]):
                t=time.perf_counter_ns()
                for _ in range(300):
                    result=EvidenceIndex(rows).lookup(keys[0]) if indexed else scan(rows,keys[0])
                    assert result == expected[0]
                pair[str(indexed)]=time.perf_counter_ns()-t
            cold.append(pair)
        tracemalloc.start(); trial=EvidenceIndex(rows); mem=tracemalloc.get_traced_memory(); tracemalloc.stop()
        return {'cold_samples_ns':cold,'cold_calls_per_side':300,'cold_median_ratio':statistics.median(x['True']/x['False'] for x in cold),'index_traced_current_peak_bytes':mem,'samples_ns':samples,'queries_per_pair_side':30*len(keys),'median_ratio':statistics.median(x['True']/x['False'] for x in samples),'scope':'warm in-memory lookup only; excludes build, disk and full archive verification'}
    return {'records':[asdict(r) for r in rows],'queries':len(keys),'hits':sum(x is not None for x in expected),'misses':sum(x is None for x in expected),'exact_match':True,'roles':{role:sum(r.role==role for r in rows) for role in sorted({r.role for r in rows})}}

if __name__=='__main__':
    print(json.dumps(main('cost' in sys.argv),sort_keys=True,separators=(',',':')))
