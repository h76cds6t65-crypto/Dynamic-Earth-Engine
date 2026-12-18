"""Diagnostic profile. Cumulative buckets overlap. Use bench.py for wall time."""
import cProfile
import json
import os
import pstats
import tempfile
from contextlib import closing
from pathlib import Path

from cases import CASES, case, baseline, fixture, insert, verify_inputs
from exact_writer import accelerated
from resume import need


def profile(root,f,seq):
    l,old,prev,want = case(root,f,seq)
    from src.r02_epoch_ledger import canonical
    with tempfile.TemporaryDirectory() as d, closing(fixture(Path(d)/'profile.sqlite')) as db:
        pr = cProfile.Profile()
        with accelerated(l.model):
            pr.enable()
            row = baseline(l,old,prev[1])
            insert(db,row)
            pr.disable()
        need(row==want and canonical(old)==prev[2], 'v1 mismatch')
    s = pstats.Stats(pr)
    def cumulative(match):
        return sum(v[3] for (p,_,n),v in s.stats.items() if match(p,n))
    def own(match):
        return sum(v[2] for (p,_,n),v in s.stats.items() if match(p,n))
    return dict(factor=f,seq=seq,body_bytes=len(row[2].encode()),row_exact=True,
                seconds_profiled=s.total_tt,
                geometry_cum=cumulative(lambda p,n:n=='geometry'),
                validate_cum=cumulative(lambda p,n:n=='validate' and p.endswith('uniform_generated.py')),
                fractions_gcd_self=own(lambda p,n:p.endswith('/fractions.py') or 'math.gcd' in n),
                gcd_self=own(lambda p,n:'math.gcd' in n),
                subprocess_cum=cumulative(lambda p,n:n=='run' and p.endswith('subprocess.py')),
                canonical_cum=cumulative(lambda p,n:n=='canonical'),
                json_cum=cumulative(lambda p,n:n in ('loads','dumps') and p.endswith('json/__init__.py')),
                sha256_self=own(lambda p,n:'sha256' in n or 'hexdigest' in n),
                sqlite_insert_commit_cum=cumulative(lambda p,n:n=='insert' and p.endswith('/cases.py')))


if __name__ == '__main__':
    root = Path(os.environ['M1_ROOT']).resolve()
    verify_inputs(root, CASES)
    for f,seqs in CASES.items():
        for seq in seqs:
            print(json.dumps(profile(root,f,seq)),flush=True)
    verify_inputs(root, CASES)
