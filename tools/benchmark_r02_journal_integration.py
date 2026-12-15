"""Paired complete refresh + full replay on the same immutable actual Journal."""
import hashlib
import json
from pathlib import Path
from statistics import median
import tempfile
from time import perf_counter_ns
import tracemalloc
from src.r02_joint_checkpoint import Journal
from src.r02_journal_archive import replay
from src.r02_journal_tiers import Mirror
from src.r02_journal_integration import refresh_from_journal, verify_stream
from tools.experiment_r02_worker_checkpoint import cases, DT


def benchmark():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        _, _, _, _, c, x = next(v for v in cases() if v[:4] == (0,300,200,False))
        j = Journal(root/'source.db',c,x)
        for _ in range(3):
            j.commit(j.head()[0],DT,1)
        previous = j.head()[0]
        prefix = tuple(j.db.execute('SELECT seq,pin,body FROM joint ORDER BY seq'))
        for _ in range(5):
            j.commit(j.head()[0],DT,1)
        target = j.head()[0]
        reference = j.verify()
        source_sha = hashlib.sha256((root/'source.db').read_bytes()).hexdigest()
        def run(kind, name, trace=False):
            m = Mirror(root/name)
            m.refresh(prefix,None,previous,lambda rows: replay(j,rows,previous)[1])
            if trace:
                tracemalloc.start()
            start = perf_counter_ns()
            if kind == 'baseline':
                snapshot = tuple(j.db.execute('SELECT seq,pin,body FROM joint ORDER BY seq'))
                physical = lambda rows: replay(j,rows,target)[1]
                m.refresh(snapshot,previous,target,physical)
                checked = m.verify(target,physical)
            else:
                result = refresh_from_journal(m,j,previous,target)
                verified = verify_stream(m,j,target)
            elapsed = perf_counter_ns()-start
            peak = tracemalloc.get_traced_memory()[1] if trace else None
            if trace:
                tracemalloc.stop()
            assert tuple(m.rows()) == tuple(j.db.execute('SELECT seq,pin,body FROM joint ORDER BY seq'))
            if kind == 'baseline':
                assert replay(j,checked,target) == reference
            else:
                assert result == verified == reference
            m.close()
            return elapsed,peak,(root/name).stat().st_size
        pairs=[]
        for i in range(5):
            order = ('baseline','stream') if i%2==0 else ('stream','baseline')
            results = {kind:run(kind,f'{kind}-{i}.db')[0] for kind in order}
            pairs.append([results['baseline'],results['stream']])
        base=run('baseline','baseline-memory.db',True)
        stream=run('stream','stream-memory.db',True)
        assert hashlib.sha256((root/'source.db').read_bytes()).hexdigest()==source_sha
        ratios=[b/a for a,b in pairs]
        j.close()
        return dict(scope='actual immutable 3:2 wet source, 3-window prefix to 8-window head; full refresh plus full physical verify; excludes construction, no solver acceleration',pairs_ns=pairs,median_ratio=median(ratios),wins=sum(r<1 for r in ratios),traced_peak_bytes=[base[1],stream[1]],mirror_bytes=[base[2],stream[2]],source_bytes=(root/'source.db').stat().st_size,source_sha_unchanged=True)


if __name__ == '__main__':
    print(json.dumps(benchmark(),sort_keys=True))
